"""变异测试：撤销真图层的三处关键逻辑，确认 run_layer.py 会失败。"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESOLVE = ROOT / "fyb" / "resolve.py"
PAINTER = ROOT / "fyb" / "painter.py"
TESTS = ROOT / "tests" / "run_layer.py"

MUTATIONS = [
    (RESOLVE, "撤销 layer_id 标记（不按层合成）",
     "        if layer_stack:\n            p.layer_id = layer_stack[-1][0]",
     "        if layer_stack:\n            pass"),
    (PAINTER, "撤销 layer alpha（整层不透明）",
     "            tp.setOpacity(alpha)",
     "            tp.setOpacity(1.0)"),
    (PAINTER, "撤销 layer blend（只按 normal 合成）",
     '            if mode != "normal":',
     "            if False:"),
]


def run_tests():
    r = subprocess.run([sys.executable, str(TESTS)], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stdout or "")


def main() -> int:
    originals = {p: p.read_text(encoding="utf-8") for p in (RESOLVE, PAINTER)}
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
        print("已还原 resolve.py / painter.py")
    return 0 if caught == len(MUTATIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
