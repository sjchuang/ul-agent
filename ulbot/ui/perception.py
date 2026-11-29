"""從 760x680 對戰畫面讀出狀態。

卡片種類以色條「色相」判斷（當前階段不能用的牌會變暗，不能用絕對顏色）。
事件卡 = 下色條為灰色；種類由上色條決定：
  白 → DRAW（抽牌）、紅 → ATK+（中央有紅點準星 = 槍，否則 = 劍）、紫 → MOV+、藍 → DEF+，其餘 → EVT?。
"""
from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from . import digits
from .layout import CARD_W, HAND_DX, HAND_MAX, HAND_X0, NUM_REGIONS, is_battle, phase

TPL_DIR = Path(__file__).resolve().parent / "templates"
DIST_BOX = (295, 178, 465, 198)


def _stripe(im, x0, x1, y0, y1) -> str | None:
    c = im[y0:y1, x0:x1].reshape(-1, 3).astype(np.float32).mean(0)
    px = np.uint8([[c]])
    h, s, v = (int(t) for t in cv2.cvtColor(px, cv2.COLOR_BGR2HSV)[0, 0])
    if s < 60:
        if v >= 170:
            return "WHITE"
        if v >= 75:
            return "GRAY"
        return None
    if v < 60:
        return None
    if h < 10 or h > 168:
        return "SWD"
    if 14 <= h <= 36:
        return "SPC"
    if 42 <= h <= 80:
        return "ARW"
    if 98 <= h <= 128:
        return "DEF"
    if 132 <= h <= 167:
        return "MOVE"
    return None


def _digit(crop) -> int:
    v = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[..., 2]
    thr = max(110, int(v.max() * 0.8))
    s = digits.read(crop, thr=thr, max_sat=90)
    return int(s) if s.isdigit() else 0


def read_card(im, x: int, y: int) -> dict | None:
    """讀一張牌（左上角 x, y；手牌 y=469）。回傳 {up:(type,val), down:(type,val)|None, event:str|None}。"""
    top = _stripe(im, x + 5, x + CARD_W - 4, y + 6, y + 9)
    if top is None or top == "GRAY":
        return None
    bot = _stripe(im, x + 5, x + CARD_W - 4, y + 77, y + 80)
    val = _digit(im[y + 10:y + 36, x + 1:x + 20])
    if bot in (None, "GRAY", "WHITE"):          # 事件卡
        if top == "WHITE":
            return {"up": ("DRAW", val), "down": None, "event": "DRAW"}
        if top in ("SWD", "ARW"):               # 紅 = 劍（交叉雙劍）、綠 = 槍（準星）
            return {"up": (top, val), "down": None, "event": "ATK+"}
        if top == "MOVE":
            return {"up": ("MOVE", val), "down": None, "event": "MOV+"}
        if top == "DEF":
            return {"up": ("DEF", val), "down": None, "event": "DEF+"}
        return {"up": ("EVT", val), "down": None, "event": f"EVT?{top}"}
    if top == "WHITE":
        return None
    val2 = _digit(np.ascontiguousarray(im[y + 49:y + 75, x + 34:x + 53][::-1, ::-1]))
    return {"up": (top, val), "down": (bot, val2), "event": None}


def read_hand(im) -> list[dict]:
    out = []
    for i in range(HAND_MAX):
        x = HAND_X0 + HAND_DX * i
        if x + CARD_W > 760:
            break
        c = read_card(im, x, 469)
        if c:
            c.update(slot=i, x=x)
            out.append(c)
    return out


def read_row(im, y: int, x0: int = 120, x1: int = 640) -> list[dict]:
    """掃描桌上一列牌（敵方出牌 y=88；我方出牌 y=338）。牌的位置不固定，沿上色條找連續有色區段。"""
    row = im[y + 6:y + 9, x0:x1].astype(np.float32).mean(0)
    hsv = cv2.cvtColor(np.uint8([row]), cv2.COLOR_BGR2HSV)[0]
    on = ((hsv[:, 1] > 90) & (hsv[:, 2] > 70)) | ((hsv[:, 1] < 40) & (hsv[:, 2] > 190))
    out, i = [], 0
    while i < len(on):
        if on[i]:
            j = i
            while j < len(on) and on[j]:
                j += 1
            if 38 <= j - i <= 54:
                c = read_card(im, x0 + i - 5, y)
                if c:
                    c["x"] = x0 + i - 5
                    out.append(c)
            i = j
        else:
            i += 1
    return out


def read_distance(im) -> int | None:
    """1 近 / 2 中 / 3 遠。用距離文字的樣板比對（templates/dist_N.png）。"""
    x0, y0, x1, y1 = DIST_BOX
    crop = im[y0:y1, x0:x1]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 1] > 110) & (hsv[..., 2] > 90)).astype(np.float32)
    if mask.mean() < 0.03:
        return None
    best, bs = None, -1.0
    for d in (1, 2, 3):
        p = TPL_DIR / f"dist_{d}.png"
        if not p.exists():
            continue
        t = (cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) > 127).astype(np.float32)
        s = float((t * mask).sum() / max(1.0, np.sqrt((t * t).sum() * (mask * mask).sum())))
        if s > bs:
            best, bs = d, s
    return best if bs > 0.55 else None


def save_distance_template(im, d: int):
    x0, y0, x1, y1 = DIST_BOX
    hsv = cv2.cvtColor(im[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    mask = ((hsv[..., 1] > 110) & (hsv[..., 2] > 90)).astype(np.uint8) * 255
    TPL_DIR.mkdir(exist_ok=True)
    cv2.imwrite(str(TPL_DIR / f"dist_{d}.png"), mask)


def _num(im, key, max_sat: int = 70) -> str:
    x0, y0, x1, y1 = NUM_REGIONS[key]
    return digits.read(im[y0:y1, x0:x1], max_sat=max_sat)


def find_buttons(im, name: str, region=(0, 0, 760, 680), thr: float = 0.8) -> list[tuple[int, int]]:
    """以樣板找按鈕（templates/<name>.png），回傳中心座標（由左到右）。"""
    t = cv2.imread(str(TPL_DIR / f"{name}.png"))
    if t is None:
        return []
    x0, y0, x1, y1 = region
    res = cv2.matchTemplate(im[y0:y1, x0:x1], t, cv2.TM_CCOEFF_NORMED)
    out = []
    while True:
        _, v, _, loc = cv2.minMaxLoc(res)
        if v < thr:
            break
        out.append((x0 + loc[0] + t.shape[1] // 2, y0 + loc[1] + t.shape[0] // 2))
        cv2.rectangle(res, (loc[0] - t.shape[1], loc[1] - t.shape[0]), (loc[0] + t.shape[1], loc[1] + t.shape[0]), -1, -1)
    return sorted(out)


def _hp(s: str) -> tuple[int | None, int | None]:
    if "/" in s:
        a, b = s.split("/", 1)
        return (int(a) if a.isdigit() else None), (int(b) if b.isdigit() else None)
    return None, None


def ok_active(im) -> bool:
    r = cv2.cvtColor(im[605:655, 543:593], cv2.COLOR_BGR2HSV)
    return float((r[..., 2] > 200).mean()) > 0.06


def read_state(im) -> dict | None:
    if not is_battle(im):
        return None
    ph, seg = phase(im)
    turn = _num(im, "turn")
    my_hp, my_max = _hp(_num(im, "hp_me"))
    foe_hp, foe_max = _hp(_num(im, "hp_foe"))
    r1, r2 = _num(im, "res1_hp", 255), _num(im, "res2_hp", 255)   # 受傷時數字是黃色
    return {
        "phase": ph, "seg": seg, "turn": int(turn) if turn.isdigit() else None,
        "dist": read_distance(im), "ok": ok_active(im),
        "my_hp": my_hp, "my_max": my_max, "foe_hp": foe_hp, "foe_max": foe_max,
        "res_hp": [int(r) if r.isdigit() else None for r in (r1, r2)],
        "hand": read_hand(im), "foe_cards": read_row(im, 88), "my_cards": read_row(im, 338),
    }
