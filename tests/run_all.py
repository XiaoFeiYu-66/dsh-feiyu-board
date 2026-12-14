"""跑全部测试：功能测试 + 变异测试，最后汇总。

用法：
    python tests/run_all.py             # 全部
    python tests/run_all.py --no-mutation
    python tests/run_all.py run_text.py # 只跑指定的几个
"""
from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ROOT / "tests"


def run(path: Path) -> tuple[int, float, str]:
    t0 = time.perf_counter()
    r = subprocess.run([sys.executable, str(path)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace",
                       cwd=str(ROOT))
    return r.returncode, time.perf_counter() - t0, (r.stdout or "") + (r.stderr or "")


def main(argv: list[str]) -> int:
    skip_mutation = "--no-mutation" in argv
    names = [a for a in argv if not a.startswith("-")]
    if names:
        files = [TESTS / n for n in names]
    else:
        # run_all.py 自己也匹配 run_*.py —— 必须排除，否则递归派生自己
        files = sorted(f for f in TESTS.glob("run_*.py") if f.name != "run_all.py")
        # pen_parity 不是 run_ 开头，但它也是测试（没有 node 会自己跳过）
        pp = TESTS / "pen_parity.py"
        if pp.exists():
            files.append(pp)
        if not skip_mutation:
            files += sorted(TESTS.glob("mutation_*.py"))

    failed: list[tuple[str, str]] = []
    total = 0.0
    for f in files:
        if not f.exists():
            print(f"[!] 没有 {f.name}")
            failed.append((f.name, "文件不存在"))
            continue
        code, dt, out = run(f)
        total += dt
        if code == 0:
            print(f"[ok] {f.name:26} {dt:5.1f}s")
        else:
            print(f"[FAIL] {f.name:24} {dt:5.1f}s")
            tail = [ln for ln in out.splitlines() if ln.strip()][-6:]
            for ln in tail:
                print("       " + ln[:120])
            failed.append((f.name, out))

    print("-" * 60)
    print(f"共 {len(files)} 个测试文件，用时 {total:.1f}s")
    if failed:
        print(f"失败 {len(failed)} 个：" + ", ".join(n for n, _ in failed))
        return 1
    print("全部通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
