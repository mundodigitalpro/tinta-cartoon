# Instrucciones para trabajar en Tinta Cartoon

- Documentación, comentarios y mensajes en español.
- El estilo es fijo (ver `docs/prompt-original.md`): tinta de plumilla sepia, rellenos planos, 4–5 colores bloqueados por historia, luz en dos tonos con diagonales duras, ticks y puntos en lugar de rayado largo, y el acabado de `kit/video.py`. Solo cambian la historia, el reparto, los platós y la paleta.
- Todo se dibuja en código con `kit/tinta.py`: nada de generadores de imagen o vídeo con IA, stock ni fotos. Se pueden caricaturizar personajes históricos, pero nunca personas reales vivas. No copies personajes de referencias ni de otros canales.
- Cada historia vive en `historias/<nombre>/` con su propio reparto y sus platós. No reutilices los de otra historia. Lo que sirva para más de una historia va a `kit/`, sin efectos al importarlo.
- Determinismo: semilla fija por parte del cuerpo y nada de aleatoriedad sin semilla ni dependencia del reloj.
- Verificación: `python -m unittest discover -s tests -v`, `python -m py_compile` de lo modificado y `python render.py <historia> --hoja` antes de cualquier render largo. Empieza a 540 de ancho.
- Voz: Google Cloud Text-to-Speech con `kit/voz.py` (en la nube, la clave la pone el proxy; en un PC, `GOOGLE_API_KEY`). No introduzcas otros servicios de pago ni clonación de voces. Los subtítulos nunca se adelantan a la voz.
- No versiones `cache/`, `salidas/`, MP4 ni WAV.
