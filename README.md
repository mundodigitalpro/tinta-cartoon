# Muestras de Tinta Cartoon

Rama solo de archivos de prueba, sin historia común con `main`: no se fusiona nunca. El código está en `main`.

| Archivo | Qué es |
|---|---|
| `videos/anselmo-v1-540.mp4` | Primera prueba de concepto (9,2 s, solo subtítulos) |
| `videos/anselmo-v2-540.mp4` | v2: siluetas, pelo, siete expresiones, profundidad y deformación (9,2 s) |
| `videos/anselmo-v3-540.mp4` | v3: línea, cabezas, ropa, brazos, luz, multitud y voz (6,7 s) |
| `comparaciones/v1-referencia.png` | Referencia frente a la v1 |
| `comparaciones/v1-v2.png` | Referencia, v1 y v2 |
| `comparaciones/v2-v3.png` | Referencia, v2 y tres planos de la v3 |
| `voz/anselmo/` | Locución de la v3 (Google TTS: Puck narra, Charon es Anselmo) y los tiempos de cada trozo |

## Reutilizar la voz sin volver a pedirla

Copia `voz/anselmo/voz.wav` y `voz/anselmo/tiempos.json` a `cache/anselmo/voz/` en una copia de `main`. `python render.py anselmo` la usará sin llamar a Google, mientras no cambien el texto, las voces ni la velocidad.
