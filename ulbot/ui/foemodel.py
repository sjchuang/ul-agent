"""任務怪（原版 CPU AI）的手牌模型：從共用牌庫抽樣對手的手牌，套 CPU 規則推出它會出的牌。

對局的行動牌是雙方共用的同一副牌庫。Revive 版的牌庫和原版的 STAGE_DECK 都對不上，
所以牌的分布用實戰紀錄裡我方「新抽到的牌」統計（deck_cards.json，由 `python -m ulbot.ui.foemodel` 產生）。

CPU 的出牌規則（ai.rb，見 ulbot/cpu.py）：
- 攻擊：距離 1 把所有有劍面的牌丟出去，其他距離把所有有槍面的牌丟出去。
- 防禦：把所有有盾面的牌丟出去。
- 移動：有移動牌就全部出；手上劍的點數比槍多就前進，否則後退（平手後退）。
"""
from __future__ import annotations

import collections
import json
import random
import sys
from functools import lru_cache
from pathlib import Path

DECK_FILE = Path(__file__).resolve().parent / "deck_cards.json"
HAND = 6                     # 移動階段對手手上 7 張（gs.foe_hand_n）：6 張行動牌 + 1 張事件牌，和我方一樣


def _key(c: dict) -> tuple:
    faces = sorted([tuple(c["up"]), tuple(c["down"] or c["up"])])
    return faces[0][0], faces[0][1], faces[1][0], faces[1][1]


def build(runs: list[Path]) -> dict:
    """統計每場戰鬥中「新抽到」的牌：每個移動階段的手牌扣掉上一個移動階段留下來的（多重集合相減）。"""
    cnt: collections.Counter = collections.Counter()
    for run in runs:
        prev: collections.Counter | None = None
        prev_turn = None
        for line in (run / "game.jsonl").open(encoding="utf-8"):
            e = json.loads(line)
            if e.get("kind") == "quest" or (e.get("kind") == "state" and e.get("turn") == 1 and prev_turn != 1):
                prev = None                         # 新的一場戰鬥：牌庫重洗
            if e.get("kind") != "state" or e.get("phase") != "move":
                continue
            prev_turn = e.get("turn")
            hand = collections.Counter(_key(c) for c in (e.get("gs") or {}).get("hand") or []
                                       if not c.get("event") and c.get("up"))
            cnt.update(hand - prev if prev is not None else hand)
            prev = hand
    return {"cards": [{"up": [k[0], k[1]], "down": [k[2], k[3]], "n": n} for k, n in sorted(cnt.items())],
            "total": sum(cnt.values()), "runs": len(runs)}


@lru_cache(maxsize=1)
def pool() -> list[dict]:
    """牌庫分布（依出現次數展開成一串牌）。沒有統計檔時退回原版第 0 關的牌庫。"""
    try:
        data = json.loads(DECK_FILE.read_text(encoding="utf-8"))
        out = [{"up": tuple(c["up"]), "down": tuple(c["down"]), "event": None}
               for c in data["cards"] for _ in range(c["n"])]
        if out:
            return out
    except (OSError, ValueError, KeyError):
        pass
    from ..data import stage_deck
    name = {1: "SWD", 2: "ARW", 3: "DEF", 4: "MOVE", 5: "SPC"}
    return [{"up": (name[c.u_type], c.u_value), "down": (name[c.b_type], c.b_value), "event": None}
            for c in stage_deck(0) if not c.event_no and c.u_type in name and c.b_type in name]


def sample_hands(k: int, seed: int = 0, size: int = HAND) -> list[list[dict]]:
    """k 組對手手牌（固定種子：同一個局面每個選項比較的是同一批手牌，分數差才有意義）。"""
    rng = random.Random(seed)
    p = pool()
    return [rng.sample(p, min(size, len(p))) for _ in range(k)]


def type_points(hand: list[dict], t: str) -> int:
    """CPU 比較劍 / 槍多寡用的點數：兩面都算（cards_swd_points）。"""
    return sum(v for c in hand for tt, v in (c["up"], c["down"]) if tt == t)


def attack_plays(hand: list[dict], d: int) -> list[tuple[dict, bool]]:
    """CPU 的攻擊出牌：[(牌, 是否翻面)]。兩面都是該類型時用正面（點數相同的情況居多）。"""
    t = "SWD" if d == 1 else "ARW"
    out = []
    for c in hand:
        if c["up"][0] == t:
            out.append((c, False))
        elif c["down"] and c["down"][0] == t:
            out.append((c, True))
    return out


_TYPES = {"SWD": 1, "ARW": 2, "DEF": 3, "MOVE": 4, "SPC": 5}       # ulbot.data 的類型編號


def _action_card(c: dict, i: int):
    from ..data import ActionCard
    down = c["down"] or c["up"]
    return ActionCard(i, _TYPES.get(c["up"][0], 0), c["up"][1], _TYPES.get(down[0], 0), down[1])


def cpu_move(hand: list[dict]) -> tuple[int, int, list[dict]]:
    """CPU 的移動（ulbot/cpu.py 的 cpu_move，rank 10）：回傳 (位移, 出牌張數, 剩下的手牌)。
    位移 <0 靠近、>0 遠離（還沒加上我方、也還沒限制在 1–3）。"""
    from .. import cpu
    from ..data import MOVE
    from ..game import FORWARD
    acs = [_action_card(c, i) for i, c in enumerate(hand)]
    direction, play = cpu.cpu_move(acs, None, 2)
    mp = sum(ac.value(MOVE, up) for ac, up in play)
    played = {ac.id for ac, _ in play}
    rest = [c for i, c in enumerate(hand) if i not in played]
    return (-mp if direction == FORWARD else mp), len(play), rest


def sample_turn(k: int, foe_n: int, seed: int = 0, last_atk: str | None = None, n_left: int = 0) -> list[tuple[int, list[dict]]]:
    """抽樣對手這回合的手牌並套用 CPU 的移動規則，只留下「出牌張數 = 對手實際蓋的張數 foe_n」的樣本。
    回傳 [(位移, 移動後剩下的手牌)]。

    last_atk / n_left：上回合對手用 last_atk（"SWD"/"ARW"）攻擊，CPU 會把所有有該類型面的牌一起丟出，
    所以留到這回合的 n_left 張牌裡不會有該類型；其餘是新抽的牌。"""
    rng = random.Random(seed)
    p = pool()
    left_pool = [c for c in p if last_atk not in (c["up"][0], (c["down"] or c["up"])[0])] if last_atk else p
    n_left = min(max(0, n_left), HAND) if last_atk and left_pool else 0
    out, loose = [], []
    for _ in range(k * 8):
        hand = rng.sample(left_pool, n_left) + rng.sample(p, HAND - n_left)
        shift, n, rest = cpu_move(hand)
        if n == foe_n:
            out.append((shift, rest))
            if len(out) >= k:
                break
        elif foe_n > 0 and n > 0 and len(loose) < k:
            loose.append((shift, rest))    # 張數對不上（技能牌、讀錯張數）時的備用樣本
    return out if len(out) >= k // 4 else (out + loose)[:k]


def main(argv=None):
    root = Path(__file__).resolve().parents[2] / "runs"
    args = list(sys.argv[1:] if argv is None else argv)
    runs = [Path(a) for a in args] or sorted(p.parent for p in root.glob("*/game.jsonl"))
    data = build(runs)
    DECK_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{DECK_FILE.name}：{data['runs']} 份紀錄，{data['total']} 張牌，{len(data['cards'])} 種")


if __name__ == "__main__":
    main()
