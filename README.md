# Tinta Cartoon

Kit para hacer cortos verticales (9:16) con aspecto de **cel de cartoon antiguo entintado a mano**, dibujados enteramente en código: sin generadores de imagen o vídeo con IA, sin stock y sin fotos.

Nació como prueba de concepto del prompt que publicó trey (@treyscalez) para Opus 5.5 (ver [`docs/prompt-original.md`](docs/prompt-original.md)). Es un proyecto independiente, sin relación con otros motores de vídeo del canal.

## Uso

Hace falta Python 3.10+, `ffmpeg` en el PATH y:

```bash
pip install -r requirements.txt
```

```bash
python render.py anselmo --hoja
```

```bash
python render.py anselmo
```

```bash
python render.py anselmo --ancho 1080
```

- `--hoja` genera `salidas/anselmo_hoja.png`, con una imagen por plano para revisar antes del render largo.
- Sin opciones sale un MP4 de prueba a 540×960; con `--ancho 1080`, el tamaño final a 1080×1920.
- Las capas dibujadas se guardan en `cache/<historia>/`. Cambia el dibujo y usa `--rehacer` (o borra la carpeta).
- Tests: `python -m unittest discover -s tests -v`

Funciona igual en Windows, macOS y Linux (todo es CPU; no hace falta GPU).

## Estructura

| Ruta | Qué hay |
|---|---|
| `kit/tinta.py` | El kit de dibujo: trazo de plumilla (Catmull-Rom, presión, puntas afiladas, temblor), manchas grumosas, contornos en varios trazos, siluetas unidas (varias formas con un solo contorno), lados rectos, mechones de pelo con púas, ticks, puntos, filas de guiones, grietas, destellos, manos de una pieza con antebrazo y manga, figurantes para multitudes y la paleta. |
| `kit/video.py` | Lo común a cualquier historia: cámara afín, articulaciones con pivote, muelles, deformación por malla (estirar y aplastar, caída de mandíbula, doblar, hinchar), acabado de cartoon antiguo, barridos entre planos, subtítulos, partículas de fondo, efectos de sonido sintetizados y codificación con ffmpeg. |
| `historias/<nombre>/reparto.py` | El reparto y los platós de esa historia (originales, uno nuevo por historia). |
| `historias/<nombre>/escena.py` | Planos, tiempos, subtítulos y sonido de esa historia. |
| `render.py` | Renderiza cualquier historia. |
| `docs/` | El prompt original y notas. |

### Nueva historia

1. Copia `historias/anselmo/` a `historias/<nombre>/`.
2. Dibuja un reparto y unos platós nuevos en `reparto.py`. No reutilices los de otra historia.
3. Define `TITULO`, `DUR`, `CORTES`, `TROZOS`, `CAPAS`, `derivadas`, `PLANOS`, `HOJA`, `fotograma` y `sonido` en `escena.py`.
4. Ejecuta `python render.py <nombre> --hoja`, revisa la hoja y luego renderiza el vídeo.

## Cómo funciona

1. Cada parte del personaje (cuerpo, manos, **una cabeza por expresión**) se dibuja una sola vez a 2× y se reduce con Lanczos. Es un rig recortable: capas transparentes con su pivote.
2. Cada parte se dibuja con su propia semilla. Por eso se redibuja idéntica y solo se mueve lo que se anima.
3. En cada fotograma se calculan las poses (muelles con rebote) y la cámara. Lo que tiene que cambiar de forma (estirarse, aplastarse, abrir la mandíbula, doblarse, respirar) se deforma con una malla antes de pintarlo. Después cada capa se pinta con una sola transformación afín. El plató va en capas de profundidad (calle, figurantes, sala, haz de luz, primer término desenfocado), con paralaje.
4. El acabado se aplica al fotograma entero: tinta suavizada ~1 px, máscara de enfoque (radio 5, 60 %), croma desenfocado y desplazado 2 px, moteado lento, bloom, tono cálido, negros marrones, viñeta y grano solo en el brillo.
5. Los subtítulos se queman después del acabado para que el texto quede nítido. Son amarillos (#ffe21a) con borde oscuro y entran tenues durante 3 fotogramas.

## Diferencias con el prompt original

- **Rasterizado**: se dibuja con polígonos de Pillow supermuestreados, no con SVG y `rsvg-convert`. El resultado es equivalente y no depende de librsvg (más fácil en Windows).
- **Codificación**: en una sola pasada a ffmpeg (libx264, CRF 17), no un MP4 por plano unido después con concat.
- **Sonido**: si no hay paquete de efectos, se sintetizan (whoosh, campanilla, golpe).
- **Voz**: la historia de ejemplo no tiene voz (modo «solo subtítulos», ~1,1 s por trozo).

## Valoración honesta

El vídeo que acompañaba al prompt **casi seguro no se hizo así**. Tiene luz volumétrica, profundidad de campo, multitudes de cien personas, rótulos con letras sin sentido y deformaciones continuas, todo típico de generadores de imagen y vídeo con IA. Este método reproduce la *gramática* del estilo (tinta, paleta, luz con diagonales duras, ritmo, subtítulos, acabado), no ese vídeo.

Parecido de la escena de ejemplo con la referencia, comparando fotogramas a tamaño real y sin redondear:

| Aspecto | v1 | v2 (actual) |
|---|---|---|
| Subtítulos | ~85 % | ~85 % |
| Paleta y acabado | ~55 % | ~60 % |
| Dibujo del personaje | ~30 % | ~40 % |
| Animación | ~20 % | ~30 % |
| Decorados | ~10–15 % | ~25 % |
| **En conjunto** | **~25–30 %** | **~35–40 %** |

En el plano de reacción, con un personaje en primer plano, la v2 llega a ~40–45 %. En los planos abiertos se queda por debajo.

Lo que se arregló en la v2:
- El gorro y las manos son una sola silueta (no se ven los círculos ni las piezas).
- El bigote y las cejas son mechones irregulares.
- La cabeza es más grumosa.
- Hay siete expresiones (`neutral`, `blink`, `down`, `smug`, `anger`, `shock`, `fear`).
- Un segundo personaje reacciona.
- El plató tiene profundidad: figurantes en el escaparate, haz de luz con polvo y primer término desenfocado.
- Las figuras se estiran, se aplastan y abren la mandíbula.

Lo que todavía la delata:
- La línea es más blanda que la de la referencia, por el acabado y por remuestrear dos veces lo que se deforma, y algo más uniforme.
- Las cabezas siguen siendo muy redondas y simétricas.
- Los cuerpos son formas sencillas sin pliegues de ropa (el de Toribio es casi un tubo).
- No hay luz volumétrica de verdad ni multitudes grandes.
- Los brazos y las piernas casi no actúan.
- No hay sincronía de labios (no hay voz).

## Tiempos de referencia

En un contenedor en la nube (CPU), las capas tardan unos 3 minutos la primera vez y luego salen de la caché. Los 276 fotogramas a 540×960 tardan ~4 minutos (las deformaciones por malla doblan el tiempo de la v1). A 1080×1920 hay que contar unas 4 veces más por fotograma.
