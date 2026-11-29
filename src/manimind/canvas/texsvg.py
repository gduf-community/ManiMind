"""Real LaTeX -> glyph outlines for Canvas scenes (exploration).

Each formula is TeX in which parts are marked ``[[pid:...]]``. Parts are tagged the way ManimGL does
it: every part is wrapped in a unique RGB colour, compiled with latex (or xelatex for CJK) and
converted by dvisvgm with --no-fonts, so every glyph becomes a path and keeps its tag as the fill
colour of its group. Colours written as ``\\color{#RRGGBB}`` inside a part become that part's display
colour and are stripped before compiling (they would overwrite the tag).

Output per formula: width/height in pt and items ``{"pid", "glyph", "x", "y"}`` (glyph = key into a
shared table of path ``d`` strings) or rules ``{"pid", "rect": [x, y, w, h]}``, all in pt with the
origin at the formula's top-left. Results are cached by content hash under runtime/cache/texsvg/.

    python -m manimind.canvas.texsvg formulas.json out.js [--var TEX]
formulas.json: {"id": {"tex": "...", "engine": "latex"|"xelatex"}, ...}
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET

REPO = Path(__file__).resolve().parents[3]
CACHE = REPO / "runtime/cache/texsvg"
TAG = re.compile(r"\[\[([A-Za-z0-9_]+):")
COLOR = re.compile(r"\\color\{#([0-9A-Fa-f]{6})\}")
SVG = "{http://www.w3.org/2000/svg}"
XLINK = "{http://www.w3.org/1999/xlink}href"
PREAMBLE = {
    "latex": r"\documentclass[preview]{standalone}\usepackage{amsmath,amssymb,xcolor}",
    "xelatex": r"\documentclass[preview]{standalone}\usepackage{amsmath,amssymb,xcolor}\usepackage[UTF8]{ctex}",
}


def tex_bin(name: str) -> str:
    for candidate in (os.environ.get("MANIMIND_TEX_BIN"), str(Path.home() / "Library/TinyTeX/bin/universal-darwin")):
        if candidate and (Path(candidate) / name).exists():
            return str(Path(candidate) / name)
    found = shutil.which(name)
    if not found:
        raise FileNotFoundError(f"{name} not found (set MANIMIND_TEX_BIN)")
    return found


def _close(tex: str, start: int) -> int:
    """Index of the ']]' closing a [[pid: opened just before ``start`` (nested [[...]] not allowed)."""
    depth = 0
    i = start
    while i < len(tex):
        if tex.startswith("]]", i) and depth == 0:
            return i
        if tex[i] == "{":
            depth += 1
        elif tex[i] == "}":
            depth -= 1
        i += 1
    raise ValueError("unclosed [[pid:...]] in " + tex)


def tag_parts(tex: str):
    """Replace [[pid:content]] by colour-tagged groups; returns (tex, {tag_hex: pid}, {pid: colour})."""
    tags, colors, out, i, k = {}, {}, [], 0, 0
    while True:
        m = TAG.search(tex, i)
        if not m:
            out.append(tex[i:])
            break
        end = _close(tex, m.end())
        content = tex[m.end():end]
        pid = m.group(1)
        found = COLOR.search(content)
        if found:
            colors[pid] = "#" + found.group(1).upper()
        content = COLOR.sub("", content)
        k += 1
        tags[f"#{k:06X}"] = pid
        out.append(tex[i:m.start()] + "{\\color[RGB]{" + f"{k >> 16},{(k >> 8) & 255},{k & 255}" + "}" + content + "}")
        i = end + 2
    plain = COLOR.sub("", "".join(out))
    return plain, tags, colors


def _hex(fill):
    """dvisvgm writes #000011 as #001; expand 3-digit colours before looking up tags."""
    fill = (fill or "").upper()
    return "#" + "".join(c * 2 for c in fill[1:]) if len(fill) == 4 else fill


def _parse(svg_text: str, tags: dict):
    root = ET.fromstring(svg_text)
    vb = [float(v) for v in root.get("viewBox").split()]
    defs = {p.get("id"): p.get("d") for p in root.iter(SVG + "path") if p.get("id")}
    items = []

    def walk(node, fill):
        fill = node.get("fill", fill)
        for child in node:
            if child.tag == SVG + "g":
                walk(child, fill)
            elif child.tag == SVG + "use":
                ref = child.get(XLINK, "").lstrip("#")
                items.append({"pid": tags.get(_hex(fill)), "glyph": ref,
                              "x": float(child.get("x", 0)) - vb[0], "y": float(child.get("y", 0)) - vb[1]})
            elif child.tag == SVG + "rect":
                items.append({"pid": tags.get(_hex(fill)), "rect": [
                    float(child.get("x")) - vb[0], float(child.get("y")) - vb[1],
                    float(child.get("width")), float(child.get("height"))]})
            elif child.tag == SVG + "path" and not child.get("id"):
                raise ValueError("inline path outside defs is not supported yet")

    page = next(g for g in root.iter(SVG + "g") if g.get("id") == "page1")
    walk(page, None)
    used = {it["glyph"] for it in items if "glyph" in it}
    return {"width": vb[2], "height": vb[3], "items": items}, {g: defs[g] for g in used}


_VERSIONS = {}


def _tool_versions(engine: str) -> str:
    """First version lines of the TeX engine and dvisvgm, so a toolchain change invalidates the cache."""
    if engine not in _VERSIONS:
        lines = []
        for name in (engine, "dvisvgm"):
            out = subprocess.run([tex_bin(name), "--version"], capture_output=True, text=True).stdout
            lines.append(out.splitlines()[0] if out else name)
        _VERSIONS[engine] = " | ".join(lines)
    return _VERSIONS[engine]


def compile_formula(tex: str, engine: str = "latex") -> dict:
    """Compile one tagged formula (cached). Returns {"width", "height", "items", "glyphs", "colors"}."""
    plain, tags, colors = tag_parts(tex)
    body = f"{PREAMBLE[engine]}\\begin{{document}}${plain}$\\end{{document}}\n"
    key = hashlib.sha256(f"{engine}\n{_tool_versions(engine)}\n{body}".encode()).hexdigest()[:24]
    cached = CACHE / f"{key}.json"
    if cached.exists():
        return json.loads(cached.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp / "f.tex").write_text(body, encoding="utf-8")
        args = [tex_bin(engine), "-interaction=nonstopmode", "-halt-on-error"] + (["-no-pdf"] if engine == "xelatex" else []) + ["f.tex"]
        run = subprocess.run(args, cwd=tmp, capture_output=True, text=True)
        dvi = tmp / ("f.xdv" if engine == "xelatex" else "f.dvi")
        if run.returncode or not dvi.exists():
            log = (tmp / "f.log").read_text(errors="ignore") if (tmp / "f.log").exists() else run.stdout
            raise RuntimeError(f"TeX failed for {tex!r}:\n" + "\n".join(l for l in log.splitlines() if l.startswith("!"))[:800])
        subprocess.run([tex_bin("dvisvgm"), "--no-fonts", "--exact-bbox", "-o", "f.svg", dvi.name], cwd=tmp,
                       capture_output=True, check=True)
        formula, glyphs = _parse((tmp / "f.svg").read_text(encoding="utf-8"), tags)
    missing = sorted(set(tags.values()) - {it["pid"] for it in formula["items"]})
    if missing:
        raise RuntimeError(f"parts produced no glyphs: {missing} in {tex!r}")
    result = {**formula, "glyphs": glyphs, "colors": colors}
    CACHE.mkdir(parents=True, exist_ok=True)
    cached.write_text(json.dumps(result), encoding="utf-8")
    return result


def compile_all(formulas: dict) -> dict:
    """{"glyphs": {key: d}, "formulas": {id: {width, height, items, colors}}} with glyph keys made unique."""
    glyphs, out = {}, {}
    for fid, spec in formulas.items():
        r = compile_formula(spec["tex"], spec.get("engine", "latex"))
        rename = {}
        for g, d in r["glyphs"].items():
            key = "g" + hashlib.sha1(d.encode()).hexdigest()[:12]   # same outline -> same key across formulas
            glyphs[key] = d
            rename[g] = key
        items = [{**it, "glyph": rename[it["glyph"]]} if "glyph" in it else it for it in r["items"]]
        out[fid] = {"width": r["width"], "height": r["height"], "items": items, "colors": r["colors"]}
    return {"glyphs": glyphs, "formulas": out}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compile tagged LaTeX formulas to glyph outlines for Canvas scenes")
    ap.add_argument("formulas", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--var", default="TEX")
    a = ap.parse_args(argv)
    data = compile_all(json.loads(a.formulas.read_text(encoding="utf-8")))
    a.out.write_text(f"// Generated by manimind.canvas.texsvg from {a.formulas.name}\nwindow.{a.var} = "
                     + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(f"{len(data['formulas'])} formulas, {len(data['glyphs'])} glyph outlines -> {a.out}")


if __name__ == "__main__":
    main()
