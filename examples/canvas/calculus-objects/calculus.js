// 数学对象库演示：坐标系、函数图像、切线、面积、黎曼和（Canvas + 真 LaTeX，静音）.
"use strict";

window.createFilm = () => {
  const cu = document.getElementById("under").getContext("2d");
  const ct = document.getElementById("tex").getContext("2d");
  const co = document.getElementById("over").getContext("2d");
  const K = { bg: "#101416", ink: "#EEF1F4", muted: "#A5AFB3", green: "#58CFA9", yellow: "#F1CD68", pink: "#F08D85", blue: "#72C9D8" };
  const ax = E.Axes.manim({ x_range: [0, 4.5, 1], y_range: [0, 8, 2], width: 7.6, height: 5.8, center: [-2.7, -0.15] });
  const f = (x) => 0.4 * x * x + 0.5;
  const Fint = (x) => (0.4 * x ** 3) / 3 + 0.5 * x;                   // antiderivative
  const integral = (b) => Fint(b) - Fint(1);
  const F = new E.TexFormulas(window.TEX);
  F.add("f", { x: 1610, y: 250, size: 52 });
  F.add("d", { x: 1610, y: 420, size: 52 });
  F.add("i", { x: 1560, y: 610, size: 52 });
  const T = { axes: 0.0, f: 1.0, graph: 1.4, d: 3.6, tan: 4.0, tanEnd: 8.0, i: 8.0, area: 8.4, areaEnd: 11.4,
    riemann: 11.6, end: 16.0 };
  const NS = [4, 8, 16, 32];
  const caps = [
    { start: 0.4, end: 3.5, runs: [["坐标系与函数图像", K.ink]] },
    { start: 3.7, end: 8.0, runs: [["切线沿曲线滑动，", K.ink], ["斜率", K.yellow], ["就是导数", K.ink]] },
    { start: 8.1, end: 11.5, runs: [["面积", K.green], ["随上限累积", K.ink]] },
    { start: 11.6, end: 15.6, runs: [["矩形越分越细，和趋近于积分", K.ink]] },
  ];
  const enter = (id, t0, t, dur = 1.3) => { if (t >= t0) { const k = (t - t0) / dur; if (k < 1) F.enter(id, k, "write"); else F.show(id); } };

  return {
    duration: T.end,
    seek(t) {
      F.reset();
      for (const c of [cu, ct, co]) c.clearRect(0, 0, 1920, 1080);
      cu.fillStyle = K.bg; cu.fillRect(0, 0, 1920, 1080);
      E.text(cu, "微积分 · 数学对象库演示", 64, 56, { font: '500 28px "PingFang SC"', color: K.muted });
      ax.grid(cu, { alpha: M.prog(t, 0.2, 0.8) });
      ax.draw(cu, { progress: M.prog(t, T.axes, 1.2) });

      // area and Riemann rectangles sit under the curve
      const sweep = M.easeInOut(M.prog(t, T.area, T.areaEnd - T.area));
      const areaFade = 1 - M.prog(t, T.riemann, 0.5);
      if (t > T.area) E.area(cu, ax, f, 1, 4, { progress: sweep, color: K.green, alpha: 0.42 * (0.3 + 0.7 * areaFade) });
      let nNow = null, sumNow = null;
      NS.forEach((n, i) => {
        const t0 = T.riemann + i * 0.95;
        const a = M.prog(t, t0, 0.35) * (i === NS.length - 1 ? 1 : 1 - M.prog(t, t0 + 0.95, 0.3));
        if (a <= 0) return;
        const s = E.riemann(cu, ax, f, 1, 4, n, { rule: "left", grow: M.prog(t, t0, 0.6), color: K.blue, alpha: 0.5 * a });
        if (t >= t0) { nNow = n; sumNow = s; }
      });

      // graph traced by a comet
      const gp = M.easeInOut(M.prog(t, T.graph, 2.0));
      const head = E.plot(cu, ax, f, { domain: [0, 4.3], progress: gp, color: K.green, width: 4.5, glow: 10 });
      if (head && gp < 1) E.dot(co, head, { r: 7, color: K.ink, glow: 18 });

      // tangent sliding along the curve
      const tk = M.easeInOut(M.prog(t, T.tan, T.tanEnd - T.tan));
      const tanA = M.prog(t, T.tan - 0.2, 0.3) * (1 - M.prog(t, T.tanEnd + 0.3, 0.5));
      if (tanA > 0) {
        const x0 = 0.6 + 3.0 * tk;
        const { slope, point } = E.tangent(co, ax, f, x0, { length: 2.4, color: K.yellow, alpha: tanA });
        const foot = ax.c2p(x0, 0);
        co.save(); co.setLineDash([6, 7]); co.globalAlpha = 0.55 * tanA; co.strokeStyle = K.muted; co.lineWidth = 2;
        co.beginPath(); co.moveTo(...point); co.lineTo(...foot); co.stroke(); co.restore();
        E.dot(co, point, { r: 7, color: K.yellow, alpha: tanA });
        E.dot(co, foot, { r: 5, color: K.muted, alpha: tanA, glow: 0 });
        E.text(co, `m = ${E.fmt(slope, 2)}`, point[0] + 26, point[1] - 34, { font: "34px KaTeX_Main", color: K.yellow, alpha: tanA, glow: 8 });
        E.text(co, `x = ${E.fmt(x0, 2)}`, foot[0], foot[1] + 44, { font: "28px KaTeX_Main", color: K.muted, alpha: tanA, align: "center" });
      }

      // right panel: formulas and live values
      enter("f", T.f, t);
      enter("d", T.d, t);
      enter("i", T.i, t);
      const valA = M.prog(t, T.area, 0.3);
      if (valA > 0) {
        const b = 1 + 3 * sweep;
        E.text(co, `x = ${E.fmt(b, 2)}`, 1415, 715, { font: "34px KaTeX_Main", color: K.muted, alpha: valA * areaFade });
        E.text(co, `= ${E.fmt(integral(b), 3)}`, 1690, 715, { font: "38px KaTeX_Main", color: K.green, alpha: valA, glow: 6 });
      }
      if (nNow !== null) {
        const a = M.prog(t, T.riemann, 0.3);
        E.text(co, `n = ${nNow}`, 1415, 800, { font: "34px KaTeX_Main", color: K.blue, alpha: a });
        E.text(co, `Σ = ${E.fmt(sumNow, 3)}`, 1580, 800, { font: "38px KaTeX_Main", color: K.blue, alpha: a, glow: 6 });
        E.text(co, `误差 ${E.fmt(integral(4) - sumNow, 3)}`, 1415, 865, { font: '400 28px "PingFang SC"', color: K.muted, alpha: a });
      }
      for (const cap of caps) M.caption(co, t, cap, { font: '500 40px "PingFang SC"', baseline: 1034, width: 1920, outline: 7,
        outlineColor: "#0A0D0E" });
      const fade = Math.max(1 - M.prog(t, 0, 0.3), M.prog(t, T.end - 0.5, 0.5));
      F.globalAlpha = 1 - fade;
      F.render(ct);
      if (fade > 0) { co.fillStyle = M.rgba(K.bg, fade); co.fillRect(0, 0, 1920, 1080); }
      return true;
    },
  };
};
