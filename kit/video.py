"""Piezas comunes para montar cualquier historia del estilo tinta.

Cámara afín, muelles, acabado de cartoon antiguo, barridos entre planos,
subtítulos amarillos, efectos de sonido sintetizados y codificación con ffmpeg.
Nada se crea al importar el módulo: todo vive en objetos que se piden.
"""
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from kit.tinta import INK

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / 'assets' / 'fonts' / 'Montserrat-ExtraBold.ttf'
DISENO_W = 1080           # ancho del espacio de diseño (1080x1920)


# ---------------------------------------------------------------- matrices
def T(x, y): return np.array([[1, 0, x], [0, 1, y], [0, 0, 1.]])
def Sc(s): return np.array([[s, 0, 0], [0, s, 0], [0, 0, 1.]])


def R(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]])


def pivote(p, M):
    """Aplica M alrededor del punto p (articulación del rig)."""
    return T(*p) @ M @ T(-p[0], -p[1])


def aplicar(M, x, y):
    v = M @ np.array([x, y, 1.])
    return v[0], v[1]


# -------------------------------------------------------------- animación
def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def muelle(t, t0, amp=1.0, freq=2.6, damp=5.0):
    """Cambio de pose que salta en un fotograma, se pasa y se asienta (0 antes de t0, tiende a amp)."""
    if t < t0:
        return 0.0
    u = t - t0
    return amp * (1 - np.exp(-damp * u) * np.cos(2 * np.pi * freq * u))


# ------------------------------------------------------------ deformación
# Un rig recortable solo gira, mueve y escala. Para estirar, aplastar, doblar o abrir la
# mandíbula se deforma la capa con una malla: cada celda de la rejilla toma los píxeles de un
# cuadrilátero de origen. Las funciones de abajo devuelven f(X, Y) -> (Xorigen, Yorigen).

def deformar(capa, f, celdas=(14, 24), caja=None):
    """Deforma una capa de diseño con una malla. caja=(x0, y0, x1, y1) limita la rejilla a una zona."""
    w, h = capa.size
    x0, y0, x1, y1 = caja or (0, 0, w, h)
    xs = np.linspace(x0, x1, celdas[0] + 1).round().astype(int)
    ys = np.linspace(y0, y1, celdas[1] + 1).round().astype(int)
    X, Y = np.meshgrid(xs.astype(float), ys.astype(float))
    SX, SY = f(X, Y)
    malla = []
    for j in range(len(ys) - 1):
        for i in range(len(xs) - 1):
            malla.append(((int(xs[i]), int(ys[j]), int(xs[i + 1]), int(ys[j + 1])),
                          (SX[j, i], SY[j, i], SX[j + 1, i], SY[j + 1, i],
                           SX[j + 1, i + 1], SY[j + 1, i + 1], SX[j, i + 1], SY[j, i + 1])))
    out = capa.transform(capa.size, Image.MESH, malla, resample=Image.BICUBIC)
    if caja:      # fuera de la caja, la capa queda como estaba
        base = capa.copy()
        base.paste((0, 0, 0, 0), (x0, y0, x1, y1))
        base.alpha_composite(out.crop((x0, y0, x1, y1)), (x0, y0))
        out = base
    return out


def estirar(pivote_xy, s, alcance=700):
    """Estira (s > 0) o aplasta (s < 0) hacia arriba desde el pivote, más cuanto más lejos: «chicle».
    El ancho compensa para conservar el volumen."""
    px, py = pivote_xy

    def f(X, Y):
        d = np.clip((py - Y) / alcance, 0, 1.6)
        v = 1 + s * d
        return px + (X - px) * np.sqrt(v), py - (py - Y) / v
    return f


def mandibula(cx, y0, k, ancho=220):
    """Baja la mitad inferior de la cara (y > y0), más en el centro: la mandíbula cae de verdad."""
    def f(X, Y):
        w = np.exp(-((X - cx) / ancho) ** 2)
        Ys = np.where(Y > y0, y0 + (Y - y0) / (1 + k * w), Y)
        return X, Ys
    return f


def inclinar(pivote_xy, a, alcance=900):
    """Dobla la figura hacia un lado (a en px en la punta), en curva y no en bloque."""
    px, py = pivote_xy

    def f(X, Y):
        d = np.clip((py - Y) / alcance, 0, 1.6)
        return X - a * d * d, Y
    return f


def hinchar(c, r, k):
    """Abomba una zona redonda (respiración de la barriga, mejillas)."""
    cx, cy = c

    def f(X, Y):
        dx, dy = X - cx, Y - cy
        q = np.exp(-(dx * dx + dy * dy) / (r * r))
        s = 1 / (1 + k * q)
        return cx + dx * s, cy + dy * s
    return f


def componer(*fs):
    """Encadena deformaciones (la primera de la lista se aplica la última sobre el origen)."""
    def f(X, Y):
        for g in fs:
            X, Y = g(X, Y)
        return X, Y
    return f


# ----------------------------------------------------------------- salida
class Salida:
    """Tamaño de salida (9:16) y todo lo que depende de él."""

    def __init__(self, ancho=540, fps=30):
        self.w = int(ancho)
        self.h = self.w * 16 // 9
        self.k = self.w / DISENO_W
        self.fps = fps
        self._mottle = None
        self._vig = None
        self._fuente = None

    def cam(self, cx, cy, z, rot=0.0):
        """Cámara: el punto de diseño (cx, cy) queda en el centro, con zoom z y giro rot."""
        return T(self.w / 2, self.h / 2) @ Sc(z * self.k) @ R(rot) @ T(-cx, -cy)

    def lienzo(self):
        return Image.new('RGBA', (self.w, self.h), (0, 0, 0, 255))

    def poner(self, frame, capa, M, f=None, celdas=(18, 32)):
        """Dibuja una capa de diseño en el fotograma.

        Sin f: una sola transformación afín. Con f (una deformación de diseño, ver deformar()): la cámara y la
        deformación se aplican juntas en una malla sobre la salida, con un solo remuestreo (la línea no se ablanda).
        """
        inv = np.linalg.inv(M)
        if f is None:
            im = capa.transform((self.w, self.h), Image.AFFINE, data=tuple(inv[:2].ravel()), resample=Image.BICUBIC)
        else:
            us = np.linspace(0, self.w, celdas[0] + 1).round().astype(int)
            vs = np.linspace(0, self.h, celdas[1] + 1).round().astype(int)
            U, V = np.meshgrid(us.astype(float), vs.astype(float))
            X = inv[0, 0] * U + inv[0, 1] * V + inv[0, 2]
            Y = inv[1, 0] * U + inv[1, 1] * V + inv[1, 2]
            SX, SY = f(X, Y)
            malla = []
            for j in range(len(vs) - 1):
                for i in range(len(us) - 1):
                    malla.append(((int(us[i]), int(vs[j]), int(us[i + 1]), int(vs[j + 1])),
                                  (SX[j, i], SY[j, i], SX[j + 1, i], SY[j + 1, i],
                                   SX[j + 1, i + 1], SY[j + 1, i + 1], SX[j, i + 1], SY[j, i + 1])))
            im = capa.transform((self.w, self.h), Image.MESH, malla, resample=Image.BICUBIC)
        frame.alpha_composite(im)

    def poner_luz(self, frame, capa, M, fuerza=1.0):
        """Capa de luz en modo «trama» (screen): aclara sin tapar, como un haz que pasa por delante."""
        inv = np.linalg.inv(M)
        im = capa.transform((self.w, self.h), Image.AFFINE, data=tuple(inv[:2].ravel()), resample=Image.BILINEAR)
        a = np.asarray(im, float)
        al = a[..., 3:4] / 255 * fuerza
        base = np.asarray(frame, float)
        rgb = base[..., :3]
        luz = a[..., :3]
        scr = 255 - (255 - rgb) * (255 - luz) / 255
        base[..., :3] = rgb * (1 - al) + scr * al
        frame.paste(Image.fromarray(base.astype(np.uint8), 'RGBA'))

    # ---------------------------------------------------------- acabado
    def acabado(self, img, i):
        """Pasada de cartoon antiguo sobre el fotograma ya compuesto (RGB)."""
        s = self.k
        if self._mottle is None:
            rng = np.random.default_rng(11)
            self._mottle = [np.asarray(Image.fromarray((rng.random((24, 14)) * 255).astype(np.uint8))
                                       .resize((self.w, self.h), Image.BICUBIC), float) / 255 for _ in range(4)]
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            self._vig = 1 - 0.24 * (((xx / self.w - .5) * 1.6) ** 2 + ((yy / self.h - .5) * 1.25) ** 2)
        # tinta suavizada ~0,6 px y máscara de enfoque (radio 5, 60 %): borde pálido en cada trazo
        img = img.filter(ImageFilter.GaussianBlur(0.6 * s))
        img = img.filter(ImageFilter.UnsharpMask(radius=5 * s, percent=60, threshold=0))
        # croma más borroso que el brillo y desplazado 2 px del registro
        y, cb, cr = img.convert('YCbCr').split()
        d = max(1, round(2 * s))
        cb = ImageChops.offset(cb.filter(ImageFilter.GaussianBlur(3 * s)), d, 0)
        cr = ImageChops.offset(cr.filter(ImageFilter.GaussianBlur(3 * s)), -d, 0)
        a = np.asarray(Image.merge('YCbCr', (y, cb, cr)).convert('RGB'), float)
        # moteado lento de los rellenos
        ph = (i / self.fps) * 0.6
        k = int(ph) % 4
        w = ph - int(ph)
        m = self._mottle[k] * (1 - w) + self._mottle[(k + 1) % 4] * w
        a *= (0.975 + 0.05 * m)[..., None]
        # bloom suave
        br = np.clip((a.mean(2) - 175) / 80, 0, 1)[..., None] * a
        bl = np.asarray(Image.fromarray(br.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14 * s)), float)
        a += 0.22 * bl
        # tono cálido, negros algo levantados a marrón oscuro, viñeta
        a = a * np.array([1.03, 0.995, 0.93])
        a = a * (1 - 16 / 255) + np.array([16, 8, 5])
        a *= self._vig[..., None]
        # grano fino solo en el brillo (semilla por fotograma: determinista)
        a += np.random.default_rng(1000 + i).normal(0, 4.5, (self.h, self.w))[..., None]
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))

    def barrido(self, img, t, cortes, fotogramas=5):
        """Barrido con desenfoque de unos 5 fotogramas alrededor de cada corte (sin cortes secos)."""
        half = fotogramas / 2
        for c in cortes:
            d = (t - c) * self.fps
            if -half <= d < half:
                amt = 1 - abs(d) / half
                sh = int(amt * self.w * 0.09)
                a = np.asarray(img, float)
                acc = np.zeros_like(a)
                n = 9
                for j in range(n):
                    acc += np.roll(a, int((j / (n - 1) - .5) * 2 * sh), axis=1)
                img = Image.fromarray((acc / n).astype(np.uint8))
                # el plano que sale escapa a la izquierda; el que entra llega por la derecha
                img = ImageChops.offset(img, int(-amt * self.w * 0.12 * (1 if d < 0 else -1)), 0)
        return img

    def subtitulo(self, img, t, trozos, fin):
        """Trozos de 1 a 3 palabras en amarillo (#ffe21a) con borde oscuro; llegan tenues 3 fotogramas."""
        if self._fuente is None:
            self._fuente = ImageFont.truetype(str(FUENTE), round(self.w * 0.092))
        cur = None
        for txt, t0 in trozos:
            if t >= t0:
                cur = (txt, t0)
        if cur is None or t > fin - 0.1:
            return img
        txt, t0 = cur
        a = 110 if (t - t0) * self.fps < 2.999 else 255
        capa = Image.new('RGBA', img.size, (0, 0, 0, 0))
        ImageDraw.Draw(capa).text((self.w / 2, self.h * 0.79), txt, font=self._fuente, anchor='mm',
                                  fill=(255, 226, 26, a), stroke_width=max(3, round(self.w / 100)),
                                  stroke_fill=INK + (a,))
        img = img.convert('RGBA')
        img.alpha_composite(capa)
        return img.convert('RGB')


# ------------------------------------------------------------------ partículas
def particulas(frame, M, salida, t, n, semilla, mover, color):
    """Vida de fondo. mover(i, u, t, x0) -> (x, y, r, fase); color(fase) -> RGBA."""
    d = ImageDraw.Draw(frame)
    rng = np.random.default_rng(semilla)
    for i in range(n):
        sp, ph, x0, sz = rng.uniform(.6, 1.2), rng.uniform(0, 1), rng.uniform(-1, 1), rng.uniform(.6, 1.4)
        x, y, r, fase = mover(i, sp, ph, x0, t)
        X, Y = aplicar(M, x, y)
        rr = r * sz * salida.k * 1.2
        d.ellipse([X - rr, Y - rr, X + rr, Y + rr], fill=color(fase))


# --------------------------------------------------------------------- sonido
class Pista:
    """Efectos sintetizados (sin paquete de sonidos): whoosh, campanilla, golpe."""

    def __init__(self, dur, sr=44100):
        self.sr = sr
        self.out = np.zeros(int(dur * sr))
        self.rng = np.random.default_rng(3)

    def add(self, sig, t0):
        i = int(t0 * self.sr)
        j = min(len(self.out), i + len(sig))
        if i < j:
            self.out[i:j] += sig[:j - i]

    def whoosh(self, t_pico, dur=0.35):
        m = int(dur * self.sr)
        noise = self.rng.normal(0, 1, m)
        y = np.zeros(m)
        acc = 0.0
        for k in range(m):      # paso bajo que se abre y se cierra (barrido)
            acc += (0.02 + 0.25 * np.sin(np.pi * k / m)) * (noise[k] - acc)
            y[k] = acc
        self.add(0.9 * y * np.sin(np.pi * np.arange(m) / m) ** 2, t_pico - dur / 2)

    def tono(self, t0, freqs, dur, decay, vol):
        tt = np.arange(int(dur * self.sr)) / self.sr
        self.add(vol * sum(np.sin(2 * np.pi * f * tt) for f in freqs) * np.exp(-decay * tt) / len(freqs), t0)

    def campanilla(self, t0):
        self.tono(t0, [1568, 2093, 3136], 1.2, 4, 0.35)

    def susto(self, t0):
        self.tono(t0, [220, 233, 330, 466], 1.4, 2.2, 0.5)
        self.tono(t0, [55, 82], 0.5, 9, 0.6)

    def tic(self, t0):
        self.tono(t0, [880, 1320], 0.4, 10, 0.25)

    def guardar(self, path):
        out = np.clip(self.out / max(1e-6, np.abs(self.out).max()) * 0.8, -1, 1)
        with wave.open(str(path), 'wb') as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(self.sr)
            w.writeframes((out * 32767).astype(np.int16).tobytes())


# ------------------------------------------------------------------ codificar
def codificar(salida, n_fotogramas, fotograma, destino, audio=None, crf=17):
    """Envía los fotogramas RGB a ffmpeg (libx264, CRF 17) y añade el audio al final."""
    cmd = ['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{salida.w}x{salida.h}',
           '-r', str(salida.fps), '-i', '-']
    if audio:
        cmd += ['-i', str(audio)]
    cmd += ['-c:v', 'libx264', '-crf', str(crf), '-preset', 'medium', '-pix_fmt', 'yuv420p']
    if audio:
        cmd += ['-c:a', 'aac', '-b:a', '160k', '-shortest']
    cmd += ['-movflags', '+faststart', str(destino)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n_fotogramas):
        p.stdin.write(fotograma(i).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError('ffmpeg ha fallado')
