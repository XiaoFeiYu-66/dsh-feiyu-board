"""渲染 ↔ 参考图对照。

`--under` 只能把参考图垫在底下看；这里要回答的是**差在哪**：

  1. 并排：左边是渲染，右边是参考图（等比缩到画布高、水平居中，和 `--under` 一致）
  2. 叠加：两张各一半透明度叠在一起 —— 位置对不上一眼能看出来
  3. 数字：墨迹包围盒（渲染）vs 前景包围盒（参考图）的交并比、
     中心偏移、宽高比

参考图的"前景"按它的左上角颜色当底色来判（和场景 bg 同理，
拿白当基准会把米色底整张算成前景）。
"""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw

from .balance import _font, image_to_array


def fit_to_canvas(ref: Image.Image, w: int, h: int, bg=(255, 255, 255)) -> Image.Image:
    """把参考图等比缩到画布高、水平居中，铺进一张 w×h 的图（与 --under 一致）。"""
    rw, rh = ref.size
    nw = max(1, int(round(rw * h / rh)))
    scaled = ref.convert("RGB").resize((nw, h), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), bg)
    canvas.paste(scaled, ((w - nw) // 2, 0))
    return canvas


def _bbox(arr: np.ndarray, bg, tol: int = 12):
    """(h,w,3) → 和 bg 差得够多的像素的包围盒 (x0,y0,x1,y1)；没有返回 None。"""
    diff = np.abs(arr.astype(np.int16) - np.array(bg, dtype=np.int16)).max(axis=2)
    ys, xs = np.nonzero(diff > tol)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def _hx(color: str):
    c = (color or "#ffffff").lstrip("#")
    if len(c) == 8:
        c = c[:6]
    if len(c) != 6:
        return (255, 255, 255)
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16))


def _iou(a, b):
    if a is None or b is None:
        return 0.0
    ix0, iy0 = max(a[0], b[0]), max(a[1], b[1])
    ix1, iy1 = min(a[2], b[2]), min(a[3], b[3])
    iw, ih = max(0, ix1 - ix0 + 1), max(0, iy1 - iy0 + 1)
    inter = iw * ih
    ua = (a[2] - a[0] + 1) * (a[3] - a[1] + 1)
    ub = (b[2] - b[0] + 1) * (b[3] - b[1] + 1)
    return inter / max(1, ua + ub - inter)


def compare(render_img, ref_path, scene_bg="#ffffff", alpha: float = 0.5,
            grid: str = "thirds"):
    """返回 (指标 dict, 对照图 PIL)。render_img 是 QImage。"""
    w, h = render_img.width(), render_img.height()
    ren = Image.fromarray(image_to_array(render_img))

    ref = Image.open(str(ref_path)).convert("RGB")
    ref_fit = fit_to_canvas(ref, w, h, bg=_hx(scene_bg))

    # 参考图的前景基准：左上角那个像素（通常是纸/底）
    ref_bg = ref_fit.getpixel((0, 0))
    ren_arr = np.asarray(ren)
    ref_arr = np.asarray(ref_fit)

    rb = _bbox(ren_arr, _hx(scene_bg))
    fb = _bbox(ref_arr, ref_bg)

    def box_size(b):
        return (b[2] - b[0] + 1, b[3] - b[1] + 1) if b else (0, 0)

    rw, rh = box_size(rb)
    fw, fh = box_size(fb)
    iou = _iou(rb, fb)

    def center(b):
        return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if b else None

    rc, fc = center(rb), center(fb)
    metrics = {
        "canvas": (w, h),
        "render_bbox": rb,
        "ref_bbox": fb,
        "iou": iou,
        "render_center": rc,
        "ref_center": fc,
        "center_offset": (rc[0] - fc[0], rc[1] - fc[1]) if rc and fc else None,
        "size_ratio": (rw / fw if fw else 0.0, rh / fh if fh else 0.0),
    }

    # 叠加：各一半
    overlay = Image.blend(ren, ref_fit, alpha)
    # 差异图：绝对差，压暗一点免得刺眼
    diff_arr = np.abs(ren_arr.astype(np.int16) - ref_arr.astype(np.int16)).astype(np.uint8)
    diff_img = Image.fromarray(diff_arr)

    # 拼图：上排两张并排，下排叠加 + 差异
    gap, bar = 12, 30
    pw = w
    canvas = Image.new("RGB", (pw * 2 + gap, (h + bar) * 2 + gap), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    font = _font(18) or None
    labels = [("渲染", 0, 0), ("参考图", pw + gap, 0),
              ("叠加（各一半）", 0, h + bar + gap),
              ("差异（|渲染-参考|）", pw + gap, h + bar + gap)]
    for text, x, y in labels:
        if font:
            draw.text((x + 6, y + 6), text, fill=(40, 40, 40), font=font)
    canvas.paste(ren, (0, bar))
    canvas.paste(ref_fit, (pw + gap, bar))
    canvas.paste(overlay, (0, h + bar + gap + bar))
    canvas.paste(diff_img, (pw + gap, h + bar + gap + bar))

    # 叠加图上可选构图线
    if grid and grid != "none":
        ox, oy = 0, h + bar + gap + bar
        d2 = ImageDraw.Draw(canvas)
        if grid == "thirds":
            xs = [w / 3, w * 2 / 3]
            ys = [h / 3, h * 2 / 3]
        elif grid == "golden":
            g = 0.381966
            xs = [w * g, w * (1 - g)]
            ys = [h * g, h * (1 - g)]
        else:
            xs, ys = [], []
        for x in xs:
            d2.line([(ox + x, oy), (ox + x, oy + h)], fill=(255, 90, 60), width=1)
        for y in ys:
            d2.line([(ox, oy + y), (ox + w, oy + y)], fill=(255, 90, 60), width=1)
    return metrics, canvas
