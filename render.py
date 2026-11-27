"""Renderiza una historia del estilo tinta.

    python render.py anselmo               # MP4 de prueba a 540x960
    python render.py anselmo --ancho 1080  # tamaño final 1080x1920
    python render.py anselmo --hoja        # solo la hoja de contactos (una imagen por plano)

Las capas dibujadas se guardan en cache/<historia>/ (bórralo si cambias el dibujo).
Las salidas van a salidas/.
"""
import argparse
import importlib
import sys
import time
from pathlib import Path

from PIL import Image

RAIZ = Path(__file__).resolve().parent
sys.path.insert(0, str(RAIZ))

from kit.video import Salida, codificar  # noqa: E402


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


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('historia', help='carpeta dentro de historias/ (p. ej. anselmo)')
    ap.add_argument('--ancho', type=int, default=540)
    ap.add_argument('--fps', type=int, default=30)
    ap.add_argument('--hoja', action='store_true', help='solo la hoja de contactos')
    ap.add_argument('--rehacer', action='store_true', help='vuelve a dibujar las capas aunque estén en caché')
    a = ap.parse_args()

    escena = importlib.import_module(f'historias.{a.historia}.escena')
    o = Salida(a.ancho, a.fps)
    salidas = RAIZ / 'salidas'
    salidas.mkdir(exist_ok=True)
    print('Dibujando capas…')
    L = cargar_capas(escena, a.rehacer)

    def final(i, t):
        im = o.acabado(escena.fotograma(L, o, t).convert('RGB'), i)
        im = o.barrido(im, t, escena.CORTES)
        return o.subtitulo(im, t, escena.TROZOS, escena.DUR)   # el texto va después del acabado: nítido

    if a.hoja:
        ims = [final(int(t * o.fps), t) for t in escena.HOJA]
        hoja = Image.new('RGB', (o.w * len(ims), o.h))
        for k, im in enumerate(ims):
            hoja.paste(im, (k * o.w, 0))
        destino = salidas / f'{escena.TITULO}_hoja.png'
        hoja.save(destino)
        print(f'Hoja: {destino}')
        return

    audio = salidas / f'{escena.TITULO}_sfx.wav'
    escena.sonido(audio)
    n = int(escena.DUR * o.fps)
    destino = salidas / f'{escena.TITULO}_{o.w}.mp4'
    t0 = time.time()
    codificar(o, n, lambda i: final(i, i / o.fps), destino, audio)
    print(f'Vídeo: {destino} ({n} fotogramas en {time.time() - t0:.0f} s)')


if __name__ == '__main__':
    main()
