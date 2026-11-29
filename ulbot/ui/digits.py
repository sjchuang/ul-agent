"""白色數字辨識：二值化 → 連通區塊 → 依外框正規化 → 最近鄰樣板。

樣板存在 ulbot/ui/templates/digits.npz（key = 標籤，如 "3"、"/"、"x"=雜訊），
由 ulbot/ui/label_digits.py 從截圖分群後人工標註產生。
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

TPL = Path(__file__).resolve().parent / "templates" / "digits.npz"
NW, NH = 16, 24
_cache: dict[str, list[np.ndarray]] | None = None


def binarize(crop: np.ndarray, thr: int = 190, max_sat: int = 70, dark: bool = False) -> np.ndarray:
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    if dark:   # 黑字白框（例如非作用方的攻防數字）：取被白框圍住、且本身是黑色的區域
        white = ((hsv[..., 2] >= thr) & (hsv[..., 1] <= max_sat)).astype(np.uint8)
        free = (1 - white).copy()
        h, w = free.shape
        mask = np.zeros((h + 2, w + 2), np.uint8)
        for x in range(w):
            for y in (0, h - 1):
                if free[y, x] == 1:
                    cv2.floodFill(free, mask, (x, y), 2)
        for y in range(h):
            for x in (0, w - 1):
                if free[y, x] == 1:
                    cv2.floodFill(free, mask, (x, y), 2)
        return ((free == 1) & (hsv[..., 2] <= 60)).astype(np.uint8)
    return ((hsv[..., 2] >= thr) & (hsv[..., 1] <= max_sat)).astype(np.uint8)


def components(b: np.ndarray, min_h: int = 6) -> list[tuple[int, int, int, int]]:
    """回傳 (x, y, w, h)，依 x 排序；過小的雜點略過。相鄰重疊的直向片段合併（例如「1」被切斷）。"""
    n, _, stats, _ = cv2.connectedComponentsWithStats(b, connectivity=8)
    boxes = [tuple(int(v) for v in stats[i][:4]) for i in range(1, n) if stats[i][3] >= min_h or stats[i][4] >= 12]
    boxes.sort()
    merged: list[list[int]] = []
    for x, y, w, h in boxes:
        if merged and x < merged[-1][0] + merged[-1][2] - 1 and min(w, merged[-1][2]) > 0:
            mx, my, mw, mh = merged[-1]
            nx, ny = min(mx, x), min(my, y)
            merged[-1] = [nx, ny, max(mx + mw, x + w) - nx, max(my + mh, y + h) - ny]
        else:
            merged.append([x, y, w, h])
    W = b.shape[1]
    # 貼著左右邊緣的細長線條多半是框線
    return [tuple(m) for m in merged if not (m[2] <= 3 and (m[0] == 0 or m[0] + m[2] >= W))]


def normalize(b: np.ndarray, box) -> np.ndarray:
    x, y, w, h = box
    g = b[y:y + h, x:x + w].astype(np.float32)
    # 保留長寬比：放進正方形再縮放（「1」很窄，直接拉伸會跟其他數字混淆）
    s = max(w, h * NW / NH)
    canvas = np.zeros((int(np.ceil(s * NH / NW)), int(np.ceil(s))), np.float32)
    oy, ox = (canvas.shape[0] - h) // 2, (canvas.shape[1] - w) // 2
    canvas[oy:oy + h, ox:ox + w] = g
    return cv2.resize(canvas, (NW, NH), interpolation=cv2.INTER_AREA)


def load() -> dict[str, list[np.ndarray]]:
    global _cache
    if _cache is None:
        _cache = {}
        if TPL.exists():
            z = np.load(TPL)
            for k in z.files:
                lab = k.split("__")[0]
                _cache.setdefault(lab, []).append(z[k])
    return _cache


def classify(v: np.ndarray) -> tuple[str, float]:
    best, bd = "?", 9.0
    for lab, vs in load().items():
        for t in vs:
            d = float(np.abs(t - v).mean())
            if d < bd:
                best, bd = lab, d
    return best, bd


def learn(crop: np.ndarray, text: str, dark: bool = False, thr: int = 190, max_sat: int = 70) -> bool:
    """以已知字串新增樣板（區塊數須等於字數）。寫回 TPL。"""
    global _cache
    b = binarize(crop, thr, max_sat, dark)
    boxes = components(b)
    if len(boxes) != len(text):
        return False
    store = {}
    if TPL.exists():
        z = np.load(TPL)
        store = {k: z[k] for k in z.files}
    for ch, box in zip(text, boxes):
        store[f"{ch}__{len(store)}"] = normalize(b, box)
    np.savez(TPL, **store)
    _cache = None
    return True


def read(crop: np.ndarray, thr: int = 190, max_sat: int = 70, max_dist: float = 0.25, dark: bool | None = False) -> str:
    """讀出區域內的字串（只含已標註的字元；雜訊標籤 'x' 會被略過）。dark=None：白字讀不到時改讀黑字。"""
    if dark is None:
        return read(crop, thr, max_sat, max_dist, False) or read(crop, thr, max_sat, max_dist, True)
    b = binarize(crop, thr, max_sat, dark)
    out = []
    for box in components(b):
        lab, d = classify(normalize(b, box))
        if d <= max_dist and lab != "x":
            out.append((lab, box[3]))
    # 「1」和「/」形狀接近：有多個 '/' 時只保留最矮的那個當斜線，其餘視為 1
    slashes = [i for i, (lab, _) in enumerate(out) if lab == "/"]
    if len(slashes) > 1:
        keep = min(slashes, key=lambda i: out[i][1])
        out = [("1" if (lab == "/" and i != keep) else lab, h) for i, (lab, h) in enumerate(out)]
    return "".join(lab for lab, _ in out)
