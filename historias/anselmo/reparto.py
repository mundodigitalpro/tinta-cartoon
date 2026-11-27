"""Reparto y platós originales: el panadero Anselmo (cabeza enorme, gorro alto, bigote de púas)."""
import numpy as np
from PIL import Image, ImageFilter
from kit.tinta import *

W, H = 1080, 1920
HX, HY = 540, 800          # centro de la cabeza
NECK = (540, 1160)         # pivote de la cabeza


def _eye(L, ex, ey, expr, side):
    L.seed(100 + side)
    if expr == 'shock':
        L.ellipse(ex, ey, 44, 46, LILAC)
        L.outline(blob(ex, ey, 44, 46, 7 + side, lump=0.02), w=3.2, pieces=2)
        L.ellipse(ex, ey, 4.5, 4.5, INK)
        # pestañas cortas
        for a in np.linspace(-2.6, -0.5, 5):
            L.ink([(ex + np.cos(a) * 46, ey + np.sin(a) * 48), (ex + np.cos(a) * 58, ey + np.sin(a) * 60)], w=2.6)
        return
    white = blob(ex, ey, 30, 20, 11 + side, lump=0.03, n=24)
    L.fill(white, LILAC)
    px = ex + (4 if side else -4)
    py = ey + (9 if expr == 'down' else 2)
    if expr != 'blink':
        L.ellipse(px, py, 8.5, 9.5, INK)
        L.ellipse(px - 3, py - 3, 2.2, 2.2, LILAC)
    # párpado encapotado (cubre la parte de arriba)
    cover = 0.52 if expr != 'down' else 0.68
    if expr == 'blink':
        cover = 1.15
    lid_y = ey - 20 + 40 * cover
    lid = [(ex - 40, ey - 34), (ex + 40, ey - 34), (ex + 38, lid_y - 2), (ex, lid_y + 4), (ex - 38, lid_y - 2)]
    L.fill(lid, SKIN if side == 0 else SKIN_D, smooth=False, jitter=0.4)
    # línea gruesa de pestañas sobre el borde del párpado
    L.ink([(ex - 34, lid_y - 1), (ex, lid_y + 4), (ex + 34, lid_y - 1)], w=6.5)
    L.fine([(ex - 30, lid_y - 14), (ex, lid_y - 12), (ex + 30, lid_y - 14)], w=2)
    if expr != 'blink':
        L.ink([(ex - 30, ey + 16), (ex, ey + 21), (ex + 28, ey + 15)], w=2.6)
    # bolsas apiladas
    for k, dy in enumerate((30, 44)):
        L.fine([(ex - 26 + 4 * k, ey + dy), (ex, ey + dy + 6), (ex + 26 - 4 * k, ey + dy)], w=2.1)


def _brow(L, ex, ey, expr, side):
    L.seed(200 + side)
    sgn = -1 if side == 0 else 1
    lift = -46 if expr == 'shock' else 0
    tilt = 10 if expr == 'shock' else -4
    y0 = ey - 56 + lift
    pts = []
    for i in range(9):
        k = i / 8
        x = ex + sgn * (-42 + 86 * k)
        y = y0 - 14 * np.sin(k * np.pi) + tilt * k * (1 if side == 0 else 1)
        pts.append((x, y - 10))
    bottom = []
    for i in range(9):
        k = 1 - i / 8
        x = ex + sgn * (-42 + 86 * k)
        y = y0 - 14 * np.sin(k * np.pi) + tilt * k + 8 + (6 if i % 2 else 0)  # borde de púas
        bottom.append((x, y))
    L.fill(pts + bottom, INK, smooth=False, jitter=0.8)


def head(expr='neutral'):
    """expr: neutral, blink, down, shock. Una cabeza dibujada por expresión."""
    L = Layer(W, H)
    jaw = 95 if expr == 'shock' else 0
    cx, cy = HX, HY
    # orejas
    for side, sx in ((0, -1), (1, 1)):
        L.seed(10 + side)
        ear = blob(cx + sx * 318, cy + 30, 48, 74, 20 + side, lump=0.07, n=24)
        L.fill(ear, SKIN if side == 0 else SKIN_D)
        L.outline(ear, w=4, pieces=2)
        L.fine([(cx + sx * 305, cy + 5), (cx + sx * 330, cy + 30), (cx + sx * 312, cy + 70)], w=2.4)
    # cabeza: masa grumosa con papada
    L.seed(1)
    hp = blob(cx, cy, 318, 345, 3, lump=0.045, jowl=0.2, jaw=jaw)

    def paint(t):
        t.fill(hp, SKIN, jitter=0)
        # luz en dos tonos planos separados por una diagonal dura
        t.fill([(cx + 150, cy - 450), (cx + 460, cy - 450), (cx + 460, cy + 560), (cx + 20, cy + 560)], SKIN_D, smooth=False, jitter=0)
        # sombra bajo la papada
        t.fill(blob(cx, cy + 330 + jaw, 260, 70, 5, lump=0.05), SKIN_D)
        # luces donde asoma hueso o grasa
        t.fill(blob(cx - 110, cy - 215, 95, 38, 6, rot=-0.2), SKIN_L)
        t.fill(blob(cx - 190, cy + 120, 52, 34, 8), SKIN_L)
    L.clipped(hp, paint)
    L.seed(2)
    # arrugas de la frente que siguen el cráneo
    for k, yy in enumerate((-150, -118, -88)):
        for a, b in ((-120, -25), (10, 110)):
            xs = np.linspace(a, b, 5) + k * 6
            L.fine([(cx + x, cy + yy + 0.0022 * x * x) for x in xs], w=2.4)
    # pliegues nariz-papada y doble barbilla
    for sx in (-1, 1):
        L.ink([(cx + sx * 80, cy + 95), (cx + sx * 128, cy + 175), (cx + sx * 150, cy + 260 + jaw * 0.6)], w=3.4)
        L.fine([(cx + sx * 205, cy + 210), (cx + sx * 225, cy + 290 + jaw * 0.5)], w=2.4)
    L.fine([(cx - 140, cy + 285 + jaw), (cx, cy + 308 + jaw), (cx + 140, cy + 285 + jaw)], w=2.6)
    L.fine([(cx - 80, cy + 255 + jaw), (cx, cy + 268 + jaw), (cx + 80, cy + 255 + jaw)], w=2.2)
    # poros y barba de tres días
    L.seed(3)
    L.dots(cx - 170, cy + 150, 80, 60, 40)
    L.dots(cx + 170, cy + 150, 80, 60, 40)
    L.ticks(cx, cy + 270 + jaw, 170, 50, 90, length=7, w=2)
    L.ticks(cx - 200, cy - 40, 50, 40, 8, length=6)
    # boca
    L.seed(4)
    if expr == 'shock':
        top, bot = cy + 175, cy + 225 + jaw + 70
        mouth = blob(cx, (top + bot) / 2, 105, (bot - top) / 2, 9, lump=0.03, n=30)
        L.fill(blob(cx, (top + bot) / 2, 118, (bot - top) / 2 + 12, 9, lump=0.03, n=30), SKIN_D)  # borde del labio
        L.fill(mouth, MOUTH)
        L.fill(blob(cx + 10, bot - 38, 70, 34, 12), RED)  # lengua
        L.fine([(cx + 10, bot - 60), (cx + 12, bot - 30)], w=2.2)
        # dientes de arriba y de abajo, uno a uno
        for row, (yy, hgt) in enumerate(((top + 8, 34), (bot - 80, -26))):
            n = 7 if row == 0 else 6
            xs = np.linspace(cx - 76, cx + 76, n + 1)
            for i in range(n):
                x0, x1 = xs[i] + 2, xs[i + 1] - 2
                y1 = yy + hgt * (1 - 0.25 * abs(i - n / 2 + 0.5) / n)
                tooth = [(x0, yy), (x1, yy), (x1, y1 - 4 * np.sign(hgt)), ((x0 + x1) / 2, y1), (x0, y1 - 4 * np.sign(hgt))]
                L.fill(tooth, CREAM, smooth=False, jitter=0.3)
                L.outline(tooth, w=1.8, pieces=1, color=FINE)
        L.outline(mouth, w=4.2, pieces=3)
    else:
        L.ink([(cx - 55, cy + 232), (cx, cy + 240), (cx + 55, cy + 230)], w=4)
        L.fine([(cx - 28, cy + 262), (cx, cy + 268), (cx + 28, cy + 262)], w=2.6)
    # nariz bulbosa
    L.seed(5)
    nose = blob(cx + 5, cy + 72, 64, 58, 13, lump=0.06)
    L.clipped(nose, lambda t: (t.fill(nose, SKIN, jitter=0),
                               t.fill([(cx + 25, cy), (cx + 120, cy), (cx + 120, cy + 160), (cx - 15, cy + 160)], SKIN_D, smooth=False, jitter=0),
                               t.fill(blob(cx - 18, cy + 55, 20, 14, 2), SKIN_L)))
    L.outline(nose, w=4.4, pieces=2)
    L.ellipse(cx - 22, cy + 112, 7, 5, INK)
    L.ellipse(cx + 30, cy + 112, 7, 5, INK)
    # bigote enorme de púas (el rasgo reconocible)
    L.seed(6)
    up = 18 if expr == 'shock' else 0
    top_edge = [(cx - 245, cy + 88 - up), (cx - 170, cy + 132), (cx - 60, cy + 128), (cx, cy + 140), (cx + 60, cy + 128), (cx + 170, cy + 132), (cx + 245, cy + 88 - up)]
    bottom = []
    for i in range(23):
        k = 1 - i / 22
        x = cx - 245 + 490 * k
        base = cy + 140 + 55 * np.sin(k * np.pi) ** 0.7 - up * (1 - np.sin(k * np.pi))
        bottom.append((x, base + (16 if i % 2 else 0)))
    L.fill(top_edge + bottom, INK, smooth=False, jitter=0.7)
    for i in range(8):
        x = cx - 170 + i * 48
        L.ink([(x, cy + 150), (x + 8, cy + 178)], w=2, color=(90, 40, 30), alpha=200)
    # ojos y cejas apiñados en el centro
    for side, ex in ((0, cx - 78), (1, cx + 82)):
        _eye(L, ex, cy - 18, expr, side)
        _brow(L, ex, cy - 18, expr, side)
    # contorno de la cabeza (encima de todo)
    L.seed(7)
    L.outline(hp, w=5, pieces=4)
    # gorro alto de panadero
    L.seed(8)
    cap_y = cy - 300
    band = [(cx - 270, cap_y + 40), (cx - 250, cap_y - 70), (cx + 250, cap_y - 70), (cx + 270, cap_y + 40), (cx, cap_y + 60)]
    puff = []
    for i, (px, py, r) in enumerate(((-210, -170, 110), (-90, -260, 135), (60, -270, 140), (190, -175, 115), (0, -150, 160))):
        puff.append(blob(cx + px, cap_y + py, r, r * 0.9, 30 + i, lump=0.05, n=26))
    for p in puff:
        L.fill(p, CREAM)
    for p in puff[:4]:
        L.clipped(p, lambda t, p=p: t.fill([(cx + 40, cap_y - 500), (cx + 400, cap_y - 500), (cx + 400, cap_y), (cx - 60, cap_y)], CREAM_D, smooth=False, jitter=0))
    for p in puff[:4]:
        L.outline(p, w=4, pieces=2)
    L.fill(band, CREAM, smooth=False)
    L.clipped(band, lambda t: t.fill([(cx + 120, cap_y - 100), (cx + 300, cap_y - 100), (cx + 300, cap_y + 80), (cx + 60, cap_y + 80)], CREAM_D, smooth=False, jitter=0))
    L.outline(band, w=4.5, pieces=2)
    L.dash_rows(cx - 240, cap_y - 50, cx + 240, cap_y + 30, gap=22, length=12, w=1.8)
    for x in (-150, -40, 70, 170):
        L.fine([(cx + x, cap_y - 120), (cx + x + 12, cap_y - 190)], w=2.2)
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
        for x in range(-560, 600, 70):  # tela a cuadros de verdad
            t.fill([(cx + x, 1080), (cx + x + 14, 1080), (cx + x + 14, 1960), (cx + x, 1960)], (70, 104, 190), smooth=False, jitter=0)
        for y in range(1100, 1960, 70):
            t.fill([(cx - 560, y), (cx + 560, y), (cx + 560, y + 10), (cx - 560, y + 10)], (88, 70, 150), smooth=False, jitter=0)
        t.fill([(cx + 180, 1050), (cx + 600, 1050), (cx + 600, 1960), (cx + 320, 1960)], COBALT_D, smooth=False, jitter=0)
    L.clipped(torso, shirt)
    L.outline(torso, w=5, pieces=3)
    apron = [(cx - 300, 1960), (cx - 280, 1420), (cx - 230, 1300), (cx + 230, 1300), (cx + 280, 1420), (cx + 300, 1960)]

    def ap(t):
        t.fill(apron, CREAM, jitter=0)
        t.fill([(cx + 110, 1250), (cx + 400, 1250), (cx + 400, 1960), (cx + 230, 1960)], CREAM_D, smooth=False, jitter=0)
        t.dots(cx - 60, 1600, 200, 250, 70, r=3, color=(255, 252, 240))  # harina
    L.clipped(apron, ap)
    L.outline(apron, w=4.5, pieces=2)
    for sx in (-1, 1):
        L.fill([(cx + sx * 230, 1300), (cx + sx * 200, 1300), (cx + sx * 150, 1110), (cx + sx * 185, 1110)], CREAM, smooth=False)
        L.ink([(cx + sx * 230, 1300), (cx + sx * 185, 1110)], w=3.5)
    L.fill([(cx - 120, 1520), (cx + 120, 1520), (cx + 110, 1650), (cx - 110, 1650)], CREAM_D, smooth=False)
    L.outline([(cx - 120, 1520), (cx + 120, 1520), (cx + 110, 1650), (cx - 110, 1650)], w=3.2, pieces=2)
    L.dash_rows(cx - 100, 1540, cx + 100, 1640, gap=18, length=9)
    return L.done()


def hands_up():
    L = Layer(W, H)
    hand(L, 170, 1260, -0.35, 1.25, lit=True, ring=False, seed=60, spread=0.3)
    hand(L, 910, 1260, 0.35, 1.25, lit=False, ring=True, seed=61, spread=0.3)
    return L.done()


# ---- platós -------------------------------------------------------------
BW, BH = 1400, 2300   # plató más grande que el encuadre (la cámara se limita a él)


def bakery():
    """Obrador por dentro: pared fría, rayo de luz cálido, horno de ladrillo y estantes con pan."""
    L = Layer(BW, BH)
    L.seed(70)
    L.fill([(0, 0), (BW, 0), (BW, BH), (0, BH)], COBALT_D, smooth=False, jitter=0)
    L.fill([(0, 0), (BW, 0), (BW, 1350), (0, 1350)], COBALT, smooth=False, jitter=0)
    # rayo de luz de la ventana: mancha cálida en la habitación fría
    L.fill([(80, 200), (470, 120), (760, 1500), (330, 1600)], (214, 128, 112), smooth=False, jitter=0)
    L.fill([(140, 260), (300, 230), (560, 1350), (390, 1390)], SKIN_L, smooth=False, jitter=0)
    # horno de ladrillo (hiladas rotas y grietas)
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
    L.clipped(oven, bricks)
    mouthp = [(ox + 110, oy + 620), (ox + 110, oy + 420), (ox + 260, oy + 330), (ox + 410, oy + 420), (ox + 410, oy + 620)]
    L.fill(mouthp, (60, 18, 12))
    L.fill(blob(ox + 260, oy + 560, 120, 60, 3), (240, 120, 40))
    L.fill(blob(ox + 260, oy + 575, 70, 30, 4), (255, 210, 90))
    L.outline(mouthp, w=5)
    L.outline(oven, w=5, pieces=4)
    # estantes con hogazas (cada sustantivo, un dibujo)
    for sy in (520, 860):
        L.fill([(40, sy), (720, sy), (720, sy + 24), (40, sy + 24)], (120, 70, 50), smooth=False)
        L.ink([(40, sy), (720, sy)], w=4)
        for i, x in enumerate(range(90, 700, 130)):
            loaf = blob(x, sy - 38, 58, 38, 80 + i + sy, lump=0.06, top_flat=0.1)
            L.fill(loaf, GOLD)
            L.clipped(loaf, lambda t, x=x: t.fill([(x + 10, sy - 100), (x + 90, sy - 100), (x + 90, sy), (x - 20, sy)], GOLD_D, smooth=False, jitter=0))
            L.outline(loaf, w=3.5, pieces=2)
            for k in range(3):
                L.fine([(x - 30 + k * 22, sy - 62), (x - 18 + k * 22, sy - 48)], w=2.4)
    # vigas del suelo / mesa
    L.fill([(0, 1350), (BW, 1350), (BW, 1400), (0, 1400)], (120, 70, 50), smooth=False)
    L.ink([(0, 1350), (BW, 1352)], w=5)
    return L.done()


TW, TH = 1300, 2200


def table():
    """Inserto: masa sobre la mesa de madera con una moneda de oro dentro."""
    L = Layer(TW, TH)
    L.seed(90)
    L.fill([(0, 0), (TW, 0), (TW, TH), (0, TH)], (205, 120, 80), smooth=False, jitter=0)
    # sombra fría en diagonal dura
    L.fill([(780, 0), (TW, 0), (TW, TH), (180, TH)], (120, 82, 140), smooth=False, jitter=0)
    # tablones: juntas y vetas
    for x in range(-200, TW + 300, 210):
        L.ink([(x, 0), (x + 120, TH)], w=4)
        for k in range(26):
            y = L.rng.uniform(0, TH)
            xx = x + 120 * y / TH + L.rng.uniform(20, 190)
            L.ink([(xx, y), (xx + 3, y + L.rng.uniform(14, 30))], w=2.2, color=FINE, alpha=170)
    # masa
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
    # perfil: corona, nariz larguísima, papada
    prof = [(cx - 40, cy - 70), (cx + 10, cy - 66), (cx + 30, cy - 30), (cx + 95, cy + 5), (cx + 40, cy + 12),
            (cx + 38, cy + 40), (cx + 10, cy + 70), (cx - 50, cy + 85), (cx - 70, cy + 20)]
    L.fill(prof, GOLD_D, smooth=True)
    L.outline(prof, w=3, pieces=2)
    crown = [(cx - 60, cy - 70), (cx - 55, cy - 120), (cx - 35, cy - 90), (cx - 15, cy - 130), (cx + 5, cy - 90), (cx + 25, cy - 120), (cx + 22, cy - 66)]
    L.fill(crown, GOLD_D, smooth=False)
    L.outline(crown, w=2.8, pieces=1)
    L.ellipse(cx + 8, cy - 30, 5, 5, INK)
    # labio de masa que tapa el borde inferior de la moneda
    lip = blob(cx - 10, cy + 165, 230, 60, 5, lump=0.05)
    L.fill(lip, CREAM)
    L.clipped(lip, lambda t: t.fill([(cx + 80, cy + 50), (cx + 300, cy + 50), (cx + 300, cy + 300), (cx + 20, cy + 300)], CREAM_D, smooth=False, jitter=0))
    L.outline(lip, w=4.5, pieces=2)
    return L.done()
