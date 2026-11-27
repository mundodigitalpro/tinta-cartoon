"""Locución con Google Cloud Text-to-Speech (voces Chirp 3 HD) y tiempos de cada trozo de subtítulo.

Las voces Chirp 3 HD no devuelven marcas de tiempo, y aquí no hay Whisper. Por eso se sintetiza cada frase
entera y, además, cada prefijo («Un panadero», «Un panadero amasa el pan»…). La duración de un prefijo
marca dónde acaba ese trozo dentro de la frase. Un prefijo suelto alarga un poco su última sílaba, así
que el subtítulo puede llegar unas centésimas tarde, nunca antes que la voz.

Clave: en la nube la pone el proxy del entorno. En tu PC, define GOOGLE_API_KEY y se manda en X-Goog-Api-Key.
El resultado se guarda en una caché por historia y solo se vuelve a pedir si cambia el texto, la voz o la velocidad.
"""
import base64
import hashlib
import io
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np

API = 'https://texttospeech.googleapis.com/v1/text:synthesize'
SR = 44100
HUECO = 0.28        # silencio entre frases (s)


def _sintetizar(texto, voz, velocidad):
    cuerpo = {'input': {'text': texto},
              'voice': {'languageCode': voz[:5], 'name': voz},
              'audioConfig': {'audioEncoding': 'LINEAR16', 'sampleRateHertz': SR, 'speakingRate': velocidad}}
    cmd = ['curl', '-sS', '-m', '120', API, '-H', 'Content-Type: application/json', '--data-binary', '@-']
    if os.environ.get('GOOGLE_API_KEY'):
        cmd += ['-H', 'X-Goog-Api-Key: ' + os.environ['GOOGLE_API_KEY']]
    p = subprocess.run(cmd, input=json.dumps(cuerpo), capture_output=True, text=True)
    r = json.loads(p.stdout or '{}')
    if 'audioContent' not in r:
        raise RuntimeError(f"Google TTS: {r.get('error', {}).get('message', p.stderr.strip() or 'sin respuesta')}")
    with wave.open(io.BytesIO(base64.b64decode(r['audioContent']))) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    return x


def _recortar(x, umbral=0.02, margen=0.03):
    """Quita el silencio del principio y del final (deja unos milisegundos de margen)."""
    env = np.abs(x)
    idx = np.where(env > umbral * env.max())[0]
    if not len(idx):
        return x
    m = int(margen * SR)
    return x[max(0, idx[0] - m): idx[-1] + m]


def locucion(trozos, lineas, voces, velocidad, carpeta, forzar=False):
    """Genera (o lee de la caché) la locución.

    trozos: [(texto, ...)] como TROZOS de la escena (se usa el texto).
    lineas: [(personaje, [índices de trozos], silencio_después_opcional)] en orden; cada línea es una frase
    de un mismo personaje.
    voces: {personaje: nombre de voz}. Devuelve un dict con el audio y los tiempos reales.
    """
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    clave = hashlib.sha1(json.dumps([[t[0] for t in trozos], lineas, voces, velocidad]).encode()).hexdigest()[:12]
    meta_p, wav_p = carpeta / 'tiempos.json', carpeta / 'voz.wav'
    if not forzar and meta_p.exists() and wav_p.exists():
        meta = json.loads(meta_p.read_text())
        if meta.get('clave') == clave:
            with wave.open(str(wav_p)) as w:
                meta['audio'] = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
            return meta
    limpio = [t[0].replace('*', '') for t in trozos]
    partes, inicios, lineas_t = [], [0.0] * len(trozos), []
    t = 0.0
    for linea in lineas:
        quien, idx = linea[0], linea[1]
        hueco = linea[2] if len(linea) > 2 else HUECO
        voz = voces[quien]
        frase = ' '.join(limpio[i] for i in idx)
        audio = _recortar(_sintetizar(frase, voz, velocidad))
        dur = len(audio) / SR
        inicios[idx[0]] = t
        for j in range(1, len(idx)):
            pref = _recortar(_sintetizar(' '.join(limpio[i] for i in idx[:j]), voz, velocidad))
            inicios[idx[j]] = t + min(len(pref) / SR, dur - 0.15)
        lineas_t.append({'quien': quien, 'inicio': t, 'fin': t + dur})
        partes += [audio, np.zeros(int(hueco * SR))]
        t += dur + hueco
    audio = np.concatenate(partes)
    with wave.open(str(wav_p), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    meta = {'clave': clave, 'inicios': inicios, 'lineas': lineas_t, 'fin': t - hueco}
    meta_p.write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    meta['audio'] = audio
    return meta


def envolvente(audio, fps, inicio, fin):
    """Apertura de boca (0..1) por fotograma real a partir del volumen de un tramo de la locución."""
    n = int(np.ceil(len(audio) / SR * fps)) + 1
    out = np.zeros(n)
    paso = SR / fps
    for i in range(n):
        t = i / fps
        if inicio <= t <= fin:
            a = audio[int(i * paso): int((i + 1) * paso)]
            out[i] = np.sqrt(np.mean(a * a)) if len(a) else 0
    if out.max() > 0:
        out = np.clip(out / (0.7 * out.max()), 0, 1)
    return out
