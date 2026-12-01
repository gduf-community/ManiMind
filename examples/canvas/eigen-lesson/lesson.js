// 特征向量 · 完整一课（3b1b 风格，静音预览）. See storyboard.md.
// One clock (CUES); every shot is a pure function of t. Style from B3 (ManimGL numbers), formulas are real LaTeX.
"use strict";

const CUES = {
  title: 0.3, question: 1.4, titleOut: 3.6, grid: 4.0, arrows: 5.0, matrix: 6.0, apply1: 7.0, revert1: 10.5,
  focus: 12.0, sweep: 12.6, sweepEnd: 23.0,
  lines: 24.5, apply2: 26.5, def: 30.0, defLam: 31.6, neg: 34.0, negApply: 36.0, negLabel: 39.5,
  algebra: 44.0, def2: 47.0, def3: 49.5, def4: 52.5, det: 57.5, slider: 61.5, poly: 85.5, roots: 89.0, rootsBox: 92.0,
  examples: 100.0, exApply: 104.0, exShear: 112.0, exRot: 117.0, exScale: 122.0,
  power: 132.0, powerSteps: 136.0, summary: 170.0, sum2: 173.5, fadeOut: 183.5, end: 185.0,
};

const NARRATION = [
  [0.8, 3.8, "特征向量。先问一个问题：哪些方向在变换后不转？"],
  [6.0, 11.5, "矩阵 A 作用在整个平面上，大多数箭头不仅长度变了，方向也转了。"],
  [12.5, 23.0, "让一支箭头转一整圈，右边记下它和变换后箭头之间的夹角。夹角回到零的地方，就是我们要找的方向。"],
  [24.5, 33.5, "原来只有两条直线上的箭头不转，它们只被拉长或缩短。伸缩的倍数叫做特征值：这条线上是三，那条线上是一。"],
  [34.5, 43.0, "如果倍数是负的，箭头会翻到反方向，但仍然留在同一条直线上。"],
  [44.5, 56.0, "怎样不靠转圈把它们找出来？从 A v 等于 λ v 出发。把 λ v 写成 λ 乘单位矩阵再乘 v，移到左边，再把 v 提出来。"],
  [56.5, 61.0, "要让不是零的向量被压成零，A 减 λI 必须把平面压成一条线，也就是行列式等于零。"],
  [61.5, 84.0, "拖动 λ 看看：单位正方形的面积随 λ 变化，在 λ 等于一和三时恰好变成零。"],
  [85.5, 99.0, "解这个方程，得到两个特征值，再代回去就能求出特征方向。"],
  [100.5, 131.0, "再看三个例子。剪切只有一条特征直线；旋转九十度没有任何方向保持不动；均匀放大时，每个方向都是特征方向。"],
  [132.5, 169.0, "特征向量有什么用？把同一个矩阵反复作用。沿三倍方向的部分每次乘三，另一部分保持不变，所以几次之后，任何箭头都会越来越贴近这条直线。"],
  [170.5, 182.5, "特征向量是变换中不转的方向；特征值是沿这个方向伸缩的倍数。"],
];

window.createFilm = () => {
  const cu = document.getElementById("under").getContext("2d");
  const ct = document.getElementById("tex").getContext("2d");
  const co = document.getElementById("over").getContext("2d");
  const K = B3.C, C = CUES, sm = B3.smooth;
  const A = [[2, 1], [1, 2]], Bm = [[1, 2], [2, 1]];
  const D1 = [Math.SQRT1_2, Math.SQRT1_2], D2 = [Math.SQRT1_2, -Math.SQRT1_2];
  const EIG1 = K.YELLOW, EIG2 = K.TEAL;
  const P = (t, t0, d) => M.clamp((t - t0) / d);            // linear progress
  const S = (t, t0, d) => sm((t - t0) / d);                 // smooth progress
  const track = (t, v, segs) => { for (const [t0, d, to] of segs) { if (t <= t0) break; v = v + (to - v) * S(t, t0, d); } return v; };
  const mat = (k, T) => E.lerpMat(E.I, T, k);
  const mul = (m, v) => E.apply(m, v);
  const mix = (a, b, k) => {
    const pa = parseInt(a.slice(1), 16), pb = parseInt(b.slice(1), 16);
    return "#" + [16, 8, 0].map((s) => Math.round((pa >> s & 255) + ((pb >> s & 255) - (pa >> s & 255)) * M.clamp(k)).toString(16).padStart(2, "0")).join("");
  };

  // ---------- formulas ----------
  const F = new E.TexFormulas(window.TEX);
  F.add("title", { x: 960, y: 430, size: 110 });
  F.add("q", { x: 960, y: 580, size: 52 });
  F.add("mat", { x: 250, y: 130, size: 44 });
  F.add("matB", { x: 250, y: 130, size: 44 });
  for (const id of ["def", "def2", "def3", "def4"]) F.add(id, { x: 1520, y: 190, size: 50 });
  F.add("det", { x: 1520, y: 290, size: 50 });
  F.add("poly", { x: 1520, y: 290, size: 50 });
  F.add("roots", { x: 1520, y: 390, size: 50 });
  F.add("shear", { x: 330, y: 235, size: 40 });
  F.add("rot", { x: 960, y: 235, size: 40 });
  F.add("scale", { x: 1590, y: 235, size: 40 });
  F.add("power", { x: 1560, y: 200, size: 56 });
  F.add("sum1", { x: 960, y: 450, size: 58 });
  F.add("sum2", { x: 960, y: 560, size: 58 });
  const write = (id, t, t0, dur = 1.4, out = Infinity, outDur = 0.6) => {
    if (t < t0 || t >= out + outDur) return;
    const k = (t - t0) / dur;
    if (k < 1) F.enter(id, k, "write"); else F.show(id, { opacity: 1 - P(t, out, outDur) });
  };

  // ---------- captions (estimated windows until voiced) ----------
  const caps = [];
  for (const [t0, t1, text] of NARRATION) {
    const parts = text.split(/(?<=[，。；：？])/).map((s) => s.replace(/[，。；：？]$/, "")).filter(Boolean);
    const merged = [];
    for (const p of parts) { if (merged.length && merged[merged.length - 1].length + p.length <= 16) merged[merged.length - 1] += "  " + p; else merged.push(p); }
    const total = merged.reduce((s, m) => s + m.length, 0);
    let cur = t0;
    for (const m of merged) { const span = ((t1 - t0) * m.length) / total; caps.push({ start: cur, end: cur + span - 0.05, runs: [[m, K.GREY_A]] }); cur += span; }
  }

  // ---------- the ring of vectors ----------
  const RING = Array.from({ length: 16 }, (_, i) => {
    const th = (i * Math.PI) / 8;
    return { i, v: [1.4 * Math.cos(th), 1.4 * Math.sin(th)], eig: i % 8 === 2 ? 1 : i % 8 === 6 ? 2 : 0 };
  });

  // ---------- section 1: sweep a vector, plot the angle to its image ----------
  const sweepTheta = (t) => 2 * Math.PI * sm((t - C.sweep) / (C.sweepEnd - C.sweep));
  const signedAngle = (u, w) => Math.atan2(u[0] * w[1] - u[1] * w[0], u[0] * w[0] + u[1] * w[1]);
  const g = (th) => (signedAngle([Math.cos(th), Math.sin(th)], mul(A, [Math.cos(th), Math.sin(th)])) * 180) / Math.PI;
  const inset = new E.Axes({ x_range: [0, 360, 90], y_range: [-30, 30, 15], ox: 1300, oy: 770, sx: 520 / 360, sy: 150 / 30 });
  const crossings = [45, 135, 225, 315].map((deg) => {   // film time when the sweep passes each zero
    let lo = C.sweep, hi = C.sweepEnd;
    for (let i = 0; i < 40; i++) { const mid = (lo + hi) / 2; if ((sweepTheta(mid) * 180) / Math.PI < deg) lo = mid; else hi = mid; }
    return { deg, t: hi, color: deg % 180 === 45 ? EIG1 : EIG2 };
  });

  // ---------- section 3: lambda slider ----------
  const lam = (t) => track(t, 0, [[C.slider, 3.0, 1], [C.slider + 5.0, 5.0, 3], [C.slider + 12.0, 3.0, 4], [C.slider + 17.5, 3.0, 2.0]]);
  const detOf = (l) => (2 - l) ** 2 - 1;
  const detAxes = new E.Axes({ x_range: [-0.5, 4.5, 1], y_range: [-1.5, 5.5, 1], ox: 1330 + 0.5 * 100, oy: 840 - 1.5 * 40, sx: 100, sy: 40 });
  const lamLine = new E.Axes({ x_range: [-0.5, 4.5, 1], y_range: [-1, 1, 1], ox: 1330 + 50, oy: 925, sx: 100, sy: 1 });
  lamLine.single = true;

  // ---------- section 4: three example planes ----------
  const EX = [
    { id: "shear", T: [[1, 1], [0, 1]], cx: 330, eig: [[1, 0]], note: null },
    { id: "rot", T: [[0, -1], [1, 0]], cx: 960, eig: [], note: "没有实数特征值" },
    { id: "scale", T: [[2, 0], [0, 2]], cx: 1590, eig: Array.from({ length: 8 }, (_, i) => [Math.cos((i * Math.PI) / 8), Math.sin((i * Math.PI) / 8)]), note: null },
  ];

  // ---------- section 5: repeated application ----------
  const U = [1.0, -0.7];
  const powers = [U];
  for (let n = 1; n <= 5; n++) powers.push(mul(A, powers[n - 1]));
  const stepK = (t) => { // continuous n in [0, 5]
    let n = 0;
    for (let i = 0; i < 5; i++) n += S(t, C.powerSteps + 4 * i, 2.2);
    return n;
  };
  const pointAt = (n) => { const i = Math.min(4, Math.floor(n)), f = n - i; return [powers[i][0] + (powers[i + 1][0] - powers[i][0]) * f, powers[i][1] + (powers[i + 1][1] - powers[i][1]) * f]; };

  function seek(t) {
    F.reset();
    for (const c of [cu, ct, co]) c.clearRect(0, 0, 1920, 1080);
    cu.fillStyle = K.BLACK; cu.fillRect(0, 0, 1920, 1080);

    // ===== main plane (sections 1-3, 5-6) =====
    const mainA = ((1 - P(t, C.examples, 1.2)) + P(t, C.power - 0.5, 1.0)) * (1 - P(t, C.summary, 0.8));
    let unit = 90;
    if (t >= C.power) { const n = stepK(t); const r = Math.hypot(...pointAt(n)); unit = 90 / Math.max(1, r / 3.6); }
    const cam = { cx: 700, cy: 560, unit };
    // which matrix acts on the plane now
    let m = E.I;
    const k1 = track(t, 0, [[C.apply1, 3.0, 1], [C.revert1, 1.0, 0]]);
    const k2 = track(t, 0, [[C.apply2, 3.0, 1], [C.neg, 1.0, 0]]);
    const k3 = track(t, 0, [[C.negApply, 3.0, 1], [C.algebra, 1.0, 0]]);
    if (t < C.lines) m = mat(k1, A);
    else if (t < C.neg + 1.0) m = mat(k2, A);
    else if (t < C.slider - 1) m = mat(k3, Bm);
    else if (t < C.examples) { const l = lam(t); const blend = S(t, C.slider - 1, 1.2); m = mat(blend, [[2 - l, 1], [1, 2 - l]]); }
    if (mainA > 0) {
      const moving = Math.max(k1, k2, k3, t >= C.slider - 1 && t < C.examples ? 1 : 0);
      if (moving > 0.001) B3.ghostPlane(cu, cam, { alpha: mainA });
      const zoomed = 90 / cam.unit;
      const sliding = t >= C.slider - 1 && t < C.examples;
      B3.plane(cu, cam, m, { create: P(t, C.grid, 1.6), extent: Math.ceil(14 * zoomed), faded: !sliding && zoomed < 2, fadedAlpha: 0.3,
        step: 2 ** Math.max(0, Math.ceil(Math.log2(zoomed) - 0.3)),
        alpha: mainA * (t >= C.power ? 0.6 : sliding ? 0.45 : 1) });
    }

    // ===== section 1 =====
    write("title", t, C.title, 1.6, C.titleOut);
    write("q", t, C.question, 1.6, C.titleOut);
    // matrix card: written, then morphed to [[1,2],[2,1]] and back; never two cards at once
    if (t < C.neg) write("mat", t, C.matrix, 1.2);
    else if (t >= C.algebra + 1.0) F.show("mat", { opacity: 1 - P(t, C.examples - 1.0, 0.6) });
    const sweepOn = P(t, C.focus, 0.6) * (1 - P(t, C.lines, 0.6));
    for (const r of RING) {
      const grow = sm(B3.lagged(P(t, C.arrows, 1.0), r.i, 16, 0.08));
      const dim = r.eig ? 1 - 0.85 * sweepOn : 1 - 0.85 * sweepOn;
      const s2 = t >= C.lines ? (r.eig ? 1 : 0.25) : 1;
      const out = 1 - P(t, C.algebra, 0.8);
      let color = K.GREY_A;
      if (r.eig && t >= C.lines) color = mix(K.GREY_A, r.eig === 1 ? EIG1 : EIG2, P(t, C.lines + (r.eig === 1 ? 0 : 0.5), 0.6));
      B3.vector(cu, cam, [0, 0], mul(m, r.v), { color, alpha: grow * dim * s2 * out * mainA, grow: 1, thickness: r.eig && t >= C.lines ? 4 : 3 });
    }
    if (sweepOn > 0) {
      const th = sweepTheta(t), v = [1.9 * Math.cos(th), 1.9 * Math.sin(th)], Av = mul(A, v);
      B3.vector(cu, cam, [0, 0], Av, { color: K.BLUE_C, alpha: sweepOn, thickness: 4 });
      B3.vector(cu, cam, [0, 0], v, { color: K.WHITE, alpha: sweepOn, thickness: 4 });
      const a0 = Math.atan2(v[1], v[0]), a1 = Math.atan2(Av[1], Av[0]);
      let d = a1 - a0; while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      E.arc(cu, cam, 0.8, a0, a0 + d, { color: K.GOLD_C, width: 3, alpha: sweepOn });
      E.text(co, "v", ...E.toScreen(cam, [v[0] * 1.12, v[1] * 1.12]), { font: "italic 34px KaTeX_Math", color: K.WHITE, alpha: sweepOn, align: "center" });
      E.text(co, "Av", ...E.toScreen(cam, [Av[0] * 1.08, Av[1] * 1.08]), { font: "italic 34px KaTeX_Math", color: K.BLUE_C, alpha: sweepOn, align: "center" });
      // inset: angle between v and Av as v turns
      B3.backgroundRect(cu, [1270, 590, 1850, 960], { buff: 0, alpha: sweepOn });
      inset.draw(cu, { alpha: sweepOn, font: "22px KaTeX_Main", exclude: [], labelColor: K.GREY_B, color: K.GREY_B });
      E.text(co, "v 的方向", 1840, 805, { font: '400 24px "Songti SC"', color: K.GREY_B, alpha: sweepOn, align: "right" });
      E.text(co, "夹角", 1300, 610, { font: '400 24px "Songti SC"', color: K.GOLD_C, alpha: sweepOn });
      const deg = (th * 180) / Math.PI;
      E.plot(cu, inset, (x) => g((x * Math.PI) / 180), { domain: [0, Math.max(0.01, deg)], samples: 300, color: K.GOLD_C, width: 3, clip: false });
      E.dot(co, inset.c2p(deg, g(th)), { r: 6, color: K.GOLD_C, glow: 0, alpha: sweepOn });
      for (const c of crossings) {
        if (t < c.t) continue;
        E.dot(co, inset.c2p(c.deg, 0), { r: 7, color: c.color, glow: 0, alpha: sweepOn });
        B3.flash(co, inset.c2p(c.deg, 0), P(t, c.t, 0.7), { color: c.color, radius: 40, length: 18 });
        const dir = [Math.cos((c.deg * Math.PI) / 180), Math.sin((c.deg * Math.PI) / 180)];
        B3.spanLine(cu, cam, dir, { color: c.color, alpha: 0.55 * sweepOn, create: P(t, c.t, 0.8), width: 2 });
      }
    }

    // ===== section 2 =====
    if (t >= C.lines && t < C.examples) {
      const fadeLines = t >= C.algebra ? 0.4 + 0.6 * (1 - P(t, C.algebra, 0.8)) : 1;
      B3.spanLine(cu, cam, D1, { color: EIG1, create: P(t, C.lines, 1.2), alpha: fadeLines });
      B3.spanLine(cu, cam, D2, { color: EIG2, create: P(t, C.lines + 0.5, 1.2), alpha: fadeLines });
      for (const [dir, c, t0] of [[D1, EIG1, C.lines + 1.3], [D2, EIG2, C.lines + 1.8]]) {
        B3.passingFlash(co, [E.toScreen(cam, [-dir[0] * 8, -dir[1] * 8]), E.toScreen(cam, [dir[0] * 8, dir[1] * 8])], P(t, t0, 1.0), { color: c, width: 7 });
      }
    }
    if (t >= C.apply2 && t < C.algebra) {
      const a = P(t, C.apply2, 0.4) * (1 - P(t, C.algebra - 0.6, 0.6));
      const k = t < C.neg + 1.0 ? k2 : k3;
      const T = t < C.neg + 1.0 ? A : Bm;
      const s1 = 1 + (T === A ? 2 : 2) * k, s2v = T === A ? 1 : 1 - 2 * k;
      const tip1 = mul(mat(k, T), RING[2].v), tip2 = mul(mat(k, T), RING[14].v);
      E.text(co, `×${E.fmt(s1, 1)}`, ...E.toScreen(cam, [tip1[0] + 0.35, tip1[1] + 0.1]), { font: "38px KaTeX_Main", color: EIG1, alpha: a });
      E.text(co, `×${E.fmt(s2v, 1)}`, ...E.toScreen(cam, [tip2[0] + 0.35, tip2[1] - 0.2]), { font: "38px KaTeX_Main", color: EIG2, alpha: a });
      if (t >= C.negLabel) {
        const p = E.toScreen(cam, [tip2[0] - 0.2, tip2[1] + 0.3]), q = E.toScreen(cam, [tip2[0] + 1.5, tip2[1] - 0.6]);
        B3.circumscribe(co, [Math.min(p[0], q[0]), Math.min(p[1], q[1]), Math.max(p[0], q[0]), Math.max(p[1], q[1])], P(t, C.negLabel, 2.0), { buff: 6 });
      }
    }
    // definition and its Indicate on lambda
    if (t >= C.def && t < C.def2) {
      write("def", t, C.def, 1.4);
      const ind = B3.indicate(P(t, C.defLam, 1.0));
      if (ind.tint > 0) F.part("def", "l", { scale: ind.scale, color: mix(K.RED_C, K.YELLOW, ind.tint) });
    }
    // matrix A -> [[1,2],[2,1]] -> A
    if (t >= C.neg && t < C.neg + 1.0) F.morph("matB", ["mat"], P(t, C.neg, 1.0), { map: { a: { src: "a", cross: true }, b: { src: "b", cross: true }, c: { src: "c", cross: true }, d: { src: "d", cross: true } } });
    else if (t >= C.neg + 1.0 && t < C.algebra) F.show("matB");
    else if (t >= C.algebra && t < C.algebra + 1.0) F.morph("mat", ["matB"], P(t, C.algebra, 1.0), { map: { a: { src: "a", cross: true }, b: { src: "b", cross: true }, c: { src: "c", cross: true }, d: { src: "d", cross: true } } });
    if (F.visible("mat") || F.visible("matB") || (t >= C.matrix && t < C.examples)) B3.backgroundRect(cu, F.items.mat.box, { alpha: P(t, C.matrix, 0.5) * (1 - P(t, C.examples - 1.0, 0.6)) });

    // ===== section 3: algebra chain + slider =====
    const chain = [["def", "def2", C.def2], ["def2", "def3", C.def3], ["def3", "def4", C.def4]];
    if (t >= C.def2 && t < C.examples) {
      let shown = false;
      for (const [from, to, at] of chain) {
        if (t >= at && t < at + 1.2) {
          const opts = to === "def3" ? { map: { l: { src: "l", bow: -70 }, I: { src: "I", bow: -70 }, w: { src: "w", bow: -70 } } }
            : to === "def4" ? { map: { v: { src: "w" } }, merge: { v: "v" } } : {};
          F.morph(to, [from], (t - at) / 1.2, opts); shown = true;
        }
      }
      if (!shown) {
        const cur = t < C.def3 ? "def2" : t < C.def4 ? "def3" : "def4";
        if (t >= C.def2 + 1.2) F.show(cur, { opacity: 1 - P(t, C.examples - 1.0, 0.6) });
      }
      // det(A - lambda I) = 0 copied from the line above, later solved
      if (t >= C.det && t < C.det + 1.2) F.morph("det", [{ id: "def4", keep: true }], (t - C.det) / 1.2, { auto: true });
      else if (t >= C.det + 1.2 && t < C.poly) F.show("det");
      else if (t >= C.poly && t < C.poly + 1.4) F.morph("poly", ["det"], (t - C.poly) / 1.4, {});
      else if (t >= C.poly + 1.4) F.show("poly", { opacity: 1 - P(t, C.examples - 1.0, 0.6) });
      write("roots", t, C.roots, 1.4, C.examples - 1.0);
      B3.circumscribe(co, F.items.roots.box, P(t, C.rootsBox, 2.2));
      const panelA = P(t, C.def2, 0.4) * (1 - P(t, C.examples - 1.0, 0.6));
      B3.backgroundRect(cu, [1180, 140, 1860, 440], { buff: 0, alpha: panelA });
      if (t >= C.det + 1.2) {
        const ind = B3.indicate(P(t, C.det + 1.4, 1.0));
        if (ind.tint > 0) F.part("det", "det", { scale: ind.scale, color: mix(K.WHITE, K.YELLOW, ind.tint) });
      }
    }
    if (t >= C.def && t < C.def2) B3.backgroundRect(cu, [1180, 140, 1860, 250], { buff: 0, alpha: P(t, C.def, 0.4) });
    // slider: unit square, det readout, det(lambda) graph, number line
    const sl = P(t, C.slider - 1, 1.0) * (1 - P(t, C.examples - 1.0, 0.6));
    if (sl > 0) {
      const l = lam(t), mm = [[2 - l, 1], [1, 2 - l]], d = detOf(l);
      const sq = [[0, 0], mul(mm, [1, 0]), mul(mm, [1, 1]), mul(mm, [0, 1])].map((p) => E.toScreen(cam, p));
      cu.save(); cu.globalAlpha = sl; cu.fillStyle = M.rgba(K.YELLOW, 0.35); cu.strokeStyle = K.YELLOW; cu.lineWidth = 3;
      cu.beginPath(); sq.forEach((p, i) => (i ? cu.lineTo(...p) : cu.moveTo(...p))); cu.closePath(); cu.fill(); cu.stroke(); cu.restore();
      B3.vector(cu, cam, [0, 0], mul(mm, [1, 0]), { color: K.GREEN_C, alpha: sl });
      B3.vector(cu, cam, [0, 0], mul(mm, [0, 1]), { color: K.RED_C, alpha: sl });
      const near = 1 - M.clamp(Math.abs(d) / 0.35);
      if (near > 0) { const dir = Math.abs(l - 3) < Math.abs(l - 1) ? D1 : D2; B3.spanLine(co, cam, dir, { color: dir === D1 ? EIG1 : EIG2, alpha: near, width: 5 }); }
      B3.backgroundRect(cu, [1270, 470, 1860, 990], { buff: 0, alpha: sl });
      detAxes.draw(cu, { alpha: sl, font: "22px KaTeX_Main", exclude: [], color: K.GREY_B, labelColor: K.GREY_B });
      E.plot(cu, detAxes, detOf, { domain: [-0.5, 4.5], color: K.YELLOW, width: 3, alpha: sl * 0.9 });
      E.dot(co, detAxes.c2p(l, d), { r: 7, color: K.YELLOW, glow: 0, alpha: sl });
      lamLine.draw(cu, { alpha: sl, font: "22px KaTeX_Main", exclude: [], color: K.GREY_B, labelColor: K.GREY_B });
      E.dot(co, lamLine.c2p(l, 0), { r: 9, color: K.RED_C, glow: 0, alpha: sl });
      E.text(co, `λ = ${E.fmt(l, 2)}`, 1290, 500, { font: "34px KaTeX_Main", color: K.RED_C, alpha: sl });
      E.text(co, `det = ${E.fmt(d, 2)}`, 1560, 500, { font: "34px KaTeX_Main", color: K.YELLOW, alpha: sl });
      for (const root of [1, 3]) {
        const tRoot = root === 1 ? C.slider + 3.0 : C.slider + 10.0;
        B3.flash(co, detAxes.c2p(root, 0), P(t, tRoot, 0.7), { color: root === 3 ? EIG1 : EIG2, radius: 36, length: 16 });
      }
    }

    // ===== section 4: examples =====
    const exA = P(t, C.examples + 1.0, 0.6) * (1 - P(t, C.power - 1.0, 0.6));
    if (exA > 0) {
      const kx = S(t, C.exApply, 3.0);
      for (const ex of EX) {
        const ecam = { cx: ex.cx, cy: 600, unit: 55 };
        cu.save(); cu.beginPath(); cu.rect(ex.cx - 270, 330, 540, 540); cu.clip();
        const mm = mat(kx, ex.T);
        B3.ghostPlane(cu, ecam, { extent: 6, alpha: exA * (kx > 0 ? 1 : 0) });
        B3.plane(cu, ecam, mm, { extent: 6, create: P(t, C.examples + 1.0, 1.4), alpha: exA });
        for (let i = 0; i < 12; i++) {
          const th = (i * Math.PI) / 6, v = [1.8 * Math.cos(th), 1.8 * Math.sin(th)];
          B3.vector(cu, ecam, [0, 0], mul(mm, v), { color: K.GREY_A, alpha: exA * sm(B3.lagged(P(t, C.examples + 1.6, 0.8), i, 12, 0.1)), thickness: 2.5 });
        }
        for (const dir of ex.eig) B3.spanLine(cu, ecam, dir, { color: K.YELLOW, create: P(t, C.exApply + 3.4, 1.0), alpha: exA * 0.9, width: 3, extent: 8 });
        cu.restore();
        cu.save(); cu.strokeStyle = M.rgba(K.GREY_D, exA); cu.lineWidth = 2; cu.strokeRect(ex.cx - 270, 330, 540, 540); cu.restore();
        write(ex.id, t, C.examples + 1.5, 1.4, C.power - 1.0);
        if (ex.note) E.text(co, ex.note, ex.cx, 910, { font: '400 32px "Songti SC"', color: K.RED_C, alpha: exA * P(t, C.exApply + 3.6, 0.6), align: "center" });
        const when = { shear: C.exShear, rot: C.exRot, scale: C.exScale }[ex.id];
        B3.circumscribe(co, [ex.cx - 270, 330, ex.cx + 270, 870], P(t, when, 2.4), { buff: 8 });
      }
    }

    // ===== section 5: repeated application =====
    if (t >= C.power - 0.5 && t < C.fadeOut + 1.5) {
      const a = P(t, C.power, 0.6) * (1 - P(t, C.summary, 0.8));
      B3.spanLine(cu, cam, D1, { color: EIG1, alpha: 0.7 * a, width: 3, extent: 16 * 90 / cam.unit });
      B3.spanLine(cu, cam, D2, { color: EIG2, alpha: 0.5 * a, width: 2, extent: 16 * 90 / cam.unit });
      const n = stepK(t);
      const pts = [];
      for (let i = 0; i <= Math.floor(n); i++) pts.push(E.toScreen(cam, powers[i]));
      pts.push(E.toScreen(cam, pointAt(n)));
      M.stroke(cu, pts, K.GREY_B, 2, 0.6 * a);
      for (let i = 0; i <= Math.floor(n); i++) E.dot(cu, E.toScreen(cam, powers[i]), { r: 6, color: K.GREY_A, glow: 0, alpha: a });
      B3.vector(cu, cam, [0, 0], pointAt(n), { color: K.WHITE, alpha: a, thickness: 4 });
      write("power", t, C.power + 1.0, 1.2, C.summary - 0.6);
      const cur = pointAt(n);
      const ang = Math.abs((signedAngle(cur, D1) * 180) / Math.PI);
      E.text(co, `n = ${Math.round(n * 100) / 100 >= Math.floor(n) + 0.5 ? Math.floor(n) + 1 : Math.floor(n)}`, 1440, 300, { font: "40px KaTeX_Main", color: K.GREY_A, alpha: a });
      E.text(co, `与黄线夹角 ${E.fmt(ang, 1)}°`, 1440, 370, { font: '400 32px "Songti SC"', color: K.YELLOW, alpha: a });
      // unit-circle inset: direction of A^n u
      const ic = { cx: 1560, cy: 700, unit: 150 };
      B3.backgroundRect(cu, [1380, 520, 1740, 880], { buff: 0, alpha: a });
      cu.save(); cu.strokeStyle = M.rgba(K.GREY_C, a); cu.lineWidth = 2; cu.beginPath(); cu.arc(ic.cx, ic.cy, 150, 0, 2 * Math.PI); cu.stroke(); cu.restore();
      B3.spanLine(cu, ic, D1, { color: EIG1, alpha: 0.6 * a, width: 2, extent: 1 });
      for (let i = 0; i <= Math.floor(n); i++) {
        const p = powers[i], r = Math.hypot(...p);
        B3.vector(cu, ic, [0, 0], [p[0] / r, p[1] / r], { color: K.GREY_A, alpha: a * (i === Math.floor(n) ? 1 : 0.3), thickness: 3 });
      }
    }

    // ===== section 6: summary =====
    write("sum1", t, C.summary + 0.6, 1.8);
    write("sum2", t, C.sum2, 1.8);
    if (t >= C.summary + 0.4) { const bx = [Math.min(F.items.sum1.box[0], F.items.sum2.box[0]), F.items.sum1.box[1], Math.max(F.items.sum1.box[2], F.items.sum2.box[2]), F.items.sum2.box[3]]; B3.backgroundRect(cu, bx, { buff: 24, alpha: P(t, C.summary + 0.4, 0.5) }); }

    for (const cap of caps) M.caption(co, t, cap, { font: '500 38px "Songti SC"', baseline: 1040, width: 1920, outline: 6, outlineColor: K.BLACK });
    const fade = Math.max(1 - P(t, 0, 0.3), P(t, C.fadeOut, C.end - C.fadeOut));
    F.globalAlpha = 1 - fade;
    F.render(ct);
    if (fade > 0) { co.fillStyle = M.rgba(K.BLACK, fade); co.fillRect(0, 0, 1920, 1080); }
    return true;
  }

  return { duration: C.end, seek };
};
