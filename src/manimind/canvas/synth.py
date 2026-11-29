"""A small deterministic synthesizer for original film music (numpy/scipy only, no samples, no models).

Voices: FM bell/celesta, Karplus-Strong pluck, detuned additive pad, sine bass. A seeded noise-tail
convolution reverb glues them. Everything is a pure function of its arguments and the seed, so the
same score always renders the same samples.

State: none persistent. Scores live with their scene (e.g. examples/canvas/<scene>/opening_music.py) and
write a WAV into an outputs/ attempt; the WAV is valid only for that score and this module's code.
"""

from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np
from scipy.signal import fftconvolve

SR = 48000


def hz(note: str | int) -> float:
    """MIDI number or name like 'D5', 'F#4', 'Bb3' -> frequency (A4 = 440 Hz)."""
    if isinstance(note, (int, float)):
        midi = note
    else:
        names = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
        pc = names[note[0].upper()]
        rest = note[1:]
        while rest and rest[0] in "#b":
            pc += 1 if rest[0] == "#" else -1
            rest = rest[1:]
        midi = 12 * (int(rest) + 1) + pc
    return 440.0 * 2 ** ((midi - 69) / 12)


def _t(dur):
    return np.arange(int(round(dur * SR))) / SR


def envelope(n, attack=0.005, decay=0.0, sustain=1.0, release=0.05):
    """Linear attack, exponential-ish decay to sustain, release at the end; n samples."""
    t = np.arange(n) / SR
    dur = n / SR
    env = np.ones(n)
    a = t < attack
    env[a] = t[a] / max(attack, 1e-6)
    if decay > 0:
        d = (t >= attack)
        env[d] = sustain + (1 - sustain) * np.exp(-(t[d] - attack) / decay)
    rel = t > dur - release
    env[rel] *= np.clip((dur - t[rel]) / max(release, 1e-6), 0, 1)
    return env


def bell(note, dur=2.0, amp=0.3, ratio=4.0, index=1.4, decay=0.9, bright=1.0):
    """FM celesta-like bell: harmonic modulator (`ratio` 4) whose index decays faster than the tone.

    Inharmonic ratios such as 3.5 or 1.4 give a metallic clang; integer ratios stay sweet and pitched.
    """
    f = hz(note)
    t = _t(dur)
    idx = index * bright * np.exp(-t / (decay * 0.35))
    mod = np.sin(2 * math.pi * f * ratio * t)
    tone = np.sin(2 * math.pi * f * t + idx * mod)
    tone += 0.25 * np.sin(2 * math.pi * 2 * f * t) * np.exp(-t / (decay * 0.5))   # a soft octave partial
    return amp * tone * np.exp(-t / decay) * envelope(len(t), attack=0.003, release=0.05)


def pluck(note, dur=1.6, amp=0.3, damping=0.996, seed=0, brightness=0.6):
    """Karplus-Strong plucked string; `brightness` low-passes the initial noise burst."""
    f = hz(note)
    n = int(round(dur * SR))
    period = max(2, int(round(SR / f)))
    rng = np.random.default_rng(seed)
    burst = rng.uniform(-1, 1, period)
    for _ in range(int((1 - brightness) * 6)):          # soften the attack
        burst = 0.5 * (burst + np.roll(burst, 1))
    out = np.zeros(n)
    buf = burst.copy()
    for i in range(n):
        j = i % period
        out[i] = buf[j]
        buf[j] = damping * 0.5 * (buf[j] + buf[(j + 1) % period])
    out -= out.mean()
    return amp * out / (np.abs(out).max() + 1e-9) * envelope(n, attack=0.002, release=0.08)


def pad(notes, dur=4.0, amp=0.12, attack=1.2, release=1.5, detune=0.006, harmonics=10, warmth=1.6):
    """Soft chord: each note is 3 slightly detuned additive saw-like voices with rolled-off harmonics."""
    t = _t(dur)
    out = np.zeros_like(t)
    for k, note in enumerate(notes):
        f0 = hz(note)
        for d in (-detune, 0.0, detune):
            f = f0 * (1 + d)
            phase = 2 * math.pi * ((k * 0.37 + d * 50) % 1)
            for h in range(1, harmonics + 1):
                out += np.sin(2 * math.pi * f * h * t + phase * h) / h ** warmth
    out /= np.abs(out).max() + 1e-9
    slow = 1 + 0.08 * np.sin(2 * math.pi * 0.23 * t)        # gentle movement
    return amp * out * slow * envelope(len(t), attack=attack, release=release)


def sine(note, dur=3.0, amp=0.25, attack=0.4, release=1.2):
    t = _t(dur)
    f = hz(note)
    tone = np.sin(2 * math.pi * f * t) + 0.12 * np.sin(2 * math.pi * 2 * f * t)
    return amp * tone * envelope(len(t), attack=attack, release=release)


class Mix:
    """A stereo bus: place mono sounds at times with a pan, then reverb and write."""

    def __init__(self, duration):
        self.n = int(round(duration * SR))
        self.dry = np.zeros((2, self.n))

    def add(self, sound, at, pan=0.0, gain=1.0):
        i = int(round(at * SR))
        if i >= self.n:
            return
        s = sound[: self.n - i] * gain
        left, right = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)   # equal-power pan
        self.dry[0, i:i + len(s)] += left * s
        self.dry[1, i:i + len(s)] += right * s

    def render(self, reverb=0.35, room=2.4, predelay=0.02, seed=11, fade_out=None):
        """Dry + seeded noise-tail reverb (decorrelated L/R); optional fade-out window (start, end) in s."""
        rng = np.random.default_rng(seed)
        m = int(room * SR)
        tail = np.exp(-np.arange(m) / (room * SR / 6.9))      # -60 dB at `room` seconds
        wet = np.zeros_like(self.dry)
        for ch in range(2):
            ir = rng.normal(0, 1, m) * tail
            ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
            ir = np.convolve(ir, np.ones(8) / 8, mode="same")   # darken the tail a little
            wet[ch] = fftconvolve(self.dry[ch], ir)[: self.n]
        wet *= np.abs(self.dry).max() / (np.abs(wet).max() + 1e-9)
        out = (1 - reverb) * self.dry + reverb * wet
        if fade_out:
            a, b = (int(x * SR) for x in fade_out)
            g = np.ones(self.n)
            g[a:b] = 0.5 * (1 + np.cos(np.linspace(0, math.pi, b - a)))
            g[b:] = 0
            out *= g
        return np.tanh(out * 1.1) / 1.1                       # gentle soft clip, no hard clipping


def write_wav(path: Path, stereo: np.ndarray, peak_dbfs=-3.0):
    """Normalise to `peak_dbfs` (one constant gain) and write 48 kHz 16-bit stereo."""
    peak = np.abs(stereo).max() + 1e-12
    scaled = stereo * (10 ** (peak_dbfs / 20) / peak)
    data = (np.clip(scaled, -1, 1) * 32767).astype("<i2").T.copy()
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    return path
