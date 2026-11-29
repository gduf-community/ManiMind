"""Render a ManiMind Canvas scene with the pinned HyperFrames CLI and keep a receipt.

    python -m manimind.canvas.render SCENE_DIR --out NEW_DIR [--audio AUDIO.json] [--check 12:13]
    python -m manimind.canvas.render SCENE_DIR --out NEW_DIR --stills 2.0,7.5,12   # a few PNG frames only
    python -m manimind.canvas.render SCENE_DIR --preview                            # HyperFrames live studio

Steps: assemble a silent HyperFrames project (project.py) -> ``hyperframes lint`` -> ``hyperframes
render`` the picture -> mix the voice under the constant-gain rule and copy the video stream into
NEW_DIR/film.mp4 (voice.py) -> optional determinism check -> NEW_DIR/receipt.json.

Pinned and recorded: HyperFrames/GSAP/KaTeX versions (tools/hyperframes/package-lock.json), the
browser executable and its version, FFmpeg, every input file hash. HyperFrames telemetry, update
checks and auto-installs are switched off through its own environment variables for every call.

Determinism check: builds a silent project showing only the given span (same scene code, same film
times), renders it twice as PNG frames, once with one worker and once with three (frames then render
in a different order), and requires byte-identical frames.

State: NEW_DIR is create-only derived output (writer: this command; readers: reviewers, publishers);
the receipt is valid only for the exact inputs it lists. A failed run keeps its evidence; rerun into
a new directory instead of overwriting.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import glob
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from . import project, voice

REPO = project.REPO
TOOLS = project.TOOLS
CLI = TOOLS / "node_modules/hyperframes/bin/hyperframes.mjs"
DEFAULT_BROWSER = "~/Library/Caches/ms-playwright/chromium_headless_shell-1234/*/chrome-headless-shell"
QUIET_ENV = {"DO_NOT_TRACK": "1", "HYPERFRAMES_NO_TELEMETRY": "1", "HYPERFRAMES_NO_UPDATE_CHECK": "1",
             "HYPERFRAMES_NO_AUTO_INSTALL": "1", "HYPERFRAMES_NO_OPTIONAL_INSTALL": "1",
             "HYPERFRAMES_NO_CAPTURE_DOTENV": "1"}


def browser_path() -> Path:
    """The pinned headless browser: MANIMIND_CANVAS_BROWSER, else the cached chrome-headless-shell."""
    explicit = os.environ.get("MANIMIND_CANVAS_BROWSER")
    hits = [Path(explicit)] if explicit else [Path(p) for p in glob.glob(os.path.expanduser(DEFAULT_BROWSER))]
    hits = [p for p in hits if p.is_file()]
    if not hits:
        raise FileNotFoundError("Pinned browser not found; set MANIMIND_CANVAS_BROWSER to a chrome-headless-shell")
    return hits[0]


def environment(browser: Path) -> dict:
    env = dict(os.environ, **QUIET_ENV, HYPERFRAMES_BROWSER_PATH=str(browser))
    ffmpeg_dir = REPO / "manimgl_env/bin"
    if (ffmpeg_dir / "ffmpeg").exists():
        env["PATH"] = f"{ffmpeg_dir}{os.pathsep}{env.get('PATH', '')}"
        # HyperFrames resolves the encoder from these first; PATH alone was not honoured.
        env["FFMPEG_PATH"] = env["HYPERFRAMES_FFMPEG_PATH"] = str((ffmpeg_dir / "ffmpeg").resolve())
        env["FFPROBE_PATH"] = str((ffmpeg_dir / "ffprobe").resolve())
    return env


def node() -> str:
    for candidate in (os.environ.get("MANIMIND_NODE"), "node"):
        if not candidate:
            continue
        try:
            out = subprocess.run([candidate, "--version"], capture_output=True, text=True, check=True).stdout
        except (OSError, subprocess.CalledProcessError):
            continue
        if int(out.strip().lstrip("v").split(".")[0]) >= 22:
            return candidate
    raise RuntimeError("Node.js >= 22 is required (set MANIMIND_NODE to its path)")


def hyperframes(args, env, log: Path):
    """Run the pinned CLI from the attempt directory, so it never reads the repository's .env."""
    cmd = [node(), str(CLI), *(str(Path(a).resolve()) if isinstance(a, Path) else a for a in args)]
    with open(log, "ab") as out:
        out.write(("$ " + " ".join(cmd[1:]) + "\n").encode())
        out.flush()
        result = subprocess.run(cmd, env=env, stdout=out, stderr=subprocess.STDOUT, cwd=log.parent)
    if result.returncode:
        raise RuntimeError(f"hyperframes {args[0]} failed ({result.returncode}); see {log}")


def versions(browser: Path, env) -> dict:
    lock = json.loads((TOOLS / "package-lock.json").read_text(encoding="utf-8"))["packages"]
    browser_version = subprocess.run([str(browser), "--version"], capture_output=True, text=True).stdout.strip()
    ffmpeg = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True, env=env).stdout.split("\n")[0]
    return {"hyperframes": lock["node_modules/hyperframes"]["version"], "gsap": lock["node_modules/gsap"]["version"],
            "katex": lock["node_modules/katex"]["version"], "package_lock_sha256": project.sha256(TOOLS / "package-lock.json"),
            "browser": str(browser), "browser_version": browser_version, "ffmpeg": ffmpeg}


def frames_digest(directory: Path) -> dict:
    return {str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.rglob("*.png"))}


def check_determinism(scene_dir, span: str, out: Path, env, log: Path, fps: int = 30) -> dict:
    """Render one span of the film twice as PNG frames (1 worker, then 3) and compare bytes."""
    start, end = (float(x) for x in span.split(":"))
    project.assemble(scene_dir, out / "determinism-project", span=(start, end))
    runs = {}
    for name, workers in (("one-worker", "1"), ("parallel", "3")):
        target = out / f"determinism-{name}"
        hyperframes(["render", out / "determinism-project", "--format", "png-sequence", "--workers", workers,
                     "--fps", str(fps), "-o", target, "--quiet"], env, log)
        runs[name] = frames_digest(target)
    a, b = runs["one-worker"], runs["parallel"]
    differing = sorted(k for k in a if a.get(k) != b.get(k))
    return {"span": [start, end], "frames": len(a), "identical": bool(a) and a.keys() == b.keys() and not differing,
            "differing_frames": differing[:20]}


def render(scene_dir, out, audio=None, check=None, fps=30, span=None) -> dict:
    """Render the film (or only ``span`` = (start, end) seconds of it) with voice and music.

    Voice: whole takes, one constant gain to a loudness target (voice.mix). Music: scene.json ``music`` =
    [{"src", "start", "gain_db"}], placed with its own constant gain under the voice (voice.place).
    """
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    log = out / "hyperframes.log"
    browser = browser_path()
    env = environment(browser)
    scene = project.read_scene(Path(scene_dir))
    start, end = span or (0.0, float(scene["duration"]))
    duration = round(end - start, 3)
    shift = lambda rows: [{**r, "start": float(r["start"]) - start} for r in rows]  # noqa: E731
    tracks = shift(project.resolve_audio(scene, audio))
    music = shift(project.resolve_audio({"audio": scene.get("music", [])}))
    manifest = project.assemble(scene_dir, out / "project", span=span)
    receipt = {"schema_version": 1, "writer": "manimind.canvas.render", "consumers": ["reviewer", "publisher"],
               "lifecycle": "This render attempt only", "invalidation": "Any listed input, version or browser change",
               "started_at": datetime.now(timezone.utc).isoformat(), "versions": versions(browser, env),
               "inputs": manifest, "fps": fps, "span": [start, end],
               "audio": [{**t, "source": str(t["source"])} for t in tracks],
               "music": [{**t, "source": str(t["source"])} for t in music]}
    hyperframes(["lint", out / "project"], env, log)
    picture = out / ("picture.mp4" if tracks or music else "film.mp4")
    hyperframes(["render", out / "project", "--fps", str(fps), "--quality", "looks", "-o", picture, "--quiet"], env, log)
    receipt["picture"] = {"path": str(picture), "sha256": project.sha256(picture)}
    if tracks or music:
        voice_wav = music_wav = None
        if tracks:
            if span:   # a span may cut through takes: place them as they are, without the whole-take check
                voice_wav = voice.place(tracks, duration, out / "voice.wav", env)
            else:
                receipt["voice"] = voice.mix(tracks, duration, out / "voice.wav", env)
                voice_wav = out / "voice.wav"
        if music:
            music_wav = voice.place(music, duration, out / "music.wav", env, channels=2)
            receipt["music_loudness"] = voice.loudness(music_wav, env)
        voice.combine(voice_wav, music_wav, out / "mix.wav", env)
        receipt["mix_loudness"] = voice.loudness(out / "mix.wav", env)
        voice.mux(picture, out / "mix.wav", out / "film.mp4", env)
    receipt["film"] = {"path": str(out / "film.mp4"), "sha256": project.sha256(out / "film.mp4")}
    if check:
        receipt["determinism"] = check_determinism(scene_dir, check, out, env, log, fps)
    receipt["finished_at"] = datetime.now(timezone.utc).isoformat()
    (out / "receipt.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=1), encoding="utf-8")
    if check and not receipt["determinism"]["identical"]:
        raise RuntimeError(f"Determinism check failed: {receipt['determinism']['differing_frames']}")
    return receipt


def stills(scene_dir, out, times, fps=30) -> list:
    """Render single frames at film times ``times`` (seconds) as PNGs, without rendering the film.

    Each frame is a one-frame span project rendered by HyperFrames, so it is exactly what the film shows.
    """
    import shutil
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    browser = browser_path()
    env = environment(browser)
    duration = float(project.read_scene(Path(scene_dir))["duration"])
    log = out / "hyperframes.log"
    written = []
    frames = sorted({min(max(0, round(float(t) * fps)), round(duration * fps) - 1) for t in times})
    for index in frames:
        start = index / fps
        tmp = out / f".still-{start:07.3f}"
        if tmp.exists():
            shutil.rmtree(tmp)
        project.assemble(scene_dir, tmp / "project", span=(start, start + 1.0 / fps))
        hyperframes(["render", tmp / "project", "--format", "png-sequence", "--workers", "1", "--fps", str(fps),
                     "-o", tmp / "frames", "--quiet"], env, log)
        frame = sorted((tmp / "frames").rglob("*.png"))[0]
        target = out / f"t{start:07.3f}-f{index:05d}.png"
        shutil.move(str(frame), target)
        shutil.rmtree(tmp)
        written.append(str(target))
    return written


def preview(scene_dir, port=3002):
    """Assemble into runtime/tmp/canvas-preview/<id> and open HyperFrames' live studio (blocks until stopped)."""
    import shutil
    scene = project.read_scene(Path(scene_dir))
    target = REPO / "runtime/tmp/canvas-preview" / scene["id"]
    if target.exists():
        shutil.rmtree(target)
    project.assemble(scene_dir, target / "project")
    env = environment(browser_path())
    print(f"Assembled {target / 'project'}; edits to the scene need a rerun of this command.")
    subprocess.run([node(), str(CLI), "preview", str(target / "project"), "--port", str(port)], env=env, cwd=target)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("scene", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--audio", type=Path, help='JSON list [{"src", "start", "volume"}] overriding scene.json audio')
    ap.add_argument("--check", help="START:END seconds rendered twice (1 vs 3 workers) and compared byte for byte")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--stills", help="comma-separated film times; writes only these PNG frames into --out")
    ap.add_argument("--preview", action="store_true", help="open the HyperFrames live studio for this scene")
    ap.add_argument("--span", help="START:END seconds: render only this part of the film (with its audio)")
    a = ap.parse_args(argv)
    if a.preview:
        return preview(a.scene)
    if not a.out:
        ap.error("--out is required")
    if a.stills:
        print("\n".join(stills(a.scene, a.out, [float(x) for x in a.stills.split(",")], a.fps)))
        return 0
    audio = json.loads(a.audio.read_text(encoding="utf-8")) if a.audio else None
    span = tuple(float(x) for x in a.span.split(":")) if a.span else None
    receipt = render(a.scene, a.out, audio=audio, check=a.check, fps=a.fps, span=span)
    print(json.dumps({"film": receipt["film"], "determinism": receipt.get("determinism")}, ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
