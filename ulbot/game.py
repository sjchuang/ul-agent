"""Unlight 對戰模擬器（依 multi_duel.rb / entrant.rb / action_card_event.rb 實作）。

尚未支援：武器加成、狀態異常、多數技能的附加效果（只套用 ATK+N / DEF+N）、
專注卡（event 18）、速攻卡（event 10，原始碼本身就沒有實作效果）。
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Protocol, Sequence

from .data import (ARW, BATTLE_FORBIDDEN_EVENTS, DEF, EV_CHALICE, EV_CHANCE, EV_CURSE, EV_HEAL, EV_POISON,
                   EV_VIRUS, MOVE, MOVE_FORBIDDEN_EVENTS, SWD, ActionCard, CharaCard, build_event_deck, stage_deck)
from .feats import feat_active

FORWARD, STAY, BACKWARD, CHANGE = -1, 0, 1, 3
DIR_NAME = {FORWARD: "前進", STAY: "停留", BACKWARD: "後退", CHANGE: "換角"}
HAND_MAX = 5
DISTANCE_MAX = 3
MAX_TURNS = 18
EVENT_DRAW = 1

Play = list[tuple[ActionCard, bool]]  # (卡, 是否正面朝上)


def faces(play: Sequence[tuple[ActionCard, bool]]) -> list[tuple[int, int]]:
    return [c.face(up) for c, up in play]


def attack_type(distance: int) -> int:
    return SWD if distance == 1 else ARW


def attack_value(chara: CharaCard, play: Sequence[tuple[ActionCard, bool]], distance: int) -> tuple[int, list]:
    """攻擊值：桌上同類型點數 > 0 才加上 ATK；再加上發動的 ATK+N 技能。"""
    f = faces(play)
    t = attack_type(distance)
    s = sum(v for tt, v in f if tt == t)
    val = s + chara.ap if s > 0 else 0
    active = [ft for ft in chara.feats if ft.atk_plus and feat_active(ft, distance, f)]
    val += sum(ft.pow for ft in active)
    return max(val, 0), active


def defense_value(chara: CharaCard, play: Sequence[tuple[ActionCard, bool]], distance: int) -> tuple[int, list]:
    """防禦值：盾的點數 + DEF（不出牌也有 DEF）+ DEF+N 技能。"""
    f = faces(play)
    val = sum(v for t, v in f if t == DEF) + chara.dp
    active = [ft for ft in chara.feats if ft.def_plus and feat_active(ft, distance, f)]
    val += sum(ft.pow for ft in active)
    return max(val, 0), active


def move_points(play: Sequence[tuple[ActionCard, bool]]) -> int:
    return sum(v for t, v in faces(play) if t == MOVE)


def is_special(c: ActionCard) -> bool:
    """有特殊效果的事件卡（機會、回復、詛咒、病毒…）。數值型事件卡 event_no = 0，跟一般卡一樣。"""
    return c.event_no > 0


@dataclass
class Side:
    charas: list[CharaCard]
    name: str = ""
    hp: list[int] = field(default_factory=list)
    cur: int = 0
    hand: list[ActionCard] = field(default_factory=list)
    event_deck: list[ActionCard] = field(default_factory=list)   # 尚未抽的事件卡（自己的牌庫，不會重洗）
    event_all: frozenset[int] = frozenset()                      # 所有事件卡 id
    event_drawn: int = 0                                         # 已抽的事件卡張數（公開）
    event_seen: set[int] = field(default_factory=set)            # 已公開（打出或被丟棄）的事件卡 id

    def __post_init__(self):
        if not self.hp:
            self.hp = [c.hp for c in self.charas]

    @property
    def current(self) -> CharaCard:
        return self.charas[self.cur]

    @property
    def cur_hp(self) -> int:
        return self.hp[self.cur]

    def alive(self) -> list[int]:
        return [i for i, h in enumerate(self.hp) if h > 0]

    @property
    def dead(self) -> bool:
        return not self.alive()

    @property
    def total_hp(self) -> int:
        return sum(self.hp)

    def heal(self, n: int):
        self.hp[self.cur] = min(self.current.hp, self.cur_hp + n)

    def events_in_hand(self) -> int:
        """手上還沒公開的事件卡張數（公開資訊推得出來）。"""
        return self.event_drawn - len(self.event_seen)


@dataclass
class View:
    """給 agent 的資訊，只包含該玩家合法能看到的東西。"""
    me: Side
    foe: Side                 # 只能看 charas / hp / cur / 事件卡公開資訊；不要偷看 foe.hand、foe.event_deck
    distance: int
    turn: int
    initiative: bool          # 本回合是否先攻
    exchange: int             # 第幾次攻防（0 或 1）
    foe_hand_size: int
    stage_cards: list[ActionCard]
    used_ids: frozenset[int]  # 共用牌庫的棄牌堆（公開資訊）
    foe_table: Play = field(default_factory=list)  # 防守時可以看到攻方的牌
    foe_event_pool: list[ActionCard] = field(default_factory=list)  # 對手尚未公開的事件卡
    foe_events_in_hand: int = 0

    def unknown_pool(self) -> list[ActionCard]:
        """對手手牌中「共用牌庫的牌」可能的來源：全牌庫 − 我的手牌 − 棄牌堆 − 桌上的牌。"""
        known = {c.id for c in self.me.hand} | set(self.used_ids) | {c.id for c, _ in self.foe_table}
        return [c for c in self.stage_cards if c.id not in known]


class Agent(Protocol):
    def events(self, v: View) -> Play: ...           # 移動階段開始前先打出的事件卡（會重複呼叫直到回傳空）
    def move(self, v: View) -> tuple[int, Play]: ...
    def attack(self, v: View) -> Play: ...
    def defend(self, v: View) -> Play: ...
    def change(self, v: View) -> int: ...


@dataclass
class Result:
    winner: int | None   # 0 / 1 / None（平手）
    turns: int
    hp: tuple[list[int], list[int]]


class Game:
    def __init__(self, charas0: list[CharaCard], charas1: list[CharaCard], agents: tuple[Agent, Agent],
                 stage: int = 0, seed: int | None = None, max_turns: int = MAX_TURNS, log: bool = False,
                 hp0: list[int] | None = None, hp1: list[int] | None = None,
                 events0: list[int] | None = None, events1: list[int] | None = None, use_events: bool = True):
        self.rng = random.Random(seed)
        self.sides = [Side(list(charas0), "P0", list(hp0 or [])), Side(list(charas1), "P1", list(hp1 or []))]
        if use_events:
            for i, (s, ev) in enumerate(zip(self.sides, (events0, events1))):
                s.event_deck = build_event_deck(list(ev or []), i, len(s.charas), self.rng)
                s.event_all = frozenset(c.id for c in s.event_deck)
                self.rng.shuffle(s.event_deck)
        self.agents = agents
        self.stage_cards = stage_deck(stage)
        self.deck = list(self.stage_cards)
        self.rng.shuffle(self.deck)
        self.used: list[ActionCard] = []
        self.distance = 2
        self.turn = 0
        self.max_turns = max_turns
        self.log_on = log
        self.lines: list[str] = []

    # ---------- 工具 ----------
    def log(self, s: str):
        if self.log_on:
            self.lines.append(s)

    def view(self, i: int, initiative: bool = False, exchange: int = 0, foe_table: Play | None = None) -> View:
        me, foe = self.sides[i], self.sides[1 - i]
        pool = [c for c in foe.event_deck] + [c for c in foe.hand if c.id in foe.event_all]
        pool = [c for c in pool if c.id not in foe.event_seen]
        return View(me, foe, self.distance, self.turn, initiative, exchange, len(foe.hand),
                    self.stage_cards, frozenset(c.id for c in self.used), list(foe_table or []),
                    sorted(pool, key=lambda c: c.id), foe.events_in_hand())

    def draw(self, n: int) -> list[ActionCard]:
        out = []
        while len(out) < n:
            if not self.deck:
                if not self.used:
                    break
                self.deck = self.used
                self.used = []
                self.rng.shuffle(self.deck)
            out.append(self.deck.pop())
        return out

    def discard(self, side: Side, cards: Sequence[ActionCard]):
        """打出或被丟棄的牌：共用牌庫的牌進棄牌堆，事件卡直接移出遊戲。"""
        for c in cards:
            if c.id in side.event_all:
                side.event_seen.add(c.id)
            else:
                self.used.append(c)

    def take(self, i: int, play: Play, forbidden: set[int] = frozenset()) -> Play:
        """把 play 從手牌移到桌上（不在手上或該階段不能出的牌會被忽略），並觸發事件卡效果。"""
        side = self.sides[i]
        ok: Play = []
        for c, up in play:
            if c in side.hand and all(c is not x for x, _ in ok) and c.event_no not in forbidden:
                side.hand.remove(c)
                ok.append((c, bool(up)))
        for c, _ in ok:
            if is_special(c):
                self.trigger(i, c)
        return ok

    def trigger(self, i: int, c: ActionCard):
        me, foe = self.sides[i], self.sides[1 - i]
        ev = c.event_no
        if ev in EV_CHANCE or ev == EV_CHALICE:
            n = EV_CHANCE.get(ev, 1)
            got = self.draw(n)
            me.hand += got
            self.log(f"  P{i} 機會卡：抽 {len(got)} 張")
        elif ev in EV_HEAL:
            me.heal(EV_HEAL[ev])
            self.log(f"  P{i} 回復 {EV_HEAL[ev]}")
        elif ev in EV_CURSE or ev == EV_POISON:
            n = EV_CURSE.get(ev, 1)
            lost = self.rng.sample(foe.hand, min(n, len(foe.hand)))
            for x in lost:
                foe.hand.remove(x)
            self.discard(foe, lost)
            self.log(f"  P{i} 詛咒：P{1 - i} 丟掉 {lost}")
        elif ev == EV_VIRUS:
            me.hp[me.cur] = max(0, me.cur_hp - 2)
            self.log(f"  P{i} 病毒：自己受到 2 點傷害")

    def roll(self, n: int) -> int:
        return sum(1 for _ in range(max(n, 0)) if self.rng.randrange(6) > 3)

    # ---------- 回合 ----------
    def run(self) -> Result:
        while self.turn < self.max_turns and not any(s.dead for s in self.sides):
            self.play_turn()
        a, b = (s.total_hp for s in self.sides)
        winner = None if a == b else (0 if a > b else 1)
        return Result(winner, self.turn, (list(self.sides[0].hp), list(self.sides[1].hp)))

    def play_turn(self):
        self.turn += 1
        for s in self.sides:
            s.hand += self.draw(HAND_MAX - len(s.hand))
        for s in self.sides:
            for _ in range(EVENT_DRAW):
                if s.event_deck:
                    s.hand.append(s.event_deck.pop())
                    s.event_drawn += 1
        self.log(f"== 第 {self.turn} 回合 距離{self.distance} HP {self.sides[0].hp} vs {self.sides[1].hp}")

        # 移動階段前：事件卡（機會卡抽到的牌可以馬上用）
        for i in (0, 1):
            for _ in range(10):
                play = self.take(i, self.agents[i].events(self.view(i)), MOVE_FORBIDDEN_EVENTS)
                if not play:
                    break
                self.discard(self.sides[i], [c for c, _ in play])
                self.log(f"  P{i} 事件卡 {[c for c, _ in play]}")
        if any(s.cur_hp <= 0 for s in self.sides):  # 病毒自爆
            self.dead_change()
            return

        # 移動階段（同時決定）
        decisions = [self.agents[i].move(self.view(i)) for i in (0, 1)]
        dirs, mps = [], []
        for i, (d, play) in enumerate(decisions):
            d = d if d in DIR_NAME else STAY
            play = self.take(i, play, MOVE_FORBIDDEN_EVENTS)
            mp = move_points(play)
            dirs.append(d)
            mps.append(mp)
            self.discard(self.sides[i], [c for c, _ in play])
            self.log(f"  P{i} {DIR_NAME[d]} MP{mp} {[c for c, _ in play]}")
        if mps[0] != mps[1]:
            first = 0 if mps[0] > mps[1] else 1
        else:
            first = self.rng.randrange(2)
        det = sum((d if d in (FORWARD, BACKWARD) else 0) * mp for d, mp in zip(dirs, mps))
        det = max(-DISTANCE_MAX, min(DISTANCE_MAX, det))
        self.distance = max(1, min(DISTANCE_MAX, self.distance + det))
        for i, s in enumerate(self.sides):
            if dirs[i] == STAY:
                s.heal(1)
            elif dirs[i] == CHANGE and len(s.alive()) > 1:
                self.change(i)
        self.log(f"  → 距離 {self.distance}，P{first} 先攻")

        # 戰鬥 ×2
        order = [first, 1 - first]
        for k in range(2):
            att, dfn = order
            if self.sides[att].cur_hp <= 0 or self.sides[dfn].cur_hp <= 0:
                break
            A_side, D_side = self.sides[att], self.sides[dfn]
            aplay = self.take(att, self.agents[att].attack(self.view(att, att == first, k)), BATTLE_FORBIDDEN_EVENTS)
            if D_side.cur_hp <= 0 or A_side.cur_hp <= 0:
                self.discard(A_side, [c for c, _ in aplay])
                break
            dplay = self.take(dfn, self.agents[dfn].defend(self.view(dfn, dfn == first, k, aplay)),
                              BATTLE_FORBIDDEN_EVENTS)
            A, af = attack_value(A_side.current, aplay, self.distance)
            D, df = defense_value(D_side.current, dplay, self.distance)
            ha, hd = self.roll(A), self.roll(D)
            dmg = max(0, ha - hd)
            D_side.hp[D_side.cur] = max(0, D_side.cur_hp - dmg)
            self.discard(A_side, [c for c, _ in aplay])
            self.discard(D_side, [c for c, _ in dplay])
            self.log(f"  P{att} 攻 {A}{[f.name for f in af]} {aplay_str(aplay)} vs "
                     f"P{dfn} 守 {D}{[f.name for f in df]} {aplay_str(dplay)} → 骰 {ha}-{hd} 傷害 {dmg}")
            order = [dfn, att]

        self.dead_change()

    def dead_change(self):
        for i, s in enumerate(self.sides):
            if s.cur_hp <= 0 and s.alive():
                self.change(i)

    def change(self, i: int):
        s = self.sides[i]
        idx = self.agents[i].change(self.view(i))
        if idx not in s.alive():
            idx = s.alive()[0]
        s.cur = idx
        self.log(f"  P{i} 換上 {s.current}")


def aplay_str(play: Play) -> str:
    """顯示朝上那一面在前。"""
    from .data import TYPE_NAME
    out = []
    for c, up in play:
        (t1, v1), (t2, v2) = c.face(up), c.face(not up)
        out.append(f"{TYPE_NAME[t1]}{v1}" + ("" if (t1, v1) == (t2, v2) else f"({TYPE_NAME[t2]}{v2})"))
    return "[" + " ".join(out) + "]"
