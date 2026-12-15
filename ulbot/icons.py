"""視窗介面的圖示：用幾個基本形狀（24x24 的格子）定義，畫在 Canvas 上。

macOS 直接用 Canvas 的向量圖形畫（有反鋸齒，Retina 螢幕也清楚）。
Windows / Linux 的 Canvas 沒有反鋸齒，改用 Pillow 放大畫好再縮小成圖片貼上去（沒有 Pillow 就退回向量）。
環境變數 ULBOT_ICON_RENDER=canvas|pil 可以強制指定（測試用）。
"""
from __future__ import annotations

import base64
import io
import os
import sys
import tkinter as tk

GRID = 24
SS = 4                 # Pillow 版先放大幾倍再縮小


# 形狀：
#   ("poly", 點, 圓角線寬)        實心多邊形（外加一圈同色的線讓角變圓）
#   ("outline", 點, 線寬)         封閉的外框
#   ("line", 點, 線寬)            折線（圓頭）
#   ("arc", cx, cy, r, a1, a2, 線寬)   弧線，從 a1 順時針到 a2（度）
#   ("ring", cx, cy, r, 線寬)     圓框
#   ("dot", cx, cy, r)            實心圓
def _gear(teeth: int = 8, r_out: float = 9.6, r_in: float = 7.0, cx: float = 12, cy: float = 12) -> list[tuple]:
    """齒輪的外框：每一齒在外圈佔 0.36 個齒距、在內圈佔 0.56 個（齒的兩側是斜的）。"""
    import math
    step = 2 * math.pi / teeth
    pts = []
    for i in range(teeth):
        a = i * step - math.pi / 2
        for r, off in ((r_in, -0.28), (r_out, -0.18), (r_out, 0.18), (r_in, 0.28)):
            pts.append((round(cx + r * math.cos(a + off * step), 2), round(cy + r * math.sin(a + off * step), 2)))
    return pts


ICONS: dict[str, list[tuple]] = {
    "play": [("poly", [(8.5, 5.5), (18.5, 12), (8.5, 18.5)], 2.0)],
    "stop": [("poly", [(7.5, 7.5), (16.5, 7.5), (16.5, 16.5), (7.5, 16.5)], 2.5)],
    "record": [("ring", 12, 12, 8, 2.0), ("dot", 12, 12, 3.6)],
    "folder": [("outline", [(3.5, 5.5), (9, 5.5), (11, 8.5), (20.5, 8.5), (20.5, 18.5), (3.5, 18.5)], 2.0)],
    "update": [("ring", 12, 12, 8.5, 2.0), ("line", [(12, 16.5), (12, 8)], 2.0),
               ("line", [(8.8, 11.2), (12, 8), (15.2, 11.2)], 2.0)],
    "upgrade": [("line", [(12, 19), (12, 6)], 2.2), ("line", [(6.5, 11.5), (12, 6), (17.5, 11.5)], 2.2)],
    "copy": [("outline", [(9, 9), (19.5, 9), (19.5, 19.5), (9, 19.5)], 2.0),
             ("line", [(5.5, 15), (4.5, 15), (4.5, 4.5), (15, 4.5), (15, 5.5)], 2.0)],
    "check": [("line", [(5, 12.5), (10, 17.5), (19, 7)], 2.4)],
    "clock": [("ring", 12, 12, 8.5, 2.0), ("line", [(12, 7.5), (12, 12), (15.5, 14)], 2.0)],
    "settings": [("outline", _gear(), 1.8), ("ring", 12, 12, 3.0, 1.8)],
    "left": [("line", [(14.5, 6), (8.5, 12), (14.5, 18)], 2.4)],
    "right": [("line", [(9.5, 6), (15.5, 12), (9.5, 18)], 2.4)],
    "close": [("line", [(7, 7), (17, 17)], 2.2), ("line", [(17, 7), (7, 17)], 2.2)],
}


def _mode() -> str:
    forced = os.environ.get("ULBOT_ICON_RENDER")
    if forced in ("canvas", "pil"):
        return forced
    return "canvas" if sys.platform == "darwin" else "pil"


def draw(canvas: tk.Canvas, name: str, cx: float, cy: float, size: int, color: str):
    """把圖示畫在 canvas 上，中心在 (cx, cy)，邊長 size。"""
    if _mode() == "pil":
        try:
            canvas.create_image(cx, cy, image=_image(canvas, name, size, color))
            return
        except Exception:  # noqa: BLE001  沒有 Pillow 或 Tk 讀不了 PNG：退回向量
            pass
    _draw_canvas(canvas, name, cx, cy, size, color)


def _draw_canvas(c: tk.Canvas, name: str, cx: float, cy: float, size: int, color: str):
    s = size / GRID
    ox, oy = cx - size / 2, cy - size / 2
    P = lambda pts: [v for x, y in pts for v in (ox + x * s, oy + y * s)]
    for shape in ICONS[name]:
        kind = shape[0]
        if kind == "poly":
            c.create_polygon(P(shape[1]), fill=color, outline=color, width=shape[2] * s, joinstyle="round")
        elif kind == "outline":
            c.create_polygon(P(shape[1]), fill="", outline=color, width=shape[2] * s, joinstyle="round")
        elif kind == "line":
            c.create_line(P(shape[1]), fill=color, width=shape[2] * s, capstyle="round", joinstyle="round")
        elif kind == "arc":
            _, x, y, r, a1, a2, w = shape
            box = (ox + (x - r) * s, oy + (y - r) * s, ox + (x + r) * s, oy + (y + r) * s)
            c.create_arc(box, start=-a2, extent=a2 - a1, style="arc", outline=color, width=w * s)   # Tk 的角度是逆時針
        elif kind == "ring":
            _, x, y, r, w = shape
            c.create_oval(ox + (x - r) * s, oy + (y - r) * s, ox + (x + r) * s, oy + (y + r) * s, outline=color, width=w * s)
        elif kind == "dot":
            _, x, y, r = shape
            c.create_oval(ox + (x - r) * s, oy + (y - r) * s, ox + (x + r) * s, oy + (y + r) * s, fill=color, outline=color)


_cache: dict[tuple, tk.PhotoImage] = {}


def render(name: str, size: int, color: str, scale: int = SS):
    """用 Pillow 畫出 size x size 的 RGBA 圖（放大 scale 倍畫，再縮小，邊緣才平滑）。"""
    from PIL import Image, ImageDraw
    n = size * scale
    s = n / GRID
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    P = lambda pts: [(x * s, y * s) for x, y in pts]

    def stroke(pts, w, closed=False):
        w = max(1, round(w * s))
        q = P(pts)
        d.line(q + q[:2] if closed else q, fill=color, width=w, joint="curve")
        if not closed:                                   # 圓頭
            for x, y in (q[0], q[-1]):
                d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=color)

    for shape in ICONS[name]:
        kind = shape[0]
        if kind == "poly":
            d.polygon(P(shape[1]), fill=color)
            stroke(shape[1], shape[2], closed=True)
        elif kind == "outline":
            stroke(shape[1], shape[2], closed=True)
        elif kind == "line":
            stroke(shape[1], shape[2])
        elif kind in ("arc", "ring"):
            x, y, r, w = shape[1], shape[2], shape[3], shape[-1]
            a1, a2 = (shape[4], shape[5]) if kind == "arc" else (0, 360)
            o = r + w / 2                                # Pillow 的線寬往框內長：框要往外擴半個線寬
            d.arc(((x - o) * s, (y - o) * s, (x + o) * s, (y + o) * s), a1, a2, fill=color, width=max(1, round(w * s)))
        elif kind == "dot":
            _, x, y, r = shape
            d.ellipse(((x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s), fill=color)
    return img.resize((size, size), Image.LANCZOS)


def _image(master: tk.Misc, name: str, size: int, color: str) -> tk.PhotoImage:
    key = (name, size, color)
    if key not in _cache:
        buf = io.BytesIO()
        render(name, size, color).save(buf, "PNG")
        _cache[key] = tk.PhotoImage(master=master, data=base64.b64encode(buf.getvalue()))
    return _cache[key]
