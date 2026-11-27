"""Escena de prueba (~9 s): Anselmo encuentra en la masa una moneda con la cara del rey.

Tres planos: primer plano -> inserto del objeto -> reacción (con Toribio reaccionando detrás),
unidos con barridos.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from kit.video import (T, R, Sc, pivote, aplicar, ease, muelle, particulas, Pista,
                       deformar, estirar, mandibula, inclinar, hinchar, componer)
from historias.anselmo import reparto

TITULO = 'anselmo'
DUR = 9.2
CORTES = (3.3, 5.5)
# Sin voz: ~1,1 s por trozo de subtítulo
TROZOS = [('Un panadero', 0.0), ('amasa el pan', 1.1), ('y encuentra', 2.2), ('una moneda', 3.3),
          ('de oro.', 4.4), ('¡Es del rey!', 5.5), ('Y el rey', 6.6), ('la busca.', 7.7)]

CAPAS = {
    'body': reparto.body, 'hands': reparto.hands_up,
    'exterior': reparto.exterior, 'gente0': lambda: reparto.gente(0), 'gente1': lambda: reparto.gente(1),
    'bakery': reparto.bakery, 'haz': reparto.haz, 'mostrador': reparto.mostrador,
    'table': reparto.table, 'coin': reparto.coin,
    'tor_body': reparto.toribio_body,
    'tor_neutral': lambda: reparto.toribio_head('neutral'), 'tor_shock': lambda: reparto.toribio_head('shock'),
}
for _e in reparto.EXPRESIONES:
    CAPAS['head_' + _e] = (lambda e=_e: reparto.head(e))

FONDO = ('exterior', 'gente0', 'gente1', 'bakery')


def _bruma(im, k=0.12, color=(150, 168, 220)):
    """Perspectiva aérea: lo lejano se tiñe un poco del aire frío de la habitación."""
    a = np.asarray(im).astype(float)
    a[..., :3] = a[..., :3] * (1 - k) + np.array(color) * k
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def derivadas(L):
    """Fondos desenfocados (más cuanto más cerrado es el plano) y primer término muy desenfocado."""
    for n in FONDO:
        L[n + '_far'] = _bruma(L[n].filter(ImageFilter.GaussianBlur(7)))
        L[n + '_mid'] = _bruma(L[n].filter(ImageFilter.GaussianBlur(3.5)), 0.08)
    L['haz_b'] = L['haz'].filter(ImageFilter.GaussianBlur(28))
    L['mostrador_b'] = L['mostrador'].filter(ImageFilter.GaussianBlur(10))


OBRADOR = (-160, -190)   # desplazamiento del plató del obrador respecto al espacio de diseño


def golpe(t, t0, amp, freq=2.4, damp=6.0):
    """Impulso de estirar y aplastar: salta a amp y oscila hasta 0 (se pasa al lado contrario)."""
    if t < t0:
        return 0.0
    u = t - t0
    return amp * np.exp(-damp * u) * np.cos(2 * np.pi * freq * u)


def _brasas(f, M, o, t):
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.35 + ph) % 1
        return 1140 + x0 * 120 + 40 * np.sin(u * 9 + i), 1260 - u * 900, 6 * (1 - 0.5 * u), u
    particulas(f, M, o, t, 26, 5, mover, lambda u: (255, 190 - int(90 * u), 70, int(255 * (1 - u))))


def _polvo(f, M, o, t):
    """Motas que flotan en el haz de luz del escaparate."""
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.05 + ph) % 1
        k = (i * 0.37) % 1
        x = 300 + k * 450 + u * 250 + 20 * np.sin(t * 0.8 + i)
        return x, 300 + u * 1000 + 15 * np.sin(t + i * 2), 3.2, u
    particulas(f, M, o, t, 34, 8, mover, lambda u: (255, 240, 210, int(200 * np.sin(np.pi * u))))


def _harina(f, M, o, t):
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.08 + ph) % 1
        return 650 + x0 * 600 + 30 * np.sin(t * 1.3 + i), 1800 - u * 1500, 5, u
    particulas(f, M, o, t, 40, 6, mover, lambda u: (255, 250, 235, int(170 * np.sin(np.pi * u))))


def _fondo(f, L, o, Cb, t, nivel):
    """Plató en capas: calle, curiosos que se balancean, obrador, haz de luz con polvo, brasas."""
    o.poner(f, L['exterior_' + nivel], Cb @ T(-6 * np.sin(t * 0.5), 0))     # la calle, con algo más de paralaje
    o.poner(f, L['gente0_' + nivel], Cb @ T(3 * np.sin(t * 2.1), 5 * np.sin(t * 3.3)))
    o.poner(f, L['gente1_' + nivel], Cb @ T(-3 * np.sin(t * 1.7 + 1), 6 * np.sin(t * 2.7 + 2)))
    o.poner(f, L['bakery_' + nivel], Cb)
    o.poner(f, L['haz_b'], Cb)
    _polvo(f, Cb, o, t)
    _brasas(f, Cb, o, t)


def _respira(L, t, k=0.035, periodo=2.6):
    """La barriga de Anselmo se hincha al respirar (deformación, no solo subir y bajar)."""
    b = k * (0.5 + 0.5 * np.sin(2 * np.pi * t / periodo))
    return deformar(L['body'], hinchar((540, 1560), 330, b), celdas=(10, 12), caja=(160, 1150, 920, 1920))


def plano_a(L, o, t):
    """Primer plano: respira, presume, parpadea y mira la masa. Golpe de zoom en «y encuentra»."""
    z = 1.0 + 0.07 * ease(t / 3.3) + 0.08 * muelle(t, 2.2, damp=6)
    cx, cy = 540 + 25 * np.sin(t * 0.9), 860 - 30 * ease(t / 3.3)
    C = o.cam(cx, cy, z, 0.012 * np.sin(t * 0.7))
    f = o.lienzo()
    p = 0.45   # paralaje del fondo
    Cb = o.cam(540 + (cx - 540) * p, 860, 1 + (z - 1) * p) @ T(*OBRADOR)
    _fondo(f, L, o, Cb, t, 'far')
    bob = 6 * np.sin(2 * np.pi * t / 2.6)
    o.poner(f, _respira(L, t), C @ T(0, bob))
    expr = 'neutral'
    for t0, e in ((0.75, 'blink'), (0.88, 'neutral'), (1.1, 'smug'), (1.68, 'blink'), (1.8, 'smug'),
                  (2.2, 'down'), (2.95, 'blink'), (3.08, 'down')):
        if t >= t0:
            expr = e
    # chulería: barbilla arriba con muelle; al mirar abajo, la cabeza baja y se aplasta
    chin = -0.06 * muelle(t, 1.1, damp=5) * (1 if t < 2.2 else 0) + (0.05 * muelle(t, 2.2) if t >= 2.2 else 0)
    tilt = 0.03 * np.sin(2 * np.pi * t / 3.1) + chin
    s = golpe(t, 1.1, 0.09) + golpe(t, 2.2, -0.10)
    head = L['head_' + expr]
    if abs(s) > 0.004:
        head = deformar(head, estirar(reparto.NECK, s, 750), caja=(0, 0, 1080, 1250))
    H = C @ pivote(reparto.NECK, T(0, bob * 1.4 + 10 * muelle(t, 2.2) - 14 * muelle(t, 1.1) * (t < 2.2)) @ R(tilt))
    o.poner(f, head, H)
    Cf = o.cam(cx + (cx - 540) * 0.35, cy, z * 1.03) @ T(*OBRADOR)
    o.poner(f, L['mostrador_b'], Cf)
    return f


def plano_b(L, o, t):
    """Inserto del objeto: la moneda en la masa, destello en «de oro»."""
    u = t - 3.3
    z = 0.97 + 0.12 * ease(u / 2.2) + 0.05 * muelle(t, 4.4, damp=7)
    C = o.cam(650 + 20 * np.sin(u), 1070, z, -0.03 + 0.05 * ease(u / 2.2))
    f = o.lienzo()
    o.poner(f, L['table'], C)
    o.poner(f, L['coin'], C @ T(0, -8 * muelle(t, 3.35, damp=8)))
    _harina(f, C, o, t)
    g = max(0.0, 1 - abs(t - 4.5) / 0.45)   # destello: estrella de cuatro puntas que crece y gira
    if g > 0:
        X, Y = aplicar(C, 760, 960)
        r = (30 + 70 * g) * o.k * z
        pts = []
        for i in range(8):
            a = t * 2 + i * np.pi / 4
            rr = r if i % 2 == 0 else r * 0.16
            pts.append((X + np.cos(a) * rr, Y + np.sin(a) * rr))
        ImageDraw.Draw(f).polygon(pts, fill=(255, 250, 225, int(255 * min(1, g * 1.6))))
    return f


T_SUSTO = 5.5 + 2 / 30      # dos fotogramas de transición antes de la cara de susto


def plano_c(L, o, t):
    """Reacción: la mandíbula cae, la cabeza se estira y rebota, las manos saltan; Toribio se asusta detrás."""
    u = t - 5.5
    z = 0.84 + 0.1 * muelle(t, 5.5, damp=4.5) + 0.04 * ease((t - 6.6) / 2.6)
    shake = 6 * np.sin(t * 61) * np.exp(-1.2 * u)
    cx, cy = 585 + shake + 25 * np.sin(u * 0.8), 980 - 40 * muelle(t, 5.5)
    C = o.cam(cx, cy, z, -0.02 * np.sin(u * 0.9))
    f = o.lienzo()
    p = 0.5
    Cb = o.cam(540 + (cx - 540) * p, 980, 1 + (z - 1) * p) @ T(*OBRADOR)
    _fondo(f, L, o, Cb, t, 'mid')
    # Toribio, detrás y a la derecha: reacciona un cuarto de segundo después
    t_tor = 5.78
    tor_e = 'tor_shock' if t >= t_tor else 'tor_neutral'
    lean = -55 * muelle(t, t_tor, damp=3.5)
    jump = -40 * golpe(t, t_tor, 1.0, freq=1.5, damp=4)   # da un respingo y vuelve
    Mt = C @ T(1000, 330 + jump) @ Sc(0.55) @ T(-540, 0)
    o.poner(f, deformar(L['tor_body'], inclinar((540, 1900), lean * 0.5, 1100), celdas=(6, 12)) if abs(lean) > 1 else L['tor_body'], Mt)
    th = L[tor_e]
    st = golpe(t, t_tor, 0.14)
    if abs(st) > 0.004 or abs(lean) > 1:
        th = deformar(th, componer(inclinar(reparto.T_NECK, lean, 500), estirar(reparto.T_NECK, st, 500)), caja=(0, 0, 1080, 900))
    o.poner(f, th, Mt @ pivote(reparto.T_NECK, T(lean * 0.6, 0) @ R(-0.12 * muelle(t, t_tor, damp=3))))
    # Anselmo
    breath = 9 * np.sin(2 * np.pi * t / 0.9) * min(1, u)
    recoil = -50 * muelle(t, 5.5, damp=4)
    o.poner(f, _respira(L, t, k=0.06, periodo=0.9), C @ T(0, breath * 0.6 - recoil * 0.3))
    hy = 380 * (1 - muelle(t, 5.53, freq=2.2, damp=4.2))
    hands = L['hands']
    sh = golpe(t, 5.53, 0.18, freq=2.2)
    if abs(sh) > 0.004:     # las manos se estiran al subir y se aplastan al frenar
        hands = deformar(hands, estirar((540, 1450), sh, 400), celdas=(12, 10), caja=(0, 900, 1080, 1550))
    o.poner(f, hands, C @ T(0, hy + 4 * np.sin(t * 40)))
    if t < T_SUSTO:
        # fotogramas de transición: la cara de antes con la mandíbula cayendo (sin corte entre poses)
        k = (t - 5.5) * 30 + 1
        head = deformar(L['head_down'], componer(estirar(reparto.NECK, 0.08 * k, 750), mandibula(540, 980, 0.32 * k, 240)),
                        caja=(0, 0, 1080, 1400))
    else:
        expr = 'shock'
        for t0, e in ((6.6, 'fear'), (7.3, 'shock'), (7.75, 'fear'), (8.45, 'shock'), (8.7, 'fear')):
            if t >= t0:
                expr = e
        s = golpe(t, T_SUSTO, 0.16) + golpe(t, 7.3, 0.07) + golpe(t, 8.45, 0.06)
        head = L['head_' + expr]
        if abs(s) > 0.004:
            head = deformar(head, estirar(reparto.NECK, s, 750), caja=(0, 0, 1080, 1400))
    H = C @ pivote(reparto.NECK, T(0, recoil + breath)
                   @ R(-0.07 * muelle(t, 5.5, damp=3.5) + 0.02 * np.sin(t * 2)) @ Sc(1 + 0.03 * muelle(t, 5.5)))
    o.poner(f, head, H)
    Cf = o.cam(cx + (cx - 540) * 0.35, cy, z * 1.03) @ T(*OBRADOR)
    o.poner(f, L['mostrador_b'], Cf)
    return f


PLANOS = [(0, CORTES[0], plano_a), (CORTES[0], CORTES[1], plano_b), (CORTES[1], DUR, plano_c)]
# Una imagen por plano para la hoja de contactos
HOJA = (0.6, 1.3, 2.6, 4.5, 5.54, 5.75, 6.3, 7.9)


def fotograma(L, o, t):
    for a, b, fn in PLANOS:
        if a <= t < b:
            return fn(L, o, t)
    return PLANOS[-1][2](L, o, t)


def sonido(path):
    """Un efecto por acontecimiento, con el pico en su fotograma."""
    s = Pista(DUR)
    s.tic(1.1)
    s.tic(2.2)
    for c in CORTES:
        s.whoosh(c)
    s.campanilla(4.42)
    s.susto(5.5)
    s.tic(5.78)
    s.tic(7.3)
    s.guardar(path)
