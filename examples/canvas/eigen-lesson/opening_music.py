"""Opening music for the eigenvector lesson — an original cue composed against the picture.

D major, 12.5 s. Every entry sits on a visual event of lesson.js (CUES):
  0.30 title starts writing      bell motif D5 A5 F#5 E5 (statement)
  1.40 question writes           answer phrase B4 D5 F#5 A5 -> E6 left open (it is a question)
  4.00 the grid spreads out      bass B1 and pad move to Bm9
  5.00 16 arrows grow, staggered one pluck per arrow, B3 ... B6, panned left to right
  6.00 matrix card is written    soft bell chord D-F#-A
  7.00 the plane starts moving   pad moves to Gmaj7(#11), then everything fades by 12 s
    manimgl_env/bin/python examples/canvas/eigen-lesson/opening_music.py OUT.wav
"""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from manimind.canvas import synth as s  # noqa: E402

# Arrow i of 16 starts growing at 5.0 + i * 0.08 / (1 + 0.08 * 15) s (B3.lagged with lag 0.08 over 1 s).
ARROW_T = [5.0 + i * 0.08 / (1 + 0.08 * 15) for i in range(16)]
GLISS = ["B3", "D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6", "A6", "B6"]


def score(duration=12.5):
    m = s.Mix(duration)
    # pads (chord changes on the grid and on the first transformation)
    m.add(s.pad(["D3", "A3", "C#4", "E4", "F#4"], dur=4.6, amp=0.10, attack=1.6, release=1.4), 0.0)
    m.add(s.pad(["B2", "F#3", "A3", "C#4", "D4"], dur=4.2, amp=0.10, attack=0.9, release=1.4), 3.6)
    m.add(s.pad(["G2", "D3", "F#3", "B3", "C#4"], dur=5.4, amp=0.09, attack=1.0, release=2.6), 7.0)
    # bass
    m.add(s.sine("D2", dur=4.4, amp=0.16, attack=1.2, release=1.2), 0.0)
    m.add(s.sine("B1", dur=3.6, amp=0.20, attack=0.25, release=1.2), 4.0)
    m.add(s.sine("G1", dur=5.0, amp=0.18, attack=0.6, release=2.4), 7.0)
    # title: statement
    for t, n, pan in [(0.30, "D5", -0.2), (0.62, "A5", 0.1), (0.94, "F#5", -0.1), (1.26, "E5", 0.15)]:
        m.add(s.bell(n, dur=2.4, amp=0.26, decay=1.1), t, pan)
    # question: answer phrase, left open on E6
    for t, n, pan in [(1.40, "B4", 0.2), (1.72, "D5", -0.1), (2.04, "F#5", 0.15), (2.36, "A5", -0.15)]:
        m.add(s.bell(n, dur=2.2, amp=0.22, decay=0.9), t, pan)
    m.add(s.bell("E6", dur=3.2, amp=0.18, decay=1.6, bright=0.7), 2.70, 0.0)
    # grid: a low bell under the bass swell
    m.add(s.bell("B3", dur=3.0, amp=0.14, decay=1.4, ratio=2.0, index=1.2), 4.0, 0.0)
    # arrows: one pluck per arrow, rising and travelling left -> right
    for i, (t, n) in enumerate(zip(ARROW_T, GLISS)):
        m.add(s.pluck(n, dur=1.8, amp=0.20 - 0.006 * i, seed=100 + i, brightness=0.55), t, -0.8 + 1.6 * i / 15)
    # matrix card: soft strummed chord
    for k, n in enumerate(["D5", "F#5", "A5"]):
        m.add(s.bell(n, dur=2.6, amp=0.14, decay=1.3, bright=0.6), 6.0 + 0.03 * k, -0.3 + 0.3 * k)
    # first transformation: two quiet bells, then fade
    m.add(s.bell("G4", dur=3.0, amp=0.12, decay=1.6, ratio=2.0, index=1.0), 7.0, -0.2)
    m.add(s.bell("D5", dur=3.0, amp=0.10, decay=1.6, ratio=2.0, index=1.0), 8.0, 0.2)
    return m.render(reverb=0.38, room=2.6, fade_out=(9.5, 12.2))


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    s.write_wav(out, score())
    print(out)
