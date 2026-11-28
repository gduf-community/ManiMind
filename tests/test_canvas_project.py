import json
from pathlib import Path

import pytest

from manimind.canvas import project

FIXTURE = Path(__file__).parent / "fixtures/canvas/tiny"


def test_assemble_builds_a_silent_hyperframes_composition(tmp_path):
    manifest = project.assemble(FIXTURE, tmp_path / "p")
    index = (tmp_path / "p/index.html").read_text(encoding="utf-8")
    assert 'data-composition-id="root"' in index and 'data-duration="1.0"' in index
    assert "<audio" not in index                       # HyperFrames renders the picture only
    assert index.index("engine/adapter.js") < index.index("scene/tiny.js")
    register = json.loads(index.split("ManimindCanvas.register(")[1].split(");")[0])
    assert register == {"compositionId": "root", "duration": 1.0, "fonts": ["40px KaTeX_Main", "40px KaTeX_Math"],
                        "offset": 0.0}
    for name in ("engine/engine.js", "engine/motion.js", "engine/base.css", "vendor/gsap.min.js",
                 "vendor/katex/katex.min.js", "scene/tiny.js"):
        assert name in manifest["files"]
    with pytest.raises(FileExistsError):
        project.assemble(FIXTURE, tmp_path / "p")


def test_span_project_keeps_film_time(tmp_path):
    project.assemble(FIXTURE, tmp_path / "s", span=(0.25, 0.75))
    index = (tmp_path / "s/index.html").read_text(encoding="utf-8")
    assert 'data-duration="0.5"' in index and '"offset": 0.25' in index
    with pytest.raises(ValueError):
        project.assemble(FIXTURE, tmp_path / "bad", span=(0.5, 2.0))


def test_scene_scripts_must_stay_inside_the_scene(tmp_path):
    scene = tmp_path / "scene"
    scene.mkdir()
    (scene / "scene.json").write_text(json.dumps({"id": "x", "duration": 1, "layers": [{"type": "canvas", "id": "c"}],
                                                  "scripts": ["../escape.js"]}), encoding="utf-8")
    with pytest.raises(ValueError):
        project.read_scene(scene)


def test_audio_resolves_against_the_repository_and_is_hashed(tmp_path):
    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF0000WAVE")
    tracks = project.resolve_audio({"audio": []}, [{"src": str(wav), "start": 1.5}])
    assert tracks[0]["start"] == 1.5 and tracks[0]["volume"] == 1.0 and len(tracks[0]["sha256"]) == 64
    with pytest.raises(FileNotFoundError):
        project.resolve_audio({"audio": [{"src": "outputs/does-not-exist.wav", "start": 0}]})


def test_video_layer_is_timed_and_shifted_for_span_projects(tmp_path):
    scene = tmp_path / "scene"
    scene.mkdir()
    clip = tmp_path / "clip.webm"
    clip.write_bytes(b"\x1aE\xdf\xa3")
    (scene / "s.js").write_text("window.createFilm = () => ({ duration: 10, seek() {} });", encoding="utf-8")
    (scene / "scene.json").write_text(json.dumps({
        "id": "v", "duration": 10, "scripts": ["s.js"],
        "layers": [{"type": "canvas", "id": "c"},
                   {"type": "video", "id": "m", "src": str(clip), "start": 2.0, "duration": 6.0, "x": 10, "y": 20,
                    "width": 800, "height": 450}]}), encoding="utf-8")
    project.assemble(scene, tmp_path / "full")
    full = (tmp_path / "full/index.html").read_text(encoding="utf-8")
    assert 'data-start="2.000" data-duration="6.000" data-media-start="0.000"' in full and "media/m.webm" in full
    project.assemble(scene, tmp_path / "span", span=(4.0, 5.0))
    span = (tmp_path / "span/index.html").read_text(encoding="utf-8")
    assert 'data-start="0.000" data-duration="1.000" data-media-start="2.000"' in span   # same film time, same frame


def test_every_example_scene_assembles(tmp_path):
    root = Path(__file__).resolve().parents[1] / "examples/canvas"
    scenes = sorted(p.parent for p in root.glob("*/scene.json"))
    assert any(s.name == "_template" for s in scenes)
    for scene in scenes:
        data = project.read_scene(scene)
        needs_media = any(l["type"] == "video" for l in data["layers"])
        if needs_media and not all((project.REPO / l["src"]).exists() for l in data["layers"] if l["type"] == "video"):
            continue   # ManimGL media lives in outputs/, not in Git
        project.assemble(scene, tmp_path / scene.name)
        assert (tmp_path / scene.name / "index.html").exists()
