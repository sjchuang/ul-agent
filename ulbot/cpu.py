"""原版 CPU AI（rule/ai.rb）的重現，寫成純函式，決策引擎也拿來預測敵人。

rank（CpuCardDatas.csv 的 ai_rank）：
- 10（CPU_AI_OLD）：基本貪婪策略
- 15（CPU_AI_MEDIUM）：另外把低數值的牌當垃圾丟掉
- 20（CPU_AI_FEAT_ON）：另外會補上湊技能需要的牌（近似實作）
"""
from __future__ import annotations

import itertools
from typing import Sequence

from .data import ARW, DEF, MOVE, SWD, ActionCard, CharaCard
from .feats import feat_active
from .game import BACKWARD, FORWARD, STAY, Play, View, attack_type

CPU_AI_MEDIUM = 15
CPU_AI_FEAT_ON = 20


def _type_values(hand: Sequence[ActionCard], t: int) -> tuple[int, dict]:
    """cards_swd_points 等：先看反面再看正面，後者覆蓋 → 回傳 (總點數, {card: (權重, 朝向)})。"""
    total, out = 0, {}
    for c in hand:
        for up in (False, True):
            v = c.value(t, up)
            if v > 0:
                total += v
                out[c] = (5 + v, up)
    return total, out


def feat_cards(hand: Sequence[ActionCard], chara: CharaCard, phase: str, distance: int) -> dict:
    """rank 20：找出能湊出該階段技能的最少張數組合。"""
    out = {}
    for ft in chara.feats:
        if ft.phase != phase:
            continue
        best = None
        for n in range(1, len(hand) + 1):
            for combo in itertools.combinations(hand, n):
                for ups in itertools.product((True, False), repeat=n):
                    play = list(zip(combo, ups))
                    if feat_active(ft, distance, [c.face(u) for c, u in play]):
                        best = play
                        break
                if best:
                    break
            if best:
                break
        for c, up in best or []:
            out[c] = (15, up)
    return out


def _merge_useless(hand: Sequence[ActionCard], values: dict) -> dict:
    """rank 15：useless_card_mearge。"""
    s = len(hand)
    out = dict(values)
    for c in hand:
        w = s - max(c.u_value, c.b_value)
        if c in out:
            out[c] = (out[c][0] + w, out[c][1])
        else:
            out[c] = (w, True)
    return out


def _select(values: dict, threshold: int) -> Play:
    return [(c, up) for c, (w, up) in values.items() if w >= threshold]


def cpu_move(hand: Sequence[ActionCard], chara: CharaCard, distance: int, rank: int = 10) -> tuple[int, Play]:
    ret, hmv = 0, {}
    for c in hand:
        if ret > 3:
            break
        for up in (False, True):
            v = c.value(MOVE, up)
            if v > 0:
                ret += v
                hmv[c] = (12 - ret, up)
    direction = STAY
    if ret > 0:
        swd, swd_v = _type_values(hand, SWD)
        arw, arw_v = _type_values(hand, ARW)
        sub, direction = (swd_v, FORWARD) if swd > arw else (arw_v, BACKWARD)
        hmv = {c: (w - sub[c][0], up) if c in sub else (w, up) for c, (w, up) in hmv.items()}
    play = _select(hmv, 9)
    if rank >= CPU_AI_FEAT_ON:
        rest = [c for c in hand if all(c is not x for x, _ in play)]
        for c, (w, up) in feat_cards(rest, chara, "move", distance).items():
            play.append((c, up))
    return direction, play


def cpu_attack(hand: Sequence[ActionCard], chara: CharaCard, distance: int, rank: int = 10) -> Play:
    _, values = _type_values(hand, attack_type(distance))
    values.update({c: (10, up) for c, up in cpu_curses(hand)})
    if rank >= CPU_AI_FEAT_ON:
        values.update(feat_cards(hand, chara, "attack", distance))
    if rank >= CPU_AI_MEDIUM:
        values = _merge_useless(hand, values)
    return _select(values, 3)


def cpu_defend(hand: Sequence[ActionCard], chara: CharaCard, distance: int, rank: int = 10) -> Play:
    _, values = _type_values(hand, DEF)
    values.update({c: (10, up) for c, up in cpu_curses(hand)})
    if rank >= CPU_AI_FEAT_ON:
        values.update(feat_cards(hand, chara, "defense", distance))
    if rank >= CPU_AI_MEDIUM:
        values = _merge_useless(hand, values)
    return _select(values, 3)


def cpu_events(hand: Sequence[ActionCard]) -> Play:
    """drop_chance_card：移動階段一開始無條件打出 event_no 1–10（機會、回復、聖水、速攻）。"""
    return [(c, True) for c in hand if 0 < c.event_no < 11]


def cpu_curses(hand: Sequence[ActionCard]) -> Play:
    """carce?：攻防時把 event_no > 10 的卡（詛咒、毒杯、病毒…）一起丟出去。"""
    return [(c, True) for c in hand if c.event_no > 10]


def cpu_change(hp: Sequence[int]) -> int:
    """HP 最低的存活角色。"""
    alive = [(h, i) for i, h in enumerate(hp) if h > 0]
    return min(alive)[1]


class CpuAgent:
    def __init__(self, rank: int = 10):
        self.rank = rank

    def events(self, v: View):
        return cpu_events(v.me.hand)

    def move(self, v: View):
        return cpu_move(v.me.hand, v.me.current, v.distance, self.rank)

    def attack(self, v: View):
        return cpu_attack(v.me.hand, v.me.current, v.distance, self.rank)

    def defend(self, v: View):
        return cpu_defend(v.me.hand, v.me.current, v.distance, self.rank)

    def change(self, v: View):
        return cpu_change(v.me.hp)
