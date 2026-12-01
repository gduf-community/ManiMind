"""Canvas E.Axes.manim must place points exactly where ManimGL's Axes(...).c2p does."""

import json
from pathlib import Path
import subprocess
import sys

import numpy as np

from manimind.canvas import render

ASSET = Path(__file__).resolve().parents[1] / "src/manimind/canvas/assets/mathobjects.js"
CASES = [
    {"x_range": [-1, 4, 1], "y_range": [-1, 9, 2], "width": 7, "height": 5.5, "center": [-2.5, 0]},
    {"x_range": [0, 10, 2], "y_range": [-3, 3, 1], "width": 9, "height": 4, "center": [1, -0.5]},   # axis at range edge
    {"x_range": [0, 4.5, 1], "y_range": [0, 8, 2], "width": 7.6, "height": 5.8, "center": [-2.7, -0.15]},
    {"x_range": [-8, 8, 1], "y_range": [-4, 4, 1], "width": None, "height": None, "center": [0, 0]},
]


def manim_points():
    argv, sys.argv = sys.argv, sys.argv[:1]
    try:
        from manimlib import Axes
    finally:
        sys.argv = argv
    out = []
    for c in CASES:
        kw = {k: c[k] for k in ("width", "height") if c[k] is not None}
        ax = Axes(x_range=c["x_range"], y_range=c["y_range"], **kw)
        ax.shift(np.array([*c["center"], 0.0]))
        pts = [(x, y) for x in (c["x_range"][0], 0.5, c["x_range"][1]) for y in (c["y_range"][0], 1.0, c["y_range"][1])]
        out.append([[x, y, 960 + 135 * float(ax.c2p(x, y)[0]), 540 - 135 * float(ax.c2p(x, y)[1])] for x, y in pts])
    return out


def test_axes_match_manimgl_to_the_pixel():
    script = (
        "const fs=require('fs');global.window={};global.M={clamp:(x,a=0,b=1)=>Math.min(b,Math.max(a,x))};"
        f"eval(fs.readFileSync({json.dumps(str(ASSET))},'utf8'));"
        "const [cases,ref]=JSON.parse(fs.readFileSync(0,'utf8'));"
        "console.log(JSON.stringify(cases.map((c,i)=>{const ax=window.E.Axes.manim(c);"
        "return Math.max(...ref[i].map(([x,y,px,py])=>{const [qx,qy]=ax.c2p(x,y);return Math.hypot(qx-px,qy-py);}));})));")
    errors = json.loads(subprocess.run([render.node(), "-e", script], input=json.dumps([CASES, manim_points()]),
                                       capture_output=True, text=True, check=True).stdout)
    assert max(errors) < 0.01, errors
