"""Opening music for the eigenvector lesson — an original cue in Classical-period style, composed against the picture.

Piano with a small string section (violin II, viola, cello, bass), D major, 4/4, quarter = 0.5 s (120),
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
from manimind.canvas import synth as s  # noqa: E402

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


def score(duration=12.5):
    m = s.Mix(duration)
    for k, (b, n, cello, viola, vln2, bass) in enumerate(STRINGS):
        dur = n * Q + 0.05                                   # legato: each chord overlaps the next by its release
        first = k == 0
        for part, (note, pan, amp) in enumerate([(cello, 0.45, 0.075), (viola, 0.15, 0.06), (vln2, -0.35, 0.055),
                                                  (bass, 0.6, 0.06)]):
            m.add(s.bowed(note, dur, amp, attack=1.2 if first else 0.12, release=0.35 if k < len(STRINGS) - 1 else 2.0,
                          seed=40 * k + part, swell=0.25 if n >= 2 else 0.0), b * Q, pan)
    for b, n, note, vel in MELODY:
        m.add(s.piano(note, n * Q + 0.1, vel), b * Q, -0.05)
    for i, note in enumerate(TRILL):
        m.add(s.piano(note, 0.09, 0.42 if i % 2 else 0.48), (13 + i / 8) * Q, -0.05)
    for b, n, pattern in ALBERTI:
        for i in range(int(n * 2)):
            note = pattern[i % 4]
            m.add(s.piano(note, Q / 2 + 0.05, 0.30 if i % 4 else 0.36), (b + i / 2) * Q, -0.25)
    for b, n, notes, vel in LH_CHORDS:
        for note in notes:
            m.add(s.piano(note, n * Q + 0.1, vel), b * Q, -0.25)
    for i, (t, note) in enumerate(zip(ARROW_T, RUN)):     # one note per arrow; the real piano is low-left, high-right
        m.add(s.piano(note, 1.0 - (t - 5.0), 0.40 + 0.012 * i), t, -0.45 + 0.6 * i / 15)
    return m.render(reverb=0.30, room=2.2, predelay=0.025, fade_out=(9.5, 12.2))


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score())
    print(out)
