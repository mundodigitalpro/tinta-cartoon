"""Escena de prueba (~9 s): Anselmo encuentra en la masa una moneda con la cara del rey.

Tres planos: primer plano -> inserto del objeto -> reacción, unidos con barridos.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from kit.video import T, R, Sc, pivote, aplicar, ease, muelle, particulas, Pista
from historias.anselmo import reparto

TITULO = 'anselmo'
DUR = 9.2
CORTES = (3.3, 5.5)
# Sin voz: ~1,1 s por trozo de subtítulo
TROZOS = [('Un panadero', 0.0), ('amasa el pan', 1.1), ('y encuentra', 2.2), ('una moneda', 3.3),
          ('de oro.', 4.4), ('¡Es del rey!', 5.5), ('Y el rey', 6.6), ('la busca.', 7.7)]

CAPAS = {
    'body': reparto.body, 'hands': reparto.hands_up, 'bakery': reparto.bakery,
    'table': reparto.table, 'coin': reparto.coin,
    'head_neutral': lambda: reparto.head('neutral'), 'head_blink': lambda: reparto.head('blink'),
    'head_down': lambda: reparto.head('down'), 'head_shock': lambda: reparto.head('shock'),
}


def derivadas(L):
    """Capas que salen de otras: el obrador desenfocado detrás de los primeros planos."""
    L['bakery_far'] = L['bakery'].filter(ImageFilter.GaussianBlur(7))
    L['bakery_mid'] = L['bakery'].filter(ImageFilter.GaussianBlur(3.5))


OBRADOR = (-160, -190)   # desplazamiento del plató del obrador respecto al espacio de diseño


def _brasas(f, M, o, t):
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.35 + ph) % 1
        return 1140 + x0 * 120 + 40 * np.sin(u * 9 + i), 1260 - u * 900, 6 * (1 - 0.5 * u), u
    particulas(f, M, o, t, 26, 5, mover, lambda u: (255, 190 - int(90 * u), 70, int(255 * (1 - u))))


def _harina(f, M, o, t):
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.08 + ph) % 1
        return 650 + x0 * 600 + 30 * np.sin(t * 1.3 + i), 1800 - u * 1500, 5, u
    particulas(f, M, o, t, 40, 6, mover, lambda u: (255, 250, 235, int(170 * np.sin(np.pi * u))))


def plano_a(L, o, t):
    """Primer plano: respira, parpadea y mira la masa. Empuje + golpe de zoom en «y encuentra»."""
    z = 1.0 + 0.07 * ease(t / 3.3) + 0.08 * muelle(t, 2.2, damp=6)
    C = o.cam(540 + 25 * np.sin(t * 0.9), 860 - 30 * ease(t / 3.3), z, 0.012 * np.sin(t * 0.7))
    f = o.lienzo()
    p = 0.45   # paralaje del fondo
    Cb = o.cam(540 + 25 * np.sin(t * 0.9) * p, 860, 1 + (z - 1) * p) @ T(*OBRADOR)
    o.poner(f, L['bakery_far'], Cb)
    _brasas(f, Cb, o, t)
    bob = 6 * np.sin(2 * np.pi * t / 2.6)
    o.poner(f, L['body'], C @ T(0, bob))
    expr = 'neutral'
    if 1.30 <= t < 1.43:
        expr = 'blink'
    if t >= 2.2:
        expr = 'down'
    if 2.95 <= t < 3.08:
        expr = 'blink'
    tilt = 0.03 * np.sin(2 * np.pi * t / 3.1) + (0.05 * muelle(t, 2.2) if t >= 2.2 else 0)
    H = C @ pivote(reparto.NECK, T(0, bob * 1.4 + 10 * muelle(t, 2.2)) @ R(tilt))
    o.poner(f, L['head_' + expr], H)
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


def plano_c(L, o, t):
    """Reacción: susto con muelle, cabeza atrás, manos que saltan, temblor y pecho agitado."""
    u = t - 5.5
    z = 0.84 + 0.1 * muelle(t, 5.5, damp=4.5) + 0.04 * ease((t - 6.6) / 2.6)
    shake = 6 * np.sin(t * 61) * np.exp(-1.2 * u)
    C = o.cam(540 + shake + 30 * np.sin(u * 0.8), 980 - 40 * muelle(t, 5.5), z, -0.02 * np.sin(u * 0.9))
    f = o.lienzo()
    p = 0.5
    Cb = o.cam(540 + shake * p, 980, 1 + (z - 1) * p) @ T(*OBRADOR)
    o.poner(f, L['bakery_mid'], Cb)
    _brasas(f, Cb, o, t)
    breath = 9 * np.sin(2 * np.pi * t / 0.9) * min(1, u)
    recoil = -50 * muelle(t, 5.5, damp=4)
    o.poner(f, L['body'], C @ T(0, breath * 0.6 - recoil * 0.3))
    hy = 380 * (1 - muelle(t, 5.53, freq=2.2, damp=4.2))
    o.poner(f, L['hands'], C @ T(0, hy + 4 * np.sin(t * 40)))
    H = C @ pivote(reparto.NECK, T(0, recoil + breath)
                   @ R(-0.07 * muelle(t, 5.5, damp=3.5) + 0.02 * np.sin(t * 2)) @ Sc(1 + 0.03 * muelle(t, 5.5)))
    o.poner(f, L['head_shock'], H)
    return f


PLANOS = [(0, CORTES[0], plano_a), (CORTES[0], CORTES[1], plano_b), (CORTES[1], DUR, plano_c)]
# Una imagen por plano para la hoja de contactos
HOJA = (0.6, 2.6, 3.9, 4.5, 5.75, 7.9)


def fotograma(L, o, t):
    for a, b, fn in PLANOS:
        if a <= t < b:
            return fn(L, o, t)
    return PLANOS[-1][2](L, o, t)


def sonido(path):
    """Un efecto por acontecimiento, con el pico en su fotograma."""
    s = Pista(DUR)
    s.tic(2.2)
    for c in CORTES:
        s.whoosh(c)
    s.campanilla(4.42)
    s.susto(5.5)
    s.guardar(path)
