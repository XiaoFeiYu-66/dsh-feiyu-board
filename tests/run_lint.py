"""`check` 警告（能编译但多半画错）的回归测试。

每条警告都对应一个真实踩过的坑：
  1. shadow 写在形状后面 → 影子盖在形状上
  2. fill=none stroke=none 的形状没人引用 → 白写
  3. 整块在画布外 → 永远画不出来
  4. 文字估出来会出画布
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fyb.compiler import compile_text          # noqa: E402

fails: list[str] = []


def check(name, cond, detail=""):
    if cond:
        print(f"ok   {name}")
    else:
        fails.append(name)
        print(f"FAIL {name}  {detail}")


def warns(src: str) -> list[str]:
    r = compile_text(src)
    assert r.ok, [(e.code, e.message) for e in r.errors]
    return list(r.scene.warnings)


H = "canvas 400x300\nbg #FFFFFF\n"
SHAPE = "ellipse 200,150,60,40 fill=#888 name=身\n"

# 1) shadow 写在形状后面 → 警告
w1 = warns(H + SHAPE + "shadow ref=身 dx=4 dy=6 blur=4 alpha=0.3\n")
check("shadow 写在形状后面会警告", any("写在形状后面" in x for x in w1), str(w1))

# 2) shadow 写在前面 → 不警告
w2 = warns(H + "shadow ref=身 dx=4 dy=6 blur=4 alpha=0.3\n" + SHAPE)
check("shadow 写在前面不警告", not w2, str(w2))

# 3) 没人引用的不可见形状 → 警告
w3 = warns(H + "curve [10,10 100,10 100,80] fill=none stroke=none closed name=靶\n"
               "ellipse 200,150,60,40 fill=#888\n")
check("没人引用的不可见形状会警告", any("靶" in x and "没人引用" in x for x in w3), str(w3))

# 4) 被 clip 引用 → 不警告
w4 = warns(H + "curve [10,10 100,10 100,80] fill=none stroke=none closed name=靶\n"
               "clip 靶\nellipse 50,40,20,20 fill=#888\nendclip\n")
check("被 clip 引用的不可见形状不警告",
      not any("没人引用" in x for x in w4), str(w4))

# 5) 模板子图元（天然不可见）→ 不警告
w5 = warns(H + "group name=叶 template=1\n"
               "  curve [0,0 10,0 10,10] fill=none stroke=none closed name=路\n"
               "endgroup\n"
               "ellipse 200,150,60,40 fill=#888\n")
check("模板子图元不算没人引用", not any("没人引用" in x for x in w5), str(w5))

# 6) 整块在画布外 → 警告
w6 = warns(H + "curve [500,500 600,500 600,600] fill=#888 closed\n")
check("整块在画布外会警告", any("画布外" in x for x in w6), str(w6))

# 7) 文字跑出右边 → 警告
w7 = warns(H + 'text 380,100 "这是一行很长的文字会超出画布" 20 color=#333\n')
check("文字超出右缘会警告", any("超过画布宽" in x for x in w7), str(w7))

# 8) 正常的文字 → 不警告
w8 = warns(H + 'text 40,100 "标题" 20 color=#333\n')
check("正常文字不警告", not w8, str(w8))

# 9) 干净场景 → 零警告
w9 = warns(H + "ellipse 200,150,60,40 fill=#888\n")
check("干净场景零警告", not w9, str(w9))

# 10) 警告只提醒，不影响编译成功
r = compile_text(H + SHAPE + "shadow ref=身 dx=4 dy=6 blur=4 alpha=0.3\n")
check("有警告仍然编译成功（不是错误）", r.ok and bool(r.scene.warnings))

print()
if fails:
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
