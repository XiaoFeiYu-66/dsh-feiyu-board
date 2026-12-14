"""编译器 fuzz：随机输入只能"报错"，不能"崩"。

判据：喂进的任何东西，`compile_text` 必须返回一个 Result（ok 或带 errors），
而不是抛异常（IndexError / AttributeError / 死循环都算崩）。
用固定种子，失败时可复现。
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fyb.compiler import compile_text          # noqa: E402

fails: list[str] = []

VOCAB = [
    "canvas", "bg", "group", "endgroup", "clip", "endclip", "blend", "endblend",
    "blur", "endblur", "layer", "endlayer", "shadow", "hatch", "bool", "along",
    "use", "grad", "ink", "curve", "poly", "rect", "circle", "ellipse", "text",
    "hand", "let", "def", "enddef", "include", "ref=", "group=", "name=",
    "fill=", "stroke=", "w=", "width=", "alpha=", "at=", "scale=", "rot=",
    "spread=", "spacing=", "jitter=", "tracking=", "color_jitter=",
    "along=", "template=1", "closed", "smooth", "x", "y", "0", "-1", "1.5",
    "99999", "[", "]", ",", "\"", "\"字\"", "#zzz", "#ff0000", "\\", "\n",
    "group", "(", ")", "=", "中文", "", " ", "blend=multiply", "blur=12",
]


def check_compile(src: str, tag: str) -> bool:
    try:
        r = compile_text(src)
        if r is None or not hasattr(r, "ok"):
            fails.append(f"{tag}: compile_text 没返回 Result")
            return False
        return True
    except Exception as ex:                       # noqa: BLE001
        fails.append(f"{tag}: 抛了 {type(ex).__name__}: {ex}")
        return False


rng = random.Random(20261215)
n_ok = 0
for i in range(260):
    k = rng.randint(1, 10)
    src = " ".join(rng.choice(VOCAB) for _ in range(k))
    if i % 3 == 0:
        src = "canvas 200x200\n" + src
    if check_compile(src, f"random#{i}"):
        n_ok += 1

# 从合法场景里随机删/改片断 —— 比纯随机更像"真写错"
BASE = """canvas 300x200
bg #ffffff
hand preset=ink seed=3
group name=g at=[100,50] scale=0.8
  ink [0,0 40,10 80,40] w=6 color=#333 tex=dry
  ellipse 10,10,30,20 fill=#f00
endgroup
use g at=[150,100] rot=15
shadow ref=g dx=2 dy=4 blur=6 alpha=0.4 spread=3
along ref=g group=g spacing=18 jitter=0.4
layer alpha=0.5 blend=multiply
  ink [10,10 200,180] w=8 color=#888 color_jitter=0.4
endlayer
text 20,180 "标题" 20 color=#000 along=g
"""
lines = BASE.splitlines()
n_mut = 0
for i in range(140):
    ls = list(lines)
    for _ in range(rng.randint(1, 3)):
        op = rng.choice(["del", "dup", "cut", "ins"])
        j = rng.randrange(len(ls))
        if op == "del":
            del ls[j]
        elif op == "dup":
            ls.insert(j, ls[j])
        elif op == "cut":
            s = ls[j]
            cut = rng.randint(1, max(1, len(s) - 1))
            ls[j] = s[:cut] + s[cut + 1:]
        else:
            ls[j] = ls[j][:rng.randint(0, len(ls[j]))] + " " + rng.choice(VOCAB)
    if check_compile("\n".join(ls), f"mut#{i}"):
        n_mut += 1

print(f"随机输入 {n_ok}/260 没崩，变异输入 {n_mut}/140 没崩")
if fails:
    for f in fails[:8]:
        print("FAIL " + f[:160])
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
