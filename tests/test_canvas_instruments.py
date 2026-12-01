"""Sampler plumbing that does not need the downloaded libraries: pitch measurement, onset trimming, SFZ parsing."""

import math

import numpy as np

from manimind.canvas import instruments as ins
from manimind.canvas.synth import SR


def _tone(f, dur=2.0, harmonics=8):
    t = np.arange(int(dur * SR)) / SR
    return sum(np.sin(2 * math.pi * f * h * t) / h for h in range(1, harmonics + 1))


def test_pitch_is_octave_safe_and_cent_accurate():
    for f in (61.7, 146.83, 440.0, 1174.66):
        for guess in (f, f / 2, f * 2):                     # file names may be an octave off
            got = ins._pitch(_tone(f), guess)
            assert got is not None
            assert abs(1200 * math.log2(got / f)) < 3, (f, guess, got)


def test_onset_trims_leading_silence():
    x = np.zeros((2, SR))
    x[:, 12000:] = 0.5 * np.sin(np.arange(SR - 12000) / 10)
    i = ins._onset(x)
    assert 12000 - int(0.006 * SR) <= i <= 12000


def test_sfz_regions_parse(tmp_path, monkeypatch):
    lib = tmp_path / "salamander" / "Salamander"
    lib.mkdir(parents=True)
    (lib / "Salamander Grand Piano V3.sfz").write_text(
        "<control> default_path=48khz24bit\\\n"
        "<group> amp_velcurve_127=1 lovel=1 hivel=26\n"
        "<region> sample=A0v1.flac lokey=21 hikey=22 pitch_keycenter=21\n"
        "<group> trigger=release lovel=1 hivel=127\n"
        "<region> sample=rel1.flac lokey=21 hikey=21\n"
        "<group> lovel=27 hivel=127\n"
        "<region> sample=C4v9.flac lokey=59 hikey=61\n")
    monkeypatch.setattr(ins, "SAMPLES", tmp_path)
    ins.piano_regions.cache_clear()
    try:
        regs = ins.piano_regions()
    finally:
        ins.piano_regions.cache_clear()
    assert [(r["lokey"], r["hikey"], r["center"], r["lovel"], r["hivel"], r["trigger"], r["path"]) for r in regs] == [
        (21, 22, 21, 1, 26, "attack", "salamander/Salamander/48khz24bit/A0v1.flac"),
        (21, 21, 60, 1, 127, "release", "salamander/Salamander/48khz24bit/rel1.flac"),
        (59, 61, 60, 27, 127, "attack", "salamander/Salamander/48khz24bit/C4v9.flac")]   # SFZ default keycenter 60
