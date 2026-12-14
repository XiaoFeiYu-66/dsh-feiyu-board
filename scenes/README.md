# scenes/ 索引

所有场景都是**一次编译就能跑**的 `.fyb`。`python tests/check_scenes.py` 会逐个编译验证。

> 仓库里跟踪的是这份索引里的场景；本地多出来的 `.fyb` 大多是还没提交的草稿（WIP），
> 不会跟着 `git push` 上去。

## 新特性示例（v1.9 ~ v1.12）

| 场景 | 画布 | 看点 |
|---|---|---|
| `three-things.fyb` | 960×640 | 印章笔刷 + 贴轮廓阴影 + 真图层，三件各占一格 |
| `moth.fyb` | 1200×920 | 用新工具画的蛾：翅缘撒粉、贴翅缘的投影、真图层压暗翅根 |
| `hand-text.fyb` | 900×720 | 颜色微抖 / 多行与字距 / 沿路径文字 |
| `hand-pencil.fyb` | 1000×1100 | 手 · 铅笔：没 trace，照着左手自己摆的；色抖 + 铅粉 + 贴轮廓影 |

## 基础

| 场景 | 看点 |
|---|---|
| `sketch.fyb` | 最简：几笔线 |
| `apple.fyb` | 阴影、高光 |
| `orange2.fyb` | 渐变 + multiply 做体积 |
| `mug.fyb` | 照参考图：身体 → 把手 → 碟子 → 杯口 |
| `lantern.fyb` | 照参考图：分 16 段的灯笼身，贴轮廓影 |
| `milk-carton.fyb` | 照参考图：纸盒 + 表情 |

## 参考临摹 / 追踪

| 场景 | 看点 |
|---|---|
| `hand.fyb` | 体积法：掌是一块，手指盖上去 |
| `hand-trace.fyb` | 按原图像素逐点描 |
| `hand-skel.fyb` | `fyb trace` 骨架模式提出来的点 |
| `hand-drawn.fyb` | 追踪后重画，带一点手味 |
| `branch.fyb` | 三样新功能合起来用 |
| `branch-color.fyb` | 写实植物插画（彩色版） |
| `branch-full.fyb` | 按 `fyb balance` 的体检结果重新构图 |
| `orange.fyb` | 一个橘子 |
| `orange-contour.fyb` | `fyb trace` contour 模式提出来的轮廓 |

## 复杂画面

| 场景 | 看点 |
|---|---|
| `cat-sticker.fyb` | 表情包风格、多层 |
| `chibi.fyb` | `fyb posterize` 生成：按颜色分层 + 逐块抽轮廓 |
| `rain-window.fyb` | 模糊、纹理、光 |
| `room.fyb` | 一点透视，坐标按灭点算 |
| `umbrella.fyb` | 伞面分瓣 |
| `whale-girl.fyb` | 多图层场景 |
| `whale-icon.fyb` | 图标化的鲸 |
| `my-whale.fyb` | 鲸鱼游过去，后面跟着一个很小的人 |
| `night-sea.fyb` | 夜景：先大形，再光 |
| `night-sea-dive.fyb` | 夜景的另一种构图 |
| `night-m1.fyb` | 月亮 |

## 零件

| 场景 | 看点 |
|---|---|
| `parts.fyb` | 可复用的模板组（`include` 用） |
