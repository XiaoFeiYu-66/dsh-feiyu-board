"""`fyb compare`（渲染 ↔ 参考图）的回归测试。

用合成图：一个黑方块当"画"，换位置再当"参考图"。
- 位置一致 → 包围盒交并比 ≈ 1，中心偏移 ≈ 0
- 位置挪一半 → 交并比明显变小，中心偏移正好是挪的那个量
- 参考图比画布高瘦 → 等比缩到画布高、水平居中（不拉伸）
"""
from __future__ import annotations

import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PIL import Image                      # noqa: E402

from fyb.compare import compare, fit_to_canvas   # noqa: E402
from fyb.compiler import compile_text            # noqa: E402
from fyb.painter import render                   # noqa: E402

fails: list[str] = []


def check(name, cond, detail=""):
    if cond:
        print(f"ok   {name}")
    else:
        fails.append(name)
        print(f"FAIL {name}  {detail}")


def render_square(x: int, y: int, size: int = 100):
    src = (f"canvas 400x300\nbg #FFFFFF\n"
           f"rect {x},{y},{size},{size} fill=#111111 stroke=none\n")
    r = compile_text(src)
    assert r.ok, [(e.code, e.message) for e in r.errors]
    return render(r.scene, scale=1).img


def ref_png(path: Path, x: int, y: int, size: int = 100, w=400, h=300):
    im = Image.new("RGB", (w, h), (255, 255, 255))
    pix = im.load()
    for yy in range(y, y + size):
        for xx in range(x, x + size):
            pix[xx, yy] = (17, 17, 17)
    im.save(str(path))


with tempfile.TemporaryDirectory() as td:
    td = Path(td)

    # 1) 完全一致
    img = render_square(100, 80)
    p1 = td / "same.png"
    ref_png(p1, 100, 80)
    m, sheet = compare(img, p1, scene_bg="#FFFFFF")
    check("一致时 IoU ≈ 1", m["iou"] > 0.97, f"{m['iou']:.3f}")
    off = m["center_offset"]
    check("一致时中心偏移 ≈ 0", off and abs(off[0]) <= 2 and abs(off[1]) <= 2, str(off))
    check("对照图是三格宽？不，是 2×2 拼图", sheet.width == 400 * 2 + 12,
          str(sheet.size))

    # 2) 参考图挪了 80 像素
    p2 = td / "shift.png"
    ref_png(p2, 180, 80)
    m2, _ = compare(img, p2, scene_bg="#FFFFFF")
    check("挪 80px 后 IoU 明显下降", m2["iou"] < 0.7, f"{m2['iou']:.3f}")
    off2 = m2["center_offset"]
    check("中心偏移 ≈ -80", off2 and abs(off2[0] + 80) <= 3, str(off2))

    # 3) 参考图比画布高瘦：等比缩到画布高、水平居中、不拉伸
    p3 = td / "tall.png"
    ref_png(p3, 20, 20, w=200, h=600)
    tall = Image.open(str(p3)).convert("RGB")
    fitted = fit_to_canvas(tall, 400, 300, bg=(255, 255, 255))
    # 200x600 → 400x300 的画布：高缩到 300 → 宽 100，居中 x≈150
    check("高瘦参考图缩完还是 400×300", fitted.size == (400, 300), str(fitted.size))
    # 中间那一列应该有黑（方块在参考图顶部，缩完在 y≈10..60），两侧是底色
    mid_x = 200
    has_dark = any(fitted.getpixel((mid_x, y))[0] < 100 for y in range(0, 80))
    check("高瘦参考图的内容落在中间", has_dark)
    check("两侧留白是底色", fitted.getpixel((40, 150))[0] > 240,
          str(fitted.getpixel((40, 150))))

print()
if fails:
    print(f"{len(fails)} 项失败")
    sys.exit(1)
print("全部通过")
