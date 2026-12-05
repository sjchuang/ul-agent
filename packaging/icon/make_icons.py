"""從 packaging/icon/logo.png 產生各平台的 app 圖示（產物有放進版本庫，CI 不必重做）。

    .venv/bin/python packaging/icon/make_icons.py

- packaging/icon/ulbot.icns：macOS（依 Apple 的圖示格線：1024 畫布裡 824 的圓角方塊，四周留白）
- packaging/icon/ulbot.ico：Windows exe 與安裝程式（16–256，圓角方塊滿版）
- ulbot/icon.png：視窗自己的圖示（tkinter iconphoto，Windows / Linux）
- ulbot/icon_mac.png：同上，macOS 用（iconphoto 會換掉 Dock 圖示，要和 .icns 一樣四周留白，不然會比別的 app 大）
"""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
SRC = HERE / "logo.png"
BG = (0, 0, 0, 255)


def logo_square(fill: float) -> Image.Image:
    """把 logo 本體（去掉黑底）置中，讓它佔正方形邊長的 fill 比例，回傳黑底正方形。"""
    im = Image.open(SRC).convert("RGB")
    a = np.asarray(im).astype(int).sum(axis=2)
    ys, xs = np.where(a > 60)
    cx, cy = (xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2
    side = max(xs.max() - xs.min(), ys.max() - ys.min()) / fill
    box = (round(cx - side / 2), round(cy - side / 2), round(cx + side / 2), round(cy + side / 2))
    sq = Image.new("RGB", (round(side), round(side)), BG[:3])
    sq.paste(im.crop(box), (0, 0))      # crop 超出原圖的部分 PIL 會補黑
    return sq


def rounded_tile(size: int, tile: int, radius: float, fill: float) -> Image.Image:
    """size 的透明畫布，中間 tile 大小的黑色圓角方塊，裡面放 logo。"""
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    off = (size - tile) // 2
    logo = logo_square(fill).resize((tile, tile), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (tile * 4, tile * 4), 0)          # 放大畫再縮小 = 圓角反鋸齒
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, tile * 4 - 1, tile * 4 - 1), radius=radius * 4, fill=255)
    canvas.paste(logo, (off, off), mask.resize((tile, tile), Image.LANCZOS))
    return canvas


def main() -> int:
    # macOS：1024 畫布、824 圓角方塊（圓角約 185），logo 佔方塊 78%
    mac = rounded_tile(1024, 824, 185, 0.78)
    with tempfile.TemporaryDirectory() as td:
        iconset = Path(td) / "ulbot.iconset"
        iconset.mkdir()
        for pt in (16, 32, 128, 256, 512):
            for scale in (1, 2):
                px = pt * scale
                name = f"icon_{pt}x{pt}{'@2x' if scale == 2 else ''}.png"
                mac.resize((px, px), Image.LANCZOS).save(iconset / name)
        if shutil.which("iconutil"):
            subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(HERE / "ulbot.icns")], check=True)
        else:
            print("沒有 iconutil（不是 macOS）：略過 .icns", file=sys.stderr)

    # Windows：滿版圓角方塊，logo 佔 82%
    win = rounded_tile(256, 256, 40, 0.82)
    win.save(HERE / "ulbot.ico", sizes=[(s, s) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)])

    # 視窗圖示
    win.save(REPO / "ulbot" / "icon.png")
    mac.resize((256, 256), Image.LANCZOS).save(REPO / "ulbot" / "icon_mac.png")
    # 視窗標題列旁的小 logo（tkinter 不會平滑縮圖，所以先縮好）
    rounded_tile(256, 256, 48, 0.86).resize((34, 34), Image.LANCZOS).save(REPO / "ulbot" / "logo_small.png")
    print("ok：ulbot.icns、ulbot.ico、ulbot/icon.png、ulbot/icon_mac.png、ulbot/logo_small.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
