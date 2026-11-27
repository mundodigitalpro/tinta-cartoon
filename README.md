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
- `--voz` genera la locución con Google Cloud Text-to-Speech y la guarda en `cache/<historia>/voz/`. Las siguientes veces se usa la de la caché sin pedirla otra vez. En tu PC hace falta la clave en la variable `GOOGLE_API_KEY`; en la nube la pone el proxy del entorno. Con `--sin-voz` sale solo con subtítulos, a ~1,1 s por trozo.
- Las capas dibujadas se guardan en `cache/<historia>/`. Cambia el dibujo y usa `--rehacer` (o borra la carpeta).
- Tests: `python -m unittest discover -s tests -v`

Funciona igual en Windows, macOS y Linux (todo es CPU; no hace falta GPU).

## Estructura

| Ruta | Qué hay |
|---|---|
| `kit/tinta.py` | El kit de dibujo: trazo de plumilla (Catmull-Rom, presión, puntas afiladas, temblor), manchas grumosas, contornos en varios trazos, siluetas unidas (varias formas con un solo contorno), lados rectos, mechones de pelo con púas, ticks, puntos, filas de guiones, grietas, destellos, manos de una pieza con antebrazo y manga, masas con bultos (cabezas que no son círculos), pliegues de tela (de tensión, de caída y en zigzag), cinemática inversa de dos huesos para los brazos, figurantes para multitudes (de busto o de cuerpo entero) y la paleta. |
| `kit/voz.py` | Locución con Google TTS (Chirp 3 HD) y tiempos de cada trozo de subtítulo, más la envolvente de volumen para mover la boca. |
| `kit/video.py` | Lo común a cualquier historia: cámara afín, articulaciones con pivote, muelles, deformación por malla (estirar y aplastar, caída de mandíbula, doblar, hinchar) aplicada junto con la cámara en un solo remuestreo, luz en modo trama para haces que pasan por delante, acabado de cartoon antiguo, barridos entre planos, subtítulos, partículas de fondo, efectos de sonido sintetizados y codificación con ffmpeg. |
| `historias/<nombre>/reparto.py` | El reparto y los platós de esa historia (originales, uno nuevo por historia). |
| `historias/<nombre>/escena.py` | Planos, tiempos, subtítulos y sonido de esa historia. |
| `render.py` | Renderiza cualquier historia. |
| `docs/` | El prompt original y notas. |

### Nueva historia

1. Copia `historias/anselmo/` a `historias/<nombre>/`.
2. Dibuja un reparto y unos platós nuevos en `reparto.py`. No reutilices los de otra historia.
3. Define en `escena.py`: `TITULO`, `DUR`, `CORTES`, `TROZOS`, `CAPAS`, `derivadas`, `PLANOS`, `HOJA`, `fotograma(L, o, t, ctx)` y `sonido(pista, real)`. Para la voz, añade también `LINEAS`, `VOCES`, `VELOCIDAD` y `COLA`. Todos los tiempos de la escena son de guion.
4. Ejecuta `python render.py <nombre> --hoja`, revisa la hoja y luego renderiza el vídeo.

## Cómo funciona

1. Cada parte del personaje (cuerpo, manos, **una cabeza por expresión**) se dibuja una sola vez a 2× y se reduce con Lanczos. Es un rig recortable: capas transparentes con su pivote.
2. Cada parte se dibuja con su propia semilla. Por eso se redibuja idéntica y solo se mueve lo que se anima.
3. En cada fotograma se calculan las poses (muelles con rebote) y la cámara. Los brazos son cadenas hombro-codo-mano: la pose dice dónde va la muñeca y hacia dónde apuntan los dedos, y la cinemática inversa coloca el codo. Lo que tiene que cambiar de forma (estirarse, aplastarse, abrir la mandíbula, doblarse, respirar, ondear) se deforma con una malla que incluye la cámara, así que cada capa se remuestrea una sola vez. El plató va en capas de profundidad (calle, figurantes, sala, haz de luz, primer término desenfocado), con paralaje.
4. El acabado se aplica al fotograma entero: tinta suavizada ~1 px, máscara de enfoque (radio 5, 60 %), croma desenfocado y desplazado 2 px, moteado lento, bloom, tono cálido, negros marrones, viñeta y grano solo en el brillo.
5. La escena se escribe en «tiempo de guion», un trozo de subtítulo cada 1,1 s. Con locución, ese tiempo se estira o se encoge a trozos para que cada uno caiga donde lo dice la voz. Las voces Chirp 3 HD no dan marcas de tiempo, así que `kit/voz.py` sintetiza también cada prefijo de la frase y mide su duración. Así el subtítulo nunca se adelanta a la voz. Cuando habla un personaje, su boca se abre según el volumen de su voz.
6. Los subtítulos se queman después del acabado para que el texto quede nítido. Son amarillos (#ffe21a) con borde oscuro y entran tenues durante 3 fotogramas.

## Diferencias con el prompt original

- **Rasterizado**: se dibuja con polígonos de Pillow supermuestreados, no con SVG y `rsvg-convert`. El resultado es equivalente y no depende de librsvg (más fácil en Windows).
- **Codificación**: en una sola pasada a ffmpeg (libx264, CRF 17), no un MP4 por plano unido después con concat.
- **Sonido**: si no hay paquete de efectos, se sintetizan (whoosh, campanilla, golpe).
- **Voz**: Google Cloud Text-to-Speech, sin Whisper. Los tiempos salen de sintetizar los prefijos de cada frase (ver arriba). Si se vuelve a generar, los tiempos cambian unas centésimas, porque la síntesis no es idéntica cada vez.

## Valoración honesta

El vídeo que acompañaba al prompt **casi seguro no se hizo así**. Tiene luz volumétrica, profundidad de campo, multitudes de cien personas, rótulos con letras sin sentido y deformaciones continuas, todo típico de generadores de imagen y vídeo con IA. Este método reproduce la *gramática* del estilo (tinta, paleta, luz con diagonales duras, ritmo, subtítulos, acabado), no ese vídeo.

Parecido de la escena de ejemplo con la referencia, comparando fotogramas a tamaño real y sin redondear:

| Aspecto | v1 | v2 | v3 (actual) |
|---|---|---|---|
| Subtítulos | ~85 % | ~85 % | ~85 % |
| Paleta y acabado | ~55 % | ~60 % | ~62 % |
| Dibujo del personaje | ~30 % | ~40 % | ~45 % |
| Animación | ~20 % | ~30 % | ~40 % |
| Decorados | ~10–15 % | ~25 % | ~30 % |
| **En conjunto** | **~25–30 %** | **~35–40 %** | **~38–42 %** |

Por planos, la v3 llega a ~45–50 % en el de reacción, a ~40 % en el primer plano, y se queda en ~25–30 % en el plano general de la calle.

Lo que se arregló en la v3:
- **Línea**: la deformación y la cámara van en un solo remuestreo, el acabado suaviza menos, los negros se levantan menos y los contornos son algo más finos.
- **Cabezas**: la de Anselmo es una masa con papadas desiguales, mofletes, mentón y chichón, no un círculo.
- **Ropa**: pliegues de tensión en axilas y pecho, de compresión en la barriga y de caída en el delantal. Hay tapeta con botones y mangas con dobladillo. Toribio tiene hombros, cintura, cuello de camisa, elástico en el jersey y pantalón. Los guardias llevan casaca con faldón.
- **Brazos y piernas que actúan**: brazos articulados con cinemática inversa. Anselmo se atusa el bigote presumiendo, levanta las manos con el susto y se las lleva a las mejillas. Toribio sube los brazos. Los guardias andan con las piernas cruzándose.
- **Luz y multitud**: el haz del escaparate se apaga con la distancia, tiene rayos y pasa por delante del personaje. Hay un plano general nuevo con una multitud de pie en tres filas, estandartes que ondean, palomas y la guardia del rey.
- **Voz**: narrador (Puck) y Anselmo con voz propia (Charon), con sincronía de labios en su grito.

Lo que todavía la delata:
- La línea sigue siendo algo más gruesa y blanda que la de la referencia.
- Los platós son frontales, sin perspectiva. La referencia tiene calles en perspectiva y profundidad de campo de cámara.
- La multitud y los guardias son sencillos: cuerpos de pocas formas y figurantes que se parecen entre sí.
- La boca se abre según el volumen, no según los sonidos (no hay visemas).
- El vídeo es corto (6,7 s con la voz) y los planos duran poco.

## Tiempos de referencia

En un contenedor en la nube (CPU), las capas tardan unos 4–5 minutos la primera vez y luego salen de la caché. Los 201 fotogramas a 540×960 (6,7 s con voz) tardan ~2,5 minutos. A 1080×1920 hay que contar unas 4 veces más por fotograma. La locución son 8 peticiones a Google TTS y solo se piden una vez.
