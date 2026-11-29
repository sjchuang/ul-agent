"""邊玩邊收集畫面：每隔 interval 秒擷取遊戲畫面（基準尺寸），畫面有明顯變化才存檔。

.venv/bin/python -m ulbot.ui.record [輸出資料夾] [秒數上限]
預設存到 reference/live_frames/，按 Ctrl+C 結束。
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np

from .capture import find_window, grab


def main():
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "reference/live_frames")
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 3600
    out.mkdir(parents=True, exist_ok=True)
    win = find_window()
    if not win:
        sys.exit("找不到遊戲視窗")
    prev = None
    n = 0
    t0 = time.time()
    while time.time() - t0 < limit:
        try:
            img, win = grab(win)
        except RuntimeError:
            time.sleep(1)
            win = find_window() or win
            continue
        small = cv2.resize(img, (190, 170)).astype(np.int16)
        if prev is None or np.abs(small - prev).mean() > 2.0:
            n += 1
            cv2.imwrite(str(out / f"{time.strftime('%H%M%S')}_{n:04d}.png"), img)
            prev = small
        time.sleep(0.7)
    print(n, "frames")


if __name__ == "__main__":
    main()
