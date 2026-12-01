"""ManiMind series opening ident — an original ~13 s cue that opens every film (not tied to any one picture).

Character: rational and unhurried. Baroque procedure in D minor at quarter = 0.65 s (92 bpm), in eighths
and quarters only, soft and legato:
  bar 1   the subject alone on piano, eighths:  D A D F | E A E G   (one shape, moved up a step)
  bar 2   the bass answers two octaves down; above it the countersubject falls in quarters F E D C#
          (the D is held over the A harmony and resolves to C#: a 4-3 suspension)
  bar 3   cadence chords, one per beat: Dm Gm E° A7 (i iv ii° V); cellos and bass pluck the roots,
          violins and violas hold soft lines; the last two beats slow down
  bar 4   the signature D-A-D in slow quarters on piano octaves; its F arrives inside the final D minor chord

The four-note head D-A-D-F is the series' memory point: it opens the cue, returns in the bass, and closes it.
Recorded instruments (manimind.canvas.instruments): Salamander Grand Piano V3 (CC BY 3.0 — credit
Alexander Holm when published) and VSCO-2 CE string sections, sustained and pizzicato (CC0).

    manimgl_env/bin/python examples/canvas/_series/opening_ident.py OUT.wav
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
import numpy as np  # noqa: E402

from manimind.canvas import instruments as ins  # noqa: E402
from manimind.canvas import synth as s  # noqa: E402

Q = 0.65                 # quarter note, seconds
DURATION = 13.5
STRINGS_UNDER_PIANO_DB = 6.0
RIT_FROM, RIT_OVER, RIT = 10.0, 2.0, 1.2     # from beat 10, over 2 beats, slow to 1.2 x the beat length


def at(beat):
    """Seconds of a beat position, with the closing ritardando (a smooth slowing, then the slower beat)."""
    if beat <= RIT_FROM:
        return beat * Q
    x = beat - RIT_FROM
    ramp = min(x, RIT_OVER)
    secs = ramp + (RIT - 1) * ramp ** 2 / (2 * RIT_OVER)   # integral of 1 + (RIT-1) * x / RIT_OVER
    secs += max(0.0, x - RIT_OVER) * RIT
    return (RIT_FROM + secs) * Q


SUBJECT = ["D5", "A4", "D5", "F5", "E5", "A4", "E5", "G5"]                      # eighths
COUNTER = ["F5", "E5", "D5", "C#5"]                                                # quarters (D5 = suspension)
# cadence, one chord per beat: piano eighths, violins, violas, cellos/bass root (pizz)
CADENCE = [
    (["F5", "A5"], "A4", "D4", "D3", "D2"),
    (["G5", "Bb5"], "Bb4", "D4", "G2", "G1"),
    (["E5", "G5"], "Bb4", "E4", "E2", "E2"),
    (["C#5", "E5"], "A4", "E4", "A2", "A1"),
]
HEAD = ["D", "A", "D"]                       # quarters; the F lands in the final chord
FINAL_PIANO = ["D2", "A2", "D3", "F3", "A3", "D4", "F4", "F5"]
FINAL_STRINGS = {"violins": ["F4", "A4"], "violas": ["D4"], "cellos": ["D3"]}


def down(note, octaves):
    return int(round(ins._midi(note))) - 12 * octaves


def _legato(rows):
    """Merge a note that simply continues into the next beat (common tone) into one bow."""
    out = []
    for b, n, note in rows:
        if out and out[-1][2] == note and abs(out[-1][0] + out[-1][1] - b) < 1e-9:
            out[-1] = (out[-1][0], out[-1][1] + n, note)
        else:
            out.append((b, n, note))
    return out


def score(buses=False):
    rng = np.random.default_rng(3)
    jit = lambda: float(rng.normal(0, 0.004))             # noqa: E731
    piano, strings = s.Mix(DURATION), s.Mix(DURATION)
    take = {"cellos": 0, "contrabass": 0}

    def pizz(inst, note, beat, dyn, pan):
        take[inst] += 1
        strings.add(ins.short(inst, note, dyn, 1.8, take=take[inst], art="pizz"), at(beat) + jit() - 0.01, pan)

    def key(note, beat, vel, beats):
        piano.add(ins.piano(note, at(beat + beats) - at(beat), vel), at(beat) + jit())

    # bar 1: the subject alone, eighths, legato (a little weight on each beat)
    for i, n in enumerate(SUBJECT):
        key(n, i / 2, 0.44 if i % 2 == 0 else 0.39, 0.52)
    # bar 2: the bass answers two octaves down; countersubject in quarters above (4-3 suspension)
    for i, n in enumerate(SUBJECT):
        key(down(n, 2), 4 + i / 2, 0.43 if i % 2 == 0 else 0.38, 0.52)
    for i, n in enumerate(COUNTER):
        key(n, 4 + i, 0.40, 1.0)
    pizz("cellos", "D3", 4, 0.3, 0.4)
    pizz("cellos", "A2", 6, 0.3, 0.4)
    # bar 3: cadence i iv ii° V, slowing over the last two beats
    upper = {"violins": [], "violas": []}
    for k, (pair, vln, vla, vc, cb) in enumerate(CADENCE):
        b = 8 + k
        for i, n in enumerate(pair):
            key(n, b + i / 2, 0.40 if i == 0 else 0.37, 0.52)
        key(vc, b, 0.40, 1.0)
        pizz("cellos", vc, b, 0.32, 0.4)
        pizz("contrabass", cb, b, 0.38, 0.55)
        upper["violins"].append((b, 1, vln))
        upper["violas"].append((b, 1, vla))
    for inst, pan in (("violins", -0.45), ("violas", 0.1)):
        for j, (b, n, note) in enumerate(_legato(upper[inst])):
            strings.add(ins.bowed(inst, note, at(b + n) - at(b) + 0.05, dyn=0.18, fade_in=0.5 if j == 0 else 0.0,
                                  release=0.4), at(b) - 0.04, pan)
    # bar 4: the signature D-A-D in slow quarters (piano octaves); F arrives inside the final chord
    for i, pc in enumerate(HEAD):
        for octave in (4, 5):
            key(f"{pc}{octave}", 12 + i, 0.44, 0.95)
    pizz("contrabass", "D2", 12, 0.35, 0.55)
    for n in FINAL_PIANO:
        key(n, 15, 0.52 if n.startswith("F") and n != "F3" else 0.40, 5.0)   # let the minor third speak
    pizz("contrabass", "D2", 15, 0.35, 0.55)
    for inst, notes in FINAL_STRINGS.items():
        pan = {"violins": -0.45, "violas": 0.1, "cellos": 0.4}[inst]
        for n in notes:
            strings.add(ins.bowed(inst, n, at(18) - at(15), dyn=0.18, fade_in=0.4, release=1.3), at(15) - 0.04, pan)
    if buses:
        return strings, piano
    # balance: strings sit STRINGS_UNDER_PIANO_DB below the piano (RMS over the cue; deterministic)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)))      # noqa: E731
    gain = rms(piano.dry) / rms(strings.dry) * 10 ** (-STRINGS_UNDER_PIANO_DB / 20)
    mix = s.Mix(DURATION)
    mix.dry = piano.dry + gain * strings.dry
    return mix.render(reverb=0.2, room=2.0, predelay=0.02, fade_out=(12.6, 13.45), soft_clip=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score(), peak_dbfs=-3.0)
    print(out)
