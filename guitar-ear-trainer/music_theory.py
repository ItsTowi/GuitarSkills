"""
music_theory.py
----------------
Pure-Python music theory engine for the Guitar Ear Trainer.

It generates a "challenge": a random root note placed on a random string,
plus a sequence of notes to play (single note, scale, interval, arpeggio or
chord progression), with each note mapped to a concrete fretboard position
so the frontend can draw markers on the SVG neck.

Supports several instruments/tunings, ascending/descending/both directions,
a fret window (e.g. practise only frets 0-5) and an optional forced root
pitch-class + string (used by the spaced-repetition "smart review" mode).

Strings are numbered the conventional way -> index 0 = 1st string (highest),
last index = lowest string.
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

# Instruments and their tunings. Strings are listed high -> low, so index 0
# == string 1 (thinnest). MIDI: guitar high e = E4 = 64, low E = E2 = 40;
# bass is an octave below the guitar's lower four strings (low E = E1 = 28);
# 5-string bass adds a low B (B0 = 23).
INSTRUMENTS = {
    'guitar': {
        'name': 'Guitarra',
        'tunings': {
            'standard': {'name': 'Estándar (EADGBE)', 'open_midi': [64, 59, 55, 50, 45, 40],
                         'labels': ['e', 'B', 'G', 'D', 'A', 'E']},
            'dropd':    {'name': 'Drop D (DADGBE)',   'open_midi': [64, 59, 55, 50, 45, 38],
                         'labels': ['e', 'B', 'G', 'D', 'A', 'D']},
            'eb':       {'name': 'E♭ estándar',       'open_midi': [63, 58, 54, 49, 44, 39],
                         'labels': ['e♭', 'B♭', 'G♭', 'D♭', 'A♭', 'E♭']},
            'dadgad':   {'name': 'DADGAD',            'open_midi': [62, 57, 55, 50, 45, 38],
                         'labels': ['d', 'A', 'G', 'D', 'A', 'D']},
        },
    },
    'bass': {
        'name': 'Bajo (4 cuerdas)',
        'tunings': {
            'standard': {'name': 'Estándar (EADG)', 'open_midi': [43, 38, 33, 28],
                         'labels': ['G', 'D', 'A', 'E']},
            'dropd':    {'name': 'Drop D (DADG)',   'open_midi': [43, 38, 33, 26],
                         'labels': ['G', 'D', 'A', 'D']},
            'eb':       {'name': 'E♭ estándar',     'open_midi': [42, 37, 32, 27],
                         'labels': ['G♭', 'D♭', 'A♭', 'E♭']},
        },
    },
    'bass5': {
        'name': 'Bajo (5 cuerdas)',
        'tunings': {
            'standard': {'name': 'Estándar (BEADG)', 'open_midi': [43, 38, 33, 28, 23],
                         'labels': ['G', 'D', 'A', 'E', 'B']},
        },
    },
}

# Backwards-compatible module-level defaults (guitar standard).
OPEN_MIDI = INSTRUMENTS['guitar']['tunings']['standard']['open_midi']
STRING_NOTE = INSTRUMENTS['guitar']['tunings']['standard']['labels']

NUM_FRETS = 15  # neck length drawn / available for fingering (>= 12 as required)

# Scales: the 7 Greek modes + pentatonics, blues and the two minor variants.
# 'degrees' are the labels shown in the chips/markers (T = tonic).
SCALES = {
    'ionian':         {'name_es': 'Escala Mayor (Jónico)',        'steps': [0, 2, 4, 5, 7, 9, 11],
                       'degrees': ['T', '2', '3', '4', '5', '6', '7', 'T']},
    'dorian':         {'name_es': 'Modo Dórico',                  'steps': [0, 2, 3, 5, 7, 9, 10],
                       'degrees': ['T', '2', '♭3', '4', '5', '6', '♭7', 'T']},
    'phrygian':       {'name_es': 'Modo Frigio',                  'steps': [0, 1, 3, 5, 7, 8, 10],
                       'degrees': ['T', '♭2', '♭3', '4', '5', '♭6', '♭7', 'T']},
    'lydian':         {'name_es': 'Modo Lidio',                   'steps': [0, 2, 4, 6, 7, 9, 11],
                       'degrees': ['T', '2', '3', '♯4', '5', '6', '7', 'T']},
    'mixolydian':     {'name_es': 'Modo Mixolidio',               'steps': [0, 2, 4, 5, 7, 9, 10],
                       'degrees': ['T', '2', '3', '4', '5', '6', '♭7', 'T']},
    'aeolian':        {'name_es': 'Escala Menor natural (Eolio)', 'steps': [0, 2, 3, 5, 7, 8, 10],
                       'degrees': ['T', '2', '♭3', '4', '5', '♭6', '♭7', 'T']},
    'locrian':        {'name_es': 'Modo Locrio',                  'steps': [0, 1, 3, 5, 6, 8, 10],
                       'degrees': ['T', '♭2', '♭3', '4', '♭5', '♭6', '♭7', 'T']},
    'pent_major':     {'name_es': 'Pentatónica Mayor',            'steps': [0, 2, 4, 7, 9],
                       'degrees': ['T', '2', '3', '5', '6', 'T']},
    'pent_minor':     {'name_es': 'Pentatónica menor',            'steps': [0, 3, 5, 7, 10],
                       'degrees': ['T', '♭3', '4', '5', '♭7', 'T']},
    'blues':          {'name_es': 'Escala de Blues',              'steps': [0, 3, 5, 6, 7, 10],
                       'degrees': ['T', '♭3', '4', '♭5', '5', '♭7', 'T']},
    'harmonic_minor': {'name_es': 'Menor armónica',               'steps': [0, 2, 3, 5, 7, 8, 11],
                       'degrees': ['T', '2', '♭3', '4', '5', '♭6', '7', 'T']},
    'melodic_minor':  {'name_es': 'Menor melódica',               'steps': [0, 2, 3, 5, 7, 9, 11],
                       'degrees': ['T', '2', '♭3', '4', '5', '6', '7', 'T']},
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

# Arpeggios: triads + 7th chords, played note by note (octave appended).
ARPEGGIOS = {
    'maj':  {'name_es': 'Triada Mayor',                  'steps': [0, 4, 7],
             'degrees': ['T', '3', '5', 'T']},
    'min':  {'name_es': 'Triada menor',                  'steps': [0, 3, 7],
             'degrees': ['T', '♭3', '5', 'T']},
    'dim':  {'name_es': 'Triada disminuida',             'steps': [0, 3, 6],
             'degrees': ['T', '♭3', '♭5', 'T']},
    'aug':  {'name_es': 'Triada aumentada',              'steps': [0, 4, 8],
             'degrees': ['T', '3', '♯5', 'T']},
    'maj7': {'name_es': 'Acorde Maj7',                   'steps': [0, 4, 7, 11],
             'degrees': ['T', '3', '5', '7', 'T']},
    'm7':   {'name_es': 'Acorde m7',                     'steps': [0, 3, 7, 10],
             'degrees': ['T', '♭3', '5', '♭7', 'T']},
    'dom7': {'name_es': 'Acorde 7 (dominante)',          'steps': [0, 4, 7, 10],
             'degrees': ['T', '3', '5', '♭7', 'T']},
    'm7b5': {'name_es': 'Acorde m7♭5 (semidisminuido)',  'steps': [0, 3, 6, 10],
             'degrees': ['T', '♭3', '♭5', '♭7', 'T']},
    'dim7': {'name_es': 'Acorde disminuido 7º',          'steps': [0, 3, 6, 9],
             'degrees': ['T', '♭3', '♭5', '♭♭7', 'T']},
}

# Chord progressions (diatonic, major key). Each chord: (semitones from the
# key root, triad quality, roman numeral). The first chord anchors the
# announced string/fret; ii–V–I therefore *starts* on the ii root.
PROGRESSIONS = {
    'p145':  {'name': 'I–IV–V',    'chords': [(0, 'maj', 'I'), (5, 'maj', 'IV'), (7, 'maj', 'V')]},
    'p251':  {'name': 'ii–V–I',    'chords': [(2, 'min', 'ii'), (7, 'maj', 'V'), (12, 'maj', 'I')]},
    'p1564': {'name': 'I–V–vi–IV', 'chords': [(0, 'maj', 'I'), (7, 'maj', 'V'), (9, 'min', 'vi'), (5, 'maj', 'IV')]},
    'p1645': {'name': 'I–vi–IV–V', 'chords': [(0, 'maj', 'I'), (9, 'min', 'vi'), (5, 'maj', 'IV'), (7, 'maj', 'V')]},
}
TRIAD_STEPS = {'maj': [0, 4, 7], 'min': [0, 3, 7]}
CHORD_TONE_DEG = {'maj': ['3', '5'], 'min': ['♭3', '5']}

ORDINAL = {1: '1ª', 2: '2ª', 3: '3ª', 4: '4ª', 5: '5ª', 6: '6ª'}

DIRECTION_TEXT = {
    'asc':  'ascendente, una octava',
    'desc': 'descendente: empieza en la octava aguda y baja hasta la tónica',
    'both': 'ascendente y descendente',
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def midi_to_name(m):
    return NOTE_NAMES[m % 12]


def midi_to_full(m):
    """e.g. 55 -> 'G3'"""
    return NOTE_NAMES[m % 12] + str(m // 12 - 1)


def _find_position(target_midi, prev, open_midi, fmin=0, fmax=NUM_FRETS):
    """Find the fretboard position (string, fret) for a MIDI note, preferring
    frets inside the [fmin, fmax] window and staying close to the previous
    position so the generated fingering looks like a natural, playable path.
    Falls back to the full neck if the window has no candidate."""
    for lo, hi in ((fmin, fmax), (0, NUM_FRETS)):
        best, best_dist = None, 1e9
        for s in range(len(open_midi)):
            fret = target_midi - open_midi[s]
            if fret < lo or fret > hi:
                continue
            if prev is None:
                dist = 0
            else:
                # moving across strings costs more than sliding along one string
                dist = abs(fret - prev['fret']) + 2.5 * abs(s - prev['string'])
            if dist < best_dist:
                best_dist, best = dist, {'string': s, 'fret': fret}
        if best is not None:
            return best
    return None


def _build_positions(seq_midi, root_pos, open_midi, fmin=0, fmax=NUM_FRETS):
    positions = [root_pos]
    prev = root_pos
    for m in seq_midi[1:]:
        p = _find_position(m, prev, open_midi, fmin, fmax)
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
        'string': pos['string'],    # 0-based, 0 = string 1 (highest)
        'fret': pos['fret'],
        'degree': degree,
    }


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def list_modes():
    """Return the catalogue of valid mode identifiers (for validation/UI)."""
    modes = ['single', 'random', 'scale:all', 'interval:all', 'arpeggio:all', 'progression:all']
    modes += ['scale:' + k for k in SCALES]
    modes += ['interval:' + k for k in INTERVALS]
    modes += ['arpeggio:' + k for k in ARPEGGIOS]
    modes += ['progression:' + k for k in PROGRESSIONS]
    return modes


def list_instruments():
    """Return the catalogue of valid instrument identifiers."""
    return list(INSTRUMENTS.keys())


def list_tunings(instrument):
    """Return the valid tuning ids for an instrument."""
    return list(INSTRUMENTS.get(instrument, INSTRUMENTS['guitar'])['tunings'].keys())


def generate(mode='single', instrument='guitar', strings=None, tuning='standard',
             direction='asc', fret_min=0, fret_max=NUM_FRETS, arpeggiate=False,
             root_pc=None, force_string=None):
    """Build a random challenge.

    mode:       'single' | 'scale:<id>' | 'interval:<id>' | 'arpeggio:<id>' |
                'progression:<id>' | '<category>:all' | 'random'
    instrument: 'guitar' | 'bass' | 'bass5'
    tuning:     a tuning id of that instrument ('standard', 'dropd', 'eb', 'dadgad')
    strings:    optional list of allowed string indices (0 = string 1)
    direction:  'asc' | 'desc' | 'both' (scales & arpeggios only)
    fret_min/fret_max: practise window on the neck (0..NUM_FRETS)
    arpeggiate: progressions only — play the full triad of each degree
    root_pc:    optional forced pitch class 0..11 for the root (smart review)
    force_string: optional forced announced string index (smart review)
    """
    inst = INSTRUMENTS.get(instrument, INSTRUMENTS['guitar'])
    tun = inst['tunings'].get(tuning) or inst['tunings']['standard']
    open_midi = tun['open_midi']
    n_strings = len(open_midi)

    # sanitize the fret window
    fmin = max(0, min(NUM_FRETS, int(fret_min)))
    fmax = max(0, min(NUM_FRETS, int(fret_max)))
    if fmax < fmin:
        fmin, fmax = fmax, fmin
    max_midi = max(open_midi) + fmax  # highest note reachable inside the window

    if direction not in DIRECTION_TEXT:
        direction = 'asc'

    allowed = [s for s in (strings if strings else range(n_strings)) if 0 <= s < n_strings]
    if not allowed:
        allowed = list(range(n_strings))

    if mode == 'random':
        pool = ['single']
        pool += ['scale:' + k for k in SCALES]
        pool += ['interval:' + k for k in INTERVALS]
        pool += ['arpeggio:' + k for k in ARPEGGIOS]
        pool += ['progression:' + k for k in PROGRESSIONS]
        mode = random.choice(pool)
    elif mode == 'scale:all':
        mode = 'scale:' + random.choice(list(SCALES))
    elif mode == 'interval:all':
        mode = 'interval:' + random.choice(list(INTERVALS))
    elif mode == 'arpeggio:all':
        mode = 'arpeggio:' + random.choice(list(ARPEGGIOS))
    elif mode == 'progression:all':
        mode = 'progression:' + random.choice(list(PROGRESSIONS))

    # ---- semitone offsets of the whole sequence (relative to the first note)
    # so we can keep the root low enough that EVERY note fits the window.
    prog_items = None           # [(offset, degree_label), ...] for progressions
    if mode == 'single':
        offsets = [0]
    elif mode.startswith('scale:'):
        offsets = SCALES[mode.split(':', 1)[1]]['steps'] + [12]
    elif mode.startswith('interval:'):
        offsets = [0, INTERVALS[mode.split(':', 1)[1]]['semitones']]
    elif mode.startswith('arpeggio:'):
        offsets = ARPEGGIOS[mode.split(':', 1)[1]]['steps'] + [12]
    elif mode.startswith('progression:'):
        chords = PROGRESSIONS[mode.split(':', 1)[1]]['chords']
        base = chords[0][0]
        prog_items = []
        for off, qual, roman in chords:
            rel = off - base
            if arpeggiate:
                labels = [roman] + CHORD_TONE_DEG[qual]
                for st, lb in zip(TRIAD_STEPS[qual], labels):
                    prog_items.append((rel + st, lb))
            else:
                prog_items.append((rel, roman))
        offsets = [o for o, _ in prog_items]
    else:
        offsets = [0]
    max_off = max(offsets)

    # ---- pick the announced string (only among allowed ones) and a root fret
    # such that the whole sequence fits inside [fmin..fmax] when possible.
    if force_string is not None and force_string in allowed:
        string = force_string
    else:
        string = random.choice(allowed)

    def window_for(s):
        lo = fmin
        hi = min(fmax, max_midi - max_off - open_midi[s])
        return lo, hi

    lo, hi = window_for(string)
    if hi < lo:  # no room on this string inside the window -> best allowed string
        string = min(allowed, key=lambda s: open_midi[s])
        lo, hi = window_for(string)
        if hi < lo:  # still impossible -> relax the window entirely
            lo = 0
            hi = min(NUM_FRETS, (max(open_midi) + NUM_FRETS) - max_off - open_midi[string])
            hi = max(hi, 0)

    # ---- optionally force the root pitch class (smart review)
    if root_pc is not None:
        candidates = [f for f in range(lo, hi + 1) if (open_midi[string] + f) % 12 == root_pc % 12]
        root_fret = random.choice(candidates) if candidates else random.randint(lo, hi)
    else:
        root_fret = random.randint(lo, hi)

    root_midi = open_midi[string] + root_fret
    root_pos = {'string': string, 'fret': root_fret}
    root_name = midi_to_name(root_midi)
    root_es = SPANISH[root_name]
    str_no = string + 1
    key_info = None

    if mode == 'single':
        notes = [_note(root_midi, root_pos, 'T')]
        instruction = (f"Toca la nota {root_es} ({root_name}) en la "
                       f"{ORDINAL[str_no]} cuerda.")
        title = f"Single note · {root_es} ({root_name})"

    elif mode.startswith('scale:'):
        key = mode.split(':', 1)[1]
        sc = SCALES[key]
        seq_midi = [root_midi + s for s in sc['steps']] + [root_midi + 12]
        positions = _build_positions(seq_midi, root_pos, open_midi, fmin, fmax)
        degs = sc['degrees']
        notes = [_note(m, p, degs[i] if i < len(degs) else str(i + 1))
                 for i, (m, p) in enumerate(zip(seq_midi, positions))]
        if direction == 'desc':
            notes = notes[::-1]
        elif direction == 'both':
            notes = notes + notes[-2::-1]
        instruction = (f"Toca la {sc['name_es']} de {root_es} ({root_name}) "
                       f"empezando en la {ORDINAL[str_no]} cuerda ({DIRECTION_TEXT[direction]}).")
        title = f"{sc['name_es']} · {root_es} ({root_name})"

    elif mode.startswith('interval:'):
        key = mode.split(':', 1)[1]
        iv = INTERVALS[key]
        target_midi = root_midi + iv['semitones']
        seq_midi = [root_midi, target_midi]
        positions = _build_positions(seq_midi, root_pos, open_midi, fmin, fmax)
        notes = [_note(root_midi, positions[0], 'T'),
                 _note(target_midi, positions[1], key)]
        t_name = midi_to_name(target_midi)
        instruction = (f"Desde la tónica {root_es} ({root_name}) en la {ORDINAL[str_no]} cuerda, "
                       f"toca su {iv['name_es']}: {SPANISH[t_name]} ({t_name}).")
        title = f"Intervalo {iv['name_es']} · {root_es} ({root_name})"

    elif mode.startswith('arpeggio:'):
        key = mode.split(':', 1)[1]
        ar = ARPEGGIOS[key]
        seq_midi = [root_midi + s for s in ar['steps']] + [root_midi + 12]
        positions = _build_positions(seq_midi, root_pos, open_midi, fmin, fmax)
        degs = ar['degrees']
        notes = [_note(m, p, degs[i] if i < len(degs) else str(i + 1))
                 for i, (m, p) in enumerate(zip(seq_midi, positions))]
        if direction == 'desc':
            notes = notes[::-1]
        elif direction == 'both':
            notes = notes + notes[-2::-1]
        instruction = (f"Toca el arpegio de {ar['name_es']} de {root_es} ({root_name}) "
                       f"empezando en la {ORDINAL[str_no]} cuerda ({DIRECTION_TEXT[direction]}).")
        title = f"Arpegio {ar['name_es']} · {root_es} ({root_name})"

    elif mode.startswith('progression:'):
        key = mode.split(':', 1)[1]
        pr = PROGRESSIONS[key]
        base = pr['chords'][0][0]
        key_pc = (root_midi - base) % 12
        key_name = NOTE_NAMES[key_pc]
        key_es = SPANISH[key_name]
        key_info = {'name': key_name, 'name_es': key_es}
        seq_midi = [root_midi + off for off, _ in prog_items]
        positions = _build_positions(seq_midi, root_pos, open_midi, fmin, fmax)
        notes = [_note(m, p, lb) for (m, p), (_, lb)
                 in zip(zip(seq_midi, positions), prog_items)]
        chord_roots = [SPANISH[NOTE_NAMES[(root_midi + off - base) % 12]]
                       for off, _, _ in pr['chords']]
        if arpeggiate:
            instruction = (f"Toca la progresión {pr['name']} en {key_es} Mayor "
                           f"arpegiando la triada de cada grado — empieza con "
                           f"{root_es} en la {ORDINAL[str_no]} cuerda.")
        else:
            instruction = (f"Toca las tónicas de la progresión {pr['name']} en {key_es} Mayor: "
                           f"{' → '.join(chord_roots)} — empieza en la {ORDINAL[str_no]} cuerda.")
        title = f"Progresión {pr['name']} · {key_es} Mayor"

    else:  # safety fallback
        notes = [_note(root_midi, root_pos, 'T')]
        instruction = f"Toca la nota {root_name}."
        title = f"Single note · {root_name}"

    return {
        'mode': mode,
        'instrument': instrument,
        'tuning': tuning if tuning in inst['tunings'] else 'standard',
        'tuning_name': tun['name'],
        'direction': direction,
        'arpeggiate': bool(arpeggiate),
        'title': title,
        'instruction': instruction,
        'num_strings': n_strings,
        'num_frets': NUM_FRETS,
        'key': key_info,
        'root': {
            'name': root_name, 'name_es': root_es,
            'string': string, 'fret': root_fret, 'midi': root_midi,
        },
        'notes': notes,
    }


if __name__ == '__main__':
    # Quick manual smoke test
    import json
    for m in ['single', 'scale:pent_minor', 'arpeggio:maj7', 'progression:p251', 'random']:
        print('=' * 60)
        print('MODE:', m)
        print(json.dumps(generate(m), ensure_ascii=False, indent=2))
