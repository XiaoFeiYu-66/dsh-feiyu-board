"""`fyb fit`（构图排版）的回归测试。

判据是**真的对上了**：给一个只用 use 摆了一小块、四周大量留白的场景，
跑 `fit --apply`，重新渲染后墨迹应该正好落在留白 10% 的框里。
"""
from __future__ import annotations

import contextlib
import io
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fyb.cli import cmd_fit                         # noqa: E402
from fyb.compiler import compile_file               # noqa: E402
from fyb.painter import render                      # noqa: E402
from fyb.fit import find_uses, measure, plan, rewrite_use   # noqa: E402

fails: list[str] = []


def check(name, cond, detail=""):
    if cond:
        print(f"ok   {name}")
    else:
        fails.append(name)
        print(f"FAIL {name}  {detail}")


# ── 纯函数 ──────────────────────────────────────────
p = plan(400, 300, (100, 100, 140, 140), margin=0.1)
# 墨迹 41×41 在 400×300 里：可用 320×240 → 高先到，k = 240/41
check("plan 的 k 受宽高较小者约束", abs(p["k"] - 240 / 41) < 0.01, f"{p['k']:.3f}")
nx0 = 100 * p["k"] + p["dx"]
ny0 = 100 * p["k"] + p["dy"]
check("plan：缩放+平移后左上角落到留白处",
      abs(nx0 - 40) < 0.5 and abs(ny0 - 30) < 0.5, f"{nx0:.1f},{ny0:.1f}")

u = find_uses("canvas 10x10\nuse 叶 at=[1,2] scale=1.5 rot=3\n")
check("find_uses 解析出 at/scale", u and u[0]["at"] == (1.0, 2.0)
      and u[0]["scale"] == 1.5, str(u))

line = rewrite_use("use 叶 at=[1,2] scale=1.5 rot=3", (10, 20), 2.5)
check("rewrite_use 换掉 at 和 scale，保留 rot",
      "at=[10,20]" in line and "scale=2.5" in line and "rot=3" in line, line)
line2 = rewrite_use("use 叶", (5, 6), 0.5)
check("rewrite_use：原行没有 at/scale 时补上",
      "at=[5,6]" in line2 and "scale=0.5" in line2, line2)

# ── 端到端：调 --apply 之后墨迹真的进框 ─────────────
SRC = """canvas 400x300
bg #FFFFFF
group name=方 template=1
  rect -20,-20,40,40 fill=#333333 stroke=none
endgroup
use 方 at=[200,160] scale=1
"""
with tempfile.TemporaryDirectory() as td:
    f = Path(td) / "t.fyb"
    f.write_text(SRC, encoding="utf-8")

    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = cmd_fit(f, 0.1, apply=True, target=None)
    out = buf.getvalue()
    check("fit --apply 成功返回", rc == 0, out[-200:])

    r = compile_file(str(f))
    check("写回后能编译", r.ok, str([(e.code, e.message) for e in r.errors]))
    if r.ok:
        cv = render(r.scene, scale=1)
        bb = measure(cv.img)
        ok = bb is not None and bb[0] >= 38 and bb[1] >= 28 \
            and bb[2] <= 361 and bb[3] <= 271
        check("墨迹落进 10% 留白框里", ok, f"bbox={bb}")
        cv2 = render(r.scene, scale=1)
        bb2 = measure(cv2.img)
        check("两次渲染一致（确定性）", bb == bb2)

print()
if fails:
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
