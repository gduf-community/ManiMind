// 三维特征方向 · Canvas 主舞台 + ManimGL 3D 素材（视频层 m3d）+ 真 LaTeX 公式。
// The 3D shot (manim_scene.py) starts at 1.0 s: arrows appear 2.0-2.5, matrix applied 2.5-6.0, hold.
"use strict";

window.createFilm = () => {
  const cu = document.getElementById("under").getContext("2d");
  const ct = document.getElementById("tex").getContext("2d");
  const co = document.getElementById("over").getContext("2d");
  const K = { bg: "#101416", ink: "#EEF1F4", muted: "#A5AFB3", green: "#58CFA9", yellow: "#F1CD68", pink: "#F08D85" };
  const F = new E.TexFormulas(window.TEX);
  F.add("mat", { x: 1600, y: 375, size: 50 });
  [["e1", 575], ["e2", 668], ["e3", 761]].forEach(([id, y]) => F.add(id, { x: 1600, y, size: 46 }));
  const T = { title: 0.3, mat: 1.6, e1: 5.4, e2: 6.1, e3: 6.8, note: 7.8, end: 12 };
  const caps = [
    { start: 2.5, end: 6.0, runs: [["同一个对称矩阵作用在整个空间", K.ink]] },
    { start: 6.1, end: 11.6, runs: [["三条", K.ink], ["特征方向", K.green], ["上，箭头只被伸缩，不改方向", K.ink]] },
  ];
  return {
    duration: T.end,
    seek(t) {
      F.reset();
      for (const c of [cu, ct, co]) c.clearRect(0, 0, 1920, 1080);
      // board with a soft light behind the 3D shot
      cu.fillStyle = K.bg; cu.fillRect(0, 0, 1920, 1080);
      const g = cu.createRadialGradient(620, 545, 60, 620, 545, 820);
      g.addColorStop(0, "rgba(88,166,216,0.10)"); g.addColorStop(1, "rgba(16,20,22,0)");
      cu.fillStyle = g; cu.fillRect(0, 0, 1920, 1080);
      E.text(cu, "线性代数 · 特征向量", 64, 56, { font: '500 28px "PingFang SC"', color: K.muted });
      // right panel
      E.kinetic(co, t, T.title, "三维里也一样", 1360, 160, { font: '600 54px "PingFang SC"', color: K.ink, rise: 22 });
      E.text(co, "对称矩阵的三个特征方向", 1362, 222, { font: '400 28px "PingFang SC"', color: K.muted,
        alpha: M.easeOut(M.prog(t, T.title + 0.6, 0.5)) });
      const enter = (id, t0, dur = 1.3) => { if (t >= t0) { const k = (t - t0) / dur; if (k < 1) F.enter(id, k, "write"); else F.show(id); } };
      enter("mat", T.mat, 1.6);
      for (const [id, color] of [["e1", K.green], ["e2", K.yellow], ["e3", K.pink]]) {
        enter(id, T[id]);
        const p = M.pulse(t, T[id] + 1.1, 0.12, 0.7);
        if (p > 0.01) F.halo(id, "l", 0.55 * p);
      }
      E.text(co, "3D 画面：ManimGL 渲染的透明通道片段", 70, 940, { font: '400 22px "PingFang SC"', color: K.muted,
        alpha: 0.7 * M.prog(t, 1.5, 0.6) });
      for (const cap of caps) M.caption(co, t, cap, { font: '500 40px "PingFang SC"', baseline: 1034, width: 1920, outline: 7,
        outlineColor: "#0A0D0E" });
      const fade = Math.max(1 - M.prog(t, 0, 0.4), M.prog(t, T.end - 0.6, 0.6));
      F.globalAlpha = 1 - fade;
      F.render(ct);
      if (fade > 0) { co.fillStyle = M.rgba(K.bg, fade); co.fillRect(0, 0, 1920, 1080); }
      return true;
    },
  };
};
