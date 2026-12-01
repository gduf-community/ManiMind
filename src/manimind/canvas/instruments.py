"""Real recorded instruments for film music: a small deterministic sampler over open sample libraries.

Libraries (downloaded once into runtime/cache/samples/, never committed):
  salamander  Salamander Grand Piano V3 (Yamaha C5, 16 velocity layers) by Alexander Holm, CC BY 3.0
              -> any published film that uses it must credit the author and licence.
  vsco2       VSCO-2 Community Edition string sections (violins, violas, cellos, solo contrabass), CC0.

Every sample is indexed by its *measured* pitch (autocorrelation, tuned to A4 = 440 Hz), not by its
file name, and the index is cached next to the samples. Notes are rendered by picking the nearest
sample (and velocity layer), resampling it to the exact pitch with a polyphase filter, trimming the
silence before the attack, and adding a natural release. Output is 48 kHz stereo, as the recording.

State: the index JSON in runtime/cache/samples/ is valid only for the downloaded library files; delete
it to rebuild. Scores live with their scene (examples/canvas/<scene>/opening_music.py).
"""

from __future__ import annotations

import json
import math
import re
from fractions import Fraction
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from .synth import SR, hz

REPO = Path(__file__).resolve().parents[3]
SAMPLES = REPO / "runtime" / "cache" / "samples"

LIBRARIES = {
    "salamander": {
        "url": "https://freepats.zenvoid.org/Piano/SalamanderGrandPiano/SalamanderGrandPiano-SFZ+FLAC-V3+20200602.tar.gz",
        "licence": "CC-BY-3.0", "credit": "Salamander Grand Piano V3 by Alexander Holm (CC BY 3.0)"},
    "vsco2": {
        "url": "https://github.com/sgossner/VSCO-2-CE (sparse: Strings/*/sus*)",
        "licence": "CC0-1.0", "credit": "VSCO-2 Community Edition by Versilian Studios (CC0)"},
}

STRING_SECTIONS = {   # instrument -> sustained (vibrato) folder
    "violins": "vsco2/Strings/Violin Section/susVib",
    "violas": "vsco2/Strings/Viola Section/susvib",
    "cellos": "vsco2/Strings/Cello Section/susvib",
    "contrabass": "vsco2/Strings/Solo Contrabass/SusVib",
}
STRING_SHORT = {      # articulation -> instrument -> folder (round-robin takes where recorded); "one" = one-shot
    "spic": {"violins": "vsco2/Strings/Violin Section/Spic", "violas": "vsco2/Strings/Viola Section/spic",
             "cellos": "vsco2/Strings/Cello Section/spic", "contrabass": "vsco2/Strings/Solo Contrabass/Spic"},
    "pizz": {"violins": "vsco2/Strings/Violin Section/Pizz", "violas": "vsco2/Strings/Viola Section/pizz",
             "cellos": "vsco2/Strings/Cello Section/pizzT", "contrabass": "vsco2/Strings/Solo Contrabass/Pizz"},
    "one": {"harp": "vsco2/Strings/Harp", "glock": "vsco2/Percussion/Glock"},
}
STRING_SECTIONS["flute"] = "vsco2/Woodwinds/Flute/susvib"   # sustained winds use the same path as strings


def _read(path: Path):
    import soundfile as sf
    data, rate = sf.read(str(path), always_2d=True, dtype="float64")
    data = data.T
    if data.shape[0] == 1:
        data = np.vstack([data, data])
    if rate != SR:
        data = _resample(data, SR / rate)
    return data[:2]


def _resample(x, ratio):
    """Stretch time by `ratio` (>1 = longer, lower) with a polyphase low-pass resampler."""
    if abs(ratio - 1) < 1e-6:
        return x
    fr = Fraction(ratio).limit_denominator(2000)
    return resample_poly(x, fr.numerator, fr.denominator, axis=-1)


def _pitch(mono, guess_hz):
    """Fundamental near `guess_hz` (octave-safe): the highest candidate whose period still correlates."""
    seg = mono[int(0.6 * SR):int(1.4 * SR)]
    if len(seg) < int(0.5 * SR):                             # short notes: the body just after the attack
        seg = mono[int(0.03 * SR):int(0.33 * SR)]
    seg = seg - seg.mean()
    n = len(seg)
    spec = np.fft.rfft(seg, 2 * n)
    ac = np.fft.irfft(spec * np.conj(spec))[:n]
    ac /= ac[0] + 1e-12
    best = None
    for k in (24, 12, 0, -12, -24):                         # high to low: first good one is the fundamental
        f = guess_hz * 2 ** (k / 12)
        lag = SR / f
        lo, hi = int(lag * 0.94), int(math.ceil(lag * 1.06))
        if hi >= n or lo < 8:
            continue
        i = lo + int(np.argmax(ac[lo:hi]))
        if ac[i] > 0.75:
            a, b, c = ac[i - 1], ac[i], ac[i + 1]
            d = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)     # parabolic peak refine
            d = d if abs(d) <= 1 else 0.0                    # a flat or odd peak: keep the integer lag
            best = SR / (i + d)
            break
    return best


def _onset(x, floor_db=-42.0):
    """First sample where the envelope rises above `floor_db` below the peak (minus 4 ms)."""
    env = np.abs(x).max(axis=0)
    thr = env.max() * 10 ** (floor_db / 20)
    idx = int(np.argmax(env > thr))
    return max(0, idx - int(0.004 * SR))


def _name_hz(name):
    m = re.search(r"([A-Ga-g][#b]?)(-?\d)", name)
    return hz(m.group(1).upper() + m.group(2)) if m else None


@lru_cache(maxsize=None)
def string_index(instrument: str, art: str = "sus"):
    """[(midi_float, layer, take, path)] for one string section and articulation ("sus", "spic", "pizz"),
    by measured pitch (cached JSON)."""
    folder = SAMPLES / (STRING_SECTIONS[instrument] if art == "sus" else STRING_SHORT[art][instrument])
    cache = SAMPLES / f"index-{instrument}-{art}.json"
    if cache.is_file():
        rows = [tuple(r) for r in json.loads(cache.read_text())]
        if rows and len(rows[0]) == 4:
            return rows
    measured = []
    for path in sorted(folder.glob("*.wav")):
        guess = _name_hz(path.stem.split("_", 1)[1] if "_" in path.stem else path.stem)
        lm, rm = re.search(r"_v(\d)", path.stem), re.search(r"_(?:RR|rr)(\d)", path.stem)
        if guess is None:
            continue
        x = _read(path)
        f = _pitch(x[:, _onset(x):].mean(axis=0), guess)
        named = 69 + 12 * math.log2(guess / 440)
        measured.append((named, None if f is None else 69 + 12 * math.log2(f / 440), int(lm.group(1)) if lm else 1,
                         int(rm.group(1)) if rm else 1, str(path.relative_to(SAMPLES))))
    # The octave comes from the library's naming convention (one shift for the whole folder, by majority);
    # the measurement only supplies the fine tuning, and is ignored where it is implausible (> 40 cents).
    shifts = [round(m - n) for n, m, *_ in measured if m is not None]
    shift = max(set(shifts), key=shifts.count)
    rows = []
    for named, m, layer, take, rel in measured:
        expect = named + shift
        fine = 0.0 if m is None else (m - expect) - 12 * round((m - expect) / 12)
        rows.append((expect + (fine if abs(fine) <= 0.4 else 0.0), layer, take, rel))
    if not rows:
        raise FileNotFoundError(f"no samples for {instrument} in {folder}; download the libraries first")
    cache.write_text(json.dumps(rows, indent=0))
    return rows


def _nearest(rows, layer, target, take=1):
    cand = [r for r in rows if r[1] == layer]
    best = min(abs(r[0] - target) for r in cand)
    near = sorted((r for r in cand if abs(r[0] - target) - best < 0.3), key=lambda r: (r[2], r[3]))
    return near[(take - 1) % len(near)]


@lru_cache(maxsize=256)
def _load(rel: str):
    x = _read(SAMPLES / rel)
    return x[:, _onset(x):]


def _midi(note):
    return 69 + 12 * math.log2(hz(note) / 440)


def bowed(instrument, note, dur, dyn=0.5, fade_in=0.0, release=0.4):
    """A sustained note by a real string section; `dyn` 0..1 crossfades the soft and loud recordings.

    Returns a (2, n) stereo array: `dur` seconds of bowing then a `release`-second bow lift.
    """
    target = _midi(note)
    rows = string_index(instrument)
    layers = sorted({r[1] for r in rows})
    soft, loud = layers[0], layers[-1]
    n = int(round((dur + release) * SR))
    out = np.zeros((2, n))
    for layer, w in ((soft, 1 - dyn), (loud, dyn)) if soft != loud else ((soft, 1.0),):
        if w <= 0:
            continue
        m, _, _, rel = _nearest(rows, layer, target)
        x = _resample(_load(rel), 2 ** ((m - target) / 12))
        x = x[:, :n]
        if x.shape[1] < n:                                  # longer than the recording: hold its last second
            x = np.pad(x, ((0, 0), (0, n - x.shape[1])))
        out += w * x
    t = np.arange(n) / SR
    shape = np.where(t > dur, np.exp(-(t - dur) / (release / 3)), 1.0)
    if fade_in > 0:
        k = np.clip(t / fade_in, 0, 1)
        shape *= k * k * (3 - 2 * k)
    shape[-int(0.01 * SR):] *= np.linspace(1, 0, int(0.01 * SR))
    return out * shape


def short(instrument, note, dyn=0.6, length=0.25, take=1, art="spic"):
    """A short or one-shot note — spiccato ("spic"), pizzicato ("pizz"), or a let-ring instrument such as harp
    or glockenspiel ("one") — from real recordings: soft/loud layers crossfaded by `dyn`, alternating recorded
    takes by `take` (1, 2, ...), cut to `length` s with a 25 ms fade."""
    target = _midi(note)
    rows = string_index(instrument, art)
    layers = sorted({r[1] for r in rows})
    soft, loud = layers[0], layers[-1]
    n = int(round(length * SR))
    out = np.zeros((2, n))
    for layer, w in ((soft, 1 - dyn), (loud, dyn)) if soft != loud else ((soft, 1.0),):
        if w <= 0:
            continue
        m, _, _, rel = _nearest(rows, layer, target, take)
        x = _resample(_load(rel), 2 ** ((m - target) / 12))[:, :n]
        out[:, :x.shape[1]] += w * x
    k = int(0.025 * SR)
    out[:, -k:] *= np.linspace(1, 0, k) ** 2
    return out


# ---- piano (Salamander SFZ) ----
@lru_cache(maxsize=1)
def piano_regions():
    """Parse the Salamander SFZ into region dicts: lokey, hikey, center, lovel, hivel, veltrack, volume_db,
    trigger ("attack" | "release"), path (relative to SAMPLES). Pedal/CC-only groups are skipped."""
    sfz = sorted((SAMPLES / "salamander").glob("**/*.sfz"), key=lambda q: ("Retuned" in q.name, q.name))
    root = sfz[0]
    text = re.sub(r"//.*", "", root.read_text(errors="ignore"))
    regions, group, default_path = [], {}, ""
    for header, body in re.findall(r"<(\w+)>([^<]*)", text):
        opts = {k: v.strip() for k, v in re.findall(r"(\w+)=(.+?)(?=\s+\w+=|\s*$)", body.strip(), flags=re.S)}
        if header == "control":
            default_path = opts.get("default_path", "").strip().replace("\\", "/")
        elif header == "group":
            group = opts
        elif header == "region":
            o = {**group, **opts}
            if "sample" not in o or "on_locc64" in o or int(o.get("hikey", 0)) < 0:
                continue
            key = int(o.get("pitch_keycenter", o.get("key", 60)))        # SFZ default keycenter is 60
            regions.append({
                "lokey": int(o.get("lokey", o.get("key", key))), "hikey": int(o.get("hikey", o.get("key", key))),
                "center": key, "lovel": int(o.get("lovel", 1)), "hivel": int(o.get("hivel", 127)),
                "veltrack": float(o.get("amp_veltrack", 100)) / 100, "volume_db": float(o.get("volume", 0)),
                "keytrack": float(o.get("pitch_keytrack", 100)) / 100, "trigger": o.get("trigger", "attack"),
                "path": str((root.parent / default_path / o["sample"].replace("\\", "/")).relative_to(SAMPLES))})
    return regions


def _pick(trigger, key, v):
    regs = [r for r in piano_regions() if r["trigger"] == trigger]
    hit = [r for r in regs if r["lokey"] <= key <= r["hikey"] and r["lovel"] <= v <= r["hivel"]]
    return hit[0] if hit else min(regs, key=lambda r: (abs(r["center"] - key), abs((r["lovel"] + r["hivel"]) / 2 - v)))


_TUNING = {}


def _cents(path, center):
    """Measured deviation (cents) of a piano sample from equal temperament at A4 = 440 Hz; cached on disk,
    so the piano sits exactly in tune with the strings (the recording is stretch-tuned, up to ~+15 c)."""
    cache = SAMPLES / "index-piano-tuning.json"
    if not _TUNING and cache.is_file():
        _TUNING.update(json.loads(cache.read_text()))
    if path not in _TUNING:
        f = _pitch(_load(path).mean(axis=0), 440 * 2 ** ((center - 69) / 12))
        _TUNING[path] = 0.0 if f is None else 1200 * math.log2(f / (440 * 2 ** ((center - 69) / 12)))
        cache.write_text(json.dumps(_TUNING, indent=0, sort_keys=True))
    return _TUNING[path]


def _velgain(r, v):
    """SFZ amp_veltrack with the default velocity curve: gain = (1 - track) + track * (v / 127)^2."""
    return ((1 - r["veltrack"]) + r["veltrack"] * (v / 127) ** 2) * 10 ** (r["volume_db"] / 20)


def piano(note, dur=1.0, vel=0.6, damper=0.16, release_noise=True):
    """A grand-piano note: the recorded velocity layer for `vel` (0..1 -> MIDI 1..127), pitched exactly,
    held `dur` seconds; then the damper falls (decay `damper` s) with the recorded damper/key-release sound.
    Stereo (2, n)."""
    target = _midi(note)
    key = int(round(target))
    v = int(np.clip(round(1 + vel * 126), 1, 127))
    r = _pick("attack", key, v)
    x = _resample(_load(r["path"]), 2 ** ((r["center"] - target) / 12 + _cents(r["path"], r["center"]) / 1200))
    n = int(round((dur + damper * 5) * SR))
    x = x[:, :n]
    if x.shape[1] < n:
        x = np.pad(x, ((0, 0), (0, n - x.shape[1])))
    t = np.arange(n) / SR
    tau = damper if key < 89 else 1.5                         # the top strings have no dampers
    shape = np.where(t > dur, np.exp(-(t - dur) / tau), 1.0)
    shape[-int(0.005 * SR):] *= np.linspace(1, 0, int(0.005 * SR))
    out = x * shape * _velgain(r, v)
    if release_noise and key < 89:
        rr = _pick("release", key, v)
        y = _load(rr["path"])
        if rr["keytrack"] > 0:
            y = _resample(y, 2 ** ((rr["center"] - target) / 12))
        i = int(round(dur * SR))
        y = y[:, : max(0, n - i)] * _velgain(rr, v) * 0.5
        out[:, i:i + y.shape[1]] += y
    return 0.5 * out


def credits(used=("salamander", "vsco2")):
    return [LIBRARIES[k]["credit"] for k in used]
