"""多行文字、字距（tracking）、沿路径文字（along=）的回归测试。"""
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


HEAD = "canvas 600x400\nbg #FFFFFF\n"


def ink_bbox(src: str):
    r = compile_text(src)
    assert r.ok, [(e.code, e.message) for e in r.errors]
    cv = render(r.scene, scale=1)
    xs, ys = [], []
    for y in range(cv.img.height()):
        for x in range(cv.img.width()):
            c = cv.img.pixelColor(x, y)
            if c.red() < 120 and c.green() < 120 and c.blue() < 120:
                xs.append(x)
                ys.append(y)
    if not xs:
        return None
    return (min(xs), min(ys), max(xs), max(ys))


# ── 多行 ────────────────────────────────────────────
t = "text 50,100 \"第一行\\n第二行\" 24 color=#222222\n"
bb2 = ink_bbox(HEAD + t)
check("两条文字行都画出来了（有墨）", bb2 is not None, str(bb2))
check("多行比单行高", bb2 is not None and bb2[3] - bb2[1] > 40,
      f"高 {bb2[3] - bb2[1] if bb2 else 0}")

r = compile_text(HEAD + t)
pr = [p for p in r.scene.prims if p.kind == "text"][0]
check("正文里的 \\n 变成真换行", "\n" in pr.text, repr(pr.text))

# ── 字距 ────────────────────────────────────────────
bb0 = ink_bbox(HEAD + "text 50,100 \"字距拉开\" 24 color=#222222\n")
bb1 = ink_bbox(HEAD + "text 50,100 \"字距拉开\" 24 color=#222222 tracking=14\n")
check("tracking 把字距拉开了",
      bb0 is not None and bb1 is not None and bb1[2] - bb1[0] > bb0[2] - bb0[0] + 30,
      f"{bb0} vs {bb1}")

# ── 沿路径文字 ──────────────────────────────────────
PATH = "curve [60,200 300,160 540,220] fill=none stroke=none name=路\n"
t_along = "text 0,0 \"沿着这条路走\" 26 color=#222222 along=路\n"
bba = ink_bbox(HEAD + PATH + t_along)
check("沿路径文字画出来了", bba is not None, str(bba))

# 沿路径文字应该贴着路径（y 在 150..230 之间），而不是在 x/y 的 (0,0) 附近
check("文字落在路径附近（不在原点）",
      bba is not None and bba[1] > 120 and bba[3] < 260, str(bba))
# 路径的 x 范围 60..540，文字应该在这个范围里
check("文字横向跟着路径走",
      bba is not None and bba[0] >= 40 and bba[2] <= 560, str(bba))

# 沿路径文字不该触发"文字在画布外"的警告（x/y 不用）
r = compile_text(HEAD + PATH + t_along)
check("沿路径文字不报文字出界警告",
      not any("文字" in x for x in r.scene.warnings), str(r.scene.warnings))

# 引用的路径不存在 → E005
r = compile_text(HEAD + "text 0,0 \"走\" 26 along=没有这条路\n")
check("along 指向不存在的路径报 E005",
      (not r.ok) and any(e.code == "E005" for e in r.errors),
      str([(e.code, e.message[:40]) for e in r.errors]))

# 沿路径文字 + 字距也能用
bba2 = ink_bbox(HEAD + PATH + "text 0,0 \"沿着这条路走\" 26 color=#222222 tracking=12 along=路\n")
check("沿路径文字支持 tracking", bba2 is not None, str(bba2))

print()
if fails:
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
