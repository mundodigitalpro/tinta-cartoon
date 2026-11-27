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
LILAC = (222, 212, 240)
MOUTH = (58, 13, 8)

S = 2  # supermuestreo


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
        """Pinta con painter(layer) en una capa temporal recortada a shape_pts."""
        tmp = Layer(self.w, self.h)
        tmp.rng = self.rng
        painter(tmp)
        mask = Image.new('L', self.im.size, 0)
        ImageDraw.Draw(mask).polygon(self._poly(catmull(shape_pts, closed=True)), fill=255)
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
        pr = 0.72 + 0.28 * np.sin(sl / 37 + ph[2])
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
        P = catmull(pts, closed=True, n=4)
        n = len(P)
        k = n // pieces
        for i in range(pieces):
            a = i * k - 3
            idx = [(j % n) for j in range(a, a + k + 7)]
            self.ink(P[idx], w=w * self.rng.uniform(0.85, 1.15), color=color, n=2)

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
def hand(L, cx, cy, ang, scale=1.0, lit=True, ring=False, seed=1, spread=0.22):
    """Dorso de la mano con dedos acolchados, arrugas en nudillos, uña corta y anillo."""
    L.seed(seed)
    base = SKIN if lit else SKIN_D
    nail = SKIN_L if lit else SKIN
    ca, sa = np.cos(ang), np.sin(ang)

    def tr(x, y):
        x, y = x * scale, y * scale
        return (cx + x * ca - y * sa, cy + x * sa + y * ca)

    # dedos (apuntan hacia -y en local)
    fingers = [(-45, 100, -spread * 1.5), (-15, 118, -spread * 0.5), (15, 112, spread * 0.5), (44, 92, spread * 1.5)]
    for i, (fx, ln, fa) in enumerate(fingers):
        cf, sf = np.cos(fa), np.sin(fa)
        segs = []
        for side in (-1, 1):
            for k in np.linspace(0, 1, 6):
                y = -40 - ln * k
                bulge = 15 + 2.5 * np.sin(k * np.pi * 3)  # almohadillas en las falanges
                x = side * bulge * (1 - 0.15 * k)
                segs.append((x, y))
        left = segs[:6]
        right = segs[6:][::-1]
        tip = [(0, -40 - ln - 13)]
        pts = left + tip + right
        pts = [(fx + x * cf - y * sf, y * cf + x * sf) for x, y in pts]
        P = [tr(x, y) for x, y in pts]
        L.fill(P, base)
        L.outline(P, w=3.4, pieces=2)
        # uña corta que termina en la yema
        nail_pts = [(-9, -40 - ln + 18), (9, -40 - ln + 18), (8, -40 - ln - 4), (0, -40 - ln - 8), (-8, -40 - ln - 4)]
        nail_pts = [(fx + x * cf - y * sf, y * cf + x * sf) for x, y in nail_pts]
        NP = [tr(x, y) for x, y in nail_pts]
        L.fill(NP, nail)
        L.outline(NP, w=1.8, pieces=1, color=FINE)
        # arrugas del nudillo
        for kk in (0.42, 0.72):
            y = -40 - ln * kk
            for dx in (-6, 0, 6):
                a = (fx + dx * cf - y * sf, y * cf + dx * sf)
                b = (fx + dx * cf - (y - 5) * sf, (y - 5) * cf + dx * sf)
                L.fine([tr(*a), tr(*b)], w=1.8)
        if ring and i == 2:
            yr = -40 - ln * 0.2
            rp = [(fx + x * cf - yr * sf, yr * cf + x * sf) for x in (-17, 17)]
            L.ink([tr(*rp[0]), tr(*rp[1])], w=9, color=GOLD_D, taper=(False, False))
            L.ink([tr(*rp[0]), tr(*rp[1])], w=5, color=GOLD, taper=(False, False))
    # pulgar
    th = [(-55, 10), (-90, -15), (-112, -50), (-104, -70), (-84, -55), (-62, -32), (-40, -20)]
    TP = [tr(x, y) for x, y in th]
    L.fill(TP, base)
    L.outline(TP, w=3.4, pieces=2)
    # palma/dorso
    palm = blob(0, 10, 70, 62, seed + 9, lump=0.04, n=28)
    PP = [tr(x, y) for x, y in palm]
    L.fill(PP, base)
    L.outline(PP, w=4, pieces=3)
    # bultos de nudillos
    for fx, _, _ in fingers:
        L.fine([tr(fx - 8, -38), tr(fx, -44), tr(fx + 8, -38)], w=2)
    L.ticks(*tr(0, 15), 40 * scale, 30 * scale, 10, length=6)
