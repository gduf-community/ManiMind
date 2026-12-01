"""ManiMind series opening ident — an original ~13 s cue that opens every film (not tied to any one picture).

Character: rational and calm. Baroque procedure in D minor at quarter = 0.55 s (109 bpm), played softly
and legato, like a prelude rather than a toccata:
  bar 1    the subject alone on piano, quiet sixteenths:  D A D F | E A E G | F A F A | G E C# E
           (one shape, moved up a step each beat: a rule you can hear)
  bar 2    the bass answers with the same subject two octaves down; cellos pluck each beat;
           the right hand adds a countersubject falling in thirds
  bars 3-4 a circle of fifths, one chord per beat: Dm Gm C F Bb E° A7 A7 — piano keeps one arpeggio
           shape, violins and violas hold soft legato lines falling in step, cellos and bass pluck the roots
  bar 5    a slight ritardando; the signature D-A-D-F once on piano in octaves, then a quiet D minor chord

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

Q = 0.55                 # quarter note, seconds
S = Q / 4                # sixteenth
DURATION = 13.0
STRINGS_UNDER_PIANO_DB = 6.0
RIT_FROM, RIT_OVER, RIT = 14.0, 2.0, 1.25    # from beat 14, over 2 beats, slow to 1.25 x the beat length


def at(beat):
    """Seconds of a beat position, with the closing ritardando (a smooth slowing, then the slower beat)."""
    if beat <= RIT_FROM:
        return beat * Q
    x = beat - RIT_FROM
    ramp = min(x, RIT_OVER)
    secs = ramp + (RIT - 1) * ramp ** 2 / (2 * RIT_OVER)   # integral of 1 + (RIT-1) * x / RIT_OVER
    secs += max(0.0, x - RIT_OVER) * RIT
    return (RIT_FROM + secs) * Q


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
FINAL_PIANO = ["D2", "A2", "D3", "F3", "A3", "D4"]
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
        strings.add(ins.short(inst, note, dyn, 1.6, take=take[inst], art="pizz"), at(beat) + jit() - 0.01, pan)

    def key(note, beat, vel, beats):
        piano.add(ins.piano(note, at(beat + beats) - at(beat), vel), at(beat) + jit())

    # bar 1: the subject alone, quiet and legato (a little weight on each beat)
    for i, n in enumerate(SUBJECT):
        key(n, i / 4, 0.48 if i % 4 == 0 else 0.42, 0.27)
    # bar 2: the bass answers two octaves down; cellos pluck the beats; countersubject above
    for i, n in enumerate(SUBJECT):
        key(down(n, 2), 4 + i / 4, 0.47 if i % 4 == 0 else 0.41, 0.27)
        if i % 4 == 0:
            pizz("cellos", down(n, 2), 4 + i / 4, 0.35, 0.4)
    for i, n in enumerate(COUNTER):
        key(n, 4 + i / 2, 0.40, 0.48)
    # bars 3-4: circle of fifths
    upper = {"violins": [], "violas": []}
    for k, (arp, vln, vla, vc, cb) in enumerate(CIRCLE):
        b = 8 + k
        for i, n in enumerate(arp):
            key(n, b + i / 4, 0.44 if i == 0 else 0.40, 0.27)
        key(vc, b, 0.42, 0.95)
        pizz("cellos", vc, b, 0.35, 0.4)
        pizz("contrabass", cb, b, 0.4, 0.55)
        upper["violins"].append((b, 1, vln))
        upper["violas"].append((b, 1, vla))
    for inst, pan in (("violins", -0.45), ("violas", 0.1)):
        for j, (b, n, note) in enumerate(_legato(upper[inst])):
            strings.add(ins.bowed(inst, note, at(b + n) - at(b) + 0.05, dyn=0.2, fade_in=0.5 if j == 0 else 0.0,
                                  release=0.4), at(b) - 0.04, pan)
    # bar 5: the signature once, on piano in octaves, then a quiet D minor chord
    for i, pc in enumerate(HEAD):
        for octave in (4, 5):
            key(f"{pc}{octave}", 16 + i / 2, 0.50, 0.48)
    pizz("cellos", "D3", 16, 0.4, 0.4)
    pizz("contrabass", "D2", 16, 0.45, 0.55)
    for n in FINAL_PIANO:
        key(n, 18, 0.45, 4.0)
    key("D5", 18, 0.42, 4.0)
    pizz("contrabass", "D2", 18, 0.4, 0.55)
    for inst, notes in FINAL_STRINGS.items():
        pan = {"violins": -0.45, "violas": 0.1, "cellos": 0.4}[inst]
        for n in notes:
            strings.add(ins.bowed(inst, n, at(21) - at(18), dyn=0.2, fade_in=0.35, release=1.2), at(18) - 0.04, pan)
    if buses:
        return strings, piano
    # balance: strings sit STRINGS_UNDER_PIANO_DB below the piano (RMS over the cue; deterministic)
    rms = lambda x: float(np.sqrt(np.mean(x ** 2)))      # noqa: E731
    gain = rms(piano.dry) / rms(strings.dry) * 10 ** (-STRINGS_UNDER_PIANO_DB / 20)
    mix = s.Mix(DURATION)
    mix.dry = piano.dry + gain * strings.dry
    return mix.render(reverb=0.2, room=2.0, predelay=0.02, fade_out=(12.2, 12.95), soft_clip=False)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score(), peak_dbfs=-3.0)
    print(out)
