"""任務地圖辨識與選路。

地圖是 3 欄的格狀節點（x = 127 / 222 / 318），每往下一列 y + 72（圖示中心 y = 120 + 72*r），
START 在第 -1 列中間。每一步只能走到下一列中「有通道相連」的節點。
- 節點：樣板比對怪物圖示 / 寶箱圖示。走過的節點沒有圖示。
- 通道：固定顏色 BGR(134,149,160)，在兩列之間的帶狀區域做連通搜尋。
- 小人：開始任務時在 START 擷取樣板（隊長造型因牌組而異），之後用樣板找位置。
"""
from __future__ import annotations

from collections import deque
from pathlib import Path

import cv2
import numpy as np

from .perception import TPL_DIR, find_buttons

COLS = [127, 222, 318]
ROW0, DY = 120, 72
MAP = (10, 40, 460, 470)
PATH_BGR = np.array([134, 149, 160])
AVATAR_TPL = TPL_DIR / "map_avatar.png"


def is_quest_map(im) -> bool:
    return bool(find_buttons(im, "map_giveup", (10, 60, 70, 110), thr=0.8))


def _cell(x, y):
    c = int(np.argmin([abs(x - cx) for cx in COLS]))
    return int(round((y - ROW0) / DY)), c


def find_nodes(im) -> dict[tuple[int, int], dict]:
    out = {}
    x0, y0, x1, y1 = MAP
    for kind in ("monster", "chest"):
        for (x, y) in find_buttons(im, f"map_{kind}", MAP, thr=0.8):
            r, c = _cell(x, y)
            if abs(x - COLS[c]) <= 14 and r >= 0:
                out[(r, c)] = {"kind": kind, "x": x, "y": y, "reward": _has_bubble(im, x, y)}
    return out


def _has_bubble(im, x, y) -> bool:
    """節點右上角的白色獎勵對話框。"""
    r = im[max(0, y - 30):y - 6, x + 12:x + 44].astype(int)
    white = (r.min(axis=2) > 235).mean()
    return bool(white > 0.12)


def save_avatar_template(im):
    """小人站在 START 時呼叫。"""
    cv2.imwrite(str(AVATAR_TPL), im[40:64, 213:232])


def find_avatar(im) -> tuple[int, int] | None:
    t = cv2.imread(str(AVATAR_TPL))
    if t is None:
        return None
    x0, y0, x1, y1 = MAP
    best, bv = None, 0.0
    for r in range(-1, 6):
        for c, cx in enumerate(COLS):
            if r == -1 and c != 1:
                continue
            cy = ROW0 + DY * r - (4 if r >= 0 else 68 - DY)      # 小人頭部大約在圖示上方
            ya, yb = max(y0, cy - 40), min(y1, cy + 30)
            xa, xb = cx - 24, cx + 24
            if yb - ya < t.shape[0] or xb - xa < t.shape[1]:
                continue
            v = float(cv2.matchTemplate(im[ya:yb, xa:xb], t, cv2.TM_CCOEFF_NORMED).max())
            if v > bv:
                best, bv = (r, c), v
    return best if bv > 0.7 else None


def _pos(cell, nodes):
    r, c = cell
    if cell in nodes:
        return nodes[cell]["x"], nodes[cell]["y"]
    return COLS[c], ROW0 + DY * r


def connected(im, a, b, nodes) -> bool:
    """a（第 r 列）到 b（第 r+1 列）之間有通道。"""
    ax, ay = _pos(a, nodes)
    bx, by = _pos(b, nodes)
    if a[0] == -1:
        ay = 62
    ya, yb = ay - 4, by + 8
    xa, xb = 95, 352
    sub = im[ya:yb, xa:xb].astype(int)
    mask = (np.abs(sub - PATH_BGR).max(axis=2) <= 14)
    # 起點與終點的地塊視為可通行
    def box(x, y, up, down):
        mask[max(0, y - up - ya):max(0, y + down - ya), max(0, x - 30 - xa):x + 30 - xa] = True
    box(ax, ay, 4, 50)
    box(bx, by, 34, 8)
    # 獎勵對話框會蓋住通道：把這兩列所有節點右上角的對話框位置視為可通行
    for (r, c), n in nodes.items():
        if r in (a[0], b[0]):
            y1b, y2b = max(0, n["y"] - 36 - ya), max(0, n["y"] - 2 - ya)
            mask[y1b:y2b, max(0, n["x"] + 8 - xa):n["x"] + 48 - xa] = True
    h, w = mask.shape
    start = (min(h - 1, ay + 10 - ya), ax - xa)
    goal = (by - ya, bx - xa)
    seen = np.zeros_like(mask)
    q = deque([start])
    seen[start] = True
    while q:
        y, x = q.popleft()
        if abs(y - goal[0]) <= 3 and abs(x - goal[1]) <= 3:
            return True
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    return False


def node_cost(n: dict, prefer_rewards: bool) -> float:
    if n["kind"] == "chest":
        return -0.5
    return 1.0 - (0.6 if (prefer_rewards and n["reward"]) else 0.0)


def plan(im, prefer_rewards: bool = True, avatar=None) -> dict:
    """回傳 {avatar, nodes, edges, path:[cell...], next:(x,y)|None}。"""
    nodes = find_nodes(im)
    av = find_avatar(im)
    rows = sorted({r for r, _ in nodes})
    if any(r == 0 for r, _ in nodes):
        av = (-1, 1)         # 第 0 列還有圖示 → 還沒出發，小人一定在 START
    elif avatar is not None:
        av = avatar          # 呼叫端追蹤的位置（比樣板可靠）
    if av is None:
        return {"avatar": None, "nodes": nodes, "edges": {}, "path": [], "next": None}
    ahead = {k: v for k, v in nodes.items() if k[0] > av[0]}
    edges: dict = {}
    layer = [av]
    seen_cells = {av}
    while layer:
        nxt = []
        for a in layer:
            for b in [k for k in ahead if k[0] == a[0] + 1]:
                if a[0] == -1 or connected(im, a, b, nodes):      # START 一定連到第 0 列的節點
                    edges.setdefault(a, []).append(b)
                    if b not in seen_cells:
                        seen_cells.add(b)
                        nxt.append(b)
        layer = nxt
    # 最深的可達節點視為 GOAL；動態規劃找成本最低的路
    reach = [c for c in seen_cells if c != av]
    if not reach:
        return {"avatar": av, "nodes": nodes, "edges": edges, "path": [], "next": None}
    last = max(r for r, _ in reach)
    best: dict = {}

    def solve(cell):
        if cell in best:
            return best[cell]
        if cell[0] == last:
            best[cell] = (0.0, [cell])
        else:
            opts = [(node_cost(nodes[b], prefer_rewards) + solve(b)[0], [cell] + solve(b)[1])
                    for b in edges.get(cell, []) if solve(b)[0] < 1e8]
            best[cell] = min(opts) if opts else (1e9, [cell])
        return best[cell]

    cost, path = solve(av)
    path = path[1:] if cost < 1e8 else []
    nx = (nodes[path[0]]["x"], nodes[path[0]]["y"] + 4) if path else None
    return {"avatar": av, "nodes": nodes, "edges": edges, "path": path, "next": nx, "cost": cost}
