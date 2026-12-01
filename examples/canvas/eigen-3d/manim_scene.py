"""3D close-up for the Canvas eigen demo, rendered by ManimGL with a transparent background.

A symmetric 3x3 matrix with eigen directions (1,1,0), (1,-1,0), (0,0,1) and eigenvalues 2.2, 1.4, 0.6
turns the unit sphere into an ellipsoid. The three eigen arrows only stretch along their lines while
the other arrows are pulled off theirs. The camera orbits slowly the whole time.

    manimgl examples/canvas/eigen-3d/manim_scene.py EigenEllipsoid -w --hd -t --vcodec qtrle --pix_fmt argb \
        --video_dir outputs/eigen-canvas-sample-20261127/manim3d-vNNN
Timeline (s): 0-1 appear, 1.5-5 matrix applied continuously, 5-8 hold; 8 s total at 30 fps.
"""

import sys

import numpy as np

_argv = sys.argv
try:
    sys.argv = _argv[:1]
    from manimlib import (Arrow, FadeIn, Line, Scene, ShowCreation, Sphere, SurfaceMesh, ThreeDAxes, ValueTracker,
                          VGroup)
finally:
    sys.argv = _argv

A = np.array([[1.8, 0.4, 0.0], [0.4, 1.8, 0.0], [0.0, 0.0, 0.6]])
EIGEN = [((1, 1, 0), "#58CFA9"), ((1, -1, 0), "#F1CD68"), ((0, 0, 1), "#F08D85")]
INK = "#EEF1F4"
SCALE = 1.6   # scene units per math unit


def directions(n=14, seed=4):
    rng = np.random.default_rng(seed)
    v = rng.normal(size=(n, 3))
    return v / np.linalg.norm(v, axis=1, keepdims=True)


class EigenEllipsoid(Scene):
    def construct(self):
        frame = self.frame
        frame.reorient(-13, 66, 0)
        frame.scale(0.72)
        frame.add_updater(lambda f, dt: f.increment_theta(dt * 4 * np.pi / 180))   # slow orbit, 4 deg/s

        k = ValueTracker(0)

        def mapping():
            return np.eye(3) + k.get_value() * (A - np.eye(3))

        axes = ThreeDAxes(x_range=(-3, 3), y_range=(-3, 3), z_range=(-2, 2), axis_config={"stroke_opacity": 0.35})
        sphere = Sphere(radius=SCALE, resolution=(48, 24)).set_color("#6FB7E8").set_opacity(0.32)
        mesh = SurfaceMesh(sphere, resolution=(16, 8)).set_stroke(INK, 1.0, opacity=0.38)
        # the three eigen lines are invariant under A, so they never move
        lines = VGroup(*(Line(-3.2 * np.array(v) / np.linalg.norm(v), 3.2 * np.array(v) / np.linalg.norm(v)).set_stroke(c, 2.5, opacity=0.45)
                         for v, c in EIGEN))
        base_sphere, base_mesh = sphere.copy(), mesh.copy()

        def follow(mob, base):
            mob.add_updater(lambda m: m.become(base.copy().apply_matrix(mapping())))
            return mob

        others = VGroup(*(Arrow(np.zeros(3), SCALE * d, buff=0, thickness=4).set_color(INK).set_opacity(0.8)
                          for d in directions()))
        eigen = VGroup(*(Arrow(np.zeros(3), SCALE * np.array(v) / np.linalg.norm(v), buff=0, thickness=8).set_color(c)
                         for v, c in EIGEN))
        base_others, base_eigen = others.copy(), eigen.copy()

        def follow_arrows(group, base):
            def update(g):
                for arrow, b in zip(g, base):
                    start, end = b.get_start(), b.get_end()
                    arrow.put_start_and_end_on(mapping() @ start, mapping() @ end)
            group.add_updater(update)
            return group

        self.play(FadeIn(axes), FadeIn(sphere), ShowCreation(mesh), ShowCreation(lines), run_time=1)
        self.play(*(ShowCreation(a) for a in others), *(ShowCreation(a) for a in eigen), run_time=0.5)
        follow(sphere, base_sphere), follow(mesh, base_mesh)
        self.add(others, eigen)   # ShowCreation added the arrows one by one; the groups must be in the scene for their updaters
        follow_arrows(others, base_others), follow_arrows(eigen, base_eigen)
        self.play(k.animate.set_value(1), run_time=3.5, rate_func=lambda t: t * t * (3 - 2 * t))
        self.wait(3)
