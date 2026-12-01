"""Opening music for the eigenvector lesson — an original cue in Classical-period style, composed against the picture.

Played by recorded instruments (manimind.canvas.instruments): Salamander grand piano (CC BY 3.0, credit
Alexander Holm) and VSCO-2 string sections (CC0). Piano with strings (violins II, violas, cellos, bass), D major, 4/4, quarter = 0.5 s (120),
12.5 s. A two-bar antecedent asks the question and stops on a half cadence; the answer comes as a
perfect authentic cadence (with a cadential trill) exactly when the first matrix starts to move.

  0.0  I        strings swell in, piano Alberti bass        title writes from 0.3
  0.5           melody rises  A4 D5 F#5 A5                  question writes at 1.4
  2.0  ii6 - I6/4 - V   melody falls G5 F#5 E5, half cadence held (the question stays open)
  4.0  vi       the grid spreads: new phrase in B minor
  5.0  IV       one scale-run note per arrow (16 arrows, staggered as B3.lagged)
  6.0  I6/4 - V7    cadential 3-2-1 with a trill on E5
  7.0  I        cadence lands as the plane starts moving; plagal close IV6/4 - I, fade by 12.2 s

    manimgl_env/bin/python examples/canvas/eigen-lesson/opening_music.py OUT.wav
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from manimind.canvas import instruments as ins  # noqa: E402
from manimind.canvas import synth as s  # noqa: E402

import numpy as np  # noqa: E402

Q = 0.5                                                     # seconds per quarter note
ARROW_T = [5.0 + i * 0.08 / (1 + 0.08 * 15) for i in range(16)]   # arrow i starts growing (lesson.js)
RUN = ["G3", "A3", "B3", "C#4", "D4", "E4", "F#4", "G4", "A4", "B4", "C#5", "D5", "E5", "F#5", "G5", "A5"]

# strings: (beat, beats, cello, viola, violin II, bass); voice-led chord by chord
STRINGS = [
    (0, 4, "D3", "A3", "F#4", "D2"),      # I
    (4, 1, "G2", "B3", "E4", "G1"),       # ii6
    (5, 1, "A2", "D4", "F#4", "A1"),      # I6/4 (cadential)
    (6, 2, "A2", "C#4", "E4", "A1"),      # V  -- half cadence
    (8, 2, "B2", "D4", "F#4", "B1"),      # vi
    (10, 2, "G2", "D4", "G4", "G1"),      # IV
    (12, 1, "A2", "D4", "F#4", "A1"),     # I6/4
    (13, 1, "A2", "C#4", "G4", "A1"),     # V7
    (14, 2, "D3", "D4", "F#4", "D2"),     # I  -- perfect authentic cadence
    (16, 2, "D3", "B3", "G4", "D2"),      # IV6/4 over the tonic pedal
    (18, 7, "D3", "A3", "F#4", "D2"),     # I
]

# piano right hand: (beat, beats held, note, velocity)
MELODY = [
    (1.0, 0.5, "A4", 0.50), (1.5, 0.5, "D5", 0.55), (2.0, 1.0, "F#5", 0.62), (3.0, 1.0, "A5", 0.68),
    (4.0, 1.0, "G5", 0.62), (5.0, 1.0, "F#5", 0.58), (6.0, 2.0, "E5", 0.55),
    (8.0, 0.5, "F#5", 0.50), (8.5, 0.5, "E5", 0.45), (9.0, 1.0, "D5", 0.50),
    (12.0, 1.0, "F#5", 0.62),
    (14.0, 2.0, "D5", 0.60), (14.0, 2.0, "A4", 0.45), (14.0, 2.0, "F#4", 0.42),
    (16.0, 2.0, "D5", 0.40), (16.0, 2.0, "B4", 0.36), (16.0, 2.0, "G4", 0.34),
    (18.0, 6.0, "D5", 0.40), (18.0, 6.0, "A4", 0.34), (18.0, 6.0, "F#4", 0.32),
]
# cadential trill on E5 (starting on the upper note) with a two-note turn into the tonic at beat 14
TRILL = ["F#5", "E5", "F#5", "E5", "F#5", "E5", "D5", "E5"]

# piano left hand: Alberti bass (low-high-middle-high in eighths), then block chords
ALBERTI = [(0, 4, ["D3", "A3", "F#3", "A3"]), (4, 1, ["G3", "E4", "B3", "E4"]), (5, 1, ["A3", "F#4", "D4", "F#4"]),
           (6, 1, ["A3", "E4", "C#4", "E4"]), (8, 2, ["B2", "F#3", "D3", "F#3"])]
LH_CHORDS = [(7, 1, ["A2", "C#3", "E3"], 0.40), (12, 1, ["A2", "D3", "F#3"], 0.45), (13, 1, ["A2", "C#3", "G3"], 0.45),
             (14, 10, ["D2", "D3"], 0.50)]


def _legato(rows):
    """Per string part: merge a note that simply continues into the next chord (common tone) into one bow."""
    merged = []
    for b, n, note in rows:
        if merged and merged[-1][2] == note and abs(merged[-1][0] + merged[-1][1] - b) < 1e-9:
            merged[-1] = (merged[-1][0], merged[-1][1] + n, note)
        else:
            merged.append((b, n, note))
    return merged


def score(duration=12.5, buses=False):
    rng = np.random.default_rng(7)                          # humanising: fixed seed, same result every time
    jitter = lambda: float(rng.normal(0, 0.006))           # noqa: E731
    strings, piano = s.Mix(duration), s.Mix(duration)
    parts = {"cellos": (2, 0.35, 0.95), "violas": (1, 0.1, 0.9), "violins": (3, -0.35, 0.8), "contrabass": (4, 0.55, 0.55)}
    for inst, (col, pan, gain) in parts.items():
        rows = _legato([(row[0], row[1], row[col]) for row in STRINGS])
        for k, (b, n, note) in enumerate(rows):
            last = k == len(rows) - 1
            dyn = 0.25 if b < 8 else 0.4 if b < 14 else 0.3
            snd = ins.bowed(inst, note, n * Q + 0.06, dyn=dyn, fade_in=1.3 if b == 0 else 0.0,
                            release=2.5 if last else 0.35)
            strings.add(snd, b * Q - 0.05 + jitter(), pan, gain)   # bowed attacks speak a little late
    for b, n, note, vel in MELODY:
        roll = 0.012 * sum(1 for bb, _, nn, _ in MELODY if bb == b and ins._midi(nn) < ins._midi(note))
        piano.add(ins.piano(note, n * Q + 0.08, vel + float(rng.normal(0, 0.02))), b * Q + roll + jitter())
    for i, note in enumerate(TRILL):
        piano.add(ins.piano(note, 0.07, 0.40 if i % 2 else 0.46), (13 + i / 8) * Q + jitter() * 0.5)
    for b, n, pattern in ALBERTI:
        for i in range(int(n * 2)):
            vel = (0.30 if i % 4 else 0.35) + float(rng.normal(0, 0.015))
            piano.add(ins.piano(pattern[i % 4], Q / 2 + 0.04, vel), (b + i / 2) * Q + jitter())
    for b, n, notes, vel in LH_CHORDS:
        for j, note in enumerate(notes):
            piano.add(ins.piano(note, n * Q + 0.1, vel), b * Q + 0.01 * j + jitter())
    for i, (t, note) in enumerate(zip(ARROW_T, RUN)):     # one note per arrow (scale run)
        piano.add(ins.piano(note, 1.0 - (t - 5.0), 0.36 + 0.012 * i), t)
    if buses:
        return strings, piano
    mix = s.Mix(duration)
    mix.dry = strings.dry * STRINGS_GAIN + piano.dry
    return mix.render(reverb=0.22, room=2.3, predelay=0.022, fade_out=(9.5, 12.2), soft_clip=False)


STRINGS_GAIN = 0.36   # strings ~3.5 LU under the piano (measured on the two buses)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score())
    print(out)
