"""
music_theory.py
----------------
Pure-Python music theory engine for the Guitar Ear Trainer.

It generates a "challenge": a random root note placed on a random string,
plus a sequence of notes to play (single note, Greek mode, or interval),
with each note mapped to a concrete fretboard position so the frontend can
draw markers on the SVG neck.

Tuning: standard EADGBE.
Strings are numbered the conventional way -> index 0 = 1st string (high e),
index 5 = 6th string (low E).
"""

import random

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
NOTE_NAMES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']

# Spanish solfège names (shown alongside the English letter names)
SPANISH = {
    'C': 'Do', 'C#': 'Do#', 'D': 'Re', 'D#': 'Re#', 'E': 'Mi', 'F': 'Fa',
    'F#': 'Fa#', 'G': 'Sol', 'G#': 'Sol#', 'A': 'La', 'A#': 'La#', 'B': 'Si',
}

# Instruments and their standard tunings. Strings are listed high -> low,
# so index 0 == string 1 (thinnest). MIDI: high e(gtr)=E4=64, low E(gtr)=E2=40,
# bass is an octave below the guitar's lower four strings (low E = E1 = 28).
INSTRUMENTS = {
    'guitar': {'name': 'Guitarra', 'tuning': 'EADGBE',
               'open_midi': [64, 59, 55, 50, 45, 40], 'labels': ['e', 'B', 'G', 'D', 'A', 'E']},
    'bass':   {'name': 'Bajo',     'tuning': 'EADG',
               'open_midi': [43, 38, 33, 28],          'labels': ['G', 'D', 'A', 'E']},
}

# Guitar kept as the module-level default (backwards compatibility).
OPEN_MIDI = INSTRUMENTS['guitar']['open_midi']
STRING_NOTE = INSTRUMENTS['guitar']['labels']

NUM_FRETS = 15  # neck length drawn / available for fingering (>= 12 as required)

# Greek modes (intervals in semitones from the root)
SCALES = {
    'ionian':     {'name_es': 'Escala Mayor (Jónico)',        'steps': [0, 2, 4, 5, 7, 9, 11]},
    'dorian':     {'name_es': 'Modo Dórico',                  'steps': [0, 2, 3, 5, 7, 9, 10]},
    'phrygian':   {'name_es': 'Modo Frigio',                  'steps': [0, 1, 3, 5, 7, 8, 10]},
    'lydian':     {'name_es': 'Modo Lidio',                   'steps': [0, 2, 4, 6, 7, 9, 11]},
    'mixolydian': {'name_es': 'Modo Mixolidio',              'steps': [0, 2, 4, 5, 7, 9, 10]},
    'aeolian':    {'name_es': 'Escala Menor natural (Eolio)', 'steps': [0, 2, 3, 5, 7, 8, 10]},
    'locrian':    {'name_es': 'Modo Locrio',                  'steps': [0, 1, 3, 5, 6, 8, 10]},
}

# Intervals from the tonic — the full chromatic set within an octave.
INTERVALS = {
    'm2': {'name_es': '2ª menor',                    'semitones': 1},
    'M2': {'name_es': '2ª Mayor',                    'semitones': 2},
    'm3': {'name_es': '3ª menor',                    'semitones': 3},
    'M3': {'name_es': '3ª Mayor',                    'semitones': 4},
    'P4': {'name_es': '4ª justa',                    'semitones': 5},
    'TT': {'name_es': 'Tritono (4ª aum. / 5ª dis.)', 'semitones': 6},
    'P5': {'name_es': '5ª justa',                    'semitones': 7},
    'A5': {'name_es': '5ª aumentada (6ª menor)',     'semitones': 8},
    'M6': {'name_es': '6ª Mayor',                    'semitones': 9},
    'm7': {'name_es': '7ª menor',                    'semitones': 10},
    'M7': {'name_es': '7ª Mayor',                    'semitones': 11},
    'P8': {'name_es': '8ª justa (octava)',           'semitones': 12},
}

ORDINAL = {1: '1ª', 2: '2ª', 3: '3ª', 4: '4ª', 5: '5ª', 6: '6ª'}

# Scale-degree labels shown inside the fretboard markers / chips
SCALE_DEGREES = ['T', '2', '3', '4', '5', '6', '7', 'T']


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def midi_to_name(m):
    return NOTE_NAMES[m % 12]


def midi_to_full(m):
    """e.g. 55 -> 'G3'"""
    return NOTE_NAMES[m % 12] + str(m // 12 - 1)


def _find_position(target_midi, prev, open_midi):
    """Find the fretboard position (string, fret) for a MIDI note that lies
    within 0..NUM_FRETS and is closest to the previous position, so the
    generated fingering looks like a natural, playable path."""
    best, best_dist = None, 1e9
    for s in range(len(open_midi)):
        fret = target_midi - open_midi[s]
        if fret < 0 or fret > NUM_FRETS:
            continue
        if prev is None:
            dist = 0
        else:
            # moving across strings costs more than sliding along one string
            dist = abs(fret - prev['fret']) + 2.5 * abs(s - prev['string'])
        if dist < best_dist:
            best_dist, best = dist, {'string': s, 'fret': fret}
    return best


def _build_positions(seq_midi, root_pos, open_midi):
    positions = [root_pos]
    prev = root_pos
    for m in seq_midi[1:]:
        p = _find_position(m, prev, open_midi)
        if p is None:  # note off the drawn neck -> clamp onto previous string
            fret = max(0, min(NUM_FRETS, m - open_midi[prev['string']]))
            p = {'string': prev['string'], 'fret': fret}
        positions.append(p)
        prev = p
    return positions


def _note(midi, pos, degree):
    name = midi_to_name(midi)
    return {
        'midi': midi,
        'pc': midi % 12,            # pitch class 0..11 -> used for audio matching
        'name': name,
        'name_es': SPANISH[name],
        'full': midi_to_full(midi),
        'string': pos['string'],    # 0-based, 0 = high e
        'fret': pos['fret'],
        'degree': degree,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def list_modes():
    """Return the catalogue of valid mode identifiers (for validation/UI)."""
    modes = ['single', 'random', 'scale:all', 'interval:all']
    modes += ['scale:' + k for k in SCALES]
    modes += ['interval:' + k for k in INTERVALS]
    return modes


def list_instruments():
    """Return the catalogue of valid instrument identifiers."""
    return list(INSTRUMENTS.keys())


def generate(mode='single', instrument='guitar', strings=None):
    """Build a random challenge for the requested mode and instrument.

    mode is one of:
        'single'
        'scale:ionian' | 'scale:dorian' | ... | 'scale:locrian'
        'interval:3rd' | 'interval:5th' | 'interval:7th'
        'random'  -> picks any of the above at random
    instrument is 'guitar' (6 strings) or 'bass' (4 strings).
    strings is an optional list of allowed string indices (0 = string 1). The
    challenge's announced/root string is chosen only from these (so the user can
    temporarily exclude strings). Falls back to all strings if empty/invalid.
    """
    inst = INSTRUMENTS.get(instrument, INSTRUMENTS['guitar'])
    open_midi = inst['open_midi']
    n_strings = len(open_midi)
    max_midi = max(open_midi) + NUM_FRETS  # highest playable note on this neck

    allowed = [s for s in (strings if strings else range(n_strings)) if 0 <= s < n_strings]
    if not allowed:
        allowed = list(range(n_strings))

    if mode == 'random':
        pool = ['single']
        pool += ['scale:' + k for k in SCALES]
        pool += ['interval:' + k for k in INTERVALS]
        mode = random.choice(pool)
    elif mode == 'scale:all':          # mix of every Greek mode
        mode = 'scale:' + random.choice(list(SCALES))
    elif mode == 'interval:all':       # mix of every interval
        mode = 'interval:' + random.choice(list(INTERVALS))

    # Determine the semitone offsets of the whole sequence so we can keep the
    # root low enough that EVERY note in it stays on the playable neck.
    if mode == 'single':
        offsets = [0]
    elif mode.startswith('scale:'):
        offsets = SCALES[mode.split(':', 1)[1]]['steps'] + [12]
    elif mode.startswith('interval:'):
        offsets = [0, INTERVALS[mode.split(':', 1)[1]]['semitones']]
    else:
        offsets = [0]
    max_off = max(offsets)

    # Pick the announced/root string only among the allowed (non-excluded) ones,
    # low enough that the whole sequence still fits within 0..NUM_FRETS.
    string = random.choice(allowed)
    max_root_fret = min(NUM_FRETS, max_midi - max_off - open_midi[string])
    if max_root_fret < 0:                 # fall back to the allowed string with most room
        string = min(allowed, key=lambda s: open_midi[s])
        max_root_fret = min(NUM_FRETS, max_midi - max_off - open_midi[string])
    root_fret = random.randint(0, max_root_fret)
    root_midi = open_midi[string] + root_fret
    root_pos = {'string': string, 'fret': root_fret}
    root_name = midi_to_name(root_midi)
    root_es = SPANISH[root_name]
    str_no = string + 1

    if mode == 'single':
        seq_midi = [root_midi]
        notes = [_note(root_midi, root_pos, 'T')]
        instruction = (f"Toca la nota {root_es} ({root_name}) en la "
                       f"{ORDINAL[str_no]} cuerda.")
        title = f"Single note · {root_es} ({root_name})"

    elif mode.startswith('scale:'):
        key = mode.split(':', 1)[1]
        sc = SCALES[key]
        seq_midi = [root_midi + s for s in sc['steps']] + [root_midi + 12]
        positions = _build_positions(seq_midi, root_pos, open_midi)
        notes = [_note(m, p, SCALE_DEGREES[i] if i < len(SCALE_DEGREES) else str(i + 1))
                 for i, (m, p) in enumerate(zip(seq_midi, positions))]
        instruction = (f"Toca la {sc['name_es']} de {root_es} ({root_name}) "
                       f"empezando en la {ORDINAL[str_no]} cuerda (ascendente, una octava).")
        title = f"{sc['name_es']} · {root_es} ({root_name})"

    elif mode.startswith('interval:'):
        key = mode.split(':', 1)[1]
        iv = INTERVALS[key]
        target_midi = root_midi + iv['semitones']
        seq_midi = [root_midi, target_midi]
        positions = _build_positions(seq_midi, root_pos, open_midi)
        notes = [_note(root_midi, positions[0], 'T'),
                 _note(target_midi, positions[1], key)]
        t_name = midi_to_name(target_midi)
        instruction = (f"Desde la tónica {root_es} ({root_name}) en la {ORDINAL[str_no]} cuerda, "
                       f"toca su {iv['name_es']}: {SPANISH[t_name]} ({t_name}).")
        title = f"Intervalo {iv['name_es']} · {root_es} ({root_name})"

    else:  # safety fallback
        seq_midi = [root_midi]
        notes = [_note(root_midi, root_pos, 'T')]
        instruction = f"Toca la nota {root_name}."
        title = f"Single note · {root_name}"

    return {
        'mode': mode,
        'instrument': instrument,
        'title': title,
        'instruction': instruction,
        'tuning': inst['tuning'],
        'num_strings': n_strings,
        'num_frets': NUM_FRETS,
        'root': {
            'name': root_name, 'name_es': root_es,
            'string': string, 'fret': root_fret, 'midi': root_midi,
        },
        'notes': notes,
    }


if __name__ == '__main__':
    # Quick manual smoke test
    import json
    for m in ['single', 'scale:ionian', 'interval:5th', 'random']:
        print('=' * 60)
        print('MODE:', m)
        print(json.dumps(generate(m), ensure_ascii=False, indent=2))
