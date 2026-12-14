"""变异测试：撤销印章笔刷的 spacing / jitter / 两点 overshoot 修复。"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAINTER = ROOT / "fyb" / "painter.py"
PEN = ROOT / "fyb" / "pen.py"
TESTS = ROOT / "tests" / "run_stamp.py"

MUTATIONS = [
    (PAINTER, "撤销 spacing 按长度取枚数",
     "    if spacing > 0 and total_len > 0:\n"
     "        count = max(1, min(2000, int(round(total_len / spacing))))",
     "    if False:\n"
     "        count = max(1, min(2000, int(round(total_len / spacing))))"),
    (PAINTER, "撤销每枚 jitter 抖动",
     "        if jitter > 0:",
     "        if False:"),
    (PEN, "撤销两点 overshoot 修复（先移起点污染终点）",
     "    fdx = (first[0] - second[0]) / d0 * overshoot if d0 > 1e-9 else 0.0\n"
     "    fdy = (first[1] - second[1]) / d0 * overshoot if d0 > 1e-9 else 0.0\n"
     "    ldx = (last[0] - prev[0]) / d1 * overshoot if d1 > 1e-9 else 0.0\n"
     "    ldy = (last[1] - prev[1]) / d1 * overshoot if d1 > 1e-9 else 0.0\n"
     "    first[0] += fdx\n"
     "    first[1] += fdy\n"
     "    last[0] += ldx\n"
     "    last[1] += ldy",
     "    first[0] += (first[0] - second[0]) / d0 * overshoot if d0 > 1e-9 else 0.0\n"
     "    first[1] += (first[1] - second[1]) / d0 * overshoot if d0 > 1e-9 else 0.0\n"
     "    last[0] += (last[0] - prev[0]) / d1 * overshoot if d1 > 1e-9 else 0.0\n"
     "    last[1] += (last[1] - prev[1]) / d1 * overshoot if d1 > 1e-9 else 0.0"),
]


def run_tests():
    r = subprocess.run([sys.executable, str(TESTS)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def main() -> int:
    originals = {p: p.read_text(encoding="utf-8") for p in (PAINTER, PEN)}
    caught = 0
    try:
        for path, name, old, new in MUTATIONS:
            orig = originals[path]
            if old not in orig:
                print("[!] %s: 找不到锚点（代码变了？）" % name)
                continue
            path.write_text(orig.replace(old, new), encoding="utf-8")
            code, out = run_tests()
            fails = [ln for ln in out.splitlines() if ln.startswith("FAIL")]
            path.write_text(orig, encoding="utf-8")
            if code != 0:
                caught += 1
                print("[ok] %s -> 测试失败，%d 条断言抓到" % (name, len(fails)))
                for ln in fails[:3]:
                    print("       " + ln.strip()[:64])
            else:
                print("[!!] %s -> 测试仍然通过，说明这条守卫没用" % name)
    finally:
        for p, text in originals.items():
            p.write_text(text, encoding="utf-8")
        print("已还原 painter.py / pen.py")
    return 0 if caught == len(MUTATIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
