"""把 scenes/*.fyb 全编译一遍：有错就列出并返回非零（警告不算错）。

CI 用它，本地也能直接跑。
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from fyb.compiler import compile_file          # noqa: E402

scenes = sorted((ROOT / "scenes").glob("*.fyb"))
if not scenes:
    print("scenes/ 下没有场景")
    sys.exit(1)

bad = 0
for f in scenes:
    res = compile_file(str(f))
    if res.ok:
        continue
    bad += 1
    print(f"FAIL {f.name}")
    for e in res.errors[:4]:
        print(f"   L{e.line}:{e.col} {e.code} {e.message[:100]}")

print(f"场景 {len(scenes) - bad}/{len(scenes)} 编译通过")
sys.exit(1 if bad else 0)
