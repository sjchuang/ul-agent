"""基準畫面（760x680）上的固定座標與簡單判斷。座標取自 Steam 版實際截圖（reference/live_frames）。"""
from __future__ import annotations

import numpy as np

# 階段列四格（Draw / Move / 第一攻防 / 第二攻防），y=64..69
PHASE_SEGS = [(150, 245), (270, 375), (400, 500), (525, 620)]
PHASE_Y = (64, 69)
# 亮起時的顏色（BGR）
PHASE_COLORS = {"draw": (223, 223, 223), "move": (219, 53, 178), "defense": (206, 86, 1), "attack": (12, 1, 217)}

# 手牌：左緣 x = 175 + 60*i，寬 54；上色條 y 475..477，下色條 546..548
HAND_X0, HAND_DX, CARD_W = 175, 60, 54
HAND_Y = (469, 554)
STRIPE_TOP, STRIPE_BOT = (475, 478), (546, 549)
HAND_MAX = 10

# 色條顏色 → 卡片種類（engine.card 的常數名稱）
STRIPE_COLORS = {"SWD": (40, 32, 236), "ARW": (40, 200, 40), "DEF": (250, 45, 20),
                 "MOVE": (200, 40, 170), "SPC": (30, 180, 235)}

# 數字區域 (x0, y0, x1, y1)
NUM_REGIONS = {
    "deck": (55, 55, 95, 80),          # 牌庫剩餘張數
    "turn": (680, 52, 720, 82),        # 回合數
    "hp_me": (5, 398, 70, 432),        # 我方目前角色 HP（紅色血花上的 "9/9"）
    "hp_foe": (690, 398, 755, 432),    # 敵方目前角色 HP
    "foe_hp_top": (140, 2, 165, 30),   # 左上敵方角色資訊框的 HP
    "res1_hp": (300, 648, 335, 672),   # 我方後備 1 HP
    "res2_hp": (472, 648, 505, 672),   # 我方後備 2 HP
    "def_total": (195, 235, 245, 285),  # 攻防階段：左邊數字
    "atk_total": (495, 235, 580, 285),  # 攻防階段：右邊數字
    "timer": (360, 318, 400, 332),
}


def mean(im, x0, y0, x1, y1) -> np.ndarray:
    return im[y0:y1, x0:x1].reshape(-1, 3).mean(0)


def nearest(c, table: dict, max_d: float = 90.0):
    best, bd = None, 1e9
    for k, v in table.items():
        d = float(np.linalg.norm(np.asarray(c, float) - np.asarray(v, float)))
        if d < bd:
            best, bd = k, d
    return best if bd <= max_d else None


def phase(im) -> tuple[str | None, int | None]:
    """回傳 (階段, 第幾格)。沒有亮起的格子 → (None, None)。"""
    for i, (x0, x1) in enumerate(PHASE_SEGS):
        c = mean(im, x0, PHASE_Y[0], x1, PHASE_Y[1])
        if c.max() - c.min() > 60 or c.min() > 200:
            p = nearest(c, PHASE_COLORS, 80)
            if p:
                return p, i
    return None, None


def is_battle(im) -> bool:
    """對戰畫面：頂端 Quest 黑條 + 階段列四格皆為灰色或其中一格亮起。"""
    if mean(im, 600, 35, 750, 50).mean() > 35:
        return False
    segs = [mean(im, x0, PHASE_Y[0], x1, PHASE_Y[1]) for x0, x1 in PHASE_SEGS]
    gray = [s for s in segs if s.max() - s.min() < 12 and 85 < s.mean() < 145]
    return len(gray) >= 3


def card_type(im, x: int, stripe) -> str | None:
    row = im[stripe[0]:stripe[1], x + 5:x + CARD_W - 4].reshape(-1, 3).astype(float)
    c = row.mean(0)
    if c.max() < 100:
        return None
    return nearest(c, STRIPE_COLORS, 110)


def card_digit_crops(im) -> list[np.ndarray]:
    """所有手牌的上下數字（下方的數字旋轉 180 度轉正）。"""
    out = []
    for i in range(HAND_MAX):
        x = HAND_X0 + HAND_DX * i
        if x + CARD_W > 760 or card_type(im, x, STRIPE_TOP) is None:
            continue
        out.append(im[479:505, x + 1:x + 20])
        out.append(im[518:544, x + 34:x + 53][::-1, ::-1])
    return out


STRIPE_COLORS["EVT"] = (35, 35, 121)   # 事件卡（灰底、暗紅色條）


def read_hand(im) -> list[dict]:
    """手牌：[{slot, x, up: (type, value), down: (type, value)}]。事件卡 down 為 None。"""
    from . import digits
    out = []
    for i in range(HAND_MAX):
        x = HAND_X0 + HAND_DX * i
        if x + CARD_W > 760:
            break
        t_up = card_type(im, x, STRIPE_TOP)
        if t_up is None:
            continue
        v_up = digits.read(im[479:505, x + 1:x + 20])
        if t_up == "EVT":
            out.append({"slot": i, "x": x, "up": ("EVT", v_up), "down": None})
            continue
        t_dn = card_type(im, x, STRIPE_BOT)
        v_dn = digits.read(np.ascontiguousarray(im[518:544, x + 34:x + 53][::-1, ::-1]))
        out.append({"slot": i, "x": x, "up": (t_up, v_up), "down": (t_dn, v_dn)})
    return out
