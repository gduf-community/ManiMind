// Math objects for seek(t) scenes: axes, number lines, graphs, parametric curves, tangents,
// areas, Riemann sums, vector fields and dots. Everything is a pure draw call with a `progress`
// (0..1) where it makes sense, so a scene animates by passing time-derived values.
// Geometry mirrors ManimGL: E.Axes.manim({x_range, y_range, width, height, center}) places the axes
// exactly where `Axes(...)` would put them in a 1920x1080 frame (135 px per scene unit).
"use strict";

(function () {
  const PX = 135, CX = 960, CY = 540;            // ManimGL frame: 8 units tall at 1080 px
  const toPx = ([X, Y]) => [CX + X * PX, CY - Y * PX];

  class Axes {
    // x0/y0: math value at screen origin; sx/sy: px per math unit; screen (ox, oy) of math (x0, y0)
    constructor({ x_range, y_range, ox, oy, sx, sy }) {
      Object.assign(this, { x_range, y_range, ox, oy, sx, sy });
    }

    // Same placement as ManimGL Axes(x_range, y_range, width, height) then .center() (+ shift to center).
    static manim({ x_range = [-8, 8, 1], y_range = [-4, 4, 1], width = null, height = null, center = [0, 0] } = {}) {
      const [x0, x1] = x_range, [y0, y1] = y_range;
      const W = width ?? (x1 - x0), H = height ?? (y1 - y0);     // scene units (unit_size 1 by default)
      const ux = W / (x1 - x0), uy = H / (y1 - y0);
      // Axes.center() moves the bounding box centre to `center`. The box is the two axis lines plus the
      // other axis' ticks (0.1 unit each side) where that axis sits at the edge of a range.
      const T = 0.1, cx = Math.min(Math.max(0, x0), x1) * ux, cy = Math.min(Math.max(0, y0), y1) * uy;
      const left = Math.min(x0 * ux, cx - T), right = Math.max(x1 * ux, cx + T);
      const bottom = Math.min(y0 * uy, cy - T), top = Math.max(y1 * uy, cy + T);
      const X0 = center[0] - (left + right) / 2, Y0 = center[1] - (bottom + top) / 2;
      const [ox, oy] = toPx([X0, Y0]);
      return new Axes({ x_range, y_range, ox, oy, sx: ux * PX, sy: uy * PX });
    }

    c2p(x, y) { return [this.ox + x * this.sx, this.oy - y * this.sy]; }

    // Restrict drawing to the axes' x/y ranges (with a small margin for stroke width).
    clip(ctx, margin = 6) {
      const [a, b] = [this.c2p(this.x_range[0], this.y_range[1]), this.c2p(this.x_range[1], this.y_range[0])];
      ctx.beginPath(); ctx.rect(a[0] - margin, a[1] - margin, b[0] - a[0] + 2 * margin, b[1] - a[1] + 2 * margin); ctx.clip();
    }
    p2c(px, py) { return [(px - this.ox) / this.sx, (this.oy - py) / this.sy]; }

    draw(ctx, { progress = 1, color = "#5E6B71", width = 2.2, ticks = true, labels = true, alpha = 1, font = "24px KaTeX_Main",
      labelColor = "#A5AFB3", exclude = [0], tickSize = 8 } = {}) {
      if (alpha <= 0 || progress <= 0) return;
      const [x0, x1, xs] = this.x_range, [y0, y1, ys] = this.y_range;
      const k = M.easeOut(progress);
      ctx.save();
      ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
      const cx = M.clamp(0, x0, x1), cy = M.clamp(0, y0, y1);   // axes cross at 0 when 0 is in range
      // lines grow out from the crossing point
      const seg = (a, b) => { ctx.beginPath(); ctx.moveTo(...a); ctx.lineTo(...b); ctx.stroke(); };
      seg(this.c2p(cx + (x0 - cx) * k, cy), this.c2p(cx + (x1 - cx) * k, cy));
      if (!this.single) seg(this.c2p(cx, cy + (y0 - cy) * k), this.c2p(cx, cy + (y1 - cy) * k));
      ctx.font = font; ctx.fillStyle = labelColor;
      const tickAlpha = (v, lo, hi) => M.clamp((k - Math.abs(v - (lo + hi) / 2) / ((hi - lo) / 2 + 1e-9) * 0.6) / 0.4);
      if (ticks) {
        for (let v = Math.ceil(x0 / xs) * xs; v <= x1 + 1e-9; v += xs) {
          const a = tickAlpha(v, x0, x1); if (a <= 0) continue;
          const [px, py] = this.c2p(v, cy);
          ctx.globalAlpha = alpha * a; seg([px, py - tickSize], [px, py + tickSize]);
          if (labels && !exclude.includes(Math.round(v * 1e6) / 1e6)) {
            ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.fillText(E.fmt(v, xs % 1 ? 1 : 0), px, py + tickSize + 6);
          }
        }
        for (let v = Math.ceil(y0 / ys) * ys; !this.single && v <= y1 + 1e-9; v += ys) {
          const a = tickAlpha(v, y0, y1); if (a <= 0) continue;
          const [px, py] = this.c2p(cx, v);
          ctx.globalAlpha = alpha * a; seg([px - tickSize, py], [px + tickSize, py]);
          if (labels && !exclude.includes(Math.round(v * 1e6) / 1e6)) {
            ctx.textAlign = "right"; ctx.textBaseline = "middle"; ctx.fillText(E.fmt(v, ys % 1 ? 1 : 0), px - tickSize - 8, py);
          }
        }
      }
      ctx.restore();
    }

    // Faint background grid (NumberPlane-like).
    grid(ctx, { color = "#1F2A30", width = 1, alpha = 1, step = null } = {}) {
      const [x0, x1, xs] = this.x_range, [y0, y1, ys] = this.y_range;
      ctx.save(); ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width;
      for (let v = Math.ceil(x0 / (step || xs)) * (step || xs); v <= x1 + 1e-9; v += step || xs) {
        ctx.beginPath(); ctx.moveTo(...this.c2p(v, y0)); ctx.lineTo(...this.c2p(v, y1)); ctx.stroke();
      }
      for (let v = Math.ceil(y0 / (step || ys)) * (step || ys); v <= y1 + 1e-9; v += step || ys) {
        ctx.beginPath(); ctx.moveTo(...this.c2p(x0, v)); ctx.lineTo(...this.c2p(x1, v)); ctx.stroke();
      }
      ctx.restore();
    }
  }

  // Sample a function on [a, b]; non-finite values or jumps beyond `jump` (px) split the curve.
  function samplePieces(axes, f, a, b, n, jump) {
    const pieces = [];
    let cur = [];
    for (let i = 0; i <= n; i++) {
      const x = a + ((b - a) * i) / n;
      const y = f(x);
      const p = Number.isFinite(y) ? axes.c2p(x, y) : null;
      const last = cur[cur.length - 1];
      if (!p || (last && Math.abs(p[1] - last[1]) > jump)) { if (cur.length > 1) pieces.push(cur); cur = p ? [p] : []; continue; }
      cur.push(p);
    }
    if (cur.length > 1) pieces.push(cur);
    return pieces;
  }

  function strokePieces(ctx, pieces, progress, { color, width, alpha, glow, dash, clipTo = null }) {
    const total = pieces.reduce((s, p) => s + p.length - 1, 0);
    let budget = total * M.clamp(progress), head = null;
    ctx.save();
    if (clipTo) clipTo.clip(ctx);
    ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineJoin = "round"; ctx.lineCap = "round";
    if (glow) { ctx.shadowColor = color; ctx.shadowBlur = glow; }
    if (dash) ctx.setLineDash(dash);
    for (const p of pieces) {
      if (budget <= 0) break;
      const m = Math.min(p.length - 1, budget);
      const whole = Math.floor(m), frac = m - whole;
      ctx.beginPath(); ctx.moveTo(...p[0]);
      for (let i = 1; i <= whole; i++) ctx.lineTo(...p[i]);
      if (frac > 0 && whole + 1 < p.length) { head = [p[whole][0] + (p[whole + 1][0] - p[whole][0]) * frac, p[whole][1] + (p[whole + 1][1] - p[whole][1]) * frac]; ctx.lineTo(...head); }
      else head = p[whole];
      ctx.stroke();
      budget -= p.length - 1;
    }
    ctx.restore();
    return head;
  }

  // y = f(x) on [a, b], drawn up to `progress`; returns the head point (screen) for comets/dots.
  function plot(ctx, axes, f, { domain = null, samples = 400, progress = 1, color = "#58CFA9", width = 4, alpha = 1, glow = 0,
    dash = null, jump = 400, clip = true } = {}) {
    if (alpha <= 0 || progress <= 0) return null;
    const [a, b] = domain || [axes.x_range[0], axes.x_range[1]];
    return strokePieces(ctx, samplePieces(axes, f, a, b, samples, jump), progress,
      { color, width, alpha, glow, dash, clipTo: clip ? axes : null });
  }

  // (x, y) = g(s) for s in [s0, s1].
  function parametric(ctx, axes, g, { range = [0, 1], samples = 400, progress = 1, color = "#72C9D8", width = 4, alpha = 1, glow = 0,
    clip = true } = {}) {
    if (alpha <= 0 || progress <= 0) return null;
    const pts = [];
    for (let i = 0; i <= samples; i++) { const s = range[0] + ((range[1] - range[0]) * i) / samples; pts.push(axes.c2p(...g(s))); }
    return strokePieces(ctx, [pts], progress, { color, width, alpha, glow, clipTo: clip ? axes : null });
  }

  // Central-difference derivative (h relative to the axis scale).
  const derivative = (f, x, h = 1e-4) => (f(x + h) - f(x - h)) / (2 * h);

  // Tangent segment at x0 of total length `length` (math units along the line); returns {slope, point}.
  function tangent(ctx, axes, f, x0, { length = 2, color = "#F1CD68", width = 3.5, alpha = 1, glow = 8, clip = true } = {}) {
    const m = derivative(f, x0), y0 = f(x0);
    const dx = length / 2 / Math.sqrt(1 + m * m);
    if (alpha > 0) {
      ctx.save(); if (clip) axes.clip(ctx); ctx.globalAlpha = alpha; ctx.strokeStyle = color; ctx.lineWidth = width; ctx.lineCap = "round";
      if (glow) { ctx.shadowColor = color; ctx.shadowBlur = glow; }
      ctx.beginPath(); ctx.moveTo(...axes.c2p(x0 - dx, y0 - m * dx)); ctx.lineTo(...axes.c2p(x0 + dx, y0 + m * dx)); ctx.stroke();
      ctx.restore();
    }
    return { slope: m, point: axes.c2p(x0, y0) };
  }

  // Region between f and the x axis (or g) over [a, b]; `progress` sweeps it in from a.
  function area(ctx, axes, f, a, b, { g = () => 0, progress = 1, color = "#58CFA9", alpha = 0.35, samples = 200, gradient = true } = {}) {
    if (alpha <= 0 || progress <= 0) return;
    const end = a + (b - a) * M.clamp(progress);
    ctx.save();
    axes.clip(ctx, 0);
    ctx.beginPath();
    for (let i = 0; i <= samples; i++) { const x = a + ((end - a) * i) / samples; const p = axes.c2p(x, f(x)); i ? ctx.lineTo(...p) : ctx.moveTo(...p); }
    for (let i = samples; i >= 0; i--) { const x = a + ((end - a) * i) / samples; ctx.lineTo(...axes.c2p(x, g(x))); }
    ctx.closePath();
    if (gradient) {
      const top = Math.min(...[a, end].map((x) => axes.c2p(x, f(x))[1])), base = axes.c2p(a, 0)[1];
      const gr = ctx.createLinearGradient(0, top - 40, 0, base);
      gr.addColorStop(0, M.rgba(color, alpha)); gr.addColorStop(1, M.rgba(color, alpha * 0.35));
      ctx.fillStyle = gr;
    } else ctx.fillStyle = M.rgba(color, alpha);
    ctx.fill();
    ctx.restore();
  }

  // Riemann rectangles: n slices of [a, b], sample at left/mid/right; `grow` raises them from the axis.
  function riemann(ctx, axes, f, a, b, n, { rule = "left", grow = 1, color = "#72C9D8", alpha = 0.55, stroke = "#EEF1F4", width = 1.2 } = {}) {
    if (alpha <= 0 || grow <= 0) return 0;
    const w = (b - a) / n;
    let sum = 0;
    ctx.save();
    for (let i = 0; i < n; i++) {
      const xl = a + i * w, xs = rule === "left" ? xl : rule === "right" ? xl + w : xl + w / 2;
      const h = f(xs) * M.easeOut(M.clamp(grow * 1.2 - (i / n) * 0.2));
      sum += f(xs) * w;
      const [p0x, p0y] = axes.c2p(xl, 0), [p1x, p1y] = axes.c2p(xl + w, h);
      ctx.fillStyle = M.rgba(color, alpha); ctx.fillRect(p0x, Math.min(p0y, p1y), p1x - p0x, Math.abs(p1y - p0y));
      ctx.strokeStyle = M.rgba(stroke, alpha * 0.8); ctx.lineWidth = width; ctx.strokeRect(p0x, Math.min(p0y, p1y), p1x - p0x, Math.abs(p1y - p0y));
    }
    ctx.restore();
    return sum;
  }

  // Arrows of F(x, y) on a lattice; length is squashed so strong regions do not swamp the picture.
  function vectorField(ctx, axes, F, { step = 1, scale = 0.45, color = "#72C9D8", alpha = 0.7, width = 2, phase = null } = {}) {
    const [x0, x1] = axes.x_range, [y0, y1] = axes.y_range;
    ctx.save(); ctx.lineCap = "round";
    for (let x = Math.ceil(x0 / step) * step; x <= x1 + 1e-9; x += step) {
      for (let y = Math.ceil(y0 / step) * step; y <= y1 + 1e-9; y += step) {
        const [u, v] = F(x, y), mag = Math.hypot(u, v);
        if (mag < 1e-9) continue;
        const L = (step * scale * Math.tanh(mag)) / mag;
        const p = axes.c2p(x - (u * L) / 2, y - (v * L) / 2), q = axes.c2p(x + (u * L) / 2, y + (v * L) / 2);
        const a = alpha * (phase === null ? 1 : 0.35 + 0.65 * (0.5 + 0.5 * Math.sin(phase - (x + y) * 0.9)));
        ctx.strokeStyle = M.rgba(color, a); ctx.fillStyle = M.rgba(color, a); ctx.lineWidth = width;
        ctx.beginPath(); ctx.moveTo(...p); ctx.lineTo(...q); ctx.stroke();
        const ang = Math.atan2(q[1] - p[1], q[0] - p[0]), h = 7;
        ctx.beginPath(); ctx.moveTo(...q);
        ctx.lineTo(q[0] - h * Math.cos(ang - 0.45), q[1] - h * Math.sin(ang - 0.45));
        ctx.lineTo(q[0] - h * Math.cos(ang + 0.45), q[1] - h * Math.sin(ang + 0.45)); ctx.closePath(); ctx.fill();
      }
    }
    ctx.restore();
  }

  function dot(ctx, [x, y], { r = 7, color = "#EEF1F4", alpha = 1, ring = false, glow = 12 } = {}) {
    if (alpha <= 0) return;
    ctx.save(); ctx.globalAlpha = alpha;
    ctx.shadowColor = color; ctx.shadowBlur = glow;
    ctx.beginPath(); ctx.arc(x, y, r, 0, Math.PI * 2);
    if (ring) { ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.fillStyle = "#101416"; ctx.fill(); ctx.stroke(); }
    else { ctx.fillStyle = color; ctx.fill(); }
    ctx.restore();
  }

  // A single horizontal axis (ManimGL NumberLine placement, centred at `center`).
  const NumberLine = {
    manim({ x_range = [-8, 8, 1], width = null, center = [0, 0] } = {}) {
      const axes = Axes.manim({ x_range, y_range: [-1, 1, 1], width, height: 2, center });
      axes.oy = toPx(center)[1];
      axes.single = true;          // draw the horizontal line only
      return axes;
    },
  };

  Object.assign(window.E = window.E || {}, { Axes, NumberLine, plot, parametric, tangent, area, riemann, vectorField, dot, derivative,
    manimToPx: toPx });
})();
