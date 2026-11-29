"""用遊戲內建的任務資料選路（data/revive/Quests.json、QuestLands.json）。

Quests 的每一筆有 5 列 × 3 欄的格子：quest_land_id_<列>_<欄>（0 = 沒有節點）與 next_<列>_<欄>。
next 是「下一列哪幾欄相連」的位元：4 = 第 0 欄、2 = 第 1 欄、1 = 第 2 欄。
QuestLands：monster_no > 0 = 有怪物；treasure_no > 0 = 有獎勵（只有獎勵沒有怪物的節點不用戰鬥）。
獎勵種類依 treasure_no 的萬位（照遊戲用戶端畫地圖圖示的判斷）：
  1、4 = 紅寶箱，2 = 綠寶箱，3 = 藍寶箱，5 = 寶石（袋子），6 = EXP，7 = High & Low 小遊戲（怪物變成頭目圖示），
  8、9 = 用戶端沒有畫圖示（不明）。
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


# 路線偏好：EXP > 藍寶箱 > 紅寶箱 > 綠寶箱 > 寶石（使用者指定）。權重以 10 倍遞增 → 依序比較（字典序），
# 一條路線上最多 5 格，所以低一級的獎勵再多也贏不過高一級的一個。
REWARD_PRIORITY = ["exp", "blue", "red", "green", "gem"]
REWARD_NAME = {"exp": "EXP", "blue": "藍寶箱", "red": "紅寶箱", "green": "綠寶箱", "gem": "寶石",
               "highlow": "High&Low", "unknown": "不明"}
MONSTER_COST = 0.1           # 獎勵相同時，少打一場比較好（5 場合計 0.5，小於最低獎勵的 1）
HIGHLOW_COST = 0.5           # High & Low 小遊戲：機器人不會玩，同等條件下避開


def reward_kind(treasure_no: int) -> str | None:
    if not treasure_no:
        return None
    return {1: "red", 2: "green", 3: "blue", 4: "red", 5: "gem", 6: "exp", 7: "highlow"}.get(treasure_no // 10000, "unknown")


def reward_weight(kind: str | None) -> float:
    if kind in REWARD_PRIORITY:
        return 10.0 ** (len(REWARD_PRIORITY) - 1 - REWARD_PRIORITY.index(kind))
    return 0.0


def graph(quest_id: int):
    """回傳 (nodes, edges)。nodes[(列, 欄)] = {land, monster, treasure, reward}；edges[(列, 欄)] = [下一列的格子...]。"""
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
                                 "reward": reward_kind(land.get("treasure_no") or 0), "name": land.get("name_tcn")}
    for (r, c) in nodes:
        nx = q.get(f"next_{r}_{c}") or 0
        edges[(r, c)] = [(r + 1, c2) for c2 in range(3) if nx & BITS[c2] and (r + 1, c2) in nodes]
    return nodes, edges


def monster_cost(hp_ratio: float | None) -> float:
    """依隊伍剩餘 HP 決定「打一場」的成本（HP 在任務中延續）：
    50% 以上 → 0.1（只在獎勵相同時比較）；30～50% → 5（寧可少拿寶石也少打一場）；
    30% 以下 → 50（寧可少拿綠寶箱、寶石也少打一場，但藍、紅寶箱與 EXP 仍值得）。"""
    if hp_ratio is None or hp_ratio >= 0.5:
        return MONSTER_COST
    return 5.0 if hp_ratio >= 0.3 else 50.0


def cost(n: dict, prefer_rewards: bool = True, mcost: float = MONSTER_COST) -> float:
    """格子的成本（越低越好）：獎勵依偏好順序減分；有怪物 +mcost；High & Low +0.5。
    prefer_rewards=False：只求少打架（每場 1.0，獎勵不計）。"""
    if not prefer_rewards:
        return 1.0 if n["monster"] else 0.0
    c = -reward_weight(n.get("reward")) + (mcost if n["monster"] else 0.0)
    if n.get("reward") == "highlow":
        c += HIGHLOW_COST
    return c


def describe(n: dict) -> str:
    return ("怪" if n["monster"] else "") + (REWARD_NAME.get(n.get("reward"), "") if n.get("reward") else "")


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


def plan(quest_id: int, land, cleared=(), prefer_rewards: bool = True, hp_ratio: float | None = None) -> dict:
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
    mc = monster_cost(hp_ratio)

    def solve(k):
        if k not in best:
            sub = [solve(n) for n in edges.get(k, [])]
            tail = min(sub, key=lambda x: x[0]) if sub else (0.0, [])
            best[k] = (cost(nodes[k], prefer_rewards, mc) + tail[0], [k] + tail[1])
        return best[k]

    starts = [k for k in nodes if k[0] == 0] if pos is None else edges.get(pos, [])
    if land is not None and pos is None:
        starts = []                                   # 位置不明：不亂走
    cands = [solve(k) for k in starts]
    path = min(cands, key=lambda x: x[0])[1] if cands else []
    nxt = (COLS[path[0][1]], 120 + 72 * path[0][0] + 4) if path else None
    return {"pos": pos, "path": path, "next": nxt, "nodes": nodes, "monster_cost": mc}
