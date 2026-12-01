# Canvas 场景写作指南

写给组员，也写给帮组员写代码的 AI（DeepSeek 等）。看完能独立写出一支 Canvas 教学动画：画面是网页场景，由 HyperFrames 渲染成 MP4。原理和渲染流程见 [Canvas 主舞台](canvas.md)。

## 一、五分钟上手

```bash
cd tools/hyperframes && npm ci && cd ../..        # 第一次：安装锁定版本的渲染引擎
cp -R examples/canvas/_template examples/canvas/my-scene
```

渲染需要固定版本的无头浏览器 chrome-headless-shell 151.0.7922.34。不在这台 Mac 上时，先设置 `MANIMIND_CANVAS_BROWSER=<它的可执行文件路径>`，否则会报 "Pinned browser not found"。

1. 改 `my-scene/scene.json` 的 `id`（小写英文加连字符）和 `duration`（秒）。
2. 改 `my-scene/formulas.json` 里的公式，然后编译：

   ```bash
   PYTHONPATH=src manimgl_env/bin/python -m manimind.canvas.texsvg examples/canvas/my-scene/formulas.json examples/canvas/my-scene/tex-data.js
   ```

3. 改 `my-scene/scene.js`。模板里按 ①–⑨ 标出了每一块的作用。
4. 先看几张预览图（几秒钟）：

   ```bash
   PYTHONPATH=src manimgl_env/bin/python -m manimind.canvas.render examples/canvas/my-scene --out outputs/my-scene/stills --stills 1,3.5,6
   ```

5. 满意后渲染整片，并做确定性检查：

   ```bash
   PYTHONPATH=src manimgl_env/bin/python -m manimind.canvas.render examples/canvas/my-scene --out outputs/my-scene/v001 --check 3:4
   ```

想边改边看，可以用 `--preview` 打开 HyperFrames 的实时预览。

## 二、场景由什么组成

```text
scene.json     id、duration、layers（自下而上）、scripts（按顺序加载）、fonts、可选 audio
formulas.json  这一片的公式（真 LaTeX），编译成 tex-data.js
scene.js       定义 window.createFilm = () => ({ duration, seek(t) })
```

- **图层** `layers`：`{"type": "canvas", "id": ...}` 是一张画布；`{"type": "video", ...}` 是 ManimGL 渲染的素材片段（见第五节）。常用的三层：`under` 放背景、坐标和曲线，`tex` 放公式，`over` 放点、标注和字幕。
- **`createFilm()`**：只运行一次。在这里做准备工作：创建坐标系、排公式、预先算好不变的东西。
- **`seek(t)`**：每一帧调用一次，t 是秒。它必须根据 t 画出完整的一帧。

## 三、硬规则（违反了，成片就会和预览不一致）

1. **同一个 t，必须画出完全相同的像素。** HyperFrames 会开多个 worker 乱序渲染帧。
   - 不用 `Math.random()`，要随机就用 `M.rng(种子)`。
   - 不用 `Date`、`performance.now()`、`requestAnimationFrame` 计时。
   - 不在帧与帧之间保存状态（不要写"上一帧的位置"这种变量）。
2. **每帧从空白开始**：先 `clearRect` 每张画布、铺背景，再 `F.reset()`。
3. **发光画在画布上**：用 `M.halo` 或绘图函数的 `glow` 参数，不要用 CSS `text-shadow`。
4. **不要自己新建画布或改画布参数**：渲染入口已经把画布固定成 CPU 绘制，自建画布会出现第一帧和后面不一致的问题。
5. **时间只写在一张表里**：所有动作的时刻都放在 `CUES` 里，`seek` 中用 `M.prog(t, CUES.x, 时长)` 换算成 0 到 1 的进度。配音变了只改这张表。
6. **验证用 `--check`**：每支片至少选一段有变形或淡入淡出的时间做确定性检查，必须看到 `"identical": true`。

## 四、常用写法速查

### 进度与缓动（`M`）

| 写法 | 用途 |
| --- | --- |
| `M.prog(t, t0, dur)` | t0 之前为 0，dur 秒内线性升到 1 |
| `M.easeInOut(k)`、`M.easeOut(k)`、`M.smooth(k)` | 缓动 |
| `M.spring(k)` | 带一点回弹的弹簧，适合弹出效果 |
| `M.pulse(t, t0)` | 一次闪亮：快速升起后衰减，用来强调 |
| `M.window(t, t0, t1)` | t0 淡入、t1 淡出 |
| `M.ripple`、`M.sparks`、`M.comet` | 光环、火花、带拖尾的光点 |
| `M.markerBand` | 荧光笔：按每个字的时刻逐字涂过去 |
| `M.rollingDigit`、`E.fmt(v, 2)` | 滚动数字、数值格式化 |
| `M.caption` | 字幕：淡入并上浮，关键词可以单独着色 |

### 平面与文字（`E`）

- `E.toScreen(cam, [x, y])`：数学坐标转屏幕坐标。`cam = {cx, cy, unit}` 可以随 t 变化，镜头推拉就是改这个值。
- `E.grid(ctx, cam, 矩阵)`：画整个平面在线性变换下的网格。`E.lerpMat(E.I, A, k)` 给出连续变换。
- `E.arrow`、`E.line`、`E.segment`、`E.arc`：箭头、无限长直线、线段、弧。
- `E.kinetic(ctx, t, t0, "文字", x, y, {...})`：逐字弹入；`E.text` 画静态文字。

### 数学对象（`mathobjects.js`）

- `E.Axes.manim({x_range, y_range, width, height, center})`：参数和 ManimGL 的 `Axes(...)` 一致，位置逐点相同。方法有 `draw`、`grid`、`c2p`。
- `E.plot(ctx, ax, f, {progress})`：逐段画出曲线，返回画笔头的位置，可以在那里放 `E.dot`。
- 其他：`E.parametric`、`E.tangent`（返回斜率）、`E.area`、`E.riemann`（返回矩形和）、`E.vectorField`、`E.NumberLine.manim`。

### 公式（真 LaTeX，推荐）

`formulas.json` 里用 `[[部分名:内容]]` 标出要单独动的部分，颜色写在部分内部：

```json
{"e1": {"tex": "[[a2:2]][[ax:x]][[p:{}+{}]][[ay:y]]=[[lam:\\color{#F08D85}\\lambda]][[rx:x]]"}}
```

`+`、`=` 这类运算符要写成 `{}+{}`、`{}={}`，否则单独成组后间距不对。部分之间不能嵌套。

```js
const F = new E.TexFormulas(window.TEX);
F.add("e1", { x: 1290, y: 340, size: 56 });   // 在 createFilm 里
// seek 里：
F.enter("e1", k, "write");                     // 先描笔画再填色；"fade" 是淡入
F.show("e1", { opacity, dx, dy, scale });      // 静止显示
F.morph("e2", ["e1"], k, { map, merge });      // 从 e1 连续变形成 e2
F.tint("e1", "lam", "#F08D85");                // 某部分改色
F.halo("e1", "lam", 0.5);                      // 某部分背后的光晕
F.render(texCtx);                              // 最后统一画出
```

`F.morph` 的选项：
- **对应关系**：同名部分自动对应；`map: {目标部分: "源部分"}` 指定其他对应。`"公式名:部分名"` 表示从另一个源公式取。
- **参数**：`{src, bow: 80}` 让符号沿弧线飞（越过等号时常用）；`{src, cross: true}` 让字形本身变形（2 → 3、减号 → 等号）。
- **合并**：`merge: {源部分: 目标部分}` 让多余的源部分飞进目标部分后消失，例如 2x 和 x 合并成 x。
- **保留源式**：源写成 `{id, keep: true}`，原式不动，相当于"复制一行往下推"。
- **字形配对**：同一部分里，相同的字形会自动配对并整块移动，不同的才做轮廓变形。

KaTeX 版 `E.Formulas` 接口相同，排版快，但字形不是 LaTeX 原样，也不能做笔画描出和字形变形。已有的 KaTeX 场景可以继续用，新场景建议用真 LaTeX。

### 配音与时间表

有配音时，先按完整句子生成语音，再逐字对齐，然后：

```python
from manimind.canvas.timing import load_units, at, caption_rows
units = load_units(alignment, {"E1": 5.4, "E2": 12.8})   # 每句 WAV 在片中的起点
cues = {"morph": at(units["E1"], "作用"), "lines": at(units["E2"], "两条")}
captions = caption_rows(units.values(), replace={"拉姆达": " λ "})
```

把结果写成 `timing.js`（`window.TIMING = {...}`），场景从这里读取。`examples/canvas/eigen-intro/timing.js` 就是按这个流程从 V01 配音的逐字对齐生成的（当时的生成脚本在会话目录里，用的是同样的函数）。配音放在 `scene.json` 的 `audio` 里，渲染时按恒定增益混入。

## 五、什么时候用 ManimGL 素材

- **适合交给 Canvas**：二维构图、文字、公式推导、坐标与曲线、标注、转场。
- **适合交给 ManimGL 渲染成素材**：
  - 3D：曲面、空间变换、环绕镜头；
  - 任意形状之间的变形；
  - KaTeX 和普通 LaTeX 都难以排版的内容。

做法：ManimGL 用 `-t --vcodec qtrle --pix_fmt argb --video_dir outputs/<项目>/<素材>` 渲染透明背景（不加 `--video_dir` 会写到仓库根目录的 `videos/`），再转成 WebM：

```bash
ffmpeg -i in.mov -c:v libvpx-vp9 -pix_fmt yuva420p -b:v 0 -crf 18 out.webm
```

然后在 `layers` 里加 `{"type": "video", "id", "src", "start", "duration", "x", "y", "width", "height"}`。示例：`examples/canvas/eigen-3d`。

ManimGL 场景里要注意：用 `ShowCreation` 逐个加入的对象，如果更新函数挂在它们所在的组上，必须 `self.add(组)`，否则更新函数不会运行。

## 六、动画怎样才"不死板"

这些是这个项目试出来的经验，不是硬性要求：

- **一个镜头只讲一件事。** 先想清楚观众这一刻该看哪里，其余元素变暗。
- **符号要有来路。** 公式里的 A、v、λ 从画面上对应的对象飞过来，比凭空淡入好懂。
- **颜色有固定含义。** 同一个量全片用同一种颜色；关键词在字幕里也着同色。
- **动作卡在字上。** 讲到哪个词，对应的东西就动，误差最好在半秒以内。
- **静止是允许的。** 说完一个结论可以停住；死板指的是该动的时候只会淡入淡出。
- **常用的动效**：光点沿路径跑、数字滚动、光环和火花表示"到了"、荧光笔跟着讲解逐字涂、切线滑动、面积扫出。
- **变形重叠要短。** 两个式子交叠的时间控制在 1 秒左右，停下来时画面必须干净。

## 七、常见坑（都实际遇到过）

| 现象 | 原因与解决 |
| --- | --- |
| 预览图一片空白 | 自己写的预览脚本里，GSAP 的 `seek()` 默认不触发回调。用渲染入口的 `--stills`，不要自己 seek |
| 某几帧和别的帧有细微像素差 | 用了 CSS `text-shadow`、自建了画布，或去掉了 `base.css` 里的 `will-change` |
| 式子在变形前闪一下 | 让一个即将被变形接手的式子提前淡出了。淡出只用于真正要退场的式子 |
| 公式某部分编译后丢了 | 部分里的运算符没写成 `{}+{}`，或者部分之间嵌套了 |
| 曲线伸到坐标轴外 | 绘图函数默认会裁剪到坐标轴范围，检查是不是传了 `clip: false` |
| HyperFrames 找不到 FFmpeg | 用渲染入口，它会自动设置；不要直接运行 `npx hyperframes` |
| ManimGL 3D 箭头不动 | 见第五节最后一段：组没有加进场景 |

## 八、交给 DeepSeek 时可以这样说

```text
你在写 ManiMind 的 Canvas 教学动画场景。请只修改 examples/canvas/<场景>/ 里的 scene.js、scene.json、formulas.json。
画面是 seek(t) 纯函数：每帧清空画布并调用 F.reset()；不用 Math.random / Date / requestAnimationFrame；不在帧之间存状态。
所有动作时刻写在文件顶部的 CUES 里，用 M.prog(t, CUES.x, 时长) 求进度。
公式用 formulas.json 的 [[部分名:内容]] 标记（运算符写 {}+{}），用 E.TexFormulas 的 enter / morph / show 驱动，最后 F.render。
可用 API 以 docs/canvas-场景写作指南.md 第四节为准，不要自己造新的绘图工具或改引擎文件。
改完先跑 --stills 看 3 到 5 张预览图，再跑带 --check 的整片渲染，把输出原样贴给我。
```

## 九、交付前自检

- [ ] `--stills` 预览过开头、每个关键动作中间、结尾。
- [ ] 整片渲染的 `--check` 显示 `"identical": true`。
- [ ] 有人用 1 倍速完整看过成片；有配音的还要完整听过。预览图和检查通过都不能代替这一步。
- [ ] 字幕和讲稿一致，关键词着色正确。
- [ ] 公式在变形之后停下来时，没有残留、错位或重叠。
