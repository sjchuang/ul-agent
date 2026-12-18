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


# 選路方式（設定 route，使用者在設定視窗選）：
#   resources 最多資源：拿到最多獎勵格（寶箱、寶石、EXP 各算一個）。一樣多時依 EXP > 藍 > 紅 > 綠 > 寶石，再一樣就少打一場。
#   fewest    最少打鬥：戰鬥越少越好（一場的成本比 5 格獎勵還高）。一樣少時拿最多獎勵。
# 寶箱內容（treasure_no 萬位 = 遊戲的 ItemType，2026-12-18 對照用戶端）：紅 = 角色卡（少數是頭像配件）、綠 = 武器 / 事件卡、
# 藍 = 頭像道具；寶石袋 = 寶石；EXP = 經驗值。
ROUTE_MODES = {"resources": "最多資源", "fewest": "最少打鬥"}
REWARD_PRIORITY = ["exp", "blue", "red", "green", "gem"]
KIND_BONUS = {"exp": 0.04, "blue": 0.03, "red": 0.02, "green": 0.01, "gem": 0.0}   # 一條路最多 5 格：加起來 < 1，只在數量相同時比較
REWARD_NAME = {"exp": "EXP", "blue": "藍寶箱", "red": "紅寶箱", "green": "綠寶箱", "gem": "寶石",
               "highlow": "High&Low", "unknown": "不明"}
MONSTER_COST = 0.001         # 最多資源：獎勵完全相同時，少打一場比較好（5 場合計 0.005，小於種類差距 0.01）
FIGHT_COST = 10.0            # 最少打鬥：一場戰鬥 > 5 格獎勵
HIGHLOW_COST = 0.5           # High & Low 小遊戲：機器人不會玩，同等條件下避開


def reward_kind(treasure_no: int) -> str | None:
    if not treasure_no:
        return None
    return {1: "red", 2: "green", 3: "blue", 4: "red", 5: "gem", 6: "exp", 7: "highlow"}.get(treasure_no // 10000, "unknown")


def reward_value(kind: str | None) -> float:
    """獎勵格的價值：每一格約 1（寶箱、寶石、EXP 一樣），加上一點點種類偏好；High & Low、不明不算。"""
    return 1.0 + KIND_BONUS[kind] if kind in KIND_BONUS else 0.0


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


def route_mode(mode) -> str:
    return mode if mode in ROUTE_MODES else "resources"


def monster_cost(hp_ratio: float | None, mode: str = "resources") -> float:
    """「打一場」的成本。最少打鬥：固定 FIGHT_COST。
    最多資源依隊伍剩餘 HP（HP 在任務中延續）：50% 以上 → 只在獎勵相同時比較；
    30～50% → 0.5（有獎勵的戰鬥照打，沒獎勵的能避就避）；30% 以下 → 1.5（寧可少拿一格也不打）。"""
    if route_mode(mode) == "fewest":
        return FIGHT_COST
    if hp_ratio is None or hp_ratio >= 0.5:
        return MONSTER_COST
    return 0.5 if hp_ratio >= 0.3 else 1.5


def cost(n: dict, mcost: float = MONSTER_COST) -> float:
    """格子的成本（越低越好）：獎勵減分；有怪物 +mcost；High & Low +0.5。"""
    c = -reward_value(n.get("reward")) + (mcost if n["monster"] else 0.0)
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


def plan(quest_id: int, land, cleared=(), mode: str = "resources", hp_ratio: float | None = None) -> dict:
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
    mc = monster_cost(hp_ratio, mode)

    def solve(k):
        if k not in best:
            sub = [solve(n) for n in edges.get(k, [])]
            tail = min(sub, key=lambda x: x[0]) if sub else (0.0, [])
            best[k] = (cost(nodes[k], mc) + tail[0], [k] + tail[1])
        return best[k]

    starts = [k for k in nodes if k[0] == 0] if pos is None else edges.get(pos, [])
    if land is not None and pos is None:
        starts = []                                   # 位置不明：不亂走
    cands = [solve(k) for k in starts]
    path = min(cands, key=lambda x: x[0])[1] if cands else []
    nxt = (COLS[path[0][1]], 120 + 72 * path[0][0] + 4) if path else None
    return {"pos": pos, "path": path, "next": nxt, "nodes": nodes, "monster_cost": mc}
