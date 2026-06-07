# 🎸 Guitar Ear Trainer

Aplicación web para entrenar el oído y el conocimiento del diapasón de la guitarra.
La captura de micrófono y la **detección de notas (pitch detection)** se hacen
100 % en el navegador con la **Web Audio API** (autocorrelación), así que no hay
latencia de red. El backend en Python (Flask) sirve la SPA y genera los retos.

## Estructura del proyecto

```
guitar-ear-trainer/
├── app.py              # Servidor Flask (sirve la SPA + API de retos)
├── music_theory.py     # Motor de teoría musical (notas, modos griegos, intervalos, posiciones)
├── requirements.txt    # Dependencias (Flask)
├── README.md
└── templates/
    └── index.html      # Frontend completo: UI + SVG del mástil + audio + juego (JS integrado)
```

## Requisitos

- Python 3.9+
- Un navegador moderno (Chrome, Edge, Firefox o Safari) con micrófono.

## Cómo ejecutar

```bash
cd guitar-ear-trainer
python -m venv venv && source venv/bin/activate     # opcional pero recomendado
pip install -r requirements.txt
python app.py
```

Abre **http://localhost:5000** en el navegador.

> El micrófono (`getUserMedia`) solo funciona en *contextos seguros*. `localhost`
> ya cuenta como seguro, así que no necesitas HTTPS en desarrollo. Si lo despliegas
> en un dominio, deberás servirlo por **HTTPS**.

## Cómo se juega

1. Elige un **Modo de juego** en el desplegable.
2. Pulsa **🎲 Random Note**. El navegador pedirá permiso para el micrófono (acéptalo).
3. La app elige una nota, una cuerda y un patrón al azar, e **ilumina la tónica** en el mástil.
4. Lee la instrucción (p. ej. *"Toca la Escala Mayor de G empezando en la 4ª cuerda"*).
5. Toca las notas en orden. Cada nota correcta se **pinta de verde**.
6. Al completar la secuencia aparece **¡OK!** y, tras 1,5 s, salta automáticamente al siguiente reto.

El medidor inferior ("Detección en vivo") muestra en tiempo real la nota, los
cents de afinación y la frecuencia detectada — útil como afinador y para depurar.

### Instrumento (guitarra / bajo)

Arriba a la izquierda eliges **Guitarra (6 cuerdas, EADGBE)** o **Bajo (4 cuerdas,
EADG)**. Al cambiar, el mástil se redibuja con el número de cuerdas correcto y el
detector ajusta su rango y su ventana de análisis: el bajo llega hasta ~41 Hz (el
Mi grave, E1), por debajo del rango de la guitarra, así que usa una ventana FFT
mayor (4096) para captar bien esas frecuencias.

### Excluir cuerdas temporalmente

Bajo el mástil hay una fila **"Cuerdas activas"** con un botón por cuerda. Las que
desactives quedan **fuera de la rotación**: la app no las anunciará como cuerda de
salida (la tónica del reto). Se ven atenuadas y a rayas en el mástil. El botón
**"Todas"** las reactiva.

Además, el botón **"🎤 Excluir tocando"** activa un modo en el que, al **tocar una
cuerda al aire**, esa cuerda se activa/desactiva (te lo confirma por voz). Mientras
ese modo está activo, el reto se pausa; vuelve a pulsar el botón —o pulsa Random
Note— para seguir jugando. La cuerda se identifica por su nota al aire (en el bajo
es inmune a errores de octava porque sus cuerdas al aire tienen notas distintas; en
la guitarra, las dos Mi se distinguen por la octava exacta). Siempre se mantiene al
menos una cuerda activa.

### Modos disponibles

- **Single note** — una sola nota.
- **Modos griegos** (escala completa, una octava ascendente): Jónico/Mayor, Dórico, Frigio, Lidio, Mixolidio, Eolio/Menor natural, Locrio. Más **🎲 Todas las escalas** (mezcla de los 7 modos).
- **Intervalos desde la tónica** (catálogo completo): 2ª menor, 2ª Mayor, 3ª menor, 3ª Mayor, 4ª justa, Tritono (4ª aum./5ª dis.), 5ª justa, 5ª aumentada (6ª menor), 6ª Mayor, 7ª menor, 7ª Mayor y 8ª/octava. Más **🎲 Todos los intervalos** (mezcla).
- **🎲 Random completo** — mezcla aleatoria de todo lo anterior.

## Detalles técnicos

- **Detección de tono:** algoritmo de **autocorrelación ACF2+** (gate de RMS,
  recorte de silencios e interpolación parabólica para precisión sub-muestral).
  Rango limitado a **70–1100 Hz**, que cubre desde el Mi grave (≈82 Hz) hasta las
  notas agudas de la guitarra.
- **Emparejamiento por clase de altura (pitch class):** la app compara la nota
  detectada con la esperada por su *nombre* (Do, Re, Mi…), así que puedes tocar la
  nota en cualquier octava/posición. Se exige estabilidad de varios *frames* para
  evitar falsos positivos por transitorios.
- **Mástil dinámico:** dibujado con **SVG** (no es una imagen). 15 trastes,
  cejilla, inlays y marcadores que cambian de estado (tónica → ámbar, actual →
  pulso, completada → verde).
- **Backend:** Flask sirve `index.html` y expone `GET /api/random-challenge?mode=…`
  que devuelve el reto en JSON (nota raíz, cuerda, secuencia y posiciones en el
  mástil). Si la API no estuviera disponible, el frontend tiene un **generador
  local de respaldo** equivalente, de modo que la página funciona igualmente.

## Personalización rápida

- **Instrumentos / afinación:** edita el diccionario `INSTRUMENTS` (en
  `music_theory.py` y el `INSTRUMENTS` del `<script>` de `index.html`). Ahí defines
  las cuerdas (`open_midi`/`openMidi`), los nombres y, en el frontend, el rango de
  detección (`freqMin`/`freqMax`) y la ventana FFT. Puedes añadir bajo de 5 cuerdas,
  drop-D, etc. Por defecto: guitarra EADGBE y bajo EADG.
- **Calidad de los intervalos:** en `music_theory.py`, el diccionario `INTERVALS`
  usa 3ª mayor (4), 5ª justa (7) y 7ª mayor (11). Cambia `semitones` para usar,
  por ejemplo, 7ª menor (10).
- **Nº de trastes:** `NUM_FRETS` (≥ 12). Recuerda ajustarlo también en el frontend.
- **Sensibilidad del micrófono:** sube/baja el umbral `rms < 0.012` en `autoCorrelate`.

## Consejos para mejor detección

- Toca notas limpias y dejándolas sonar un instante.
- Mantén una guitarra bien afinada (usa el medidor en vivo como referencia).
- En entornos ruidosos, acércate al micrófono.
