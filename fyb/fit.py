"""构图排版：量出画面里"墨"的包围盒，解出该放大多少、该往哪挪。

`fyb balance` 只报"哪几格空"；这条命令给出**具体数字**：
当前墨迹占画布多少、四边留白多少、要填满的话该用多少 scale 和 at。

能直接写回文件的情况：场景里有**恰好一个** `use … at=[…] scale=…`
（模板复用那种，比如把整株植物 `use 株 at=… scale=…` 摆上去）。
改写公式（`use` 的变换是 p' = p*s + at）：
    new_scale = s * k
    new_at    = at * k + D
其中 k 是把包围盒放进画布所需的比例，D 是居中所需的平移。
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np

from .balance import image_to_array


def measure(cv_img, bg=(255, 255, 255), tol: int = 10):
    """返回墨迹包围盒 (x0, y0, x1, y1)（含端点像素）；没有墨返回 None。"""
    a = image_to_array(cv_img).astype(np.int16)
    diff = np.abs(a - np.array(bg)).max(axis=2)
    ys, xs = np.nonzero(diff > tol)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())


def plan(w: int, h: int, bbox, margin: float = 0.06):
    """算出建议：k（缩放）、D（位移）、以及当前占比。

    margin 是**每边**留白占画布的比例（0.06 = 四周各留 6%）。
    """
    x0, y0, x1, y1 = bbox
    bw = max(1, x1 - x0 + 1)
    bh = max(1, y1 - y0 + 1)
    k = min(w * (1 - 2 * margin) / bw, h * (1 - 2 * margin) / bh)
    dx = w * margin - k * x0
    dy = h * margin - k * y0
    return {
        "bbox": (x0, y0, x1, y1),
        "width": bw,
        "height": bh,
        "k": k,
        "dx": dx,
        "dy": dy,
        "fill_w": bw / w,
        "fill_h": bh / h,
    }


USE_RE = re.compile(r"^(\s*)use\s+(\S+)(.*)$")
AT_RE = re.compile(r"\bat=\[\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\]")
SCALE_RE = re.compile(r"\bscale=([-\d.]+)")


def find_uses(text: str) -> list[dict]:
    """找出场景里所有的 use 语句，带上 at / scale。"""
    out = []
    for i, line in enumerate(text.splitlines(), 1):
        m = USE_RE.match(line)
        if not m:
            continue
        at = AT_RE.search(line)
        sc = SCALE_RE.search(line)
        out.append({
            "line": i,
            "name": m.group(2),
            "at": (float(at.group(1)), float(at.group(2))) if at else (0.0, 0.0),
            "scale": float(sc.group(1)) if sc else 1.0,
            "text": line,
        })
    return out


def rewrite_use(line: str, new_at: tuple[float, float], new_scale: float) -> str:
    """把一行 use 的 at 和 scale 换掉（没有就补上）。"""
    at_txt = "at=[%g,%g]" % (round(new_at[0], 1), round(new_at[1], 1))
    sc_txt = "scale=%g" % (round(new_scale, 3))
    if AT_RE.search(line):
        line = AT_RE.sub(at_txt, line, count=1)
    else:
        line = line + " " + at_txt
    if SCALE_RE.search(line):
        line = SCALE_RE.sub(sc_txt, line, count=1)
    else:
        line = line + " " + sc_txt
    return line
