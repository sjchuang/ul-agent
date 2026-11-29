"""遊戲視窗擷取與點擊（macOS，Quartz）。

所有辨識都在「基準座標」上進行：把遊戲畫面縮放成 REF_W x REF_H（原版 Flash 客戶端 760x680），
點擊時再換算回螢幕座標，所以實際視窗大小不重要，只要長寬比相同。

需要：系統設定 → 隱私權與安全性 → 「螢幕錄製」和「輔助使用」允許執行 bot 的終端機。
執行：.venv/bin/python -m ulbot.ui.capture   （找視窗並存一張截圖到 scratch）
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

REF_W, REF_H = 760, 680
OWNER_HINTS = ("unlight revive", "unlight", "アンライト")


@dataclass
class GameWindow:
    wid: int
    owner: str
    x: float          # 遊戲畫面（不含標題列）在螢幕上的位置，單位為 point
    y: float
    w: float
    h: float

    def to_screen(self, rx: float, ry: float) -> tuple[float, float]:
        return self.x + rx * self.w / REF_W, self.y + ry * self.h / REF_H


def find_window() -> GameWindow | None:
    import Quartz
    ws = Quartz.CGWindowListCopyWindowInfo(
        Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements, Quartz.kCGNullWindowID)
    best = None
    for w in ws:
        owner = str(w.get("kCGWindowOwnerName", ""))
        # 只比對擁有者（App）名稱；視窗標題可能含專案路徑（例如 IDE 開著 unlight 資料夾）
        if not any(h in owner.lower() for h in OWNER_HINTS) or "ide" in owner.lower():
            continue
        b = w["kCGWindowBounds"]
        if b["Width"] < 300 or w.get("kCGWindowLayer", 0) != 0:
            continue
        if best is None or b["Width"] * b["Height"] > best[1]["Width"] * best[1]["Height"]:
            best = (w, b, owner)
    if not best:
        return None
    w, b, owner = best
    x, y, ww, hh = b["X"], b["Y"], b["Width"], b["Height"]
    # 視窗含標題列：依長寬比把多出來的高度視為標題列
    title = max(0.0, hh - ww * REF_H / REF_W)
    return GameWindow(int(w["kCGWindowNumber"]), owner, x, y + title, ww, hh - title)


def grab_raw(win: GameWindow) -> np.ndarray:
    """回傳整個視窗的 BGR 影像（Retina 下為實際像素）。"""
    import Quartz
    img = Quartz.CGWindowListCreateImage(Quartz.CGRectNull, Quartz.kCGWindowListOptionIncludingWindow,
                                         win.wid, Quartz.kCGWindowImageBoundsIgnoreFraming)
    if img is None:
        raise RuntimeError("擷取失敗：請確認已允許「螢幕錄製」權限")
    wpx, hpx = Quartz.CGImageGetWidth(img), Quartz.CGImageGetHeight(img)
    bpr = Quartz.CGImageGetBytesPerRow(img)
    data = Quartz.CGDataProviderCopyData(Quartz.CGImageGetDataProvider(img))
    arr = np.frombuffer(data, dtype=np.uint8).reshape(hpx, bpr // 4, 4)[:, :wpx, :3]
    return arr.copy()


def normalize(raw: np.ndarray) -> np.ndarray:
    """裁掉頂端標題列（依長寬比），縮放到基準尺寸。"""
    import cv2
    h, w = raw.shape[:2]
    title = max(0, int(round(h - w * REF_H / REF_W)))
    body = raw[title:]
    return cv2.resize(body, (REF_W, REF_H), interpolation=cv2.INTER_AREA)


def grab(win: GameWindow | None = None) -> tuple[np.ndarray, GameWindow]:
    win = win or find_window()
    if win is None:
        raise RuntimeError("找不到遊戲視窗")
    return normalize(grab_raw(win)), win


def activate():
    """把遊戲切到前景（不在前景時，第一下點擊只會拿來切換焦點）。"""
    import subprocess
    subprocess.run(["osascript", "-e", 'tell application "System Events" to set frontmost of '
                    '(first process whose name contains "UNLIGHT") to true'], capture_output=True)


def is_front() -> bool:
    from AppKit import NSWorkspace
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return "unlight" in str(app.localizedName()).lower()


def click(win: GameWindow, rx: float, ry: float, hover: float = 0.2):
    """在基準座標 (rx, ry) 點一下左鍵（必要時先切到前景）。"""
    import time

    import Quartz
    if not is_front():
        activate()
        time.sleep(0.6)
    sx, sy = win.to_screen(rx, ry)
    pt = Quartz.CGPointMake(sx, sy)
    for t, d in ((Quartz.kCGEventMouseMoved, hover), (Quartz.kCGEventLeftMouseDown, 0.12),
                 (Quartz.kCGEventLeftMouseUp, 0.1)):
        Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateMouseEvent(None, t, pt, Quartz.kCGMouseButtonLeft))
        time.sleep(d)


def hover(win: GameWindow, rx: float, ry: float, wait: float = 0.3):
    """滑鼠移到 (rx, ry)（例如讓卡片中間的旋轉鈕出現）。"""
    import time

    import Quartz
    sx, sy = win.to_screen(rx, ry)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, Quartz.CGEventCreateMouseEvent(
        None, Quartz.kCGEventMouseMoved, Quartz.CGPointMake(sx, sy), Quartz.kCGMouseButtonLeft))
    time.sleep(wait)


if __name__ == "__main__":
    import sys

    import cv2
    win = find_window()
    if not win:
        print("找不到遊戲視窗（視窗名稱需含 Unlight；若名稱皆為空，代表終端機沒有螢幕錄製權限）")
        sys.exit(1)
    print(win)
    raw = grab_raw(win)
    out = sys.argv[1] if len(sys.argv) > 1 else "game_capture.png"
    cv2.imwrite(out, raw)
    cv2.imwrite(out.replace(".png", "_ref.png"), normalize(raw))
    print("raw", raw.shape, "→", out)
