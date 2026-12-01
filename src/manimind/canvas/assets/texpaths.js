// Real-LaTeX formulas drawn as glyph outlines on a canvas (data from manimind.canvas.texsvg).
// Same API shape as E.Formulas (add/reset/show/part/enter/morph/centre/box) so scenes can switch,
// plus what DOM text cannot do: stroke-then-fill "write" and true outline morphs between glyphs.
// Retained mode: calls during a seek only record state; render(ctx) draws everything at the end.
"use strict";

(function () {
  const K = 72;                       // points per resampled contour (morphs)
  const TOKEN = /[MLHVCSQTZmlhvcsqtz]|-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?/g;

  // SVG path d -> list of contours, each a list of cubic segments [[x0,y0],[x1,y1],[x2,y2],[x3,y3]].
  function parsePath(d) {
    const t = d.match(TOKEN);
    const contours = [];
    let i = 0, cmd = null, cur = [0, 0], start = [0, 0], seg = null, lastCtrl = null, lastQ = null;
    const num = () => parseFloat(t[i++]);
    const line = (p) => { seg.push([cur, lerp2(cur, p, 1 / 3), lerp2(cur, p, 2 / 3), p]); cur = p; lastCtrl = null; };
    while (i < t.length) {
      if (/[A-Za-z]/.test(t[i])) cmd = t[i++];
      const rel = cmd === cmd.toLowerCase();
      const C = cmd.toUpperCase();
      const pt = () => { const x = num(), y = num(); return rel ? [cur[0] + x, cur[1] + y] : [x, y]; };
      if (C === "Z") { if (seg && (cur[0] !== start[0] || cur[1] !== start[1])) line(start); if (seg && seg.length) contours.push(seg); seg = null; cur = start; continue; }
      if (C === "M") { if (seg && seg.length) contours.push(seg); cur = pt(); start = cur; seg = []; cmd = rel ? "l" : "L"; continue; }
      if (!seg) { seg = []; start = cur; }
      if (C === "L") line(pt());
      else if (C === "H") { const x = num(); line([rel ? cur[0] + x : x, cur[1]]); }
      else if (C === "V") { const y = num(); line([cur[0], rel ? cur[1] + y : y]); }
      else if (C === "C") { const a = pt(), b = pt(), p = pt(); seg.push([cur, a, b, p]); lastCtrl = b; cur = p; }
      else if (C === "S") { const a = lastCtrl ? [2 * cur[0] - lastCtrl[0], 2 * cur[1] - lastCtrl[1]] : cur; const b = pt(), p = pt(); seg.push([cur, a, b, p]); lastCtrl = b; cur = p; }
      else if (C === "Q") { const q = pt(), p = pt(); seg.push([cur, lerp2(cur, q, 2 / 3), lerp2(p, q, 2 / 3), p]); lastCtrl = null; lastQ = q; cur = p; continue; }
      else if (C === "T") {   // smooth quadratic: control point reflects the previous Q/T control (TrueType outlines)
        const q = lastQ ? [2 * cur[0] - lastQ[0], 2 * cur[1] - lastQ[1]] : cur, p = pt();
        seg.push([cur, lerp2(cur, q, 2 / 3), lerp2(p, q, 2 / 3), p]); lastCtrl = null; lastQ = q; cur = p; continue;
      }
      else throw new Error("unsupported path command " + cmd);
      lastQ = null;
    }
    if (seg && seg.length) contours.push(seg);
    return contours;
  }
  const lerp2 = (a, b, k) => [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k];
  const bez = (s, u) => {
    const v = 1 - u;
    return [v * v * v * s[0][0] + 3 * v * v * u * s[1][0] + 3 * v * u * u * s[2][0] + u * u * u * s[3][0],
      v * v * v * s[0][1] + 3 * v * v * u * s[1][1] + 3 * v * u * u * s[2][1] + u * u * u * s[3][1]];
  };

  // Dense polyline of a contour, then n points evenly spaced by arc length.
  function polyline(contour, per = 12) {
    const pts = [contour[0][0]];
    for (const s of contour) for (let j = 1; j <= per; j++) pts.push(bez(s, j / per));
    return pts;
  }
  function resample(pts, n) {
    const cum = [0];
    for (let i = 1; i < pts.length; i++) cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    const L = cum[cum.length - 1] || 1, out = [];
    let j = 1;
    for (let i = 0; i < n; i++) {
      const target = (L * i) / n;
      while (j < cum.length - 1 && cum[j] < target) j++;
      const k = (target - cum[j - 1]) / Math.max(1e-9, cum[j] - cum[j - 1]);
      out.push(lerp2(pts[j - 1], pts[j], M.clamp(k)));
    }
    return out;
  }
  const area = (p) => { let a = 0; for (let i = 0; i < p.length; i++) { const q = p[(i + 1) % p.length]; a += p[i][0] * q[1] - q[0] * p[i][1]; } return a / 2; };
  const centroid = (p) => p.reduce((s, q) => [s[0] + q[0] / p.length, s[1] + q[1] / p.length], [0, 0]);

  class TexFormulas {
    constructor(data) {
      this.data = data;
      this.items = {};
      this.glyph = {};          // key -> {path: Path2D, contours: [[pts]], resampled: [[K pts]], bbox}
      this.pairs = {};          // cached contour pairings for morphs
      this.globalAlpha = 1;
      this.reset();
    }

    glyphInfo(key) {
      if (!this.glyph[key]) {
        const d = this.data.glyphs[key];
        const contours = parsePath(d).map((c) => polyline(c));
        const flat = contours.flat();
        const xs = flat.map((p) => p[0]), ys = flat.map((p) => p[1]);
        this.glyph[key] = { path: new Path2D(d), contours, resampled: contours.map((c) => resample(c, K)),
          bbox: [Math.min(...xs), Math.min(...ys), Math.max(...xs), Math.max(...ys)] };
      }
      return this.glyph[key];
    }

    add(id, { x, y, size = 64, color = "#EEF1F4" }) {
      const f = this.data.formulas[id];
      if (!f) throw new Error("no compiled formula " + id);
      const s = size / 10;                                   // px per pt: KaTeX 1em = size px, TeX 1em = 10 pt
      const left = x - (f.width * s) / 2, top = y - (f.height * s) / 2;
      const glyphs = [], parts = {};
      let u = 0;
      for (const it of f.items) {
        const pid = it.pid || `_u${u++}`;
        let box;
        if (it.rect) {
          const [rx, ry, rw, rh] = it.rect;
          box = [left + rx * s, top + ry * s, left + (rx + rw) * s, top + (ry + rh) * s];
        } else {
          const b = this.glyphInfo(it.glyph).bbox;
          box = [left + (it.x + b[0]) * s, top + (it.y + b[1]) * s, left + (it.x + b[2]) * s, top + (it.y + b[3]) * s];
        }
        const g = { pid, key: it.glyph || null, rect: it.rect || null, ox: left + (it.x || 0) * s, oy: top + (it.y || 0) * s, s, box,
          color: (it.pid && f.colors[it.pid]) || color, untagged: !it.pid };
        glyphs.push(g);
        (parts[pid] = parts[pid] || []).push(g);
      }
      const partInfo = {};
      for (const [pid, gs] of Object.entries(parts)) {
        const b = [Math.min(...gs.map((g) => g.box[0])), Math.min(...gs.map((g) => g.box[1])),
          Math.max(...gs.map((g) => g.box[2])), Math.max(...gs.map((g) => g.box[3]))];
        partInfo[pid] = { glyphs: gs, cx: (b[0] + b[2]) / 2, cy: (b[1] + b[3]) / 2, w: b[2] - b[0], h: b[3] - b[1], box: b,
          color: gs[0].color };
      }
      this.items[id] = { glyphs, parts: partInfo, x, y, size, color, box: [left, top, left + f.width * s, top + f.height * s] };
      return this.items[id];
    }

    reset() { this.state = {}; this.draws = []; this.globalAlpha = 1; }
    st(id) { return (this.state[id] = this.state[id] || { opacity: 0, dx: 0, dy: 0, scale: 1, parts: {}, write: null, handled: false }); }
    show(id, { opacity = 1, dx = 0, dy = 0, scale = 1 } = {}) { Object.assign(this.st(id), { opacity: M.clamp(opacity), dx, dy, scale }); }
    visible(id) { const s = this.state[id]; return !!s && (s.opacity > 0 || s.handled); }
    part(id, pid, { opacity = 1, dx = 0, dy = 0, scale = 1, color = null } = {}) { this.st(id).parts[pid] = { opacity, dx, dy, scale, color }; }
    tint(id, pid, color) { const p = (this.st(id).parts[pid] = this.st(id).parts[pid] || {}); p.color = color; }
    halo(id, pid, value) { const p = (this.st(id).parts[pid] = this.st(id).parts[pid] || {}); p.halo = value; }
    // "write": each glyph is outlined stroke by stroke, then filled (ManimGL's Write); "fade": plain fade.
    enter(id, k, kind = "write") { const s = this.st(id); s.opacity = kind === "fade" ? M.clamp(k) : 1; s.write = kind === "write" ? M.clamp(k) : null; }
    centre(id, pid) { const p = this.items[id].parts[pid]; return [p.cx, p.cy]; }
    box(id, ...pids) {
      const ps = pids.map((pid) => this.items[id].parts[pid].box);
      return [Math.min(...ps.map((b) => b[0])), Math.min(...ps.map((b) => b[1])), Math.max(...ps.map((b) => b[2])), Math.max(...ps.map((b) => b[3]))];
    }

    // Morph into `toId` from sources [{id, keep}], k in 0..1. Options as E.Formulas.morph: map/merge/auto,
    // with {src, bow, cross}; cross now morphs the glyph outline itself (2 -> 3, minus -> equals).
    morph(toId, sources, k, { map = {}, merge = {}, auto = true } = {}) {
      const e = M.easeInOut(k);
      const B = this.items[toId];
      const srcs = sources.map((s) => (typeof s === "string" ? { id: s } : s));
      const first = srcs[0].id;
      const used = new Set();
      this.st(toId).handled = true;
      for (const s of srcs) if (!s.keep) this.st(s.id).handled = true; else this.show(s.id);
      const late = M.smooth((e - 0.45) / 0.55);
      const resolve = (ref) => { const [fid, pid] = ref.includes(":") ? ref.split(":") : [first, ref]; return { fid, pid, part: this.items[fid].parts[pid] }; };
      // untagged glyphs (delimiters, brackets) pair with identical outlines in the first source, in order
      const freeSrc = {};
      for (const [pid, p] of Object.entries(this.items[first].parts)) if (pid.startsWith("_u")) (freeSrc[p.glyphs[0].key] = freeSrc[p.glyphs[0].key] || []).push(pid);
      for (const [pid, p] of Object.entries(B.parts)) {
        let spec = map[pid];
        if (spec === undefined && pid.startsWith("_u")) { const q = freeSrc[p.glyphs[0].key]; spec = q && q.length ? q.shift() : null; }
        else if (spec === undefined && auto && this.items[first].parts[pid]) spec = pid;
        if (!spec) { for (const g of p.glyphs) this.draws.push({ g, alpha: late, scale: 0.7 + 0.3 * late }); continue; }
        const o = typeof spec === "string" ? { src: spec } : spec;
        const { fid, pid: spid, part: S } = resolve(o.src);
        used.add(`${fid}:${spid}`);
        // Pair glyphs inside the part: identical outlines first (in order, they just move), then the rest
        // in order (their outlines morph); unpaired targets fade in, unpaired sources fade out.
        const freeA = S.glyphs.map(() => true), pairs = [];
        const restB = [];
        for (const b of p.glyphs) {
          const i = S.glyphs.findIndex((a, j) => freeA[j] && a.key && a.key === b.key);
          if (i >= 0) { freeA[i] = false; pairs.push([S.glyphs[i], b]); } else restB.push(b);
        }
        const restA = S.glyphs.filter((_, j) => freeA[j]);
        restB.forEach((b, i) => { if (i < restA.length) pairs.push([restA[i], b]); else this.draws.push({ g: b, alpha: late, scale: 0.7 + 0.3 * late }); });
        restA.slice(restB.length).forEach((a) => this.draws.push({ g: a, alpha: 1 - M.smooth(e / 0.5), shift: [0, -10 * e] }));
        for (const [a, b] of pairs) this.draws.push({ from: a, to: b, k: e, bow: o.bow || 0, alpha: 1, color: b.color, fromColor: a.color });
      }
      for (const s of srcs) {
        if (s.keep) continue;
        for (const [pid, p] of Object.entries(this.items[s.id].parts)) {
          const key = `${s.id}:${pid}`;
          if (used.has(key)) continue;
          if (pid.startsWith("_u") && s.id === first && !Object.values(freeSrc).some((q) => q.includes(pid))) continue;  // paired
          const into = merge[key] !== undefined ? merge[key] : (s.id === first ? merge[pid] : undefined);
          for (const g of p.glyphs) {
            if (into !== undefined) {
              const t = B.parts[into];
              this.draws.push({ g, alpha: 1 - M.smooth((e - 0.55) / 0.45), shift: [(t.cx - p.cx) * e, (t.cy - p.cy) * e] });
            } else this.draws.push({ g, alpha: 1 - M.smooth(e / 0.45), shift: [0, -10 * e] });
          }
        }
      }
    }

    // ---------- drawing ----------
    contoursAt(g, tx = 0, ty = 0, sc = 1, cx = 0, cy = 0) {
      const info = this.glyphInfo(g.key);
      return info.resampled.map((c) => c.map(([x, y]) => [cx + (g.ox + x * g.s - cx) * sc + tx, cy + (g.oy + y * g.s - cy) * sc + ty]));
    }

    pair(a, b) {   // contour correspondence between two glyph outlines (largest first, start points aligned)
      const key = a.key + ">" + b.key;
      if (!this.pairs[key]) {
        const ca = this.glyphInfo(a.key).resampled, cb = this.glyphInfo(b.key).resampled;
        const order = (cs) => cs.map((c, i) => [i, Math.abs(area(c))]).sort((p, q) => q[1] - p[1]).map((p) => p[0]);
        const oa = order(ca), ob = order(cb), n = Math.max(oa.length, ob.length), out = [];
        for (let i = 0; i < n; i++) {
          const ia = oa[i] ?? null, ib = ob[i] ?? null;
          let shift = 0;
          if (ia !== null && ib !== null) {
            let best = Infinity;
            for (let s = 0; s < K; s++) {
              let d = 0;
              for (let j = 0; j < K; j += 3) { const p = ca[ia][j], q = cb[ib][(j + s) % K]; d += (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2; }
              if (d < best) { best = d; shift = s; }
            }
          }
          out.push({ ia, ib, shift });
        }
        this.pairs[key] = out;
      }
      return this.pairs[key];
    }

    render(ctx) {
      ctx.save();
      for (const [id, item] of Object.entries(this.items)) {
        const s = this.state[id];
        if (!s || s.handled || s.opacity <= 0) continue;
        const n = item.glyphs.length;
        item.glyphs.forEach((g, i) => {
          const p = s.parts[g.pid] || {};
          const alpha = this.globalAlpha * s.opacity * (p.opacity ?? 1);
          if (alpha <= 0) return;
          const color = p.color || g.color;
          const pc = item.parts[g.pid];
          if (p.halo) M.halo(ctx, pc.box, color, p.halo, 6);
          const fx = (x) => (item.x + (x - item.x) * s.scale + s.dx), fy = (y) => (item.y + (y - item.y) * s.scale + s.dy);
          const tx = fx(pc.cx) - pc.cx + (p.dx || 0), ty = fy(pc.cy) - pc.cy + (p.dy || 0), sc = s.scale * (p.scale ?? 1);
          if (s.write === null) this.fillGlyph(ctx, g, color, alpha, tx, ty, sc, pc.cx, pc.cy);
          else this.writeGlyph(ctx, g, color, alpha, s.write * (1 + 0.6) - 0.6 * (i / Math.max(1, n - 1)), tx, ty, sc, pc.cx, pc.cy);
        });
      }
      for (const d of this.draws) this.drawMorph(ctx, d);
      ctx.restore();
    }

    fillGlyph(ctx, g, color, alpha, tx = 0, ty = 0, sc = 1, cx = 0, cy = 0) {
      ctx.save();
      ctx.globalAlpha = M.clamp(alpha);
      ctx.fillStyle = color;
      ctx.translate(cx + tx, cy + ty); ctx.scale(sc, sc); ctx.translate(-cx, -cy);
      if (g.rect) ctx.fillRect(g.box[0], g.box[1], g.box[2] - g.box[0], g.box[3] - g.box[1]);
      else { ctx.translate(g.ox, g.oy); ctx.scale(g.s, g.s); ctx.fill(this.glyphInfo(g.key).path); }
      ctx.restore();
    }

    // Outline drawn progressively, then the fill fades in while the outline fades out.
    writeGlyph(ctx, g, color, alpha, local, tx, ty, sc, cx, cy) {
      local = M.clamp(local);
      if (local <= 0) return;
      if (g.rect) { this.fillGlyph(ctx, g, color, alpha * M.smooth(local), tx, ty, sc, cx, cy); return; }
      const draw = M.clamp(local / 0.6), fill = M.smooth((local - 0.45) / 0.55);
      const contours = this.glyphInfo(g.key).contours.map((c) => c.map(([x, y]) => [cx + (g.ox + x * g.s - cx) * sc + tx, cy + (g.oy + y * g.s - cy) * sc + ty]));
      ctx.save();
      ctx.strokeStyle = color; ctx.lineWidth = Math.max(1.2, 0.045 * g.s * 10); ctx.lineJoin = "round"; ctx.lineCap = "round";
      ctx.globalAlpha = M.clamp(alpha * (1 - fill * 0.85));
      for (const c of contours) {
        const m = Math.max(2, Math.round(c.length * draw));
        ctx.beginPath(); ctx.moveTo(...c[0]);
        for (let i = 1; i < m; i++) ctx.lineTo(...c[i]);
        if (draw >= 1) ctx.closePath();
        ctx.stroke();
      }
      ctx.restore();
      if (fill > 0) this.fillGlyph(ctx, g, color, alpha * fill, tx, ty, sc, cx, cy);
    }

    drawMorph(ctx, d) {
      const alpha = this.globalAlpha * M.clamp(d.alpha);
      if (alpha <= 0) return;
      if (d.g) {   // a single glyph fading/drifting (source leftovers or unmatched targets)
        const sc = d.scale ?? 1, [sx, sy] = d.shift || [0, 0];
        const pcx = (d.g.box[0] + d.g.box[2]) / 2, pcy = (d.g.box[1] + d.g.box[3]) / 2;
        this.fillGlyph(ctx, d.g, d.g.color, alpha, sx, sy, sc, pcx, pcy);
        return;
      }
      const { from: a, to: b, k } = d;
      const ac = [(a.box[0] + a.box[2]) / 2, (a.box[1] + a.box[3]) / 2], bc = [(b.box[0] + b.box[2]) / 2, (b.box[1] + b.box[3]) / 2];
      const dx = bc[0] - ac[0], dy = bc[1] - ac[1], L = Math.hypot(dx, dy) || 1;
      const bow = d.bow * Math.sin(Math.PI * k);
      const off = [(-dy / L) * bow, (dx / L) * bow];
      const color = mixColor(d.fromColor, d.color, k);
      if (a.key && b.key && a.key === b.key && !a.rect) {   // same glyph: rigid move along the arc, scale between sizes
        const sc = a.s + (b.s - a.s) * k;
        const ox = a.ox + (b.ox - a.ox) * k + off[0], oy = a.oy + (b.oy - a.oy) * k + off[1];
        ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = color;
        ctx.translate(ox, oy); ctx.scale(sc, sc); ctx.fill(this.glyphInfo(a.key).path); ctx.restore();
        return;
      }
      if (a.rect || b.rect) {   // rules: interpolate the box
        const bx = a.box.map((v, i) => v + (b.box[i] - v) * k);
        ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = color;
        ctx.fillRect(bx[0] + off[0], bx[1] + off[1], bx[2] - bx[0], bx[3] - bx[1]); ctx.restore();
        return;
      }
      // different glyphs: interpolate resampled outlines contour by contour
      const A = this.contoursAt(a), Bc = this.contoursAt(b);
      const ca = centroid(A.flat()), cb = centroid(Bc.flat());
      ctx.save(); ctx.globalAlpha = alpha; ctx.fillStyle = color; ctx.beginPath();
      for (const { ia, ib, shift } of this.pair(a, b)) {
        const P = ia !== null ? A[ia] : Array(K).fill(ca), Q = ib !== null ? Bc[ib] : Array(K).fill(cb);
        for (let j = 0; j < K; j++) {
          const p = P[j], q = Q[(j + shift) % K];
          const x = p[0] + (q[0] - p[0]) * k + off[0], y = p[1] + (q[1] - p[1]) * k + off[1];
          if (j === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.closePath();
      }
      ctx.fill("evenodd");
      ctx.restore();
    }
  }

  function mixColor(a, b, k) {
    if (!a || !b || a === b) return b || a;
    const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
    return "#" + [16, 8, 0].map((s) => Math.round((pa >> s & 255) + ((pb >> s & 255) - (pa >> s & 255)) * M.clamp(k))
      .toString(16).padStart(2, "0")).join("");
  }

  window.E = window.E || {};
  window.E.TexFormulas = TexFormulas;
  window.E.parseSvgPath = parsePath;
})();
