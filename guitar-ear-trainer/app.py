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


@app.route('/api/random-challenge')
def random_challenge():
    """Return a freshly generated challenge as JSON.

    Query param:
        mode = single | scale:<mode> | interval:<n> | random   (default: single)
    """
    mode = request.args.get('mode', 'single')
    if mode not in music_theory.list_modes():
        mode = 'single'
    instrument = request.args.get('instrument', 'guitar')
    if instrument not in music_theory.list_instruments():
        instrument = 'guitar'
    # Optional ?strings=0,2,3 -> only these string indices may be announced.
    raw = request.args.get('strings', '')
    strings = [int(x) for x in raw.split(',') if x.strip().lstrip('-').isdigit()] if raw else None
    return jsonify(music_theory.generate(mode, instrument, strings))


@app.route('/api/modes')
def modes():
    """Expose the catalogue of modes (handy for debugging / extensions)."""
    return jsonify({
        'modes': music_theory.list_modes(),
        'scales': {k: v['name_es'] for k, v in music_theory.SCALES.items()},
        'intervals': {k: v['name_es'] for k, v in music_theory.INTERVALS.items()},
    })


if __name__ == '__main__':
    app.run(host='127.0.0.1', port=5000, debug=True)
