"""ManiMind series opening ident — an original ~14 s cue that opens every film (not tied to any one picture).

Language taken from a style study of 3Blue1Brown's linear-algebra/calculus piano pieces (statistics of the
composer-published MIDI files, 2026-12-01; nothing quoted): major key, maj7/maj9 colours, a bass that stays
put while the harmony moves slowly, wide pedalled arpeggios over 2.5-3 octaves in flowing eighths, a sparse
melody on top, soft dynamics, and no dominant-to-tonic push.

D major, 3/4, quarter = 0.66 s (91 bpm), solo piano:
  bar 1   Dmaj9 (bass D)    the arpeggio alone: one fixed shape, bass-5th-9th-10th-maj7-9th
  bar 2   Dmaj9             melody enters: F#
  bar 3   Gmaj9 (bass G)    melody rises E F# A
  bar 4   Bm9   (bass B)    A, then F#
  bar 5   Em9   (bass E)    E, then D
  bar 6   Dmaj9 (bass D)    the melody steps up to E, the open ninth, and the chord rings (slight ritardando)

The memory point is the rising answer E-F#-A over Gmaj9 and the final open ninth.
Recorded instrument (manimind.canvas.instruments): Salamander Grand Piano V3 (CC BY 3.0 — credit
Alexander Holm when published).

    manimgl_env/bin/python examples/canvas/_series/opening_ident.py OUT.wav
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
import numpy as np  # noqa: E402

from manimind.canvas import instruments as ins  # noqa: E402
from manimind.canvas import synth as s  # noqa: E402

Q = 0.66                     # quarter note, seconds
BAR = 3                      # beats per bar (3/4)
DURATION = 15.0
RIT_FROM, RIT_OVER, RIT = 15.0, 3.0, 1.15   # last bar slows a little

# (bass, voicing above the bass): five notes spread over ~2.5 octaves
CHORDS = [
    ["D2", "A2", "E3", "F#3", "C#4"],        # Dmaj9
    ["D2", "A2", "E3", "F#3", "C#4"],        # Dmaj9 (same pedal)
    ["G1", "D2", "A2", "B2", "F#3"],         # Gmaj9
    ["B1", "F#2", "C#3", "D3", "A3"],        # Bm9
    ["E2", "B2", "F#3", "G3", "D4"],         # Em9
    ["D2", "A2", "E3", "F#3", "C#4"],        # Dmaj9
]
SHAPE = [0, 1, 2, 3, 4, 2]                    # eighths: bass, 5th, 9th, 10th, maj7, back to the 9th
# melody: (beat from the start, beats held, note, velocity)
MELODY = [
    (3, 3, "F#5", 0.50),
    (6, 1, "E5", 0.46), (7, 1, "F#5", 0.48), (8, 1, "A5", 0.52),
    (9, 2, "A5", 0.48), (11, 1, "F#5", 0.44),
    (12, 2, "E5", 0.46), (14, 1, "D5", 0.42),
    (15, 4.5, "E5", 0.48),
]
# where the sustain pedal is changed (bar starts); bars 1-2 share one pedal (same harmony)
PEDAL_CHANGES = [0, 6, 9, 12, 15]


def at(beat):
    """Seconds of a beat position, with the closing ritardando."""
    if beat <= RIT_FROM:
        return beat * Q
    x = beat - RIT_FROM
    ramp = min(x, RIT_OVER)
    secs = ramp + (RIT - 1) * ramp ** 2 / (2 * RIT_OVER) + max(0.0, x - RIT_OVER) * RIT
    return (RIT_FROM + secs) * Q


def pedal_up_after(beat):
    """The beat at which the pedal that is down at `beat` is lifted (the next change, or the very end)."""
    later = [p for p in PEDAL_CHANGES if p > beat + 1e-9]
    return later[0] if later else 19.5


def score():
    rng = np.random.default_rng(5)
    piano = s.Mix(DURATION)

    def key(note, beat, vel, until_beat):
        lean = 0.025 if abs(beat % BAR) < 1e-9 else 0.0              # a hair of weight on each downbeat
        start = at(beat) + lean + float(rng.normal(0, 0.006))
        piano.add(ins.piano(note, max(0.1, at(until_beat) - start + 0.04), vel + float(rng.normal(0, 0.012))), start)

    for bar, voicing in enumerate(CHORDS):
        b0 = bar * BAR
        steps = SHAPE if bar < len(CHORDS) - 1 else SHAPE[:4]       # the last bar thins out and rings
        for i, idx in enumerate(steps):
            beat = b0 + i / 2
            vel = 0.42 if i == 0 else 0.33 - 0.01 * abs(i - 3)       # bass a little firmer, arpeggio soft
            key(voicing[idx], beat, vel, pedal_up_after(beat))
    for beat, beats, note, vel in MELODY:
        key(note, beat, vel, max(beat + beats, pedal_up_after(beat)))
    return piano.render(reverb=0.28, room=2.6, predelay=0.02, fade_out=(14.0, 14.95), soft_clip=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score(), peak_dbfs=-3.0)
    print(out)
