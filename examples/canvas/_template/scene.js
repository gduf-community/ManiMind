// 起步模板：复制整个 _template 文件夹，改 scene.json 的 id/duration、formulas.json 和本文件。
// 规则：seek(t) 是 t 的纯函数——每次先清空画布、F.reset()，不用 Math.random/Date，不在帧之间存状态。
"use strict";

// ① 时间表：所有动作的时刻都写在这里（有配音时由 manimind.canvas.timing 从逐字对齐生成）。
const CUES = { axes: 0.2, graph: 0.9, formula: 1.4, tangent: 3.2, morph: 5.2, end: 8.0 };

// ② 配色：沿用 ManiMind 深色板。
const K = { bg: "#101416", ink: "#EEF1F4", muted: "#A5AFB3", green: "#58CFA9", yellow: "#F1CD68" };

window.createFilm = () => {
  // ③ 图层：scene.json 里的 layers 自下而上；这里各取一个 2D 上下文。
  const under = document.getElementById("under").getContext("2d");
  const tex = document.getElementById("tex").getContext("2d");
  const over = document.getElementById("over").getContext("2d");

  // ④ 只在创建时做一次的准备：坐标系、公式排版。
  const ax = E.Axes.manim({ x_range: [-2, 2, 1], y_range: [0, 4, 1], width: 6, height: 5, center: [-2.5, -0.3] });
  const f = (x) => x * x;
  const F = new E.TexFormulas(window.TEX);          // 公式来自 tex-data.js（texsvg 编译 formulas.json）
  F.add("fx", { x: 1450, y: 420, size: 64 });
  F.add("dfx", { x: 1450, y: 420, size: 64 });       // 同一位置：后面让 fx 连续变形成 dfx
  const caption = { start: CUES.tangent, end: CUES.end - 0.3, runs: [["切线的", K.ink], ["斜率", K.yellow], ["就是导数", K.ink]] };

  return {
    duration: CUES.end,
    seek(t) {
      // ⑤ 每帧从空白开始。
      F.reset();
      for (const c of [under, tex, over]) c.clearRect(0, 0, 1920, 1080);
      under.fillStyle = K.bg; under.fillRect(0, 0, 1920, 1080);

      // ⑥ 数学对象：progress 用 M.prog(t, 开始, 时长) 得到 0..1。
      ax.grid(under, { alpha: M.prog(t, CUES.axes, 0.6) });
      ax.draw(under, { progress: M.prog(t, CUES.axes, 1.0) });
      const head = E.plot(under, ax, f, { progress: M.easeInOut(M.prog(t, CUES.graph, 1.6)), color: K.green, width: 4.5, glow: 10 });
      if (head && t < CUES.graph + 1.6) E.dot(over, head, { color: K.ink });

      // ⑦ 切线：x 随时间移动，斜率实时显示。
      const k = M.easeInOut(M.prog(t, CUES.tangent, 2.0));
      const a = M.prog(t, CUES.tangent, 0.3);
      if (a > 0) {
        const x0 = -1.5 + 2.5 * k;
        const { slope, point } = E.tangent(over, ax, f, x0, { length: 1.8, color: K.yellow, alpha: a });
        E.dot(over, point, { color: K.yellow, alpha: a });
        E.text(over, `斜率 ${E.fmt(slope, 2)}`, point[0] + 24, point[1] - 30, { font: '500 32px "PingFang SC"', color: K.yellow, alpha: a });
      }

      // ⑧ 公式：先笔画写入，再在 CUES.morph 连续变形（f -> f'，x^2 -> 2x 的字形真的变过去）。
      if (t >= CUES.formula && t < CUES.morph) {
        const w = (t - CUES.formula) / 1.4;
        if (w < 1) F.enter("fx", w, "write"); else F.show("fx");
      }
      if (t >= CUES.morph && t < CUES.morph + 1.2) F.morph("dfx", ["fx"], (t - CUES.morph) / 1.2, { map: { r: { src: "r", cross: true } } });
      if (t >= CUES.morph + 1.2) F.show("dfx");

      // ⑨ 字幕与整体淡入淡出。
      M.caption(over, t, caption, { font: '500 40px "PingFang SC"', baseline: 1034, width: 1920, outline: 7, outlineColor: "#0A0D0E" });
      const fade = Math.max(1 - M.prog(t, 0, 0.3), M.prog(t, CUES.end - 0.5, 0.5));
      F.globalAlpha = 1 - fade;
      F.render(tex);
      if (fade > 0) { over.fillStyle = M.rgba(K.bg, fade); over.fillRect(0, 0, 1920, 1080); }
      return true;
    },
  };
};
