# 变更记录

版本号的唯一真源是 `fyb/__init__.py`；`fyb --version` 读它。
**每次改行为都该在这里留一行**——文档漂移比 bug 更难查。

## 1.13.0 — 2026-12-15

工程化：CI、变异测试、fuzz、场景索引。

### 修：resolve 里的 DslError 会逃出编译

fuzz 一跑就抓到：主循环里有些分支（`bg` 颜色写错、`use at=` 写错、
`layer alpha` 超范围）抛出的 `DslError` 没被接住，直接冒到 `compile_text` 外面，
`fyb check` 会崩出一个 traceback 而不是列出错误。

现在整个主循环包了一层 `try/except DslError`，统一进 `errors`。
（合法输入行为完全不变。）

### 新增：fuzz（`tests/run_fuzz.py`）

260 条随机输入 + 140 条"合法场景随机删改" → 全部必须返回 Result，不能抛异常。
固定种子 20261215，可复现。

### 新增：CI（`.github/workflows/ci.yml`）

Windows + Python 3.12：
`pip install -r requirements.txt` → `tests/run_all.py` → `tests/check_scenes.py`
→ 渲染 `scenes/moth.fyb` 冒烟图（上传 artifact）。

### 新增：`tests/run_all.py`

一条命令跑全部（功能 + pen_parity + 变异），失败时打印每个文件的失败尾巴。
`--no-mutation` 跳过变异，传文件名只跑指定的。
⚠️ 它自己匹配 `run_*.py`，必须**排除自己**——否则无限递归派生 python 进程
（这次就踩了，几秒内 1689 个进程）。

### 新增：变异测试 3 套

- `mutation_shadow.py`：撤销 spread 外扩 → run_shadow 有 3 条断言抓到
- `mutation_stamp.py`：撤销 spacing / jitter / 两点 overshoot 修复 → 各抓到
- `mutation_layer.py`：撤销 layer_id / alpha / blend → 各抓到

为此补了两条断言：`run_stamp` 加了"两点短笔 overshoot ≤ 5.7px"，
`run_layer` 加了"layer alpha=0.5 比 1 浅"和"multiply 比 normal 深"
（原来那条"比底图暗"太弱，normal 也能过）。

### 新增：场景索引 `scenes/README.md` + `tests/check_scenes.py`

本地 worktree 里还有 33 个未跟踪的草稿场景（别的会话留下的），不跟着提交。

### 修：CI 上 `pen_parity.py` 会红

它跑的 JS 标准答案在仓库**外面**的兄弟目录（`../draw-plan/dsh-scribble-review/lib`），
本机有、CI 没有 → node 脚本找不到模块直接抛 `CalledProcessError`。
现在缺这个目录就跳过（和缺 node 一样），不再让 CI 红。本机照旧真跑：
位置偏差 0，笔宽偏差 1.776e-15 px。

---

## 1.12.0 — 2026-12-15

让文字和颜色更像手作（三小件）。

### 新增：`color_jitter=`（每笔颜色微抖）

`ink` 和带 `w=` 的 `curve`/`poly` 都支持，范围 0–1：
每通道 ±jitter×45 级。铅笔/马克笔一根笔从头到尾不是一个死色。

```
ink [...] w=24 color=#3B342B color_jitter=0.45
```

### 新增：多行文字 + 字距

- 正文里写 `\n` 就是换行（行高 1.35×字号）。
- `tracking=` 字距（逐字排，多行也适用）—— 之前参数在但没被用。

```
text 80,120 "第一行\n第二行" 26 color=#3B342B
text 80,240 "字 距 拉 开" 26 tracking=10
```

### 新增：沿路径文字

`text … along=路径名`：每字跟着路径切线转；`align=` 相对路径长度
（left 从头、center 居中、right 贴尾）；位置由路径决定，x/y 不用。

```
curve [80,560 300,490 560,540 840,470] fill=none stroke=none name=字路
text 0,0 "沿着这条路走一走" 30 color=#B24A2E along=字路
```

### 其他

- lint 学会认 `text along=` 的引用；沿路径文字不再报"文字出界"。
- 新增测试：`run_color_jitter.py`（7 条）、`run_text.py`（10 条）。
- 合计 24 套功能 + 4 套变异。

---

## 1.11.0 — 2026-12-15

### 新增：`fyb compare`（渲染 ↔ 参考图对照）

照参考图画时想知道"差在哪"。`--under` 只能把参考图垫在底下，
新命令出一张 2×2 对照图并给数字：

```
fyb compare scenes\hand-drawn.fyb refs\hands-crop.jpg
  → renders\_compare_hand-drawn.png

  渲染墨迹   x 26..892  y 8..1039
  参考前景   x 22..999  y 11..1039
  包围盒交并比 0.88   中心偏移 (-52, -2)   宽高比 0.89 / 1.00
```

- 拼图：左上渲染、右上参考图、左下叠加（带三分线）、右下差异图（|渲染−参考|）。
- 参考图按画布高等比缩放、水平居中（和 `--under` 一致），不拉伸。
- 参考图的"前景"按它左上角像素当底色判。
- 参数：`--alpha 0.5`（参考图占比）、`--grid thirds|golden|none`、`--out`。
- 插件加了 `fyb_fit` 和 `fyb_compare` 两个工具。

### 新增测试

`run_compare.py`（8 条）。合计 22 套功能 + 4 套变异。

---

## 1.10.0 — 2026-12-15

两件"让判断变容易"的东西：编译期警告 + 构图排版。

### 新增：`check` 的警告（能编译但多半画错）

警告进 `scene.warnings`，不阻止编译；`check --json` 带 `warnings` 字段。

| 警告 | 说明 |
|---|---|
| `shadow ref=X 写在形状后面` | 影子会盖在形状上（自己踩过两次） |
| `'X' 不可见又没人引用` | `fill=none stroke=none` 却没被 clip/hatch/bool/shadow/along/grad 用到 |
| `整块在画布外` | 图元的所有点都在画布外，永远画不出来 |
| `文字右缘/左缘超出画布` | 按字数估宽度（西文 0.55×字号） |

跑一遍全部场景后，只有 **lantern 和 milk-carton 各 1 条**警告 —— 两条都是真的：
shadow 写在了形状后面。已把这两处 shadow 挪到组前面并重新渲染确认。

### 新增：`fyb fit`（构图排版）

`balance` 只报"哪几格空"；`fit` 给出**具体数字**：占画布多少、留白多少、
要填满该用多少 scale / at。给了 `--apply` 就会写回对应的 `use` 行并重渲验证。

```
fyb fit scenes\branch-full.fyb --use 株
  墨迹 x 69..1030 y 52..1316，占宽 87% 占高 90%
  use 株 自身占 x 24..1031 y 37..1185
  建议改成：use 株 at=[-403.6,-66.8] scale=1.306
```

- 量的是**那个 use 自己的图元**（用 `Prim.use_line` 标记），不含题签文字。
  否则文字把包围盒撑大、算出来的 k 偏小。
- 变换公式 `p' = p·s + at` → `new_scale = s·k`，`new_at = at·k + D`。
- 多个 use 用 `--use 组名` 指定；没有 use 时只报数字（并提示怎么包成 use）。

### 其他

- `Prim` 加了 `template`（模板子图元不算"没人引用的不可见形状"）
  和 `use_line`（来自哪一行 use）。
- 新增测试：`run_lint.py`（10 条）、`run_fit.py`（9 条）。
- 合计 21 套功能测试 + 4 套变异测试。

---

## 1.9.0 — 2026-11-25

有使用者提了三项需求：图层不透明度与混合、带纹理的笔刷印章、贴着轮廓走的阴影。
三样都做了，另外顺手挖出一个潜伏很久的笔 bug。

### 新增：真图层 `layer alpha= … endlayer`

- `blend` 块是**逐图元**合成的，同一块里两笔在交点重叠就会乘两次、交点发黑。
- 新加的 `layer` 块把内容先画进自己的缓冲，**最后整体合成一次**，
  所以层内怎么重叠都不影响结果。

```fyb
layer alpha=0.6 blend=multiply
  ink [...] w=30 color=#8899AA
  ink [...] w=30 color=#8899AA    # 交点不会加深
endlayer
```

- 老写法 `layer 5`（只给 z 序数字）保持可用，两者不冲突。
- 离屏图只按这一层的包围盒开，不占整张画布。

### 新增：`along spacing= / jitter=`（印章笔刷）

- `spacing=` 按**长度**定间距（给了它就忽略 `count`）：长路径自动多、短路径自动少。
- `jitter=` 给每一枚随机偏移 + 旋转 ±20° + 缩放 ±35%，笔触从"点阵"变成"刷上去的"。
- 笔尖就是模板组，里面可以放 `tex=dry` 的 ink —— 那就是带纹理的印章。
- 抖动用散列种子，同场景两次渲染完全一致。

### 新增：`shadow spread=`（贴着轮廓的阴影）

- 按轮廓往外扩 N 像素（实现是把同一路径用粗笔描一遍再模糊），
  宽窄跟着形状走，圆角转折不会断。
- 和 `dx/dy` 可以叠加：先外扩，再整体偏移。

### 修：`apply_overshoot` 在两点笔画上把端点甩飞

两点笔画时 `first` 和 `prev` 是**同一个 list**，先移动起点会污染终点的计算：

```
0.1px 的短笔 → 终点被甩出 72px（起点只挪 5.6px）
```

印章笔刷需要"极短的一笔当笔尖"才撞出来。现在位移先算完再统一应用，
两端都正好 `overshoot` 那么多。

### 测试

- 新增 `run_shadow.py`（9 条）、`run_stamp.py`（8 条）、`run_layer.py`（8 条）。
- 合计 19 套功能测试 + 4 套变异测试，全绿；25 个场景编译通过。

---

## 1.8.0 — 2026-11-22

这一版几乎全来自一份外部使用反馈（GLM 跑了两个手绘场景，附最小复现）。
采纳了 3 条，否决了 1 条，另修了 2 个自己发现的坑。

### 新增：属性别名（消掉一类系统性 E011）

同一个概念在不同命令上名字不一样，照着上一条命令泛化就报错。
现在解析期按每个命令自己的 `Spec` **自动推导**别名，不手写表：

| 概念 | 别名关系 |
|---|---|
| 线宽 | `w=` ↔ `width=`（命令只认一个时，另一个当别名） |
| 描边色 | `stroke=` ↔ `color=` |

因此这些都通了：

```fyb
ellipse 520,820,280,180 stroke=#10102A w=6      # 以前 E011
circle 480,400,240 stroke=#10102A w=6           # 以前 E011
ink [20,60 280,60] width=18 color=#222          # 以前 E011
ink [20,60 280,60] w=18 stroke=#222             # 以前 E011
curve [0,0 100,100] w=8 color=#10102A           # 以前 E011
```

- E011 的提示里现在会附上可用别名。
- 同一个属性用正式名和别名各写一遍，仍报 `E015`（不会悄悄取后一个）。

### 新增：`text` 支持 `alpha=`

以前 spec 里没有，虽然渲染器本来就吃 `prim.alpha`。

### 修正：`--scale` 的说明是错的（文档 + 返回值）

**行为没变，错的是说法。** 输出尺寸恒等于画布尺寸，`--scale` 只影响超采样：

| 参数 | 渲染 | 落盘 |
|---|---|---|
| 默认 `--scale 2` | 2 倍超采样，再缩回 | 画布尺寸 |
| `--fast` | 不超采样、关抗锯齿 | 画布尺寸 |
| `--raw` | 2 倍超采样，不缩回 | 画布 × 倍率 |

- 命令行不再打 `@2x`（曾被理解成"文件是两倍大"），改报**落盘尺寸 + 说明**。
- `fyb_draw` 的返回值新增 `width` / `height`，摘要里带上 `1920×1080`。
  消费方不必为了知道多大而自己去开图。

### 新增：版本号

- `fyb/__init__.py` 里 `__version__`，`fyb --version` 直接读它。
- `README.md` / `DSL.md` 顶部标版本与日期。
- 本文件。

### 清理

- 删掉 `scenes/scale-probe.fyb`（M2 的临时探针）和 `scenes/night-sea-v13.fyb`
  （与 `night-sea.fyb` 字节完全相同）。

### 没采纳

- **按名字局部重渲 / 增量渲染**。前提不成立：层序是隐式的（没有显式图层），
  而 `shadow` / `clip` / `along` 可以引用**后面才定义**的名字（见 §5），
  所以"只重渲受影响语句及其后内容"并不保证正确。要做就得先引入图层 + 依赖图，
  而现在整张渲染 0.2~0.6 秒，不值得。

### 测试

- 新增 `tests/run_alias.py`（21 条断言）+ `tests/mutation_alias.py`
  （去掉别名层后测试必须变红，实测 11 条抓到）。
- 合计 16 套功能测试 + 4 套变异测试。

---

## 1.7.0 — 2026-11-20

- 插件（`plugin/index.js`）不再写死 `.venv\Scripts\python.exe`：
  按 `FYB_PYTHON` → 画板目录 `.venv`（Windows / POSIX 两种布局）→ PATH 上的
  `python`/`python3` 顺序探测；找不到时返回说明性提示而不是 `ENOENT`。
- 加 MIT 许可证（`LICENSE`）。
- 加 `.gitignore` / `.gitattributes`；`*.cmd` 强制 CRLF。
- `fyb.cmd` / `安装.cmd` 从纯 LF 改为 CRLF（cmd.exe 解析多行 `if` 和 `goto` 会出错）。
- 内部工作日志、调试脚本挪进 `_dev/`（gitignore）；场景里的本机路径洗掉。

## 1.6.0 — 2026-11-20

- 首次做「可分发」包：剔私密与本机信息、带 GUI、带样张。
- `fyb posterize` / `fyb balance` 已在此之前进入正式流程并挂到插件。

## 1.5.0 — 2026-11-19

- 新增 `fyb balance`：构图体检（覆盖率网格 + 重心 + 空角 + 标注图）。

## 1.4.0 — 2026-11-19

- 新增 `fyb posterize`：图片按颜色分层矢量化成场景。

## 1.3.0 — 2026-11-19

- 修 `use` 复用的三个静默 bug（引用不重映射、`grad` 浅拷贝、变换重复应用）。
- 新增 `tests/run_use.py` + 变异测试。

## 1.2.0 — 2026-11-19

- 画笔压曲线 `press=`（`taper` 管两头收细，`press` 管这一笔按多重）。
- 纹理改成**跟着笔走**（按笔画平均走向旋转），`fiber` 不再像麻绳。

## 1.1.0 — 2026-11-18

- `grad ref=` + `p0/p1` 两点轴渐变。
- `along` 支持嵌套（内层路径写在外层模板局部坐标里），环检测 `E019`。
- `group alpha`（组透明）、嵌套 `clip` 求交。

## 1.0.0 — 2026-11-17

- 第一个可用版本：编译器、笔、场景、CLI、DSH 插件。
