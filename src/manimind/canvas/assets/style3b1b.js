// 3Blue1Brown-like visual language for seek(t) scenes, built from ManimGL's own numbers:
// colour constants, rate functions, Arrow geometry, NumberPlane line styles, and the emphasis
// animations (Indicate, Circumscribe, Flash, ShowPassingFlash, LaggedStart). No glow, no particles:
// clean strokes on black, smooth timing, emphasis by yellow outline, colour and brief scale.
// Style only — no characters, logos or channel branding.
"use strict";

(function () {
  const C = {   // manimlib.constants (manim_config.colors), checked 2026-11-29
    BLUE_E: "#1C758A", BLUE_D: "#29ABCA", BLUE_C: "#58C4DD", BLUE_B: "#9CDCEB", TEAL_D: "#55C1A7", TEAL_C: "#5CD0B3",
    GREEN_C: "#83C167", GREEN_B: "#A6CF8C", YELLOW_C: "#FFFF00", YELLOW_D: "#F4D345", GOLD_C: "#F0AC5F", RED_C: "#FC6255",
    RED_B: "#FF8080", MAROON_C: "#C55F73", PURPLE_C: "#9A72AC", PINK: "#D147BD", ORANGE: "#FF862F",
    GREY_A: "#DDDDDD", GREY_B: "#BBBBBB", GREY_C: "#888888", GREY_D: "#444444", GREY_E: "#222222", WHITE: "#FFFFFF", BLACK: "#000000",
  };
  C.BLUE = C.BLUE_C; C.TEAL = C.TEAL_C; C.GREEN = C.GREEN_C; C.YELLOW = C.YELLOW_C; C.RED = C.RED_C;

  // ---- rate functions (manimlib/utils/rate_functions.py) ----
  const clamp = (x) => Math.min(1, Math.max(0, x));
  const smooth = (t) => { t = clamp(t); const s = 1 - t; return t ** 3 * (10 * s * s + 5 * s * t + t * t); };
  const rate = {
    linear: clamp, smooth,
    rushInto: (t) => 2 * smooth(0.5 * clamp(t)),
    rushFrom: (t) => 2 * smooth(0.5 * (clamp(t) + 1)) - 1,
    doubleSmooth: (t) => (t < 0.5 ? 0.5 * smooth(2 * t) : 0.5 * (1 + smooth(2 * t - 1))),
    thereAndBack: (t) => { t = clamp(t); return smooth(t < 0.5 ? 2 * t : 2 * (1 - t)); },
    thereAndBackWithPause: (t, p = 1 / 3) => {
      t = clamp(t); const a = 2 / (1 - p);
      return t < 0.5 - p / 2 ? smooth(a * t) : t < 0.5 + p / 2 ? 1 : smooth(a - a * t);
    },
  };

  // Progress of an animation that runs [t0, t0 + run] with a rate function (default smooth).
  const anim = (t, t0, run = 1, f = smooth) => f((t - t0) / run);

  // LaggedStart: progress of sub-animation i of n when the whole group is at k (manim's lag_ratio).
  const lagged = (k, i, n, lagRatio = 0.05) => {
    const total = 1 + lagRatio * (n - 1);
    return clamp((k * total - i * lagRatio));
  };

  const rgba = (hex, a) => M.rgba(hex, a);

  // ---- NumberPlane look ----
  // Main lines BLUE_D width 2; 4 faded lines per unit at half width and half opacity; GREY_B axes.
  // `create` in 0..1 grows the lines (ShowCreation with a lag over lines).
  function plane(ctx, cam, m, { extent = 14, alpha = 1, create = 1, faded = true, fadedAlpha = 0.5, color = C.BLUE_D, axes = C.GREY_B,
    step = 1 } = {}) {
    if (alpha <= 0 || create <= 0) return;
    const lines = [];
    const sub = faded ? 4 : 1;
    // `step`: spacing of the main lines in plane units (coarser when the camera has zoomed far out)
    for (let j = -Math.floor(extent / step) * sub; j <= Math.floor(extent / step) * sub; j++) {
      const v = (j / sub) * step, main = j % sub === 0;
      lines.push({ a: [v, -extent], b: [v, extent], main, axis: j === 0 });
      lines.push({ a: [-extent, v], b: [extent, v], main, axis: j === 0 });
    }
    ctx.save(); ctx.lineCap = "butt";
    lines.forEach((l, i) => {
      const k = smooth(lagged(create, Math.abs(Math.round(((l.a[0] === -extent ? l.a[1] : l.a[0]) / step) * sub)), Math.floor(extent / step) * sub + 1, 0.15));
      if (k <= 0) return;
      const p = E.toScreen(cam, E.apply(m, l.a)), q = E.toScreen(cam, E.apply(m, l.b));
      const mid = [(p[0] + q[0]) / 2, (p[1] + q[1]) / 2];
      const a = [mid[0] + (p[0] - mid[0]) * k, mid[1] + (p[1] - mid[1]) * k], b = [mid[0] + (q[0] - mid[0]) * k, mid[1] + (q[1] - mid[1]) * k];
      ctx.strokeStyle = rgba(l.axis ? axes : color, alpha * (l.main ? 1 : fadedAlpha));
      ctx.lineWidth = l.axis ? 2.5 : l.main ? 2 : 1;
      ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke();
    });
    ctx.restore();
  }

  // Faint, static copy of the original grid shown while a matrix is applied.
  function ghostPlane(ctx, cam, { extent = 14, alpha = 1 } = {}) {
    if (alpha <= 0) return;
    ctx.save(); ctx.strokeStyle = rgba(C.GREY_C, 0.3 * alpha); ctx.lineWidth = 1;
    for (let v = -extent; v <= extent; v++) {
      for (const [a, b] of [[[v, -extent], [v, extent]], [[-extent, v], [extent, v]]]) {
        ctx.beginPath(); ctx.moveTo(...E.toScreen(cam, a)); ctx.lineTo(...E.toScreen(cam, b)); ctx.stroke();
      }
    }
    ctx.restore();
  }

  // ---- Vector with ManimGL Arrow proportions (thickness 3, tip_width_ratio 5, tip_angle 60 deg) ----
  function vector(ctx, cam, from, to, { color = C.GREY_A, alpha = 1, grow = 1, thickness = 3 } = {}) {
    if (alpha <= 0 || grow <= 0) return;
    const end = [from[0] + (to[0] - from[0]) * grow, from[1] + (to[1] - from[1]) * grow];
    const p = E.toScreen(cam, from), q = E.toScreen(cam, end);
    const L = Math.hypot(q[0] - p[0], q[1] - p[1]);
    if (L < 0.5) return;
    const unit = Math.max(cam.unit, 90);                         // px per scene unit; floor keeps arrows readable when zoomed out
    let width = thickness * 0.015 * unit;
    if (width > 0.1 * L) width = 0.1 * L;                        // max_width_to_length_ratio
    let tipW = 5 * width, tipL = tipW / (2 * Math.tan(Math.PI / 6));
    if (tipL > 0.5 * L) { const r = (0.5 * L) / tipL; tipL *= r; tipW *= r; }
    const ux = (q[0] - p[0]) / L, uy = (q[1] - p[1]) / L, nx = -uy, ny = ux;
    const base = [q[0] - ux * tipL, q[1] - uy * tipL];
    ctx.save(); ctx.fillStyle = rgba(color, alpha); ctx.beginPath();
    ctx.moveTo(p[0] + nx * width / 2, p[1] + ny * width / 2);
    ctx.lineTo(base[0] + nx * width / 2, base[1] + ny * width / 2);
    ctx.lineTo(base[0] + nx * tipW / 2, base[1] + ny * tipW / 2);
    ctx.lineTo(q[0], q[1]);
    ctx.lineTo(base[0] - nx * tipW / 2, base[1] - ny * tipW / 2);
    ctx.lineTo(base[0] - nx * width / 2, base[1] - ny * width / 2);
    ctx.lineTo(p[0] - nx * width / 2, p[1] - ny * width / 2);
    ctx.closePath(); ctx.fill(); ctx.restore();
  }

  // Line through the origin drawn from the centre out (ShowCreation from the middle).
  function spanLine(ctx, cam, dir, { color = C.YELLOW, alpha = 1, create = 1, width = 3, extent = 16 } = {}) {
    if (alpha <= 0 || create <= 0) return;
    const s = extent * smooth(create);
    ctx.save(); ctx.strokeStyle = rgba(color, alpha); ctx.lineWidth = width; ctx.lineCap = "round";
    ctx.beginPath(); ctx.moveTo(...E.toScreen(cam, [-dir[0] * s, -dir[1] * s])); ctx.lineTo(...E.toScreen(cam, [dir[0] * s, dir[1] * s]));
    ctx.stroke(); ctx.restore();
  }

  // ---- emphasis ----
  // ShowPassingFlash: a bright piece (time_width of the path) runs along the polyline.
  function passingFlash(ctx, pts, k, { color = C.YELLOW, width = 6, timeWidth = 0.3, alpha = 1 } = {}) {
    if (k <= 0 || k >= 1) return;
    const head = k * (1 + timeWidth), tail = head - timeWidth;
    const seg = M.segment(pts, Math.max(0, tail), Math.min(1, head), 24);
    M.stroke(ctx, seg, color, width, alpha);
  }

  // Circumscribe / SurroundingRectangle drawn on (first half), held, then faded (last 30%).
  function circumscribe(ctx, box, k, { color = C.YELLOW, buff = 12, width = 4, alpha = 1 } = {}) {
    if (k <= 0 || k >= 1) return;
    const [x0, y0, x1, y1] = [box[0] - buff, box[1] - buff, box[2] + buff, box[3] + buff];
    const pts = [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]];
    const draw = smooth(k / 0.5), fade = 1 - smooth((k - 0.7) / 0.3);
    M.stroke(ctx, M.segment(pts, 0, draw, 48), color, width, alpha * fade);
  }

  // BackgroundRectangle behind text over a busy grid (black, 75% opacity, sharp corners).
  function backgroundRect(ctx, box, { buff = 14, opacity = 0.75, alpha = 1 } = {}) {
    if (alpha <= 0) return;
    ctx.save(); ctx.fillStyle = rgba(C.BLACK, opacity * alpha);
    ctx.fillRect(box[0] - buff, box[1] - buff, box[2] - box[0] + 2 * buff, box[3] - box[1] + 2 * buff); ctx.restore();
  }

  // Flash: 12 short crisp lines that shoot out and vanish (no glow).
  function flash(ctx, [x, y], k, { color = C.YELLOW, radius = 60, lines = 12, length = 28, width = 3 } = {}) {
    if (k <= 0 || k >= 1) return;
    for (let i = 0; i < lines; i++) {
      const ang = (2 * Math.PI * i) / lines;
      const r1 = radius * smooth(k), r0 = Math.max(0, r1 - length * (1 - k));
      M.stroke(ctx, [[x + r0 * Math.cos(ang), y + r0 * Math.sin(ang)], [x + r1 * Math.cos(ang), y + r1 * Math.sin(ang)]], color, width, 1 - k);
    }
  }

  // Indicate: returns {scale, tint} for a part at progress k (scale 1.2, colour to YELLOW, there and back).
  const indicate = (k, { scale = 1.2 } = {}) => { const v = rate.thereAndBack(k); return { scale: 1 + (scale - 1) * v, tint: v }; };

  window.B3 = { C, rate, smooth, anim, lagged, plane, ghostPlane, vector, spanLine, passingFlash, circumscribe, backgroundRect,
    flash, indicate };
})();
