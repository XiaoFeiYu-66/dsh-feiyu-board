"""变异测试：撤销 shadow spread 的外扩，确认 run_shadow.py 会失败。"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "fyb" / "painter.py"
TESTS = ROOT / "tests" / "run_shadow.py"

MUTATIONS = [
    ("撤销 spread 外扩",
     "        if spread > 0:",
     "        if False:"),
]


def run_tests():
    r = subprocess.run([sys.executable, str(TESTS)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def main() -> int:
    orig = RES.read_text(encoding="utf-8")
    caught = 0
    try:
        for name, old, new in MUTATIONS:
            if old not in orig:
                print("[!] %s: 找不到锚点（代码变了？）" % name)
                continue
            RES.write_text(orig.replace(old, new), encoding="utf-8")
            code, out = run_tests()
            fails = [ln for ln in out.splitlines() if ln.startswith("FAIL")]
            if code != 0:
                caught += 1
                print("[ok] %s -> 测试失败，%d 条断言抓到" % (name, len(fails)))
                for ln in fails[:3]:
                    print("       " + ln.strip()[:64])
            else:
                print("[!!] %s -> 测试仍然通过，说明这条守卫没用" % name)
    finally:
        RES.write_text(orig, encoding="utf-8")
        print("已还原 painter.py")
    return 0 if caught == len(MUTATIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
