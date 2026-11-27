"""Kit de tinta a mano: trazos de plumilla, manchas, texturas y manos.

Todo se dibuja con polígonos rellenos: ningún trazo SVG/stroke.
Se dibuja a 2x (supermuestreo) y se reduce a la resolución de diseño.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageChops, ImageFilter

INK = (23, 11, 8)          # #170b08 sepia-negro
FINE = (77, 20, 10)        # #4d140a rojo oscuro para trazos finos

# Paleta bloqueada (5 colores + tonos de piel)
COBALT = (47, 79, 168)
COBALT_D = (32, 52, 120)
SKIN = (232, 130, 106)     # salmón, para todo el reparto
SKIN_D = (184, 90, 78)
SKIN_L = (246, 170, 146)
CREAM = (241, 228, 200)
CREAM_D = (205, 190, 205)  # sombra violácea sobre crema
GOLD = (226, 176, 52)
GOLD_D = (176, 120, 40)
RED = (192, 57, 43)
RED_D = (140, 38, 40)
LILAC = (222, 212, 240)
MOUTH = (58, 13, 8)

S = 2  # supermuestreo
GROSOR = 0.82   # factor de los contornos (la referencia usa una plumilla fina)


def catmull(pts, closed=False, n=8):
    P = np.asarray(pts, float)
    if len(P) < 2:
        return P
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([P[0], P, P[-1]])
    out = []
    ts = np.linspace(0, 1, n, endpoint=False)
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in ts:
            t2, t3 = t * t, t * t * t
            out.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    if not closed:
        out.append(P[-2])
    return np.array(out)


def blob(cx, cy, rx, ry, seed, lump=0.05, n=40, jowl=0.0, jaw=0.0, rot=0.0, top_flat=0.0):
    """Masa irregular (cabezas, narices, nubes). jowl ensancha abajo, jaw alarga la barbilla."""
    rng = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.ones_like(th)
    for k in (2, 3, 5):
        r += lump / k * 2 * np.sin(k * th + rng.uniform(0, 6.28))
    s = np.sin(th)
    x = np.cos(th) * rx * r * (1 + jowl * np.clip(s, 0, None))
    y = s * ry * r + jaw * np.clip(s, 0, None) ** 2
    if top_flat:
        y = np.where(s < 0, y * (1 - top_flat), y)
    c, sn = np.cos(rot), np.sin(rot)
    return np.stack([cx + x * c - y * sn, cy + x * sn + y * c], 1)


def offset(pts, d):
    """Desplaza un contorno cerrado d px hacia dentro (d < 0: hacia fuera). Válido para las manchas de blob()."""
    P = catmull(pts, closed=True, n=4)
    t = np.roll(P, -1, axis=0) - np.roll(P, 1, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9
    N = np.stack([-t[:, 1], t[:, 0]], 1)
    # orientar la normal hacia el centroide
    c = P.mean(0)
    if np.mean(np.sum(N * (c - P), axis=1)) < 0:
        N = -N
    return P + N * d


def masa(cx, cy, rx, ry, seed, bultos=(), lump=0.04, n=64):
    """Cabeza o cuerpo como una masa con bultos donde se quieran: papadas, mofletes, chichones, mentón.

    bultos: (ángulo, cantidad, anchura) — el ángulo en radianes medido como en blob() (pi/2 = abajo),
    la cantidad en fracción del radio y la anchura en radianes. Da siluetas asimétricas y grumosas.
    """
    rng = np.random.default_rng(seed)
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    r = np.ones_like(th)
    for k in (2, 3, 5, 7):
        r += lump / k * 2 * np.sin(k * th + rng.uniform(0, 6.28))
    for a, amp, w in bultos:
        d = np.angle(np.exp(1j * (th - a)))
        r += amp * np.exp(-(d / w) ** 2)
    return np.stack([cx + np.cos(th) * rx * r, cy + np.sin(th) * ry * r], 1)


def ik(hombro, objetivo, l1, l2, codo=1):
    """Cinemática inversa de dos huesos: ángulos (brazo, antebrazo) para llevar la mano al objetivo.

    Los segmentos se dibujan apuntando hacia +y desde su pivote; R(a) los orienta. codo=±1 elige hacia
    qué lado se dobla. Devuelve (a1, a2, codo_xy).
    """
    S = np.asarray(hombro, float)
    P = np.asarray(objetivo, float)
    v = P - S
    D = np.clip(np.linalg.norm(v), 1e-6, l1 + l2 - 1e-3)
    base = np.arctan2(-v[0], v[1])
    al = np.arccos(np.clip((l1 * l1 + D * D - l2 * l2) / (2 * l1 * D), -1, 1))
    a1 = base + codo * al
    E = S + l1 * np.array([-np.sin(a1), np.cos(a1)])
    w = P - E
    a2 = np.arctan2(-w[0], w[1])
    return a1, a2, E


class Layer:
    """Capa RGBA de diseño (w x h) dibujada a 2x."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.rng = np.random.default_rng(0)

    def seed(self, n):
        # se resiembra al empezar cada parte del cuerpo
        self.rng = np.random.default_rng(n)

    # ---- rellenos -----------------------------------------------------
    def _poly(self, pts):
        return [(float(x) * S, float(y) * S) for x, y in pts]

    def fill(self, pts, color, smooth=True, jitter=0.6, alpha=255):
        P = catmull(pts, closed=True) if smooth else np.asarray(pts, float)
        if jitter:
            P = P + self.rng.normal(0, jitter, P.shape)
        if alpha == 255:
            self.d.polygon(self._poly(P), fill=color + (255,))
        else:
            tmp = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(tmp).polygon(self._poly(P), fill=color + (alpha,))
            self.im.alpha_composite(tmp)

    def ellipse(self, cx, cy, rx, ry, color):
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=color + (255,))

    def clipped(self, shape_pts, painter):
        """Pinta con painter(layer) en una capa temporal recortada a shape_pts (o a la unión de una lista de formas)."""
        tmp = Layer(self.w, self.h)
        tmp.rng = self.rng
        painter(tmp)
        mask = Image.new('L', self.im.size, 0)
        md = ImageDraw.Draw(mask)
        formas = shape_pts if isinstance(shape_pts, (list, tuple)) and len(shape_pts) and np.ndim(shape_pts[0]) == 2 else [shape_pts]
        for f in formas:
            md.polygon(self._poly(catmull(f, closed=True)), fill=255)
        a = ImageChops.multiply(tmp.im.getchannel('A'), mask)
        tmp.im.putalpha(a)
        self.im.alpha_composite(tmp.im)

    # ---- tinta --------------------------------------------------------
    def ink(self, pts, w=4.0, color=INK, wob=0.8, taper=(True, True), alpha=255, n=8):
        C = catmull(pts, False, n)
        if len(C) < 2:
            return
        seg = np.linalg.norm(np.diff(C, axis=0), axis=1)
        sl = np.concatenate([[0], np.cumsum(seg)])
        L = sl[-1] + 1e-6
        t = sl / L
        d = np.gradient(C, axis=0)
        d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9
        N = np.stack([-d[:, 1], d[:, 0]], 1)
        ph = self.rng.uniform(0, 6.28, 3)
        C = C + N * (wob * (0.6 * np.sin(sl / 23 + ph[0]) + 0.4 * np.sin(sl / 9 + ph[1])))[:, None]
        pr = 0.62 + 0.24 * np.sin(sl / 37 + ph[2]) + 0.14 * np.sin(sl / 11 + ph[0] * 1.7)
        tl = min(0.35, 22 / L)
        env = np.ones_like(t)
        if taper[0]:
            env *= np.clip(t / tl, 0, 1) ** 0.65
        if taper[1]:
            env *= np.clip((1 - t) / tl, 0, 1) ** 0.65
        hw = w * 0.5 * pr * env + 0.12
        poly = np.vstack([C + N * hw[:, None], (C - N * hw[:, None])[::-1]])
        if alpha == 255:
            self.d.polygon(self._poly(poly), fill=color + (255,))
        else:
            tmp = Image.new('RGBA', self.im.size, (0, 0, 0, 0))
            ImageDraw.Draw(tmp).polygon(self._poly(poly), fill=color + (alpha,))
            self.im.alpha_composite(tmp)

    def fine(self, pts, w=2.2):
        self.ink(pts, w=w, color=FINE, alpha=190, wob=0.5)

    def outline(self, pts, w=4.5, pieces=3, color=INK):
        """Contorno cerrado hecho con varios trazos que se solapan (afilados en los extremos)."""
        w = w * GROSOR
        P = catmull(pts, closed=True, n=4)
        n = len(P)
        k = n // pieces
        for i in range(pieces):
            a = i * k - 3
            idx = [(j % n) for j in range(a, a + k + 7)]
            self.ink(P[idx], w=w * self.rng.uniform(0.85, 1.15), color=color, n=2)

    def bordes(self, pts, w=4.5, color=INK):
        """Contorno de lados rectos (marcos, cajas): un trazo por lado, que se pasa un poco en las esquinas."""
        w = w * GROSOR
        P = np.asarray(pts, float)
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]
            d = (b - a) / (np.linalg.norm(b - a) + 1e-9)
            self.ink([a - d * 3, (a + b) / 2, b + d * 3], w=w * self.rng.uniform(0.85, 1.15), color=color, n=3)

    def silueta(self, formas, color, w=4.5):
        """Varias formas unidas en una sola masa: solo se entinta el contorno exterior.

        Truco de cel: primero se entintan todas, luego se rellenan encogidas, y el relleno
        tapa las líneas interiores (así no se ven los círculos con que se construye una nube o un gorro).
        """
        for f in formas:
            self.outline(f, w=w)
        for f in formas:
            self.fill(offset(f, w * 0.5), color, smooth=False, jitter=0)

    def mechon(self, raiz, ang, largo, ancho, curva=0.0, color=INK):
        """Un mechón de pelo: trazo grueso que se afila hasta una púa (bigotes, cejas, flequillos)."""
        x, y = raiz
        mx = x + np.cos(ang) * largo * 0.55 + np.cos(ang + np.pi / 2) * curva * largo
        my = y + np.sin(ang) * largo * 0.55 + np.sin(ang + np.pi / 2) * curva * largo
        tx = x + np.cos(ang + curva * 1.6) * largo
        ty = y + np.sin(ang + curva * 1.6) * largo
        self.ink([(x, y), (mx, my), (tx, ty)], w=ancho, color=color, taper=(False, True), wob=0.4)

    def pliegue(self, a, b, w=3.4, curva=0.15, color=INK):
        """Pliegue de tela: trazo que nace fino, engorda y muere en punta, algo curvo."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        m = (a + b) / 2 + np.array([-d[1], d[0]]) * curva
        self.ink([a, m, b], w=w, color=color, taper=(True, True), wob=0.6)

    def tension(self, centro, angulos, largo, w=3.0, desde=0.25):
        """Pliegues que irradian de un punto de tensión (axila, botón, nudo del delantal)."""
        cx, cy = centro
        for a in angulos:
            l = largo * self.rng.uniform(0.7, 1.15)
            p0 = (cx + np.cos(a) * l * desde, cy + np.sin(a) * l * desde)
            p1 = (cx + np.cos(a) * l, cy + np.sin(a) * l)
            self.pliegue(p0, p1, w=w * self.rng.uniform(0.8, 1.2), curva=self.rng.normal(0, 0.12))

    def zeta(self, p, ang, n=3, largo=34, w=3.0):
        """Pliegues de compresión en zigzag (codos, rodillas, cintura recogida)."""
        x, y = p
        ca, sa = np.cos(ang), np.sin(ang)
        for i in range(n):
            off = (i - (n - 1) / 2) * largo * 0.55
            ox, oy = x - sa * off, y + ca * off
            l = largo * self.rng.uniform(0.7, 1.1)
            self.pliegue((ox - ca * l / 2, oy - sa * l / 2), (ox + ca * l / 2 + sa * 8, oy + sa * l / 2 - ca * 8), w=w, curva=0.25 * (-1) ** i)

    # ---- texturas -----------------------------------------------------
    def ticks(self, cx, cy, rx, ry, count, length=9, w=2.2, ang=None, color=FINE, alpha=190):
        for _ in range(count):
            x = cx + self.rng.uniform(-rx, rx)
            y = cy + self.rng.uniform(-ry, ry)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1:
                continue
            a = self.rng.uniform(0, np.pi) if ang is None else ang + self.rng.normal(0, 0.25)
            dx, dy = np.cos(a) * length / 2, np.sin(a) * length / 2
            self.ink([(x - dx, y - dy), (x + dx, y + dy)], w=w, color=color, alpha=alpha, wob=0.2, n=3)

    def dots(self, cx, cy, rx, ry, count, r=1.6, color=FINE):
        for _ in range(count):
            x = cx + self.rng.uniform(-rx, rx)
            y = cy + self.rng.uniform(-ry, ry)
            if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 > 1:
                continue
            rr = r * self.rng.uniform(0.6, 1.3)
            self.ellipse(x, y, rr, rr * 0.85, color)

    def dash_rows(self, x0, y0, x1, y1, gap=14, length=10, w=2.0, color=FINE):
        y = y0
        row = 0
        while y < y1:
            x = x0 + (row % 2) * length
            while x < x1:
                self.ink([(x, y), (x + length * 0.8, y + self.rng.normal(0, 0.8))], w=w, color=color, alpha=170, wob=0.2, n=3)
                x += length * 2
            y += gap
            row += 1

    def crack(self, x, y, ang, length, depth=2):
        pts = [(x, y)]
        for _ in range(4):
            ang += self.rng.normal(0, 0.5)
            x += np.cos(ang) * length / 4
            y += np.sin(ang) * length / 4
            pts.append((x, y))
        self.ink(pts, w=2.4, color=FINE, alpha=200)
        if depth:
            mx, my = pts[2]
            self.crack(mx, my, ang + self.rng.choice([-0.9, 0.9]), length * 0.5, depth - 1)

    def sparkle(self, cx, cy, r, color=(255, 250, 225)):
        p = []
        for i in range(8):
            a = i * np.pi / 4
            rr = r if i % 2 == 0 else r * 0.18
            p.append((cx + np.cos(a) * rr, cy + np.sin(a) * rr))
        self.fill(p, color, smooth=False, jitter=0)

    def done(self):
        """Reduce a la resolución de diseño con filtro Lanczos (antialias)."""
        return self.im.resize((self.w, self.h), Image.LANCZOS)


# ---- manos ------------------------------------------------------------
def hand(L, cx, cy, ang, scale=1.0, lit=True, ring=False, seed=1, spread=0.22, espejo=False, manga=None):
    """Dorso de la mano con dedos acolchados, arrugas en nudillos, uña corta y anillo.

    espejo=True pone el pulgar al otro lado (mano contraria); manga=color dibuja el antebrazo con su manga.
    """
    L.seed(seed)
    base = SKIN if lit else SKIN_D
    nail = SKIN_L if lit else SKIN
    ca, sa = np.cos(ang), np.sin(ang)

    def tr(x, y):
        x, y = (-x if espejo else x) * scale, y * scale
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    if manga is not None:      # antebrazo que se mete en la manga
        arm = [tr(x, y) for x, y in ((-46, 60), (46, 60), (62, 240), (-58, 250))]
        L.fill(arm, base, smooth=False)
        L.ink([arm[0], arm[3]], w=3.6)
        L.ink([arm[1], arm[2]], w=3.6)
        cuff = [tr(x, y) for x, y in ((-70, 215), (75, 205), (95, 420), (-90, 430))]
        L.fill(cuff, manga, smooth=False)
        L.bordes(cuff, w=4)
        L.fine([tr(-60, 260), tr(70, 252)], w=2.2)
    # dedos (apuntan hacia -y en local): largos, más anchos en la raíz, con almohadillas en las falanges
    fingers = [(-44, 128, -spread * 1.5), (-15, 150, -spread * 0.5), (15, 142, spread * 0.5), (43, 112, spread * 1.5)]
    formas, info = [], []
    for i, (fx, ln, fa) in enumerate(fingers):
        cf, sf = np.cos(fa), np.sin(fa)

        def rot(x, y, fx=fx, cf=cf, sf=sf):
            return (fx + x * cf - y * sf, y * cf + x * sf)
        segs = []
        for side in (-1, 1):
            for k in np.linspace(0, 1, 7):
                y = -20 - ln * k
                bulge = (17 - 5 * k) + 2.2 * np.sin(k * np.pi * 3)
                segs.append((side * bulge, y))
        pts = segs[:7] + [(0, -20 - ln - 12)] + segs[7:][::-1]
        formas.append([tr(*rot(x, y)) for x, y in pts])
        info.append((rot, ln))
    th = [(-40, 20), (-78, -5), (-112, -48), (-122, -78), (-104, -86), (-82, -62), (-55, -36), (-30, -10)]
    formas.append([tr(x, y) for x, y in th])
    palm = blob(0, 5, 64, 60, seed + 9, lump=0.04, n=28, top_flat=0.15)
    formas.append([tr(x, y) for x, y in palm])
    wrist = [(-44, 40), (44, 40), (46, 120), (-44, 120)]
    formas.append([tr(x, y) for x, y in wrist])
    # una sola silueta: sin líneas donde los dedos se juntan con el dorso
    L.silueta(formas, base, w=3.6)
    for i, (rot, ln) in enumerate(info):
        tip = -20 - ln
        # uña corta y pálida que termina antes de la yema
        NP = [tr(*rot(x, y)) for x, y in ((-8, tip + 22), (8, tip + 22), (8, tip + 2), (0, tip - 3), (-8, tip + 2))]
        L.fill(NP, nail)
        L.outline(NP, w=1.6, pieces=1, color=FINE)
        # arrugas de los nudillos de las falanges
        for kk in (0.38, 0.68):
            y = -20 - ln * kk
            for dx in (-5, 1, 6):
                L.fine([tr(*rot(dx, y)), tr(*rot(dx + 1, y - 5))], w=1.6)
        # bulto del nudillo grande y tendón hacia la muñeca
        L.fine([tr(*rot(-9, -14)), tr(*rot(0, -21)), tr(*rot(9, -14))], w=2)
        if ring and i == 2:
            yr = -20 - ln * 0.18
            L.ink([tr(*rot(-19, yr)), tr(*rot(19, yr))], w=9, color=GOLD_D, taper=(False, False))
            L.ink([tr(*rot(-19, yr)), tr(*rot(19, yr))], w=5, color=GOLD, taper=(False, False))
    for fx in (-30, 0, 28):
        L.fine([tr(fx * 0.8, -5), tr(fx * 0.5, 30)], w=1.6)
    L.fine([tr(-60, -10), tr(-48, 12)], w=2)       # pliegue del pulgar
    L.ticks(*tr(0, 15), 40 * scale, 30 * scale, 10, length=6)


# ---- figurantes ---------------------------------------------------------
def figurante(L, x, y, escala, semilla, ropa, piel, sombra=False, suelo=None):
    """Extra de multitud: misma línea, menos marcas. (x, y) es la base del cuello; con suelo (una y), de cuerpo entero.

    ropa: lista de colores de la paleta de la historia; piel: (tono, tono_sombra).
    Cada semilla da una complexión, una cabeza y un sombrero o peinado distintos.
    """
    rng = np.random.default_rng(semilla)
    L.seed(semilla)
    s = escala
    ancho = rng.uniform(0.75, 1.35)
    alto = rng.uniform(0.85, 1.2)
    sk = piel[1] if sombra else piel[0]
    col = ropa[rng.integers(len(ropa))]
    if suelo is not None and suelo > y + 150 * s:      # abrigo hasta el suelo y piernas
        abrigo = [(x - 120 * s * ancho, y + 120 * s), (x + 120 * s * ancho, y + 120 * s),
                  (x + 135 * s * ancho, suelo - 90 * s), (x - 135 * s * ancho, suelo - 90 * s)]
        for dx in (-45, 45):
            pie = [(x + (dx - 22) * s, suelo - 100 * s), (x + (dx + 22) * s, suelo - 100 * s), (x + (dx + 30) * s, suelo), (x + (dx - 26) * s, suelo)]
            L.fill(pie, INK, smooth=False)
        L.fill(abrigo, col, smooth=False)
        L.bordes(abrigo, w=3.2)
        L.pliegue((x - 30 * s, y + 200 * s), (x - 40 * s, suelo - 110 * s), w=2.6)
    # hombros
    hom = blob(x, y + 150 * s, 150 * s * ancho, 130 * s, semilla + 1, lump=0.04, top_flat=0.3)
    L.fill(hom, col)
    L.outline(hom, w=3.4, pieces=2)
    # cabeza grumosa con rasgos apiñados
    hx, hy = x + rng.uniform(-8, 8) * s, y - 70 * s * alto
    cab = blob(hx, hy, 62 * s * rng.uniform(0.85, 1.2), 78 * s * alto, semilla + 2, lump=0.07, jowl=rng.uniform(0, 0.25))
    L.fill(cab, sk)
    L.clipped(cab, lambda t: t.fill([(hx + 15 * s, hy - 200 * s), (hx + 200 * s, hy - 200 * s), (hx + 200 * s, hy + 200 * s), (hx - 25 * s, hy + 200 * s)],
                                    piel[1], smooth=False, jitter=0))
    L.outline(cab, w=3.2, pieces=2)
    ey = hy - 6 * s
    for dx in (-17, 17):
        L.ellipse(hx + dx * s, ey, 4.5 * s, 5 * s, INK)
    L.ink([(hx + 2 * s, ey + 6 * s), (hx + 10 * s, ey + 30 * s), (hx - 2 * s, ey + 34 * s)], w=2.6 * s ** 0.5)
    boca = rng.choice(['linea', 'o', 'sonrisa'])
    if boca == 'o':
        L.ellipse(hx, hy + 48 * s, 9 * s, 12 * s, MOUTH)
    elif boca == 'sonrisa':
        L.ink([(hx - 18 * s, hy + 44 * s), (hx, hy + 52 * s), (hx + 18 * s, hy + 44 * s)], w=2.6 * s ** 0.5)
    else:
        L.ink([(hx - 14 * s, hy + 48 * s), (hx + 14 * s, hy + 47 * s)], w=2.6 * s ** 0.5)
    tipo = rng.choice(['gorra', 'bombin', 'pelo', 'calvo', 'panuelo'])
    top = hy - 78 * s * alto
    if tipo == 'gorra':
        g = [(hx - 66 * s, top + 22 * s), (hx - 50 * s, top - 14 * s), (hx + 50 * s, top - 14 * s), (hx + 70 * s, top + 22 * s), (hx + 105 * s, top + 30 * s)]
        L.fill(g, ropa[(rng.integers(len(ropa)))])
        L.outline(g, w=3, pieces=2)
    elif tipo == 'bombin':
        L.fill(blob(hx, top + 4 * s, 58 * s, 44 * s, semilla + 3, lump=0.02, top_flat=0.0), INK)
        L.fill([(hx - 86 * s, top + 26 * s), (hx + 86 * s, top + 26 * s), (hx + 80 * s, top + 38 * s), (hx - 80 * s, top + 38 * s)], INK)
    elif tipo == 'pelo':
        pc = [INK, (150, 70, 40), CREAM][rng.integers(3)]
        for k in range(9):
            a = np.pi + k * np.pi / 8
            L.mechon((hx + np.cos(a) * 50 * s, top + 30 * s + np.sin(a) * 30 * s), a + rng.normal(0, .2), 34 * s, 16 * s, color=pc)
    elif tipo == 'panuelo':
        L.fill(blob(hx, top + 14 * s, 70 * s, 34 * s, semilla + 4, lump=0.05), ropa[rng.integers(len(ropa))])
        L.outline(blob(hx, top + 14 * s, 70 * s, 34 * s, semilla + 4, lump=0.05), w=2.8, pieces=2)
