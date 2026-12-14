"""`color_jitter=`（每笔颜色微抖）的回归测试。"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fyb.compiler import compile_text          # noqa: E402
from fyb.painter import render                 # noqa: E402

fails: list[str] = []


def check(name, cond, detail=""):
    if cond:
        print(f"ok   {name}")
    else:
        fails.append(name)
        print(f"FAIL {name}  {detail}")


def center_px(src: str):
    r = compile_text(src)
    assert r.ok, [(e.code, e.message) for e in r.errors]
    cv = render(r.scene, scale=1)
    c = cv.img.pixelColor(200, 100)
    return (c.red(), c.green(), c.blue())


HEAD = "canvas 400x200\nbg #FFFFFF\nhand preset=clean seed=5\n"
LINE = "ink [60,100 340,100] w=30 color=#3B342B jitter=0"

base = center_px(HEAD + LINE + "\n")
check("jitter=0 时颜色就是原色", base == (59, 52, 43), str(base))

j = center_px(HEAD + LINE + " color_jitter=0.5\n")
check("color_jitter 改了笔画颜色", j != base, f"{j} vs {base}")
check("抖动幅度在合理范围（每通道 ±23 以内）",
      all(abs(a - b) <= 24 for a, b in zip(j, base)), f"{j} vs {base}")

j2 = center_px(HEAD + LINE + " color_jitter=0.5\n")
check("同一场景两次渲染一致（确定性）", j == j2)

# curve 带 w= 的笔也支持
CURVE = "curve [60,100 340,100] w=30 stroke=#3B342B jitter=0"
cb = center_px(HEAD + CURVE + "\n")
cj = center_px(HEAD + CURVE + " color_jitter=0.6\n")
check("curve 的笔也吃 color_jitter", cj != cb, f"{cj} vs {cb}")

# 范围校验
for bad, why in (("color_jitter=-1", "负数"), ("color_jitter=2", "超范围")):
    r = compile_text(HEAD + LINE + f" {bad}\n")
    check(f"color_jitter {bad}（{why}）被拒", not r.ok,
          str([(e.code, e.message[:36]) for e in r.errors]))

print()
if fails:
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
