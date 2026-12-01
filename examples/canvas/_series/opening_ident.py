"""ManiMind series opening ident — an original ~10 s cue that opens every film (not tied to any one picture).

Character: rational, exact, driven. Baroque procedure in D minor at quarter = 0.45 s (133 bpm):
  bar 1    the subject alone on piano, crisp sixteenths:  D A D F | E A E G | F A F A | G E C# E
           (one shape, moved up a step each beat: a rule you can hear)
  bar 2    the bass answers with the same subject two octaves down (piano + cellos spiccato);
           the right hand adds a countersubject falling in thirds
  bars 3-4 strings enter on a circle of fifths, one chord per beat: Dm Gm C F Bb E° A7 A7,
           piano sixteenths in one repeated arpeggio shape, upper strings in stepwise pairs, crescendo
  bar 5    the signature: D-A-D-F in octaves by everyone, then the final D minor chord

The four-note head D-A-D-F is the series' memory point: it opens the cue, returns in the bass, and closes it.
Recorded instruments (manimind.canvas.instruments): Salamander Grand Piano V3 (CC BY 3.0 — credit
Alexander Holm when published) and VSCO-2 CE string sections, spiccato and sustained (CC0).

    manimgl_env/bin/python examples/canvas/_series/opening_ident.py OUT.wav
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
import numpy as np  # noqa: E402

from manimind.canvas import instruments as ins  # noqa: E402
from manimind.canvas import synth as s  # noqa: E402

Q = 0.45                 # quarter note, seconds
S = Q / 4                # sixteenth
DURATION = 11.0
STRINGS_UNDER_PIANO_DB = 2.0

SUBJECT = ["D5", "A4", "D5", "F5", "E5", "A4", "E5", "G5", "F5", "A4", "F5", "A5", "G5", "E5", "C#5", "E5"]
COUNTER = ["A5", "F5", "G5", "E5", "F5", "D5", "E5", "C#5"]                      # eighths, falling thirds
# circle of fifths, one chord per beat: piano sixteenths, violins / violas eighths, cellos + bass quarters
CIRCLE = [
    (["D5", "F5", "A5", "F5"], "A4", "D4", "D3", "D2"),
    (["D5", "G5", "Bb5", "G5"], "G4", "D4", "G2", "G1"),
    (["C5", "E5", "G5", "E5"], "G4", "C4", "C3", "C2"),
    (["C5", "F5", "A5", "F5"], "F4", "C4", "F2", "F1"),
    (["Bb4", "D5", "F5", "D5"], "F4", "Bb3", "Bb2", "Bb1"),
    (["Bb4", "E5", "G5", "E5"], "E4", "Bb3", "E2", "E1"),
    (["A4", "C#5", "E5", "G5"], "E4", "A3", "A2", "A1"),
    (["A5", "G5", "E5", "C#5"], "C#5", "A3", "A2", "A1"),
]
HEAD = ["D", "A", "D", "F"]
FINAL = {"piano": ["D2", "D3", "A3", "D4", "F4", "A4", "D5", "F5", "A5"],
         "violins": ["D5", "F5", "A5"], "violas": ["A3", "D4"], "cellos": ["D3"], "contrabass": ["D2"]}


def down(note, octaves):
    return int(round(ins._midi(note))) - 12 * octaves


def score(buses=False):
    rng = np.random.default_rng(3)
    jit = lambda: float(rng.normal(0, 0.003))             # noqa: E731  (tight ensemble, barely human)
    piano, strings = s.Mix(DURATION), s.Mix(DURATION)
    take = {"violins": 0, "violas": 0, "cellos": 0, "contrabass": 0}

    def spic(inst, note, at, dyn, length, pan):
        take[inst] += 1
        strings.add(ins.short(inst, note, dyn, length, take=take[inst]), at + jit() - 0.012, pan)

    def key(note, at, vel, dur):
        piano.add(ins.piano(note, dur, vel), at + jit())

    # bar 1: subject alone (accent on each beat)
    for i, n in enumerate(SUBJECT):
        key(n, i * S, 0.72 if i % 4 == 0 else 0.62, S * 0.7)
    # bar 2: bass answer two octaves down (piano + cellos), countersubject above
    t0 = 4 * Q
    for i, n in enumerate(SUBJECT):
        key(down(n, 2), t0 + i * S, 0.74 if i % 4 == 0 else 0.64, S * 0.75)
        spic("cellos", down(n, 2), t0 + i * S, 0.55 if i % 4 else 0.7, S * 1.4, 0.4)
    for i, n in enumerate(COUNTER):
        key(n, t0 + i * Q / 2, 0.64, Q / 2 * 0.6)
    # bars 3-4: circle of fifths, crescendo
    t0 = 8 * Q
    for k, (arp, vln, vla, vc, cb) in enumerate(CIRCLE):
        b = t0 + k * Q
        g = k / (len(CIRCLE) - 1)
        for i, n in enumerate(arp):
            key(n, b + i * S, (0.66 if i == 0 else 0.58) + 0.16 * g, S * 0.7)
        key(down(vc, 0), b, 0.62 + 0.2 * g, Q * 0.5)
        key(down(vc, 1), b, 0.58 + 0.2 * g, Q * 0.5)
        for e in range(2):
            spic("violins", vln, b + e * Q / 2, 0.45 + 0.45 * g, Q / 2 * 0.9, -0.45)
            spic("violas", vla, b + e * Q / 2, 0.45 + 0.45 * g, Q / 2 * 0.9, 0.1)
        spic("cellos", vc, b, 0.55 + 0.4 * g, Q * 0.7, 0.4)
        spic("contrabass", cb, b, 0.5 + 0.4 * g, Q * 0.75, 0.55)
    # bar 5: the signature D-A-D-F in octaves, everyone, then the final chord
    t0 = 16 * Q
    for i, pc in enumerate(HEAD):
        b = t0 + i * Q / 2
        for octave in (2, 3, 5, 6):
            key(f"{pc}{octave}", b, 0.86, Q / 2 * 0.7)
        for inst, octave, pan in (("violins", 5, -0.45), ("violas", 4, 0.1), ("cellos", 3, 0.4), ("contrabass", 2, 0.55)):
            spic(inst, f"{pc}{octave}", b, 0.9, Q / 2 * 0.85, pan)
    t_end = t0 + 2 * Q
    for n in FINAL["piano"]:
        key(n, t_end, 0.88, 2.2)
    for inst, pan in (("violins", -0.45), ("violas", 0.1), ("cellos", 0.4), ("contrabass", 0.55)):
        for n in FINAL[inst]:
            strings.add(ins.bowed(inst, n, 1.1, dyn=0.85, release=0.25), t_end - 0.02, pan, 0.9)
            spic(inst, n, t_end, 0.95, 0.3, pan)                                  # a hard bow attack on top
    if buses:
        return strings, piano
    # balance: strings sit STRINGS_UNDER_PIANO_DB below the piano (RMS over the cue; deterministic)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)))      # noqa: E731
    gain = rms(piano.dry) / rms(strings.dry) * 10 ** (-STRINGS_UNDER_PIANO_DB / 20)
    mix = s.Mix(DURATION)
    mix.dry = piano.dry + gain * strings.dry
    return mix.render(reverb=0.14, room=1.6, predelay=0.015, fade_out=(10.4, 10.95), soft_clip=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score(), peak_dbfs=-1.5)
    print(out)
