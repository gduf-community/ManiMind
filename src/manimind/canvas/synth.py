"""A small deterministic synthesizer for original film music (numpy/scipy only, no samples, no models).

Voices: modelled piano and bowed strings (for classical writing), plus FM bell/celesta, Karplus-Strong
pluck, detuned additive pad and sine bass. A seeded noise-tail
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


def _midi(note):
    return 69 + 12 * math.log2(hz(note) / 440.0)


def piano(note, dur=1.0, vel=0.6, tail=0.35):
    """Modelled piano tone: stiff-string (inharmonic) partials, hammer-position comb, two detuned unison
    strings that beat slowly, two-stage decay (prompt sound + aftersound), a short hammer knock, and the
    damper falling `dur` seconds after the key goes down. `vel` 0..1 sets loudness and brightness."""
    f0, midi = hz(note), _midi(note)
    t = _t(dur + tail)
    B = 8e-5 * 2 ** ((midi - 48) / 12 * 0.9)               # inharmonicity grows up the keyboard
    tau0 = float(np.clip(4.5 * (262 / f0) ** 0.65, 0.6, 14))
    bright = 4 + 12 * vel
    out = np.zeros_like(t)
    norm = 0.0
    n = 1
    while True:
        fn = n * f0 * math.sqrt(1 + B * n * n)
        if fn > 11000 or n > 40:
            break
        a = math.exp(-(n - 1) / bright) / n ** 0.6 * (abs(math.sin(math.pi * n / 8.3)) + 0.12)
        taun = tau0 / (1 + 0.09 * n + 0.004 * n * n)
        env = 0.62 * np.exp(-t / (0.22 * taun)) + 0.38 * np.exp(-t / taun)
        ph = 2 * math.pi * ((n * 0.6180339) % 1)
        for d in (-0.00022, 0.00022):                        # ~0.4 cent each way: slow unison beating
            out += 0.5 * a * env * np.sin(2 * math.pi * fn * (1 + d * (1 + 0.1 * n)) * t + ph)
        norm += a * a
        n += 1
    out /= math.sqrt(norm) + 1e-9
    rng = np.random.default_rng(int(midi * 100 + vel * 1000))
    knock = rng.normal(0, 1, len(t)) * np.exp(-t / 0.004)
    knock = np.convolve(knock, np.ones(10) / 10, mode="same")
    out += 0.05 * vel * knock
    damp = np.where(t > dur, np.exp(-(t - dur) / (0.09 if midi < 90 else 0.6)), 1.0)
    return 0.30 * vel ** 1.5 * out * damp * envelope(len(t), attack=0.0015, release=0.03)


def _body(f):
    """Rough violin-family body response: low wood resonance, nasal mid, bridge hill, and air roll-off."""
    return (0.55 + 0.8 * np.exp(-((f - 450) / 230) ** 2) + 0.35 * np.exp(-((f - 1100) / 380) ** 2)
            + 0.6 * np.exp(-((f - 2800) / 850) ** 2)) / np.sqrt(1 + (f / 3600) ** 4)


def bowed(note, dur=2.0, amp=0.08, attack=0.25, release=0.45, vibrato=0.0032, players=3, seed=0, swell=0.0):
    """A string section on one note: `players` slightly detuned bowed (saw-like) voices with delayed vibrato,
    a body filter and a little bow noise. `swell` > 0 adds a crescendo over the note (messa di voce)."""
    f0 = hz(note)
    t = _t(dur + release)
    rng = np.random.default_rng(seed)
    out = np.zeros_like(t)
    nmax = max(1, int(9000 / f0))
    k = np.arange(1, nmax + 1)
    gains = _body(k * f0) / k * np.exp(-k / 30)
    for v in range(players):
        det = rng.uniform(-0.0018, 0.0018)
        rate, vph = rng.uniform(5.0, 6.1), rng.uniform(0, 2 * math.pi)
        onset = np.clip((t - 0.18 - 0.1 * rng.uniform()) / 0.45, 0, 1)
        inst = f0 * (1 + det) * (1 + vibrato * onset * np.sin(2 * math.pi * rate * t + vph)
                                 + 0.0006 * np.sin(2 * math.pi * (0.27 + 0.11 * v) * t + v))
        phase = 2 * math.pi * np.cumsum(inst) / SR + rng.uniform(0, 2 * math.pi)
        for n, g in zip(k, gains):
            out += g * np.sin(n * phase + 1.7 * n * v)
    out /= np.abs(out).max() + 1e-9
    hiss = np.convolve(rng.normal(0, 1, len(t)), [1, -1], mode="same") * 0.01
    shape = envelope(len(t), attack=attack, release=release)
    shape = shape * shape * (3 - 2 * shape)                 # bowed attack/release: smoothstep, no corner
    if swell:
        shape = shape * (1 - swell + swell * np.sin(np.pi * np.clip(t / (dur + release), 0, 1)))
    return amp * (out + hiss) * shape


class Mix:
    """A stereo bus: place mono sounds at times with a pan, then reverb and write."""

    def __init__(self, duration):
        self.n = int(round(duration * SR))
        self.dry = np.zeros((2, self.n))

    def add(self, sound, at, pan=0.0, gain=1.0):
        """Mono sounds are panned (equal power); stereo (2, n) recordings keep their image and `pan` balances."""
        i = int(round(at * SR))
        if i >= self.n:
            return
        if i < 0:
            sound = sound[..., -i:]
            i = 0
        left, right = math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)   # equal-power pan
        if np.ndim(sound) == 2:
            s = sound[:, : self.n - i] * gain
            self.dry[0, i:i + s.shape[1]] += math.sqrt(2) * left * s[0]
            self.dry[1, i:i + s.shape[1]] += math.sqrt(2) * right * s[1]
            return
        s = sound[: self.n - i] * gain
        self.dry[0, i:i + len(s)] += left * s
        self.dry[1, i:i + len(s)] += right * s

    def render(self, reverb=0.35, room=2.4, predelay=0.02, seed=11, fade_out=None, soft_clip=True):
        """Dry + seeded hall reverb (decorrelated L/R); optional fade-out window (start, end) in s.

        The hall: sparse early reflections, then a noise tail whose highs die about twice as fast as its
        lows (air and wall absorption), so the room sounds like a room rather than a flat hiss.
        """
        from scipy.signal import butter, sosfilt
        rng = np.random.default_rng(seed)
        m = int(room * SR)
        t = np.arange(m) / SR
        lo_sos, hi_sos = butter(2, 1800, "low", fs=SR, output="sos"), butter(2, 1800, "high", fs=SR, output="sos")
        wet = np.zeros_like(self.dry)
        for ch in range(2):
            noise = rng.normal(0, 1, m)
            ir = sosfilt(lo_sos, noise) * np.exp(-t / (room / 6.9)) + 0.6 * sosfilt(hi_sos, noise) * np.exp(-t / (room / 13.8))
            ir *= np.clip(t / 0.06, 0, 1)                        # the dense tail builds up after the early part
            for _ in range(10):                                   # early reflections, 7..60 ms
                k = int(rng.uniform(0.007, 0.06) * SR)
                ir[k] += rng.uniform(0.6, 1.4) * (1 - k / (0.08 * SR)) * 3
            ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
            wet[ch] = fftconvolve(self.dry[ch], ir)[: self.n]
        wet *= np.abs(self.dry).max() / (np.abs(wet).max() + 1e-9)
        out = (1 - reverb) * self.dry + reverb * wet
        if fade_out:
            a, b = (int(x * SR) for x in fade_out)
            g = np.ones(self.n)
            g[a:b] = 0.5 * (1 + np.cos(np.linspace(0, math.pi, b - a)))
            g[b:] = 0
            out *= g
        return np.tanh(out * 1.1) / 1.1 if soft_clip else out   # gentle soft clip, no hard clipping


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
