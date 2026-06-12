"""
app.py
------
Flask server for the Guitar Ear Trainer SPA.

The server is intentionally thin: all audio capture and pitch detection happen
in the browser (Web Audio API) to avoid network latency. Flask serves the
single-page app and exposes one JSON endpoint that generates random challenges
using the Python music-theory engine.

Run:
    pip install -r requirements.txt
    python app.py
Then open http://localhost:5000  (localhost counts as a secure context, so the
microphone works without HTTPS).
"""

from flask import Flask, render_template, jsonify, request

import music_theory

app = Flask(__name__)


@app.route('/')
def index():
    """Serve the single-page application."""
    return render_template('index.html')


def _int_arg(name, default, lo, hi):
    try:
        v = int(request.args.get(name, default))
    except (TypeError, ValueError):
        v = default
    return max(lo, min(hi, v))


@app.route('/api/random-challenge')
def random_challenge():
    """Return a freshly generated challenge as JSON.

    Query params:
        mode        single | scale:<id> | interval:<id> | arpeggio:<id> |
                    progression:<id> | <category>:all | random
        instrument  guitar | bass | bass5
        tuning      standard | dropd | eb | dadgad (per instrument)
        strings     comma-separated allowed string indices (0 = string 1)
        direction   asc | desc | both          (scales & arpeggios)
        fret_min / fret_max   practise window on the neck (0..NUM_FRETS)
        arpeggiate  1 -> progressions play the full triad of each degree
        root_pc     forced root pitch class 0..11 (smart review)
        force_string forced announced string index (smart review)
    """
    mode = request.args.get('mode', 'single')
    if mode not in music_theory.list_modes():
        mode = 'single'
    instrument = request.args.get('instrument', 'guitar')
    if instrument not in music_theory.list_instruments():
        instrument = 'guitar'
    tuning = request.args.get('tuning', 'standard')
    if tuning not in music_theory.list_tunings(instrument):
        tuning = 'standard'
    direction = request.args.get('direction', 'asc')
    if direction not in ('asc', 'desc', 'both'):
        direction = 'asc'
    fret_min = _int_arg('fret_min', 0, 0, music_theory.NUM_FRETS)
    fret_max = _int_arg('fret_max', music_theory.NUM_FRETS, 0, music_theory.NUM_FRETS)
    arpeggiate = request.args.get('arpeggiate', '0') in ('1', 'true', 'yes')
    root_pc = request.args.get('root_pc')
    root_pc = int(root_pc) % 12 if root_pc and root_pc.lstrip('-').isdigit() else None
    fs = request.args.get('force_string')
    force_string = int(fs) if fs and fs.isdigit() else None
    # Optional ?strings=0,2,3 -> only these string indices may be announced.
    raw = request.args.get('strings', '')
    strings = [int(x) for x in raw.split(',') if x.strip().lstrip('-').isdigit()] if raw else None
    return jsonify(music_theory.generate(mode, instrument, strings, tuning, direction,
                                         fret_min, fret_max, arpeggiate, root_pc, force_string))


@app.route('/api/modes')
def modes():
    """Expose the catalogue of modes (handy for debugging / extensions)."""
    return jsonify({
        'modes': music_theory.list_modes(),
        'scales': {k: v['name_es'] for k, v in music_theory.SCALES.items()},
        'intervals': {k: v['name_es'] for k, v in music_theory.INTERVALS.items()},
        'arpeggios': {k: v['name_es'] for k, v in music_theory.ARPEGGIOS.items()},
        'progressions': {k: v['name'] for k, v in music_theory.PROGRESSIONS.items()},
        'instruments': {k: {'name': v['name'],
                            'tunings': {t: tv['name'] for t, tv in v['tunings'].items()}}
                        for k, v in music_theory.INSTRUMENTS.items()},
    })


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
