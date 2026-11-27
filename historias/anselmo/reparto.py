"""Reparto y platós originales de «Anselmo y la moneda del rey».

- Anselmo, el panadero: enorme, cabeza grumosa, gorro alto y bigote negro de púas.
- Toribio, el aprendiz: flaco y alto, nariz ganchuda larguísima, orejas de soplillo, tupé rubio.
- Figurantes en la calle, al otro lado del escaparate.
"""
import numpy as np

from kit.tinta import *

W, H = 1080, 1920
HX, HY = 540, 800          # centro de la cabeza de Anselmo
NECK = (540, 1160)         # pivote de su cabeza

EXPRESIONES = ('neutral', 'blink', 'down', 'smug', 'anger', 'shock', 'fear')

# cejas: (subida, extremo interior) por expresión; negativo = sube
CEJAS = {'neutral': (0, 0), 'blink': (0, 0), 'down': (8, 0), 'smug': ((-24, 4), (0, 0)),
         'anger': (14, 28), 'shock': (-48, 0), 'fear': (-30, -24)}


# ----------------------------------------------------------------- Anselmo
def _eye(L, ex, ey, expr, side):
    L.seed(100 + side)
    if expr in ('shock', 'fear'):
        r = 44 if expr == 'shock' else 34
        L.ellipse(ex, ey, r, r + 2, LILAC)
        L.outline(blob(ex, ey, r, r + 2, 7 + side, lump=0.02), w=3.2, pieces=2)
        L.ellipse(ex + (0 if expr == 'shock' else (6 if side == 0 else -6)), ey, 4.5, 4.5, INK)
        for a in np.linspace(-2.6, -0.5, 5):
            L.ink([(ex + np.cos(a) * (r + 2), ey + np.sin(a) * (r + 4)), (ex + np.cos(a) * (r + 14), ey + np.sin(a) * (r + 16))], w=2.6)
        if expr == 'fear':   # párpado de abajo tenso
            L.ink([(ex - r, ey + r * 0.55), (ex, ey + r * 0.85), (ex + r, ey + r * 0.55)], w=2.6, color=FINE, alpha=200)
        return
    white = blob(ex, ey, 30, 20, 11 + side, lump=0.03, n=24)
    L.fill(white, LILAC)
    px = ex + (4 if side else -4) + (9 if expr == 'smug' else 0)
    py = ey + (9 if expr == 'down' else 2)
    rp = 6.5 if expr == 'anger' else 8.5
    if expr != 'blink':
        L.ellipse(px, py, rp, rp + 1, INK)
        L.ellipse(px - 3, py - 3, 2.2, 2.2, LILAC)
    cover = {'down': 0.68, 'blink': 1.15, 'smug': 0.64, 'anger': 0.5}.get(expr, 0.52)
    lid_y = ey - 20 + 40 * cover
    tilt = 0
    if expr == 'anger':          # párpado inclinado hacia la nariz
        tilt = 12 if side == 0 else -12
    lid = [(ex - 40, ey - 34), (ex + 40, ey - 34), (ex + 38, lid_y - 2 - tilt), (ex, lid_y + 4), (ex - 38, lid_y - 2 + tilt)]
    L.fill(lid, SKIN if side == 0 else SKIN_D, smooth=False, jitter=0.4)
    L.ink([(ex - 34, lid_y - 1 + tilt), (ex, lid_y + 4), (ex + 34, lid_y - 1 - tilt)], w=6.5)
    L.fine([(ex - 30, lid_y - 14), (ex, lid_y - 12), (ex + 30, lid_y - 14)], w=2)
    if expr != 'blink':
        L.ink([(ex - 30, ey + 16), (ex, ey + 21), (ex + 28, ey + 15)], w=2.6)
    for k, dy in enumerate((30, 44)):
        L.fine([(ex - 26 + 4 * k, ey + dy), (ex, ey + dy + 6), (ex + 26 - 4 * k, ey + dy)], w=2.1)


def _brow(L, ex, ey, expr, side):
    """Ceja de mechones: masa con el borde de púas irregulares."""
    L.seed(200 + side)
    v = CEJAS[expr]
    if isinstance(v[0], tuple):
        v = v[side]
    lift, inner = v
    sgn = -1 if side == 0 else 1          # hacia fuera de la cara
    pts = []
    for k in np.linspace(0, 1, 7):        # k = 0 junto a la nariz
        x = ex - sgn * 38 + sgn * 84 * k
        y = ey - 60 + lift - 13 * np.sin(k * np.pi) + inner * (1 - k)
        pts.append((x, y))
    L.ink(pts, w=26, taper=(True, True), wob=1.2)
    for i, (x, y) in enumerate(pts[1:]):
        a = -np.pi / 2 + sgn * (0.7 + 0.14 * i) + L.rng.normal(0, 0.25)
        L.mechon((x, y + 4), a, L.rng.uniform(20, 34), L.rng.uniform(12, 17), curva=L.rng.normal(0, 0.15))
        L.mechon((x, y + 6), np.pi / 2 + sgn * 0.7 + L.rng.normal(0, 0.3), L.rng.uniform(10, 18), L.rng.uniform(8, 12))


def _mouth(L, cx, cy, expr, jaw):
    L.seed(4)
    if expr == 'shock':
        top, bot = cy + 175, cy + 225 + jaw + 70
        mouth = blob(cx, (top + bot) / 2, 105, (bot - top) / 2, 9, lump=0.03, n=30)
        L.fill(blob(cx, (top + bot) / 2, 118, (bot - top) / 2 + 12, 9, lump=0.03, n=30), SKIN_D)   # borde del labio
        L.fill(mouth, MOUTH)
        L.fill(blob(cx + 10, bot - 38, 70, 34, 12), RED)   # lengua
        L.fine([(cx + 10, bot - 60), (cx + 12, bot - 30)], w=2.2)
        _teeth(L, cx, top + 8, 34, 7, 76)
        _teeth(L, cx, bot - 80, -26, 6, 70)
        L.outline(mouth, w=4.2, pieces=3)
    elif expr == 'fear':
        top, bot = cy + 190, cy + 280 + jaw
        P = []
        for i, a in enumerate(np.linspace(0, 2 * np.pi, 26, endpoint=False)):   # boca temblorosa
            r = 1 + 0.05 * np.sin(5 * a)
            P.append((cx + np.cos(a) * 78 * r, (top + bot) / 2 + np.sin(a) * (bot - top) / 2 * r))
        L.fill(offset(P, -9), SKIN_D, smooth=False)
        L.fill(P, MOUTH)
        _teeth(L, cx, top + 4, 22, 6, 58)
        L.outline(P, w=3.8, pieces=3)
    elif expr == 'anger':          # dientes apretados por debajo del bigote
        rim = [(cx - 150, cy + 190), (cx + 150, cy + 190), (cx + 135, cy + 262), (cx, cy + 272), (cx - 135, cy + 262)]
        L.fill(rim, SKIN_D)
        band = [(cx - 128, cy + 198), (cx + 128, cy + 198), (cx + 118, cy + 252), (cx, cy + 260), (cx - 118, cy + 252)]
        L.fill(band, CREAM)
        L.ink([(cx - 122, cy + 226), (cx, cy + 230), (cx + 122, cy + 226)], w=3)
        for x in np.linspace(cx - 100, cx + 100, 9):
            L.fine([(x, cy + 202), (x + 1, cy + 224)], w=1.8)
            L.fine([(x + 10, cy + 230), (x + 11, cy + 254)], w=1.8)
        L.outline(band, w=4, pieces=2)
        for sx in (-1, 1):
            L.ink([(cx + sx * 150, cy + 240), (cx + sx * 175, cy + 285)], w=3)
    elif expr == 'smug':           # media sonrisa que asoma por un lado del bigote
        L.ink([(cx + 60, cy + 238), (cx + 170, cy + 225), (cx + 262, cy + 160)], w=4.2)
        L.fine([(cx + 250, cy + 140), (cx + 285, cy + 175), (cx + 268, cy + 215)], w=2.6)
        L.fine([(cx - 30, cy + 262), (cx + 10, cy + 270), (cx + 50, cy + 262)], w=2.6)
    else:
        L.ink([(cx - 55, cy + 232), (cx, cy + 240), (cx + 55, cy + 230)], w=4)
        L.fine([(cx - 28, cy + 262), (cx, cy + 268), (cx + 28, cy + 262)], w=2.6)


def _teeth(L, cx, y, alto, n, half):
    xs = np.linspace(cx - half, cx + half, n + 1)
    for i in range(n):
        x0, x1 = xs[i] + 2, xs[i + 1] - 2
        y1 = y + alto * (1 - 0.25 * abs(i - n / 2 + 0.5) / n) * L.rng.uniform(0.85, 1.05)
        sg = np.sign(alto)
        tooth = [(x0, y), (x1, y), (x1, y1 - 4 * sg), ((x0 + x1) / 2, y1), (x0, y1 - 4 * sg)]
        L.fill(tooth, CREAM, smooth=False, jitter=0.3)
        L.outline(tooth, w=1.8, pieces=1, color=FINE)


def _moustache(L, cx, cy, up):
    """Bigote de mechones: cada púa es un trazo que se afila, con largos y ángulos distintos."""
    L.seed(6)
    core = [(cx - 235, cy + 96 - up), (cx - 160, cy + 128), (cx - 60, cy + 124), (cx, cy + 136), (cx + 60, cy + 124),
            (cx + 160, cy + 128), (cx + 235, cy + 96 - up), (cx + 170, cy + 168), (cx, cy + 186), (cx - 170, cy + 168)]
    L.fill(core, INK, jitter=1.0)
    for i in range(30):
        k = i / 29
        x = cx - 225 + 450 * k + L.rng.normal(0, 4)
        y = cy + 140 + 40 * np.sin(k * np.pi) ** 0.8 - up * (1 - np.sin(k * np.pi))
        lado = k - 0.5
        a = np.pi / 2 - lado * 2.0 + L.rng.normal(0, 0.18)
        largo = 26 + 40 * abs(lado) ** 1.5 + L.rng.uniform(0, 26)
        curva = -np.sign(lado) * 0.25 if abs(lado) > 0.4 else L.rng.normal(0, 0.1)   # las puntas se rizan
        L.mechon((x, y - 10), a, largo, L.rng.uniform(13, 24), curva=curva)
    for i in range(10):       # algunos pelos más claros dentro de la masa
        x = cx - 180 + i * 40 + L.rng.normal(0, 6)
        L.ink([(x, cy + 140), (x + 6, cy + 168)], w=2, color=(95, 42, 30), alpha=200)


def head(expr='neutral'):
    """Una cabeza dibujada por expresión (EXPRESIONES)."""
    L = Layer(W, H)
    jaw = {'shock': 95, 'fear': 30}.get(expr, 0)
    cx, cy = HX, HY
    for side, sx in ((0, -1), (1, 1)):
        L.seed(10 + side)
        ear = blob(cx + sx * 316, cy + 30, 50, 76, 20 + side, lump=0.08, n=24)
        L.fill(ear, SKIN if side == 0 else SKIN_D)
        L.outline(ear, w=4, pieces=2)
        L.fine([(cx + sx * 305, cy + 5), (cx + sx * 330, cy + 30), (cx + sx * 312, cy + 70)], w=2.4)
    # cabeza: masa grumosa con papada y un chichón en el cráneo
    L.seed(1)
    # papadas desiguales, mofletes, mentón y un chichón en el cráneo: nada de círculo
    hp = masa(cx, cy, 300, 335, 3, lump=0.05, bultos=(
        (np.pi / 2, 0.07, 0.30),            # mentón
        (np.pi / 2 - 0.72, 0.16, 0.30),     # papada derecha
        (np.pi / 2 + 0.80, 0.19, 0.28),     # papada izquierda, más caída
        (0.10, 0.07, 0.30), (np.pi - 0.15, 0.09, 0.28),    # mofletes
        (-np.pi / 2 - 0.85, 0.10, 0.28),    # chichón
        (-np.pi / 2 + 0.55, -0.05, 0.25),   # hundimiento de la sien
    ))
    sn = np.sin(np.arctan2(hp[:, 1] - cy, hp[:, 0] - cx))
    hp[:, 1] += jaw * np.clip(sn, 0, None) ** 2      # la mandíbula cae con la boca abierta

    def paint(t):
        t.fill(hp, SKIN, jitter=0)
        t.fill([(cx + 150, cy - 450), (cx + 460, cy - 450), (cx + 460, cy + 560), (cx + 20, cy + 560)], SKIN_D, smooth=False, jitter=0)
        t.fill(blob(cx, cy + 330 + jaw, 260, 70, 5, lump=0.05), SKIN_D)
        t.fill(blob(cx - 110, cy - 215, 95, 38, 6, rot=-0.2), SKIN_L)
        t.fill(blob(cx - 190, cy + 120, 52 + (14 if expr == 'smug' else 0), 34, 8), SKIN_L)
    L.clipped(hp, paint)
    L.seed(2)
    for k, yy in enumerate((-150, -118, -88)):
        for a, b in ((-120, -25), (10, 110)):
            xs = np.linspace(a, b, 5) + k * 6
            dy = -10 if expr in ('fear', 'shock') and a < 0 else 0
            L.fine([(cx + x, cy + yy + dy + 0.0022 * x * x) for x in xs], w=2.4)
    if expr == 'anger':       # arruga vertical del entrecejo
        for dx in (-12, 12):
            L.ink([(cx + dx, cy - 70), (cx + dx * 1.3, cy - 30)], w=3)
    for sx in (-1, 1):
        L.ink([(cx + sx * 80, cy + 95), (cx + sx * 128, cy + 175), (cx + sx * 150, cy + 260 + jaw * 0.6)], w=3.4)
        L.fine([(cx + sx * 205, cy + 210), (cx + sx * 225, cy + 290 + jaw * 0.5)], w=2.4)
    L.fine([(cx - 140, cy + 285 + jaw), (cx, cy + 308 + jaw), (cx + 140, cy + 285 + jaw)], w=2.6)
    L.fine([(cx - 80, cy + 255 + jaw), (cx, cy + 268 + jaw), (cx + 80, cy + 255 + jaw)], w=2.2)
    L.seed(3)
    L.dots(cx - 170, cy + 150, 80, 60, 40)
    L.dots(cx + 170, cy + 150, 80, 60, 40)
    L.ticks(cx, cy + 270 + jaw, 170, 50, 90, length=7, w=2)
    L.ticks(cx - 200, cy - 40, 50, 40, 8, length=6)
    _mouth(L, cx, cy, expr, jaw)
    # nariz bulbosa
    L.seed(5)
    nose = blob(cx + 5, cy + 72, 64, 58, 13, lump=0.08)
    L.clipped(nose, lambda t: (t.fill(nose, SKIN, jitter=0),
                               t.fill([(cx + 25, cy), (cx + 120, cy), (cx + 120, cy + 160), (cx - 15, cy + 160)], SKIN_D, smooth=False, jitter=0),
                               t.fill(blob(cx - 18, cy + 55, 20, 14, 2), SKIN_L)))
    L.outline(nose, w=4.4, pieces=2)
    nr = 10 if expr == 'anger' else 7         # aletas abiertas al enfadarse
    L.ellipse(cx - 22, cy + 112, nr, nr * 0.7, INK)
    L.ellipse(cx + 30, cy + 112, nr, nr * 0.7, INK)
    _moustache(L, cx, cy, 18 if expr in ('shock', 'fear') else (-6 if expr == 'anger' else 0))
    for side, ex in ((0, cx - 78), (1, cx + 82)):
        _eye(L, ex, cy - 18, expr, side)
        _brow(L, ex, cy - 18, expr, side)
    if expr == 'fear':        # gota de sudor
        L.seed(9)
        drop = [(cx + 250, cy - 170), (cx + 268, cy - 120), (cx + 262, cy - 100), (cx + 238, cy - 100), (cx + 232, cy - 120)]
        L.fill(drop, LILAC)
        L.outline(drop, w=2.6, pieces=1)
        L.ellipse(cx + 244, cy - 118, 4, 6, (255, 255, 255))
    L.seed(7)
    L.outline(hp, w=5, pieces=4)
    # gorro alto: los bollos se funden en una sola silueta
    L.seed(8)
    cap_y = cy - 300
    puffs = [blob(cx + px, cap_y + py, r, r * 0.9, 30 + i, lump=0.06, n=26)
             for i, (px, py, r) in enumerate(((-210, -170, 110), (-90, -260, 135), (60, -270, 140), (190, -175, 115), (0, -150, 160)))]
    L.silueta(puffs, CREAM, w=4.4)
    L.clipped(puffs, lambda t: t.fill([(cx + 40, cap_y - 500), (cx + 400, cap_y - 500), (cx + 400, cap_y), (cx - 60, cap_y)], CREAM_D, smooth=False, jitter=0))
    for x0, y0, x1, y1 in ((-150, -150, -120, -230), (-30, -170, -20, -300), (90, -160, 110, -290), (190, -120, 215, -200)):
        L.fine([(cx + x0, cap_y + y0), (cx + (x0 + x1) / 2 + 8, cap_y + (y0 + y1) / 2), (cx + x1, cap_y + y1)], w=2.4)
    band = [(cx - 270, cap_y + 40), (cx - 250, cap_y - 70), (cx + 250, cap_y - 70), (cx + 270, cap_y + 40), (cx, cap_y + 60)]
    L.fill(band, CREAM, smooth=False)
    L.clipped(band, lambda t: t.fill([(cx + 120, cap_y - 100), (cx + 300, cap_y - 100), (cx + 300, cap_y + 80), (cx + 60, cap_y + 80)], CREAM_D, smooth=False, jitter=0))
    L.outline(band, w=4.5, pieces=2)
    L.dash_rows(cx - 240, cap_y - 50, cx + 240, cap_y + 30, gap=22, length=12, w=1.8)
    return L.done()


def body():
    """Torso enorme: camisa cobalto a cuadros y delantal crema."""
    L = Layer(W, H)
    L.seed(40)
    cx = 540
    torso = [(cx - 520, 1950), (cx - 500, 1350), (cx - 420, 1180), (cx - 200, 1110), (cx + 200, 1110),
             (cx + 420, 1180), (cx + 500, 1350), (cx + 520, 1950)]

    def shirt(t):
        t.fill(torso, COBALT, jitter=0)
        for x in range(-560, 600, 70):
            t.fill([(cx + x, 1080), (cx + x + 14, 1080), (cx + x + 14, 1960), (cx + x, 1960)], (70, 104, 190), smooth=False, jitter=0)
        for y in range(1100, 1960, 70):
            t.fill([(cx - 560, y), (cx + 560, y), (cx + 560, y + 10), (cx - 560, y + 10)], (88, 70, 150), smooth=False, jitter=0)
        t.fill([(cx + 180, 1050), (cx + 600, 1050), (cx + 600, 1960), (cx + 320, 1960)], COBALT_D, smooth=False, jitter=0)
    L.clipped(torso, shirt)
    # pliegues de tensión desde las axilas y el pecho, y de compresión sobre la barriga
    L.seed(41)
    L.tension((cx - 430, 1290), np.linspace(-0.35, 0.45, 4), 190, w=3.4)
    L.tension((cx + 430, 1290), np.pi - np.linspace(-0.35, 0.45, 4), 190, w=3.4)
    L.zeta((cx - 380, 1560), 0.15, n=3, largo=46)
    L.zeta((cx + 390, 1600), np.pi - 0.15, n=3, largo=46)
    for sx in (-1, 1):
        L.pliegue((cx + sx * 330, 1700), (cx + sx * 360, 1900), w=3.4, curva=0.1 * sx)
    # tapeta con botones que asoma por encima del delantal
    L.pliegue((cx, 1150), (cx + 4, 1300), w=3.2, curva=0.02)
    for y in (1190, 1265):
        L.ellipse(cx + 18, y, 9, 9, CREAM)
        L.outline(blob(cx + 18, y, 9, 9, int(y), lump=0.0, n=12), w=2.4, pieces=1)
    L.outline(torso, w=5, pieces=3)
    apron = [(cx - 300, 1960), (cx - 280, 1420), (cx - 230, 1300), (cx + 230, 1300), (cx + 280, 1420), (cx + 300, 1960)]

    def ap(t):
        t.fill(apron, CREAM, jitter=0)
        t.fill([(cx + 110, 1250), (cx + 400, 1250), (cx + 400, 1960), (cx + 230, 1960)], CREAM_D, smooth=False, jitter=0)
        t.dots(cx - 60, 1600, 200, 250, 70, r=3, color=(255, 252, 240))
    L.clipped(apron, ap)
    # el delantal cuelga de la barriga: pliegues largos verticales y uno de tensión en el lazo
    L.seed(42)
    for x, cu in ((-200, 0.06), (-90, -0.04), (40, 0.05), (170, -0.06)):
        L.pliegue((cx + x, 1680), (cx + x + 14, 1940), w=3.4, curva=cu)
    L.tension((cx - 285, 1430), np.linspace(-0.25, 0.5, 3), 130, w=3)
    L.tension((cx + 285, 1430), np.pi - np.linspace(-0.25, 0.5, 3), 130, w=3)
    L.outline(apron, w=4.5, pieces=2)
    for sx in (-1, 1):
        L.fill([(cx + sx * 230, 1300), (cx + sx * 200, 1300), (cx + sx * 150, 1110), (cx + sx * 185, 1110)], CREAM, smooth=False)
        L.ink([(cx + sx * 230, 1300), (cx + sx * 185, 1110)], w=3.5)
    L.fill([(cx - 120, 1520), (cx + 120, 1520), (cx + 110, 1650), (cx - 110, 1650)], CREAM_D, smooth=False)
    L.bordes([(cx - 120, 1520), (cx + 120, 1520), (cx + 110, 1650), (cx - 110, 1650)], w=3.2)
    L.dash_rows(cx - 100, 1540, cx + 100, 1640, gap=18, length=9)
    return L.done()


# Brazos articulados: cada segmento se dibuja apuntando hacia abajo (+y) desde su pivote.
BRAZO = 330          # hombro -> codo
ANTEBRAZO = 300      # codo -> muñeca
PIV_BRAZO = (160, 80)
PIV_ANTE = (130, 50)
PIV_MANO = (200, 40)


def brazo(lado):
    """Hombro y brazo con manga corta de cuadros (lado 'izq' a la luz, 'der' a la sombra)."""
    L = Layer(320, 560)
    L.seed(43 if lado == 'izq' else 44)
    px, py = PIV_BRAZO
    col = COBALT if lado == 'izq' else COBALT_D
    piel = SKIN if lado == 'izq' else SKIN_D
    # brazo desnudo bajo la manga (hasta el codo, algo más allá para solapar)
    bare = [(px - 72, py + 200), (px + 72, py + 200), (px + 64, py + BRAZO + 40), (px - 62, py + BRAZO + 40)]
    L.fill(bare, piel, smooth=False)
    L.ink([bare[0], bare[3]], w=3.8)
    L.ink([bare[1], bare[2]], w=3.8)
    L.ticks(px, py + 280, 50, 40, 14, length=7)
    sleeve = masa(px, py + 110, 108, 165, 45, lump=0.03, bultos=((np.pi / 2, 0.12, 0.6),))

    def tela(t):
        t.fill(sleeve, col, jitter=0)
        for x in range(-140, 160, 70):
            t.fill([(px + x, 0), (px + x + 14, 0), (px + x + 14, 400), (px + x, 400)], (70, 104, 190) if lado == 'izq' else (52, 76, 150), smooth=False, jitter=0)
        for y in range(10, 400, 70):
            t.fill([(px - 160, y), (px + 160, y), (px + 160, y + 10), (px - 160, y + 10)], (88, 70, 150), smooth=False, jitter=0)
    L.clipped(sleeve, tela)
    L.zeta((px, py + 225), 0.0, n=2, largo=60, w=3)        # dobladillo recogido
    L.pliegue((px - 40, py + 40), (px - 60, py + 170), w=3)
    L.outline(sleeve, w=4.6, pieces=3)
    return L.done()


def antebrazo(lado):
    """Antebrazo grueso con vello y arrugas del codo."""
    L = Layer(260, 420)
    L.seed(46 if lado == 'izq' else 47)
    px, py = PIV_ANTE
    piel = SKIN if lado == 'izq' else SKIN_D
    fa = masa(px, py + 150, 72, 190, 48, lump=0.03, bultos=((-np.pi / 2, 0.08, 0.5), (0.2, 0.10, 0.5)))
    L.clipped(fa, lambda t: (t.fill(fa, piel, jitter=0),
                             t.fill([(px + 20, 0), (px + 200, 0), (px + 200, 420), (px + 40, 420)], SKIN_D, smooth=False, jitter=0)))
    L.ticks(px - 10, py + 170, 45, 120, 40, length=8, ang=1.3, color=INK, alpha=150)   # vello
    L.zeta((px, py + 10), 0.0, n=3, largo=36, w=2.6)                                  # arrugas del codo
    L.outline(fa, w=4.4, pieces=3)
    return L.done()


def mano(lado, anillo=False, abertura=0.3):
    """Mano de una pieza que cuelga de la muñeca (los dedos apuntan hacia +y)."""
    L = Layer(400, 520)
    s = 1.25
    px, py = PIV_MANO
    hand(L, px, py + 120 * s, np.pi, s, lit=(lado == 'izq'), ring=anillo, seed=60 if lado == 'izq' else 61,
         spread=abertura, espejo=(lado == 'der'))
    return L.done()


# ----------------------------------------------------------------- Toribio
TX, TY = 540, 560            # centro de su cabeza en su capa
T_NECK = (540, 820)


def toribio_head(expr='neutral'):
    """Cabeza estrecha y alta, nariz ganchuda enorme, orejas de soplillo, tupé rubio paja."""
    L = Layer(W, H)
    cx, cy = TX, TY
    jaw = 60 if expr == 'shock' else 0
    for side, sx in ((0, -1), (1, 1)):
        L.seed(300 + side)
        ear = blob(cx + sx * 165, cy + 10, 62, 92, 310 + side, lump=0.08, rot=sx * 0.35)
        L.fill(ear, SKIN if side == 0 else SKIN_D)
        L.outline(ear, w=4, pieces=2)
        L.fine([(cx + sx * 150, cy - 30), (cx + sx * 190, cy + 10), (cx + sx * 160, cy + 60)], w=2.4)
    L.seed(320)
    hp = blob(cx, cy, 150, 235, 321, lump=0.06, jaw=jaw, top_flat=0.08)
    L.clipped(hp, lambda t: (t.fill(hp, SKIN, jitter=0),
                             t.fill([(cx + 40, cy - 300), (cx + 260, cy - 300), (cx + 260, cy + 400), (cx - 60, cy + 400)], SKIN_D, smooth=False, jitter=0),
                             t.fill(blob(cx - 60, cy - 130, 50, 26, 3), SKIN_L)))
    L.dots(cx, cy + 40, 110, 50, 45, r=2.2, color=(170, 70, 50))      # pecas
    L.outline(hp, w=4.6, pieces=3)
    # ojos pequeños y juntos
    for side, ex in ((0, cx - 42), (1, cx + 42)):
        L.seed(330 + side)
        ey = cy - 40
        if expr == 'shock':
            L.ellipse(ex, ey, 26, 28, LILAC)
            L.outline(blob(ex, ey, 26, 28, 2 + side, lump=0.02), w=2.8, pieces=2)
            L.ellipse(ex, ey, 3.5, 3.5, INK)
            L.ink([(ex - 26, ey - 52), (ex, ey - 64), (ex + 26, ey - 52)], w=8)
        else:
            L.fill(blob(ex, ey, 20, 14, 5 + side, lump=0.03), LILAC)
            L.ellipse(ex - 6, ey + 2, 6.5, 7, INK)        # mira hacia Anselmo
            L.fill([(ex - 26, ey - 22), (ex + 26, ey - 22), (ex + 24, ey - 4), (ex - 24, ey - 4)], SKIN if side == 0 else SKIN_D, smooth=False)
            L.ink([(ex - 22, ey - 4), (ex, ey), (ex + 22, ey - 4)], w=5)
            L.ink([(ex - 24, ey - 30), (ex, ey - 36), (ex + 24, ey - 28)], w=7)
        L.fine([(ex - 16, ey + 22), (ex, ey + 27), (ex + 16, ey + 22)], w=2)
    # boca
    L.seed(340)
    if expr == 'shock':
        m = blob(cx - 10, cy + 150 + jaw * 0.5, 46, 40 + jaw * 0.4, 341, lump=0.03)
        L.fill(offset(m, -8), SKIN_D, smooth=False)
        L.fill(m, MOUTH)
        _teeth(L, cx - 10, cy + 150 + jaw * 0.5 - 40 - jaw * 0.4 + 4, 16, 4, 30)
        L.outline(m, w=3.6, pieces=2)
    else:
        L.ink([(cx - 50, cy + 150), (cx - 10, cy + 158), (cx + 30, cy + 146)], w=3.8)
    L.fine([(cx - 30, cy + 200 + jaw), (cx, cy + 208 + jaw), (cx + 30, cy + 200 + jaw)], w=2.4)
    # nariz ganchuda larguísima (el rasgo que se reconoce desde lejos)
    L.seed(350)
    nose = [(cx - 14, cy - 30), (cx + 20, cy - 26), (cx + 70, cy + 40), (cx + 125, cy + 92), (cx + 118, cy + 122),
            (cx + 82, cy + 128), (cx + 50, cy + 110), (cx + 10, cy + 112), (cx - 22, cy + 94), (cx - 14, cy + 40)]
    L.clipped(nose, lambda t: (t.fill(nose, SKIN, jitter=0),
                               t.fill([(cx + 40, cy - 40), (cx + 200, cy - 40), (cx + 200, cy + 200), (cx + 10, cy + 200)], SKIN_D, smooth=False, jitter=0)))
    L.outline(nose, w=4.2, pieces=2)
    L.ellipse(cx + 70, cy + 112, 9, 5, INK)
    # tupé rubio de mechones
    L.seed(360)
    for i in range(16):
        k = i / 15
        a = np.pi + k * np.pi
        x = cx + np.cos(a) * 128
        y = cy - 190 + np.sin(a) * 60
        up = -np.pi / 2 + (k - 0.5) * 1.4 + L.rng.normal(0, 0.2)
        if expr == 'shock':
            up = -np.pi / 2 + (k - 0.5) * 0.6 + L.rng.normal(0, 0.1)
        L.mechon((x, y + 30), up, L.rng.uniform(50, 95) * (1.3 if expr == 'shock' else 1), L.rng.uniform(20, 32),
                 curva=0.2 if expr != 'shock' else 0.02, color=GOLD)
    for i in range(6):
        x = cx - 90 + i * 36
        L.ink([(x, cy - 230), (x + 10, cy - 290)], w=2, color=FINE, alpha=200)
    return L.done()


T_HOMBROS = ((375, 960), (705, 960))
T_BRAZO, T_ANTE = 250, 230


def toribio_body():
    """Cuerpo flaco: cuello largo, cuello de camisa, jersey de punto con hombros caídos y cintura, pantalón."""
    L = Layer(W, H)
    L.seed(370)
    cx = 540
    neck = [(cx - 40, 760), (cx + 40, 760), (cx + 46, 900), (cx - 46, 900)]
    L.fill(neck, SKIN_D, smooth=False)
    L.ink([neck[0], neck[3]], w=3.6)
    L.ink([neck[1], neck[2]], w=3.6)
    trous = [(cx - 150, 1620), (cx + 150, 1620), (cx + 165, 1960), (cx - 165, 1960)]
    L.fill(trous, COBALT_D, smooth=False)
    L.bordes(trous, w=4)
    L.pliegue((cx - 10, 1640), (cx - 20, 1950), w=3)
    L.zeta((cx - 90, 1690), 0.1, n=2, largo=40)
    # hombros caídos y huesudos, axilas, cintura estrecha y bajo recto
    torso = [(cx - 60, 878), (cx - 175, 915), (cx - 205, 975), (cx - 190, 1080), (cx - 150, 1330), (cx - 140, 1450),
             (cx - 158, 1645), (cx + 158, 1645), (cx + 140, 1450), (cx + 150, 1330), (cx + 190, 1080), (cx + 205, 975),
             (cx + 175, 915), (cx + 60, 878)]
    def jersey(t):
        t.fill(torso, RED, jitter=0)
        t.fill([(cx + 40, 820), (cx + 260, 820), (cx + 260, 1700), (cx + 110, 1700)], RED_D, smooth=False, jitter=0)
        t.dash_rows(cx - 230, 960, cx + 230, 1560, gap=26, length=9, w=2.0)
        for x in range(-200, 210, 18):              # elástico del bajo
            t.ink([(cx + x, 1585), (cx + x + 2, 1650)], w=2.2, color=FINE, alpha=170)
    L.clipped(torso, jersey)
    L.seed(373)
    L.tension((cx, 1260), [np.pi / 2 + d for d in (-0.5, -0.15, 0.2)], 200, w=3, desde=0.5)   # el jersey cuelga
    L.zeta((cx + 120, 1430), np.pi - 0.2, n=2, largo=44)
    L.outline(torso, w=4.6, pieces=3)
    # cuello de camisa crema por encima del jersey
    for sx in (-1, 1):
        pt = [(cx, 905), (cx + sx * 85, 880), (cx + sx * 70, 960)]
        L.fill(pt, CREAM, smooth=False)
        L.bordes(pt, w=3.4)
    return L.done()


def toribio_brazo():
    L = Layer(200, 360)
    L.seed(374)
    px, py = 100, 50
    a = masa(px, py + 110, 52, 145, 375, lump=0.03)
    L.clipped(a, lambda t: (t.fill(a, RED, jitter=0), t.dash_rows(px - 60, py, px + 60, py + 260, gap=26, length=9, w=2.0)))
    L.pliegue((px - 20, py + 60), (px - 30, py + 200), w=2.8)
    L.outline(a, w=4.2, pieces=2)
    return L.done()


def toribio_ante():
    L = Layer(200, 340)
    L.seed(376)
    px, py = 100, 40
    a = masa(px, py + 100, 46, 130, 377, lump=0.03)
    L.clipped(a, lambda t: (t.fill(a, RED_D, jitter=0), t.dash_rows(px - 60, py, px + 60, py + 200, gap=26, length=9, w=2.0)))
    L.zeta((px, py + 20), 0.0, n=2, largo=30, w=2.6)
    cuff = [(px - 44, py + 200), (px + 44, py + 200), (px + 40, py + 232), (px - 40, py + 232)]
    L.fill(cuff, RED, smooth=False)
    L.bordes(cuff, w=3.4)
    L.outline(a, w=4.2, pieces=2)
    return L.done()


def toribio_mano(lado):
    L = Layer(300, 380)
    hand(L, 150, 40 + 120 * 0.9, np.pi, 0.9, lit=(lado == 'izq'), seed=380 if lado == 'izq' else 381,
         spread=0.35, espejo=(lado == 'der'))
    return L.done()


# ----------------------------------------------------------------- platós
BW, BH = 1400, 2300   # plató más grande que el encuadre (la cámara se limita a él)
WIN = (110, 250, 560, 760)   # escaparate en la pared del fondo


def exterior():
    """Lo que se ve por el escaparate: cielo pálido de día y la fachada de enfrente."""
    L = Layer(BW, BH)
    L.seed(80)
    x0, y0, x1, y1 = WIN
    L.fill([(x0 - 40, y0 - 40), (x1 + 40, y0 - 40), (x1 + 40, y1 + 40), (x0 - 40, y1 + 40)], (196, 214, 238), smooth=False, jitter=0)
    fac = [(x0 - 40, y0 + 90), (x1 + 40, y0 + 60), (x1 + 40, y1 + 40), (x0 - 40, y1 + 40)]
    L.fill(fac, CREAM, smooth=False)
    L.fill([(x0 + 200, y0 + 70), (x1 + 40, y0 + 60), (x1 + 40, y1 + 40), (x0 + 120, y1 + 40)], (200, 180, 205), smooth=False, jitter=0)
    for wx in (x0 + 20, x0 + 250):
        win = [(wx, y0 + 140), (wx + 120, y0 + 136), (wx + 122, y0 + 300), (wx + 2, y0 + 304)]
        L.fill(win, COBALT, smooth=False)
        L.bordes(win, w=3.4)
    for r, y in enumerate(range(y0 + 330, y1 + 40, 40)):
        for x in range(x0 - 40 + (r % 2) * 40, x1 + 40, 80):
            if L.rng.random() < 0.6:
                L.ink([(x, y), (x + 70, y + 1)], w=2.2, color=FINE, alpha=150)
    return L.done()


def gente(grupo):
    """Curiosos asomados al escaparate (dos grupos que se balancean por separado)."""
    L = Layer(BW, BH)
    x0, y0, x1, y1 = WIN
    ropa = [COBALT, RED, GOLD, CREAM, COBALT_D]
    sitios = [(x0 + 40, y1 - 120, 0.85), (x0 + 150, y1 - 95, 0.95), (x0 + 270, y1 - 130, 0.8), (x0 + 380, y1 - 100, 0.9),
              (x0 + 95, y1 - 30, 1.1), (x0 + 330, y1 - 20, 1.05)]
    for i, (x, y, s) in enumerate(sitios):
        if i % 2 == grupo:
            figurante(L, x, y, s * 0.8, 500 + i * 7, ropa, (SKIN, SKIN_D), sombra=(i % 3 == 0))
    return L.done()


def bakery():
    """Obrador: pared fría, escaparate (hueco transparente), horno de ladrillo y estantes con pan."""
    L = Layer(BW, BH)
    L.seed(70)
    L.fill([(0, 0), (BW, 0), (BW, BH), (0, BH)], COBALT_D, smooth=False, jitter=0)
    L.fill([(0, 0), (BW, 0), (BW, 1350), (0, 1350)], COBALT, smooth=False, jitter=0)
    # mancha cálida que proyecta el escaparate en la habitación fría
    L.fill([(380, 820), (720, 760), (1000, 1340), (560, 1360)], (214, 128, 112), smooth=False, jitter=0)
    L.fill([(0, 1350), (420, 1350), (820, 2300), (0, 2300)], (190, 104, 96), smooth=False, jitter=0)
    # estantes con hogazas, entre el escaparate y el horno
    for sy in (420, 720):
        L.fill([(610, sy), (860, sy), (860, sy + 22), (610, sy + 22)], (120, 70, 50), smooth=False)
        L.ink([(610, sy), (860, sy)], w=4)
        for i, x in enumerate(range(660, 860, 95)):
            loaf = blob(x, sy - 36, 44, 32, 80 + i + sy, lump=0.07, top_flat=0.1)
            L.fill(loaf, GOLD)
            L.clipped(loaf, lambda t, x=x, sy=sy: t.fill([(x + 8, sy - 100), (x + 80, sy - 100), (x + 80, sy), (x - 20, sy)], GOLD_D, smooth=False, jitter=0))
            L.outline(loaf, w=3.4, pieces=2)
            for k in range(3):
                L.fine([(x - 24 + k * 18, sy - 56), (x - 14 + k * 18, sy - 44)], w=2.2)
    # horno de ladrillo
    ox, oy = 880, 700
    oven = [(ox, oy + 900), (ox, oy + 250), (ox + 80, oy + 60), (ox + 260, oy), (ox + 440, oy + 60), (ox + 520, oy + 250), (ox + 520, oy + 900)]
    L.fill(oven, (150, 70, 60))

    def bricks(t):
        for r, y in enumerate(range(oy, oy + 900, 46)):
            off = (r % 2) * 45
            for x in range(ox - 90 + off, ox + 560, 90):
                if t.rng.random() < 0.85:
                    t.ink([(x + 6, y + 40), (x + 82, y + 41)], w=2.4, color=FINE, alpha=200)
                    t.ink([(x + 84, y + 4), (x + 84, y + 38)], w=2.2, color=FINE, alpha=200)
        t.crack(ox + 120, oy + 300, 1.2, 180)
        t.crack(ox + 400, oy + 500, 1.9, 160)
        t.fill([(ox + 300, oy - 50), (ox + 600, oy - 50), (ox + 600, oy + 950), (ox + 420, oy + 950)], (112, 50, 52), smooth=False, jitter=0)
    L.clipped(oven, bricks)
    mouthp = [(ox + 110, oy + 620), (ox + 110, oy + 420), (ox + 260, oy + 330), (ox + 410, oy + 420), (ox + 410, oy + 620)]
    L.fill(mouthp, (60, 18, 12))
    L.fill(blob(ox + 260, oy + 560, 120, 60, 3), (240, 120, 40))
    L.fill(blob(ox + 260, oy + 575, 70, 30, 4), (255, 210, 90))
    L.outline(mouthp, w=5)
    L.outline(oven, w=5, pieces=4)
    L.fill([(0, 1350), (BW, 1350), (BW, 1400), (0, 1400)], (120, 70, 50), smooth=False)
    L.ink([(0, 1350), (BW, 1352)], w=5)
    # escaparate: marco de madera con travesaños; los cristales quedan huecos
    x0, y0, x1, y1 = WIN
    marco = [(x0 - 26, y0 - 26), (x1 + 26, y0 - 26), (x1 + 26, y1 + 26), (x0 - 26, y1 + 26)]
    L.fill(marco, (120, 70, 50), smooth=False)
    L.bordes(marco, w=4.5)
    mx = (x0 + x1) / 2
    for (a, b, c, d) in ((x0, y0, mx - 9, y1), (mx + 9, y0, x1, y1)):
        L.d.rectangle([a * S, b * S, c * S, d * S], fill=(0, 0, 0, 0))
    L.bordes([(x0, y0), (mx - 9, y0), (mx - 9, y1), (x0, y1)], w=3)
    L.bordes([(mx + 9, y0), (x1, y0), (x1, y1), (mx + 9, y1)], w=3)
    L.ink([(x0 - 30, y1 + 30), (x1 + 30, y1 + 30)], w=5)
    return L.done()


def haz():
    """Haz de luz del escaparate: se apaga con la distancia y tiene rayos (luz volumétrica)."""
    from PIL import Image, ImageDraw, ImageFilter
    x0, y0, x1, y1 = WIN
    w, h = BW, BH
    poly = [(x0, y0), (x1, y0 - 20), (1060, 1360), (360, 1400)]
    mask = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mask).polygon(poly, fill=255)
    m = np.asarray(mask, float) / 255
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    # coordenada a lo largo del haz (0 en la ventana, 1 en el suelo) y a lo ancho
    eje = np.array([700 - (x0 + x1) / 2, 1380 - y0], float)
    L_ = np.linalg.norm(eje)
    u = ((xx - (x0 + x1) / 2) * eje[0] + (yy - y0) * eje[1]) / L_ ** 2
    v = ((xx - (x0 + x1) / 2) * eje[1] - (yy - y0) * eje[0]) / L_
    rng = np.random.default_rng(81)
    rayos = np.zeros_like(v)
    for k in range(7):
        f, ph, amp = rng.uniform(0.01, 0.05), rng.uniform(0, 6.28), rng.uniform(0.3, 1)
        rayos += amp * np.sin(v * f + ph)
    rayos = 0.65 + 0.35 * (rayos - rayos.min()) / (np.ptp(rayos) + 1e-9)
    alfa = m * np.clip(1 - u, 0, 1) ** 1.4 * rayos * 150
    rgb = np.zeros((h, w, 4), np.uint8)
    rgb[..., 0], rgb[..., 1], rgb[..., 2] = 255, 222, 180
    rgb[..., 3] = alfa.clip(0, 255).astype(np.uint8)
    im = Image.fromarray(rgb, 'RGBA')
    # resplandor en la propia ventana
    g = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(g).rectangle([x0, y0, x1, y1], fill=(255, 240, 215, 120))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
    return im


def mostrador():
    """Primer término: borde del mostrador con hogazas y un saco de harina (va muy desenfocado)."""
    L = Layer(BW, BH)
    L.seed(85)
    top = [(0, 1850), (BW, 1820), (BW, BH), (0, BH)]
    L.fill(top, (150, 86, 60), smooth=False)
    L.fill([(700, 1830), (BW, 1820), (BW, BH), (1000, BH)], (100, 62, 80), smooth=False, jitter=0)
    L.ink([(0, 1850), (BW, 1820)], w=6)
    for i, (x, y, r) in enumerate(((150, 1800, 110), (330, 1815, 90), (1180, 1790, 120))):
        loaf = blob(x, y, r, r * 0.62, 90 + i, lump=0.07, top_flat=0.1)
        L.fill(loaf, GOLD)
        L.clipped(loaf, lambda t, x=x, y=y: t.fill([(x + 20, y - 200), (x + 300, y - 200), (x + 300, y + 200), (x - 30, y + 200)], GOLD_D, smooth=False, jitter=0))
        L.outline(loaf, w=5, pieces=2)
        for k in range(3):
            L.fine([(x - r * 0.5 + k * r * 0.4, y - r * 0.35), (x - r * 0.3 + k * r * 0.4, y - r * 0.1)], w=3)
    sack = blob(1000, 1740, 150, 150, 97, lump=0.08, jowl=0.25, top_flat=0.2)
    L.fill(sack, CREAM)
    L.clipped(sack, lambda t: t.fill([(1040, 1500), (1200, 1500), (1200, 2000), (980, 2000)], CREAM_D, smooth=False, jitter=0))
    L.outline(sack, w=5, pieces=3)
    L.dash_rows(900, 1700, 1100, 1880, gap=24, length=12, w=2.4)
    return L.done()


TW, TH = 1300, 2200


def table():
    """Inserto: masa sobre la mesa de madera."""
    L = Layer(TW, TH)
    L.seed(90)
    L.fill([(0, 0), (TW, 0), (TW, TH), (0, TH)], (205, 120, 80), smooth=False, jitter=0)
    L.fill([(780, 0), (TW, 0), (TW, TH), (180, TH)], (120, 82, 140), smooth=False, jitter=0)
    for x in range(-200, TW + 300, 210):
        L.ink([(x, 0), (x + 120, TH)], w=4)
        for k in range(26):
            y = L.rng.uniform(0, TH)
            xx = x + 120 * y / TH + L.rng.uniform(20, 190)
            L.ink([(xx, y), (xx + 3, y + L.rng.uniform(14, 30))], w=2.2, color=FINE, alpha=170)
    cx, cy = 650, 1100
    dough = blob(cx, cy, 430, 340, 12, lump=0.07, n=40)
    L.clipped(dough, lambda t: (t.fill(dough, CREAM, jitter=0),
                                t.fill([(cx + 120, cy - 500), (cx + 600, cy - 500), (cx + 600, cy + 500), (cx - 160, cy + 500)], CREAM_D, smooth=False, jitter=0),
                                t.dots(cx, cy, 400, 300, 160, r=2.6, color=(255, 253, 245))))
    L.outline(dough, w=5, pieces=3)
    for a, b in (((-260, -80), (-120, -140)), ((150, 120), (300, 60)), ((-200, 160), (-60, 210))):
        L.fine([(cx + a[0], cy + a[1]), (cx + (a[0] + b[0]) / 2, cy + (a[1] + b[1]) / 2 - 18), (cx + b[0], cy + b[1])], w=2.6)
    return L.done()


def coin():
    """Moneda con el perfil caricaturizado de un rey inventado."""
    L = Layer(TW, TH)
    L.seed(95)
    cx, cy = 650, 1070
    r = 150
    L.ellipse(cx, cy, r, r, GOLD_D)
    L.ellipse(cx - 6, cy - 6, r - 14, r - 14, GOLD)
    L.clipped(blob(cx, cy, r, r, 1, lump=0.0), lambda t: t.fill([(cx + 40, cy - 300), (cx + 300, cy - 300), (cx + 300, cy + 300), (cx - 60, cy + 300)], GOLD_D, smooth=False, jitter=0))
    L.outline(blob(cx, cy, r, r, 2, lump=0.01, n=36), w=4.5, pieces=3)
    L.outline(blob(cx - 6, cy - 6, r - 26, r - 26, 3, lump=0.01, n=36), w=2.4, pieces=3, color=FINE)
    prof = [(cx - 40, cy - 70), (cx + 10, cy - 66), (cx + 30, cy - 30), (cx + 95, cy + 5), (cx + 40, cy + 12),
            (cx + 38, cy + 40), (cx + 10, cy + 70), (cx - 50, cy + 85), (cx - 70, cy + 20)]
    L.fill(prof, GOLD_D, smooth=True)
    L.outline(prof, w=3, pieces=2)
    crown = [(cx - 60, cy - 70), (cx - 55, cy - 120), (cx - 35, cy - 90), (cx - 15, cy - 130), (cx + 5, cy - 90), (cx + 25, cy - 120), (cx + 22, cy - 66)]
    L.fill(crown, GOLD_D, smooth=False)
    L.outline(crown, w=2.8, pieces=1)
    L.ellipse(cx + 8, cy - 30, 5, 5, INK)
    lip = blob(cx - 10, cy + 165, 230, 60, 5, lump=0.05)
    L.fill(lip, CREAM)
    L.clipped(lip, lambda t: t.fill([(cx + 80, cy + 50), (cx + 300, cy + 50), (cx + 300, cy + 300), (cx + 20, cy + 300)], CREAM_D, smooth=False, jitter=0))
    L.outline(lip, w=4.5, pieces=2)
    return L.done()


# ----------------------------------------------------------------- la calle (plano general)
CW, CH = 1500, 2300
CALLE = (-210, -190)     # desplazamiento del plató de la calle respecto al espacio de diseño


def calle():
    """Calle de día: cielo pálido, fachadas al sol con sombras azul violeta en diagonal, adoquines."""
    L = Layer(CW, CH)
    L.seed(600)
    L.fill([(0, 0), (CW, 0), (CW, CH), (0, CH)], (196, 214, 238), smooth=False, jitter=0)
    for i, (x, y, r) in enumerate(((260, 260, 120), (420, 230, 90), (1100, 320, 140), (1260, 300, 100))):
        nube = blob(x, y, r, r * 0.55, 610 + i, lump=0.08)
        L.fill(nube, (246, 240, 228))
        L.outline(nube, w=3, pieces=2, color=FINE)
    fachadas = [(0, 520, 330, CREAM), (330, 420, 640, SKIN_L), (640, 600, 950, LILAC), (950, 470, 1240, CREAM), (1240, 560, 1500, SKIN_L)]
    for i, (a, top, b, col) in enumerate(fachadas):
        f = [(a, top), (b, top), (b, 1500), (a, 1500)]
        L.fill(f, col, smooth=False)
        roof = [(a - 20, top), (b + 20, top), (b - 10, top - 90), (a + 10, top - 90)]
        L.fill(roof, RED, smooth=False)
        L.dash_rows(a, top - 80, b, top - 8, gap=18, length=14, w=2.2)
        L.bordes(roof, w=4)
        for wy in range(top + 80, 1300, 210):
            for wx in range(a + 50, b - 60, 120):
                v = [(wx, wy), (wx + 70, wy), (wx + 70, wy + 120), (wx, wy + 120)]
                L.fill(v, COBALT, smooth=False)
                L.bordes(v, w=3.2)
                L.ink([(wx - 8, wy + 126), (wx + 78, wy + 126)], w=5)
        L.bordes(f, w=4.2)
        for k in range(10):                     # desconchones con grietas
            L.crack(a + L.rng.uniform(20, b - a - 20), L.rng.uniform(top + 60, 1450), L.rng.uniform(0, 6.28), 50, depth=1)
    # sombra azul violeta en diagonal dura sobre las fachadas
    L.fill([(700, 380), (1500, 380), (1500, 1500), (1080, 1500)], (150, 140, 200), smooth=False, jitter=0, alpha=110)
    # adoquines: hiladas rotas
    L.fill([(0, 1500), (CW, 1500), (CW, CH), (0, CH)], (205, 160, 130), smooth=False, jitter=0)
    for r, y in enumerate(range(1520, CH, 44)):
        off = (r % 2) * 40
        for x in range(-40 + off, CW, 80):
            if L.rng.random() < 0.8:
                L.ink([(x + 6, y + 36), (x + 72, y + 37)], w=2.2, color=FINE, alpha=170)
                L.ink([(x + 74, y + 4), (x + 74, y + 34)], w=2, color=FINE, alpha=170)
    L.fill([(900, 1500), (CW, 1500), (CW, CH), (500, CH)], (130, 110, 170), smooth=False, jitter=0, alpha=120)
    L.ink([(0, 1500), (CW, 1500)], w=5)
    return L.done()


def bandera(i):
    """Estandarte del rey colgado de un balcón (se ondula al montar)."""
    L = Layer(CW, CH)
    L.seed(620 + i)
    x = (180, 760, 1120)[i]
    y = (430, 480, 445)[i]       # altos, por encima de las cabezas de la guardia
    b = [(x, y), (x + 150, y), (x + 150, y + 330), (x + 75, y + 280), (x, y + 330)]
    L.fill(b, GOLD, smooth=False)
    L.fill([(x + 55, y), (x + 95, y), (x + 95, y + 300), (x + 55, y + 300)], RED, smooth=False)
    crown = [(x + 40, y + 120), (x + 45, y + 70), (x + 62, y + 100), (x + 75, y + 60), (x + 88, y + 100), (x + 105, y + 70), (x + 110, y + 120)]
    L.fill(crown, GOLD_D, smooth=False)
    L.bordes(crown, w=2.6)
    L.bordes(b, w=4)
    L.ink([(x - 20, y), (x + 170, y)], w=7)
    return L.done()


def multitud(fila):
    """Filas de curiosos: al fondo muchos y pequeños, delante pocos y grandes."""
    L = Layer(CW, CH)
    ropa = [COBALT, RED, GOLD, CREAM, COBALT_D, LILAC]
    # (cuántos, escala, cuello, suelo): de pie en la acera, cada fila tapa los pies de la anterior
    n, escala, y, suelo = ((20, 0.36, 1330, 1525), (14, 0.5, 1360, 1600), (9, 0.68, 1400, 1700))[fila]
    rng = np.random.default_rng(700 + fila)
    xs = np.linspace(30, CW - 30, n) + rng.uniform(-25, 25, n)
    for i in rng.permutation(n):
        x = xs[i]
        figurante(L, x, y + rng.uniform(-25, 25), escala * rng.uniform(0.9, 1.12), 710 + fila * 40 + int(i), ropa, (SKIN, SKIN_D),
                  sombra=(x > 950), suelo=suelo + rng.uniform(-10, 10))
    return L.done()


GUARDIAS = ('grande', 'flaco', 'bajo')
G_CADERA = (300, 700)      # pivote de las piernas en la capa del guardia
G_PIERNA = (100, 30)


def guardia(tipo):
    """Guardia del rey: casco dorado con penacho, casaca cobalto con cinturón, alabarda. Tres complexiones."""
    L = Layer(600, 1100)
    L.seed(800 + GUARDIAS.index(tipo))
    cx, hip = 300, 700
    ancho = {'grande': 210, 'flaco': 120, 'bajo': 160}[tipo]
    alto = {'grande': 420, 'flaco': 470, 'bajo': 320}[tipo]
    top = hip - alto
    # alabarda (detrás del brazo)
    L.fill([(cx + ancho + 20, 40), (cx + ancho + 34, 40), (cx + ancho + 34, 1080), (cx + ancho + 20, 1080)], (120, 70, 50), smooth=False)
    L.bordes([(cx + ancho + 20, 40), (cx + ancho + 34, 40), (cx + ancho + 34, 1080), (cx + ancho + 20, 1080)], w=3)
    hoja = [(cx + ancho + 27, 0), (cx + ancho + 50, 60), (cx + ancho + 120, 90), (cx + ancho + 110, 170), (cx + ancho + 34, 150), (cx + ancho + 20, 150),
            (cx + ancho - 30, 120), (cx + ancho + 20, 100)]
    L.fill(hoja, (205, 210, 228), smooth=False)
    L.fill([(cx + ancho + 60, 80), (cx + ancho + 120, 90), (cx + ancho + 110, 170), (cx + ancho + 50, 150)], (150, 150, 190), smooth=False)
    L.bordes(hoja, w=3.6)
    # casaca
    # casaca: hombros, pecho y faldón acampanado por debajo del cinturón
    torso = [(cx, top - 5), (cx + ancho * 0.75, top + 15), (cx + ancho, top + 85), (cx + ancho * 0.92, hip - 70),
             (cx + ancho * 1.08, hip + 80), (cx - ancho * 1.08, hip + 80), (cx - ancho * 0.92, hip - 70),
             (cx - ancho, top + 85), (cx - ancho * 0.75, top + 15)]

    def casaca(t):
        t.fill(torso, COBALT, jitter=0)
        t.fill([(cx + 30, top - 100), (cx + 400, top - 100), (cx + 400, hip + 200), (cx + 80, hip + 200)], COBALT_D, smooth=False, jitter=0)
        t.fill([(cx - 300, hip - 70), (cx + 300, hip - 70), (cx + 300, hip - 30), (cx - 300, hip - 30)], (120, 70, 50), smooth=False, jitter=0)
    L.clipped(torso, casaca)
    L.tension((cx, hip - 50), [-np.pi / 2 + d for d in (-0.7, -0.3, 0.3, 0.7)], alto * 0.45, w=3, desde=0.3)
    for y in np.linspace(top + 80, hip - 100, 4):
        L.ellipse(cx + 6, y, 8, 8, GOLD)
    L.fill([(cx - 20, hip - 75), (cx + 32, hip - 75), (cx + 32, hip - 25), (cx - 20, hip - 25)], GOLD, smooth=False)
    L.bordes([(cx - 20, hip - 75), (cx + 32, hip - 75), (cx + 32, hip - 25), (cx - 20, hip - 25)], w=2.6)
    L.outline(torso, w=4.6, pieces=3)
    L.pliegue((cx - ancho * 0.5, hip - 20), (cx - ancho * 0.7, hip + 75), w=3)
    L.pliegue((cx + ancho * 0.3, hip - 20), (cx + ancho * 0.45, hip + 75), w=3)
    # cuello
    L.fill([(cx - 32, top + 10), (cx + 32, top + 10), (cx + 30, top - 40), (cx - 30, top - 40)], SKIN_D, smooth=False)
    # brazo que sujeta la alabarda
    arm = masa(cx + ancho - 10, top + 170, 50, 160, 802, lump=0.03)
    L.fill(arm, COBALT_D)
    L.zeta((cx + ancho - 10, top + 190), 0.2, n=2, largo=40)
    L.outline(arm, w=4.2, pieces=2)
    L.fill(blob(cx + ancho + 25, top + 330, 40, 36, 803, lump=0.05), SKIN_D)
    L.outline(blob(cx + ancho + 25, top + 330, 40, 36, 803, lump=0.05), w=3.6, pieces=2)
    # cabeza caricaturizada: cada uno con su rasgo
    hy = top - 110
    if tipo == 'grande':
        hd = masa(cx, hy, 120, 120, 804, bultos=((np.pi / 2, 0.45, 0.5),))         # mandíbula enorme
    elif tipo == 'flaco':
        hd = masa(cx, hy, 78, 125, 805, bultos=((np.pi / 2, 0.15, 0.3),))
    else:
        hd = masa(cx, hy, 105, 100, 806, bultos=((np.pi / 2 - 0.6, 0.1, 0.4), (np.pi / 2 + 0.6, 0.1, 0.4)))
    L.clipped(hd, lambda t: (t.fill(hd, SKIN, jitter=0),
                             t.fill([(cx + 20, hy - 300), (cx + 300, hy - 300), (cx + 300, hy + 300), (cx - 30, hy + 300)], SKIN_D, smooth=False, jitter=0)))
    L.outline(hd, w=4.4, pieces=3)
    for dx in (-28, 28):
        L.ellipse(cx + dx, hy + 5, 6, 7, INK)
        L.ink([(cx + dx - 16, hy - 10), (cx + dx + 16, hy - 6)], w=6)
    if tipo == 'flaco':      # nariz larguísima
        L.fill([(cx - 5, hy), (cx + 70, hy + 60), (cx + 20, hy + 70), (cx - 15, hy + 50)], SKIN, smooth=True)
        L.outline([(cx - 5, hy), (cx + 70, hy + 60), (cx + 20, hy + 70), (cx - 15, hy + 50)], w=3.4, pieces=1)
    else:
        nz = blob(cx + 6, hy + 40, 26, 22, 807, lump=0.05)
        L.fill(nz, SKIN)
        L.outline(nz, w=3.4, pieces=1)
    if tipo == 'bajo':       # barba de mechones claros
        for i in range(14):
            a = np.pi / 2 + (i / 13 - 0.5) * 2.2
            L.mechon((cx + np.cos(a) * 70, hy + 50 + np.sin(a) * 40), a, L.rng.uniform(40, 70), 22, color=CREAM)
    else:
        for i in range(12):
            k = i / 11
            L.mechon((cx - 70 + 140 * k, hy + 72), np.pi / 2 + (k - 0.5) * 1.6, L.rng.uniform(16, 30), 13)
    L.ink([(cx - 30, hy + 98), (cx + 30, hy + 96)], w=3.4)
    # casco dorado con penacho rojo
    cas = [(cx - 140, hy - 40), (cx - 100, hy - 120), (cx, hy - 150), (cx + 100, hy - 120), (cx + 140, hy - 40), (cx + 60, hy - 60), (cx - 60, hy - 60)]
    L.fill(cas, GOLD)
    L.clipped(cas, lambda t: t.fill([(cx + 20, hy - 200), (cx + 200, hy - 200), (cx + 200, hy), (cx - 10, hy)], GOLD_D, smooth=False, jitter=0))
    L.outline(cas, w=4.2, pieces=2)
    for i in range(9):
        L.mechon((cx - 10 + i * 4, hy - 150), -np.pi / 2 - 0.9 + i * 0.12, L.rng.uniform(60, 100), 18, curva=0.3, color=RED)
    return L.done()


def pierna(tipo):
    """Pierna con calza y bota; pivote en la cadera (cuelga hacia +y)."""
    L = Layer(200, 460)
    L.seed(820 + GUARDIAS.index(tipo))
    px, py = G_PIERNA
    largo = {'grande': 330, 'flaco': 380, 'bajo': 260}[tipo]
    gr = {'grande': 62, 'flaco': 40, 'bajo': 55}[tipo]
    leg = [(px - gr, py), (px + gr, py), (px + gr * 0.8, py + largo), (px - gr * 0.8, py + largo)]
    L.fill(leg, (230, 222, 205), smooth=False)
    L.bordes(leg, w=4)
    L.zeta((px, py + largo * 0.5), 0.0, n=2, largo=gr * 0.9, w=2.6)    # rodilla
    bota = [(px - gr * 0.9, py + largo - 40), (px + gr * 0.9, py + largo - 40), (px + gr * 0.9 + 50, py + largo + 50), (px - gr * 0.9, py + largo + 50)]
    L.fill(bota, INK, smooth=False)
    L.ink([(px - gr * 0.6, py + largo - 20), (px + gr * 0.5, py + largo - 22)], w=2.4, color=(110, 70, 50))
    return L.done()
