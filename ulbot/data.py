"""讀取原版 Unlight 的 CSV 資料（行動卡、角色卡、技能、CPU 怪物、關卡牌庫）。"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "reference/Unlight/app/server"
CSV_DIR = SERVER / "data/csv/ja"

# 行動卡類型（action_card.rb）
BLNK, SWD, ARW, DEF, MOVE, SPC, EVT, FCS = range(8)
TYPE_NAME = {BLNK: "無", SWD: "劍", ARW: "槍", DEF: "盾", MOVE: "移", SPC: "特", EVT: "事", FCS: "專"}


@dataclass(frozen=True)
class ActionCard:
    id: int
    u_type: int
    u_value: int
    b_type: int
    b_value: int
    event_no: int = 0

    def face(self, up: bool) -> tuple[int, int]:
        return (self.u_type, self.u_value) if up else (self.b_type, self.b_value)

    def value(self, type_: int, up: bool) -> int:
        t, v = self.face(up)
        return v if t == type_ else 0

    def max_value(self, type_: int) -> int:
        return max(self.value(type_, True), self.value(type_, False))

    def __str__(self) -> str:
        return f"[{TYPE_NAME[self.u_type]}{self.u_value}/{TYPE_NAME[self.b_type]}{self.b_value}]"

    __repr__ = __str__


@dataclass
class Feat:
    id: int
    name: str
    condition: str
    pow: int
    phase: str | None        # "attack" / "defense" / "move" / None
    atk_plus: bool = False   # 效果包含 ATK+pow
    def_plus: bool = False   # 效果包含 DEF+pow
    simple: bool = False     # 效果「只有」ATK+pow 或 DEF+pow，模擬器能完整重現
    caption: str = ""


@dataclass
class CharaCard:
    id: int
    name: str
    level: int
    hp: int
    ap: int
    dp: int
    kind: int
    charactor_id: int
    feats: list[Feat] = field(default_factory=list)

    def __str__(self) -> str:
        return f"{self.name} Lv{self.level} (HP{self.hp}/ATK{self.ap}/DEF{self.dp})"


@dataclass
class CpuMonster:
    id: int
    name: str
    chara_card_ids: list[int]
    ai_rank: int
    event_card_ids: list[int] = field(default_factory=list)  # EventCards.csv 的 id


@dataclass(frozen=True)
class EventCardInfo:
    id: int
    name: str
    event_no: int      # 對應 ActionCards.csv 的起始 id
    max_in_deck: int
    filler: bool


def _rows(name: str) -> list[dict]:
    with open(CSV_DIR / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _int(s: str, default: int = 0) -> int:
    try:
        return int(s)
    except (TypeError, ValueError):
        return default


@lru_cache(maxsize=None)
def action_cards() -> dict[int, ActionCard]:
    return {
        int(r["id"]): ActionCard(int(r["id"]), int(r["u_type"]), int(r["u_value"]),
                                 int(r["b_type"]), int(r["b_value"]), _int(r["event_no"]))
        for r in _rows("ActionCards.csv")
    }


@lru_cache(maxsize=None)
def stage_decks() -> list[list[int]]:
    """從 common_constants.rb 解析 STAGE_DECK。"""
    src = (SERVER / "src/constants/common_constants.rb").read_text(encoding="utf-8")
    start = src.index("STAGE_DECK = [") + len("STAGE_DECK = [")
    depth, i = 1, start
    while depth:
        depth += {"[": 1, "]": -1}.get(src[i], 0)
        i += 1
    body = re.sub(r"#[^\n]*", "", src[start:i - 1])
    return [[int(x) for x in m.split(",") if x.strip()] for m in re.findall(r"\[([\d,\s]+)\]", body)]


def stage_deck(stage: int = 0) -> list[ActionCard]:
    ac = action_cards()
    return [ac[i] for i in stage_decks()[stage] if i in ac]


_ATK = re.compile(r"ATK\+__POW__")
_DEF = re.compile(r"DEF\+__POW__")


def _parse_feat(r: dict) -> Feat:
    cap = (r["caption"] or "").split("|")[0]
    m = re.match(r"\[(攻撃|防御|移動)[^\]]*\](.*)", cap)
    phase = {"攻撃": "attack", "防御": "defense", "移動": "move"}.get(m.group(1)) if m else None
    effect = m.group(2).strip() if m else cap
    return Feat(
        id=int(r["id"]), name=r["name_tcn"] or r["name"], condition=r["condition"] or "",
        pow=_int(r["pow"]), phase=phase,
        atk_plus=bool(_ATK.search(effect)) and phase == "attack",
        def_plus=bool(_DEF.search(effect)) and phase == "defense",
        simple=effect in ("ATK+__POW__", "DEF+__POW__"),
        caption=(r["caption_tcn"] or r["caption"] or "").split("|")[0],
    )


@lru_cache(maxsize=None)
def feats() -> dict[int, Feat]:
    return {int(r["id"]): _parse_feat(r) for r in _rows("Feats.csv")}


@lru_cache(maxsize=None)
def chara_cards() -> dict[int, CharaCard]:
    fs = feats()
    inv: dict[int, list[Feat]] = {}
    for r in _rows("FeatInventories.csv"):
        f = fs.get(_int(r["feat_id"]))
        if f:
            inv.setdefault(_int(r["chara_card_id"]), []).append(f)
    out = {}
    for r in _rows("CharaCards.csv"):
        cid = int(r["id"])
        out[cid] = CharaCard(cid, r["name_tcn"] or r["name"], _int(r["level"]), _int(r["hp"]),
                             _int(r["ap"]), _int(r["dp"]), _int(r["kind"]), _int(r["charactor_id"]),
                             inv.get(cid, []))
    return out


@lru_cache(maxsize=None)
def cpu_monsters() -> dict[int, CpuMonster]:
    out = {}
    for r in _rows("CpuCardDatas.csv"):
        raw = str(r["chara_card_id"])
        if ":" in raw:  # 依玩家等級分配，例如 "1~55:10087,56~75:10088"；取第一段
            raw = raw.split(",")[0].split(":")[1]
        ids = [_int(x) for x in raw.split("/") if _int(x)]
        evs = [_int(x) for x in re.split(r"[+/]", str(r["event_card_id"] or "")) if _int(x)]
        out[int(r["id"])] = CpuMonster(int(r["id"]), r["name_tcn"] or r["name"], ids, _int(r["ai_rank"], 10), evs)
    return out


# ---- 事件卡 ----
SLOT_MAX_EVENT = 6  # 每名角色的事件卡欄位數

# ActionCard.event_no 的特殊效果（rule/event/action_card_event.rb 的 ACTION_EVENT_NO）
EV_CHANCE = {1: 1, 2: 2, 3: 3, 4: 4, 5: 5}   # 抽 N 張
EV_HEAL = {6: 1, 7: 2, 8: 3}                  # 回復 N
EV_CURSE = {11: 1, 12: 2, 13: 3, 14: 4, 15: 5}  # 對手隨機丟 N 張手牌
EV_CHALICE, EV_POISON, EV_FOCUS, EV_VIRUS = 16, 17, 18, 19
MOVE_FORBIDDEN_EVENTS = {11, 12, 13, 14, 15, 17}  # 移動階段不能出
BATTLE_FORBIDDEN_EVENTS = {18}                    # 戰鬥階段不能出


@lru_cache(maxsize=None)
def event_cards() -> dict[int, EventCardInfo]:
    return {int(r["id"]): EventCardInfo(int(r["id"]), r["name_tcn"] or r["name"], _int(r["event_no"]),
                                        _int(r["max_in_deck"]), r["filler"] == "1")
            for r in _rows("EventCards.csv")}


def filler_event_ids() -> list[int]:
    return [e.id for e in event_cards().values() if e.filler] or [1]


def build_event_deck(event_card_ids: list[int], side: int, n_charas: int, rng) -> list[ActionCard]:
    """事件卡 → 行動卡（get_from_event_card / replace_event_cards）。

    不足 6×角色數 時用隨機 filler 補滿；超過 max_in_deck 的張數會被丟掉。
    side=1 的 id 會再加上 max_in_deck，避免和 side=0 撞號。
    """
    ecs, ac = event_cards(), action_cards()
    ids = list(event_card_ids)
    fillers = filler_event_ids()
    while len(ids) < SLOT_MAX_EVENT * n_charas:
        ids.append(rng.choice(fillers))
    count: dict[int, int] = {}
    out = []
    for eid in ids:
        e = ecs.get(eid)
        if not e:
            continue
        k = count.get(e.event_no, 0)
        if k >= e.max_in_deck:
            continue
        count[e.event_no] = k + 1
        card = ac.get(e.event_no + k + (e.max_in_deck if side else 0))
        if card:
            out.append(card)
    return out
