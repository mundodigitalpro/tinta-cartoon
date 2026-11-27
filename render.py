"""Renderiza una historia del estilo tinta.

    python render.py anselmo               # MP4 de prueba a 540x960 (con voz si está en caché)
    python render.py anselmo --ancho 1080  # tamaño final 1080x1920
    python render.py anselmo --hoja        # solo la hoja de contactos (una imagen por plano)
    python render.py anselmo --voz         # (re)genera la locución con Google TTS (necesita clave)
    python render.py anselmo --sin-voz     # solo subtítulos, ~1,1 s por trozo

Las capas dibujadas se guardan en cache/<historia>/ (bórralo o usa --rehacer si cambias el dibujo) y la
locución en cache/<historia>/voz/. Las salidas van a salidas/.
"""
import argparse
import importlib
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from kit.video import Salida, Pista, codificar  # noqa: E402
from kit import voz as kvoz  # noqa: E402


def cargar_capas(escena, rehacer=False):
    cache = RAIZ / 'cache' / escena.TITULO
    cache.mkdir(parents=True, exist_ok=True)
    L = {}
    for nombre, dibujar in escena.CAPAS.items():
        p = cache / f'{nombre}.png'
        if rehacer or not p.exists():
            t0 = time.time()
            dibujar().save(p)
            print(f'  capa {nombre}: {time.time() - t0:.1f} s')
        L[nombre] = Image.open(p).convert('RGBA')
    escena.derivadas(L)
    return L


class Tiempo:
    """Paso entre «tiempo de guion» (el de la escena) y tiempo real (el de la voz)."""

    def __init__(self, escena, loc=None):
        guion = [t for _, t in escena.TROZOS] + [escena.DUR]
        if loc is None:
            real = guion
        else:
            real = list(loc['inicios']) + [loc['fin'] + escena.COLA]
        self.guion, self.real = np.array(guion, float), np.array(real, float)
        self.dur = self.real[-1]

    def a_guion(self, t):
        return float(np.interp(t, self.real, self.guion))

    def a_real(self, s):
        return float(np.interp(s, self.guion, self.real))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('historia', help='carpeta dentro de historias/ (p. ej. anselmo)')
    ap.add_argument('--ancho', type=int, default=540)
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--hoja', action='store_true', help='solo la hoja de contactos')
    ap.add_argument('--rehacer', action='store_true', help='vuelve a dibujar las capas aunque estén en caché')
    ap.add_argument('--voz', action='store_true', help='genera la locución con Google TTS')
    ap.add_argument('--sin-voz', action='store_true', help='sin locución: solo subtítulos')
    a = ap.parse_args()

    escena = importlib.import_module(f'historias.{a.historia}.escena')
    o = Salida(a.ancho, a.fps)
    salidas = RAIZ / 'salidas'
    salidas.mkdir(exist_ok=True)

    loc = None
    carpeta_voz = RAIZ / 'cache' / escena.TITULO / 'voz'
    if not a.sin_voz and hasattr(escena, 'LINEAS') and (a.voz or (carpeta_voz / 'tiempos.json').exists()):
        print('Locución…')
        loc = kvoz.locucion(escena.TROZOS, escena.LINEAS, escena.VOCES, escena.VELOCIDAD, carpeta_voz, forzar=a.voz)
        print('  trozos en', ', '.join(f'{x:.2f}' for x in loc['inicios']), f'· fin {loc["fin"]:.2f} s')
    tiempo = Tiempo(escena, loc)
    cortes = [tiempo.a_real(c) for c in escena.CORTES]
    trozos = [(txt, tiempo.a_real(t)) for txt, t in escena.TROZOS] if loc is None else \
        [(txt, s) for (txt, _), s in zip(escena.TROZOS, loc['inicios'])]

    ctx = {}
    if loc is not None:
        for ln in loc['lineas']:
            if ln['quien'] != 'narrador':
                env = kvoz.envolvente(loc['audio'], o.fps, ln['inicio'], ln['fin'])

                def boca(s, env=env, ln=ln):
                    t = tiempo.a_real(s)
                    if not (ln['inicio'] <= t <= ln['fin']):
                        return None
                    return float(env[min(len(env) - 1, int(round(t * o.fps)))])
                ctx['boca'] = boca

    print('Dibujando capas…')
    L = cargar_capas(escena, a.rehacer)

    def final(i, t):
        s = tiempo.a_guion(t)
        im = o.acabado(escena.fotograma(L, o, s, ctx).convert('RGB'), i)
        im = o.barrido(im, t, cortes)
        return o.subtitulo(im, t, trozos, tiempo.dur)   # el texto va después del acabado: nítido

    if a.hoja:
        ims = [final(int(tiempo.a_real(s) * o.fps), tiempo.a_real(s)) for s in escena.HOJA]
        hoja = Image.new('RGB', (o.w * len(ims), o.h))
        for k, im in enumerate(ims):
            hoja.paste(im, (k * o.w, 0))
        destino = salidas / f'{escena.TITULO}_hoja.png'
        hoja.save(destino)
        print(f'Hoja: {destino}')
        return

    pista = Pista(tiempo.dur)
    escena.sonido(pista, tiempo.a_real)
    if loc is not None:     # efectos por debajo de la voz
        pista.out *= 0.45 / max(1e-6, np.abs(pista.out).max())
        v = np.interp(np.arange(len(pista.out)) / pista.sr, np.arange(len(loc['audio'])) / kvoz.SR, loc['audio'], right=0)
        pista.out += 0.9 * v / max(1e-6, np.abs(v).max())
    audio = salidas / f'{escena.TITULO}_audio.wav'
    pista.guardar(audio)
    n = int(tiempo.dur * o.fps)
    destino = salidas / f'{escena.TITULO}_{o.w}.mp4'
    t0 = time.time()
    codificar(o, n, lambda i: final(i, i / o.fps), destino, audio)
    print(f'Vídeo: {destino} ({n} fotogramas en {time.time() - t0:.0f} s)')


if __name__ == '__main__':
    main()
