"""Escena de prueba (~9,5 s): Anselmo encuentra en la masa una moneda con la cara del rey.

Cuatro planos: primer plano -> inserto del objeto -> reacción (Toribio reacciona detrás) -> plano general de
la calle, con la guardia del rey buscando entre la multitud. Se unen con barridos.

Los tiempos de este archivo son «tiempo de guion»: un trozo de subtítulo cada 1,1 s. Con locución, render.py
estira o encoge ese tiempo para que cada trozo caiga donde lo dice la voz (ver kit/voz.py).
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from kit.tinta import ik
from kit.video import (T, R, Sc, pivote, aplicar, ease, muelle, particulas, Pista,
                       estirar, mandibula, inclinar, hinchar, componer)
from historias.anselmo import reparto

TITULO = 'anselmo'
DUR = 9.5
CORTES = (3.3, 5.5, 7.7)
TROZOS = [('Un panadero', 0.0), ('amasa el pan', 1.1), ('y encuentra', 2.2), ('una moneda', 3.3),
          ('de oro.', 4.4), ('¡Es del rey!', 5.5), ('Y el rey', 6.6), ('la busca.', 7.7)]
# Locución: el narrador cuenta; la exclamación es de Anselmo (con su propia voz y sincronía de labios)
# (personaje, trozos, silencio después en s): una pausa dramática antes y después del grito
LINEAS = [('narrador', [0, 1, 2, 3, 4], 0.45), ('anselmo', [5], 0.4), ('narrador', [6, 7], 0)]
VOCES = {'narrador': 'es-ES-Chirp3-HD-Puck', 'anselmo': 'es-ES-Chirp3-HD-Charon'}
VELOCIDAD = 1.12
COLA = 1.3            # segundos de plano general después de la última palabra

CAPAS = {
    'body': reparto.body,
    'exterior': reparto.exterior, 'gente0': lambda: reparto.gente(0), 'gente1': lambda: reparto.gente(1),
    'bakery': reparto.bakery, 'haz': reparto.haz, 'mostrador': reparto.mostrador,
    'table': reparto.table, 'coin': reparto.coin,
    'tor_body': reparto.toribio_body, 'tor_brazo': reparto.toribio_brazo, 'tor_ante': reparto.toribio_ante,
    'tor_mano_izq': lambda: reparto.toribio_mano('izq'), 'tor_mano_der': lambda: reparto.toribio_mano('der'),
    'tor_neutral': lambda: reparto.toribio_head('neutral'), 'tor_shock': lambda: reparto.toribio_head('shock'),
    'calle': reparto.calle,
}
for _e in reparto.EXPRESIONES:
    CAPAS['head_' + _e] = (lambda e=_e: reparto.head(e))
for _l in ('izq', 'der'):
    CAPAS['brazo_' + _l] = (lambda l=_l: reparto.brazo(l))
    CAPAS['ante_' + _l] = (lambda l=_l: reparto.antebrazo(l))
    CAPAS['mano_' + _l] = (lambda l=_l: reparto.mano(l, anillo=(l == 'der')))
for _i in range(3):
    CAPAS[f'bandera{_i}'] = (lambda i=_i: reparto.bandera(i))
    CAPAS[f'multitud{_i}'] = (lambda i=_i: reparto.multitud(i))
for _g in reparto.GUARDIAS:
    CAPAS['guardia_' + _g] = (lambda g=_g: reparto.guardia(g))
    CAPAS['pierna_' + _g] = (lambda g=_g: reparto.pierna(g))

FONDO = ('exterior', 'gente0', 'gente1', 'bakery')


def _bruma(im, k=0.12, color=(150, 168, 220)):
    """Perspectiva aérea: lo lejano se tiñe del aire (frío dentro, azul pálido en la calle)."""
    a = np.asarray(im).astype(float)
    a[..., :3] = a[..., :3] * (1 - k) + np.array(color) * k
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def derivadas(L):
    """Fondos desenfocados (más cuanto más cerrado es el plano) y primer término muy desenfocado."""
    for n in FONDO:
        L[n + '_far'] = _bruma(L[n].filter(ImageFilter.GaussianBlur(7)))
        L[n + '_mid'] = _bruma(L[n].filter(ImageFilter.GaussianBlur(3.5)), 0.08)
    L['haz_b'] = L['haz'].filter(ImageFilter.GaussianBlur(26))
    L['mostrador_b'] = L['mostrador'].filter(ImageFilter.GaussianBlur(10))
    L['calle_b'] = _bruma(L['calle'].filter(ImageFilter.GaussianBlur(2.5)), 0.12, (200, 215, 240))
    for i, (blur, k) in enumerate(((3.0, 0.22), (1.8, 0.12), (0.8, 0.05))):
        L[f'multitud{i}'] = _bruma(L[f'multitud{i}'].filter(ImageFilter.GaussianBlur(blur)), k, (200, 215, 240))


OBRADOR = (-160, -190)   # desplazamiento del plató del obrador respecto al espacio de diseño


def golpe(t, t0, amp, freq=2.4, damp=6.0):
    """Impulso de estirar y aplastar: salta a amp y oscila hasta 0 (se pasa al lado contrario)."""
    if t < t0:
        return 0.0
    u = t - t0
    return amp * np.exp(-damp * u) * np.cos(2 * np.pi * freq * u)


def mezcla(a, b, w):
    return (a[0] + (b[0] - a[0]) * w, a[1] + (b[1] - a[1]) * w)


# ------------------------------------------------------------------ vida de fondo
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
        return 300 + k * 450 + u * 250 + 20 * np.sin(t * 0.8 + i), 300 + u * 1000 + 15 * np.sin(t + i * 2), 3.2, u
    particulas(f, M, o, t, 34, 8, mover, lambda u: (255, 240, 210, int(200 * np.sin(np.pi * u))))


def _harina(f, M, o, t):
    def mover(i, sp, ph, x0, t):
        u = (t * sp * 0.08 + ph) % 1
        return 650 + x0 * 600 + 30 * np.sin(t * 1.3 + i), 1800 - u * 1500, 5, u
    particulas(f, M, o, t, 40, 6, mover, lambda u: (255, 250, 235, int(170 * np.sin(np.pi * u))))


def _palomas(f, M, o, t):
    """Pájaros que cruzan el cielo de la calle."""
    d = ImageDraw.Draw(f)
    for i in range(5):
        x = (1500 - ((t * 160 + i * 310) % 1700))
        y = 240 + 60 * i + 25 * np.sin(t * 2 + i)
        X, Y = aplicar(M, x, y)
        a = 14 * o.k * (1 + 0.6 * np.sin(t * 18 + i))
        w = 22 * o.k
        d.line([(X - w, Y - a), (X, Y), (X + w, Y - a)], fill=(40, 30, 40, 255), width=max(2, int(3 * o.k)))


def _fondo(f, L, o, Cb, t, nivel):
    """Plató en capas: calle, curiosos que se balancean, obrador, haz de luz con polvo, brasas."""
    o.poner(f, L['exterior_' + nivel], Cb @ T(-6 * np.sin(t * 0.5), 0))
    o.poner(f, L['gente0_' + nivel], Cb @ T(3 * np.sin(t * 2.1), 5 * np.sin(t * 3.3)))
    o.poner(f, L['gente1_' + nivel], Cb @ T(-3 * np.sin(t * 1.7 + 1), 6 * np.sin(t * 2.7 + 2)))
    o.poner(f, L['bakery_' + nivel], Cb)
    o.poner(f, L['haz_b'], Cb)
    _polvo(f, Cb, o, t)
    _brasas(f, Cb, o, t)


# ------------------------------------------------------------------ rig de los brazos
HOMBROS = ((70, 1300), (1010, 1300))
REPOSO = ((30, 1980), (1050, 1980))


def angulo_mano(a2, objetivo, peso):
    """La mano sigue al antebrazo (peso 0) o apunta adonde pide la pose (peso 1): arriba = pi."""
    d = np.angle(np.exp(1j * (objetivo - a2)))
    return a2 + d * np.clip(peso, 0, 1.2)


def _brazo(f, L, o, C, lado, S, P, codo, mano=None, peso=0.0):
    """Hombro -> codo -> mano: el objetivo de la muñeca manda (cinemática inversa); mano = ángulo de los dedos."""
    a1, a2, E = ik(S, P, reparto.BRAZO, reparto.ANTEBRAZO, codo)
    am = a2 if mano is None else angulo_mano(a2, mano, peso)
    o.poner(f, L['brazo_' + lado], C @ T(*S) @ R(a1) @ T(-reparto.PIV_BRAZO[0], -reparto.PIV_BRAZO[1]))
    o.poner(f, L['ante_' + lado], C @ T(*E) @ R(a2) @ T(-reparto.PIV_ANTE[0], -reparto.PIV_ANTE[1]))
    o.poner(f, L['mano_' + lado], C @ T(*P) @ R(am) @ T(-reparto.PIV_MANO[0], -reparto.PIV_MANO[1]))


def _respira(t, k=0.035, periodo=2.6):
    """La barriga se hincha al respirar (deformación, no solo subir y bajar)."""
    return hinchar((540, 1560), 330, k * (0.5 + 0.5 * np.sin(2 * np.pi * t / periodo)))


# ------------------------------------------------------------------ planos
def plano_a(L, o, t, ctx):
    """Primer plano: respira, presume atusándose el bigote, parpadea y mira la masa."""
    z = 1.0 + 0.07 * ease(t / 3.3) + 0.08 * muelle(t, 2.2, damp=6)
    cx, cy = 540 + 25 * np.sin(t * 0.9), 860 - 30 * ease(t / 3.3)
    C = o.cam(cx, cy, z, 0.012 * np.sin(t * 0.7))
    f = o.lienzo()
    p = 0.45   # paralaje del fondo
    Cb = o.cam(540 + (cx - 540) * p, 860, 1 + (z - 1) * p) @ T(*OBRADOR)
    _fondo(f, L, o, Cb, t, 'far')
    bob = 6 * np.sin(2 * np.pi * t / 2.6)
    Cbody = C @ T(0, bob)
    o.poner(f, L['body'], Cbody, f=_respira(t))
    _brazo(f, L, o, Cbody, 'izq', HOMBROS[0], REPOSO[0], -1)
    expr = 'neutral'
    for t0, e in ((0.75, 'blink'), (0.88, 'neutral'), (1.1, 'smug'), (1.68, 'blink'), (1.8, 'smug'),
                  (2.2, 'down'), (2.95, 'blink'), (3.08, 'down')):
        if t >= t0:
            expr = e
    chin = -0.06 * muelle(t, 1.1, damp=5) * (1 if t < 2.2 else 0) + (0.05 * muelle(t, 2.2) if t >= 2.2 else 0)
    tilt = 0.03 * np.sin(2 * np.pi * t / 3.1) + chin
    s = golpe(t, 1.1, 0.09) + golpe(t, 2.2, -0.10)
    H = Cbody @ pivote(reparto.NECK, T(0, bob * 0.4 + 10 * muelle(t, 2.2) - 14 * muelle(t, 1.1) * (t < 2.2)) @ R(tilt))
    o.poner(f, L['head_' + expr], H, f=estirar(reparto.NECK, s, 750) if abs(s) > 0.004 else None)
    # la mano derecha sube a atusarse la punta del bigote y gira en círculos (chulería)
    w = muelle(t, 1.05, freq=1.8, damp=7) - muelle(t, 2.15, freq=1.8, damp=8)
    punta = aplicar(np.linalg.inv(Cbody) @ H, 800, 985)
    # los dedos apuntan arriba y a la izquierda, hacia la punta del bigote; la muñeca queda debajo
    ang = 2.5 + 0.25 * np.sin(t * 9)
    dedo = np.array([-np.sin(ang), np.cos(ang)])
    P = mezcla(REPOSO[1], (punta[0] - dedo[0] * 190 + 10 * np.cos(t * 9), punta[1] - dedo[1] * 190 + 8 * np.sin(t * 9)), w)
    _brazo(f, L, o, Cbody, 'der', HOMBROS[1], P, 1, mano=ang, peso=w)
    o.poner_luz(f, L['haz_b'], Cb, 0.55)      # el haz pasa también por delante de él
    Cf = o.cam(cx + (cx - 540) * 0.35, cy, z * 1.03) @ T(*OBRADOR)
    o.poner(f, L['mostrador_b'], Cf)
    return f


def plano_b(L, o, t, ctx):
    """Inserto del objeto: la moneda en la masa, destello en «de oro»."""
    u = t - 3.3
    z = 0.97 + 0.12 * ease(u / 2.2) + 0.05 * muelle(t, 4.4, damp=7)
    C = o.cam(650 + 20 * np.sin(u), 1070, z, -0.03 + 0.05 * ease(u / 2.2))
    f = o.lienzo()
    o.poner(f, L['table'], C)
    o.poner(f, L['coin'], C @ T(0, -8 * muelle(t, 3.35, damp=8)))
    _harina(f, C, o, t)
    _destello(f, o, C, 760, 960, max(0.0, 1 - abs(t - 4.5) / 0.45), t, z)
    return f


def _destello(f, o, C, x, y, g, t, z=1.0, tam=1.0):
    """Estrella de cuatro puntas que crece y gira (monedas, cuchillas)."""
    if g <= 0:
        return
    X, Y = aplicar(C, x, y)
    r = (30 + 70 * g) * o.k * z * tam
    pts = []
    for i in range(8):
        a = t * 2 + i * np.pi / 4
        rr = r if i % 2 == 0 else r * 0.16
        pts.append((X + np.cos(a) * rr, Y + np.sin(a) * rr))
    ImageDraw.Draw(f).polygon(pts, fill=(255, 250, 225, int(255 * min(1, g * 1.6))))


T_SUSTO = 5.5 + 2 / 30      # dos fotogramas de transición antes de la cara de susto


def plano_c(L, o, t, ctx):
    """Reacción: grita «¡Es del rey!» con las manos arriba, luego se las lleva a la cara; Toribio se asusta detrás."""
    u = t - 5.5
    z = 0.84 + 0.1 * muelle(t, 5.5, damp=4.5) + 0.05 * ease((t - 6.6) / 1.1)
    shake = 6 * np.sin(t * 61) * np.exp(-1.2 * u)
    cx, cy = 585 + shake + 25 * np.sin(u * 0.8), 980 - 40 * muelle(t, 5.5)
    C = o.cam(cx, cy, z, -0.02 * np.sin(u * 0.9))
    f = o.lienzo()
    p = 0.5
    Cb = o.cam(540 + (cx - 540) * p, 980, 1 + (z - 1) * p) @ T(*OBRADOR)
    _fondo(f, L, o, Cb, t, 'mid')
    _toribio(f, L, o, C, t)
    # Anselmo
    breath = 9 * np.sin(2 * np.pi * t / 0.9) * min(1, u)
    recoil = -50 * muelle(t, 5.5, damp=4)
    Cbody = C @ T(0, breath * 0.6 - recoil * 0.3)
    o.poner(f, L['body'], Cbody, f=_respira(t, k=0.06, periodo=0.9))
    boca = ctx.get('boca', lambda t: None)(t)
    if t < T_SUSTO:
        # fotogramas de transición: la cara de antes con la mandíbula cayendo (sin corte entre poses)
        k = (t - 5.5) * 30 + 1
        head, fd = L['head_down'], componer(estirar(reparto.NECK, 0.08 * k, 750), mandibula(540, 980, 0.32 * k, 240))
    else:
        expr = 'shock'
        for t0, e in ((6.6, 'fear'), (7.25, 'shock')):
            if t >= t0:
                expr = e
        jaw = 0.0
        if boca is not None and t < 6.6:           # sincronía de labios con su propia voz
            expr = 'shock' if boca > 0.45 else 'fear'
            jaw = 0.12 * boca
        s = golpe(t, T_SUSTO, 0.16) + golpe(t, 7.25, 0.07)
        head = L['head_' + expr]
        fs = [estirar(reparto.NECK, s, 750)] if abs(s) > 0.004 else []
        if jaw > 0.01:
            fs.append(mandibula(540, 1000, jaw, 220))
        fd = componer(*fs) if fs else None
    H = Cbody @ pivote(reparto.NECK, T(0, recoil + breath - (breath * 0.6 - recoil * 0.3))
                       @ R(-0.07 * muelle(t, 5.5, damp=3.5) + 0.02 * np.sin(t * 2)) @ Sc(1 + 0.03 * muelle(t, 5.5)))
    o.poner(f, head, H, f=fd)
    # brazos: saltan arriba con muelle y tiemblan; en «Y el rey» las manos van a las mejillas
    arriba = muelle(t, 5.53, freq=1.7, damp=7)
    cara = muelle(t, 6.6, freq=1.6, damp=7)
    tiembla = 6 * np.sin(t * 47), 5 * np.cos(t * 39)
    # (lado, codo, muñeca arriba, muñeca en la mejilla, dedos arriba abiertos, dedos sobre la mejilla)
    for i, (lado, codo, alto, mej, a_up, a_mej) in enumerate((('izq', -1, (150, 1180), (300, 1130), np.pi + 0.35, np.pi - 0.15),
                                                             ('der', 1, (930, 1180), (780, 1130), np.pi - 0.35, np.pi + 0.15))):
        P = mezcla(mezcla(REPOSO[i], alto, arriba), mej, cara)
        P = (P[0] + tiembla[0] * (1 - cara) * (1 if i else -1), P[1] + tiembla[1] * (1 - cara))
        objetivo = a_up + (a_mej - a_up) * min(1, cara)
        _brazo(f, L, o, Cbody, lado, HOMBROS[i], P, codo, mano=objetivo, peso=arriba)
    o.poner_luz(f, L['haz_b'], Cb, 0.4)
    Cf = o.cam(cx + (cx - 540) * 0.35, cy, z * 1.03) @ T(*OBRADOR)
    o.poner(f, L['mostrador_b'], Cf)
    return f


def _toribio(f, L, o, C, t):
    """Detrás y a la derecha: reacciona un cuarto de segundo después, da un respingo y sube los brazos."""
    t_tor = 5.78
    lean = -55 * muelle(t, t_tor, damp=3.5)
    jump = -40 * golpe(t, t_tor, 1.0, freq=1.5, damp=4)
    Mt = C @ T(1000, 330 + jump) @ Sc(0.55) @ T(-540, 0)
    o.poner(f, L['tor_body'], Mt, f=inclinar((540, 1900), lean * 0.5, 1100) if abs(lean) > 1 else None)
    st = golpe(t, t_tor, 0.14)
    fd = componer(inclinar(reparto.T_NECK, lean, 500), estirar(reparto.T_NECK, st, 500)) if abs(st) > 0.004 or abs(lean) > 1 else None
    Hm = Mt @ pivote(reparto.T_NECK, T(lean * 0.6, 0) @ R(-0.12 * muelle(t, t_tor, damp=3)))
    o.poner(f, L['tor_shock' if t >= t_tor else 'tor_neutral'], Hm, f=fd)
    up = muelle(t, t_tor + 0.04, freq=1.8, damp=6)
    for i, (lado, codo, abajo, arriba) in enumerate((('izq', -1, (360, 1500), (250, 820)), ('der', 1, (720, 1500), (830, 800)))):
        S = (reparto.T_HOMBROS[i][0] + lean * 0.25, reparto.T_HOMBROS[i][1])
        P = mezcla(abajo, arriba, up)
        P = (P[0] + 5 * np.sin(t * 43 + i), P[1])
        a1, a2, E = ik(S, P, reparto.T_BRAZO, reparto.T_ANTE, codo)
        o.poner(f, L['tor_brazo'], Mt @ T(*S) @ R(a1) @ T(-100, -50))
        o.poner(f, L['tor_ante'], Mt @ T(*E) @ R(a2) @ T(-100, -40))
        am = angulo_mano(a2, np.pi + (0.3 if i == 0 else -0.3), up)
        o.poner(f, L['tor_mano_' + lado], Mt @ T(*P) @ R(am) @ T(-150, -40))


def plano_d(L, o, t, ctx):
    """Plano general: la guardia del rey recorre la calle entre la multitud, con estandartes al viento."""
    u = t - 7.7
    z = 0.84 + 0.07 * ease(u / 1.8)
    cx, cy = 560 - 50 * ease(u / 1.8), 1000
    C = o.cam(cx, cy, z, 0.01 * np.sin(u))
    f = o.lienzo()
    Cs = o.cam(540 + (cx - 540) * 0.6, cy, 1 + (z - 1) * 0.6) @ T(*reparto.CALLE)
    o.poner(f, L['calle_b'], Cs)
    _palomas(f, Cs, o, t)
    for i in range(3):        # estandartes: ondulan (deformación en una sola pasada)
        def onda(X, Y, i=i):
            return X + 7 * np.sin(Y / 45 + t * 6 + i) * np.clip((Y - 600) / 300, 0, 1), Y
        o.poner(f, L[f'bandera{i}'], Cs, f=onda, celdas=(10, 18))
    for i, p in enumerate((0.7, 0.82, 0.92)):
        Cm = o.cam(540 + (cx - 540) * p, cy, 1 + (z - 1) * p) @ T(*reparto.CALLE)
        o.poner(f, L[f'multitud{i}'], Cm @ T(4 * np.sin(t * (2 + i)), 6 * abs(np.sin(t * (3 + i) + i))))
    # los guardias marchan hacia la izquierda: piernas que se cruzan, bote al paso
    for i, g in enumerate(reparto.GUARDIAS):
        x = 820 + i * 330 - 240 * u
        paso = t * 2 * np.pi * 1.6 + i * 1.3
        bote = -14 * abs(np.sin(paso))
        hip = np.array([x, 1400 + bote + i * 25])
        Mg = C @ T(*hip) @ Sc(0.82 - 0.04 * i) @ T(-reparto.G_CADERA[0], -reparto.G_CADERA[1])
        for pierna, fase in ((-40, 0.0), (40, np.pi)):
            a = 0.42 * np.sin(paso + fase)
            o.poner(f, L['pierna_' + g], Mg @ T(reparto.G_CADERA[0] + pierna, reparto.G_CADERA[1] - 10) @ R(a)
                    @ T(-reparto.G_PIERNA[0], -reparto.G_PIERNA[1]))
        o.poner(f, L['guardia_' + g], Mg @ pivote(reparto.G_CADERA, R(0.03 * np.sin(paso))))
        ancho = {'grande': 210, 'flaco': 120, 'bajo': 160}[g]
        _destello(f, o, Mg, 300 + ancho + 90, 110, max(0, np.sin(t * 3 + i * 2)) ** 6, t, tam=0.5)
    return f


PLANOS = [(0, CORTES[0], plano_a), (CORTES[0], CORTES[1], plano_b), (CORTES[1], CORTES[2], plano_c), (CORTES[2], DUR, plano_d)]
# Una imagen por plano para la hoja de contactos (tiempo de guion)
HOJA = (0.6, 1.5, 2.6, 4.5, 5.75, 6.3, 7.0, 8.4)


def fotograma(L, o, t, ctx=None):
    ctx = ctx or {}
    for a, b, fn in PLANOS:
        if a <= t < b:
            return fn(L, o, t, ctx)
    return PLANOS[-1][2](L, o, t, ctx)


def sonido(pista, real):
    """Un efecto por acontecimiento, con el pico en su fotograma. real() pasa de tiempo de guion a tiempo real."""
    pista.tic(real(1.1))
    pista.tic(real(2.2))
    for c in CORTES:
        pista.whoosh(real(c))
    pista.campanilla(real(4.42))
    pista.susto(real(5.5))
    pista.tic(real(5.78))
    pista.tic(real(7.25))
    for k in range(4):          # pasos de la guardia
        pista.tono(real(7.85 + k * 0.31), [70, 95], 0.12, 30, 0.35)
