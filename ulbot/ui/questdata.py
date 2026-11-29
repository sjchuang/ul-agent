"""用遊戲內建的任務資料選路（data/revive/Quests.json、QuestLands.json）。

Quests 的每一筆有 5 列 × 3 欄的格子：quest_land_id_<列>_<欄>（0 = 沒有節點）與 next_<列>_<欄>。
next 是「下一列哪幾欄相連」的位元：4 = 第 0 欄、2 = 第 1 欄、1 = 第 2 欄。
QuestLands：monster_no > 0 = 有怪物；treasure_no > 0 = 有寶箱（只有寶箱沒有怪物的節點不用戰鬥）。
畫面座標：x = 127 / 222 / 318（欄），y = 120 + 72 × 列。
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parents[2] / "data" / "revive"
COLS = [127, 222, 318]
BITS = {0: 4, 1: 2, 2: 1}


@lru_cache(maxsize=1)
def _tables():
    quests = {q["id"]: q for q in json.loads((DIR / "Quests.json").read_text(encoding="utf-8"))}
    lands = {x["id"]: x for x in json.loads((DIR / "QuestLands.json").read_text(encoding="utf-8"))}
    return quests, lands


def graph(quest_id: int):
    """回傳 (nodes, edges)。nodes[(列, 欄)] = {land, monster, treasure}；edges[(列, 欄)] = [下一列的格子...]。"""
    quests, lands = _tables()
    q = quests.get(quest_id)
    if not q:
        return {}, {}
    nodes, edges = {}, {}
    for r in range(5):
        for c in range(3):
            lid = q.get(f"quest_land_id_{r}_{c}") or 0
            if lid:
                land = lands.get(lid, {})
                nodes[(r, c)] = {"land": lid, "monster": bool(land.get("monster_no")), "treasure": bool(land.get("treasure_no")),
                                 "name": land.get("name_tcn")}
    for (r, c) in nodes:
        nx = q.get(f"next_{r}_{c}") or 0
        edges[(r, c)] = [(r + 1, c2) for c2 in range(3) if nx & BITS[c2] and (r + 1, c2) in nodes]
    return nodes, edges


def cost(n: dict, prefer_rewards: bool = True) -> float:
    if not n["monster"]:
        return -0.5                                   # 只有寶箱：白拿
    return 1.0 - (0.6 if (prefer_rewards and n["treasure"]) else 0.0)


def locate(nodes: dict, land, n_cleared: int):
    """目前所在的格子。land = Quest 場景的 current_land_id；None = 還在 START。"""
    if land is None:
        return None
    hits = [k for k, v in nodes.items() if v["land"] == land]
    if not hits and isinstance(land, int) and 0 <= land < 15 and (land // 3, land % 3) in nodes:
        hits = [(land // 3, land % 3)]                # 也可能是格子編號
    if not hits:
        return None
    return min(hits, key=lambda k: abs(k[0] - (n_cleared - 1)))


def plan(quest_id: int, land, cleared=(), prefer_rewards: bool = True) -> dict:
    """回傳 {pos, path:[格子...], next:(x, y)|None, nodes}。path 是成本最低的走法（動態規劃）。

    cleared：Quest 場景的 quest_cleared（[{land_row, land_column}]，走過的格子，最後一個就是目前位置）。
    """
    nodes, edges = graph(quest_id)
    cleared = list(cleared or [])
    if cleared and isinstance(cleared[-1], dict) and "land_row" in cleared[-1]:
        pos = (cleared[-1]["land_row"], cleared[-1]["land_column"])
        land = land if land is not None else nodes.get(pos, {}).get("land", -1)
    else:
        pos = locate(nodes, land, len(cleared))
    best: dict = {}

    def solve(k):
        if k not in best:
            sub = [solve(n) for n in edges.get(k, [])]
            tail = min(sub, key=lambda x: x[0]) if sub else (0.0, [])
            best[k] = (cost(nodes[k], prefer_rewards) + tail[0], [k] + tail[1])
        return best[k]

    starts = [k for k in nodes if k[0] == 0] if pos is None else edges.get(pos, [])
    if land is not None and pos is None:
        starts = []                                   # 位置不明：不亂走
    cands = [solve(k) for k in starts]
    path = min(cands, key=lambda x: x[0])[1] if cands else []
    nxt = (COLS[path[0][1]], 120 + 72 * path[0][0] + 4) if path else None
    return {"pos": pos, "path": path, "next": nxt, "nodes": nodes}
