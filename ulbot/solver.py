"""規則式決策引擎。

核心想法：
1. 敵人手牌未知 → 從「全牌庫 − 我的手牌 − 棄牌堆 − 桌上的牌」抽樣出 K 組可能的手牌。
2. 敵人的行為已知（原版 CPU AI，見 cpu.py）→ 每組抽樣都能精確預測敵人怎麼出牌。
3. 擲骰機率可以精確計算（dice.py）→ 每個候選行動都能算出期望 HP 差。
4. 列舉自己所有合法出法（每張牌：不出、正面、反面，最多 3^5 = 243 種），選平均分數最高的。

評分 = 期望造成傷害 + 擊殺獎勵 − 期望受到傷害 − 陣亡懲罰。
"""
from __future__ import annotations

import itertools
import random
from functools import lru_cache
from typing import Iterator, Sequence

from . import cpu
from .data import (EV_CHALICE, EV_CHANCE, EV_CURSE, EV_FOCUS, EV_HEAL, EV_POISON, EV_VIRUS, MOVE, ActionCard,
                   CharaCard, chara_cards)
from .dice import expected_damage, kill_prob
from .game import (BACKWARD, CHANGE, DISTANCE_MAX, FORWARD, MAX_TURNS, STAY, Play, View, attack_value,
                   defense_value, is_special, move_points)

FREE_EVENTS = {9, 10, EV_FOCUS}  # 模擬器裡沒有效果的事件卡：直接打掉，空出手牌位置


def all_plays(cards: Sequence[ActionCard]) -> Iterator[tuple[Play, tuple[ActionCard, ...]]]:
    """每張牌：不出 / 正面 / 反面（兩面相同時只算一次）。回傳 (出的牌, 剩下的牌)。"""
    opts = []
    for c in cards:
        o = [None, True]
        if c.face(True) != c.face(False):
            o.append(False)
        opts.append(o)
    for choice in itertools.product(*opts):
        play = [(c, up) for c, up in zip(cards, choice) if up is not None]
        rest = tuple(c for c, up in zip(cards, choice) if up is None)
        yield play, rest


def _key(cards: Sequence[ActionCard]) -> tuple[ActionCard, ...]:
    return tuple(sorted(cards, key=lambda c: c.id))


def _chara(cid: int) -> CharaCard:
    return chara_cards()[cid]


@lru_cache(maxsize=200_000)
def best_atk(cards: tuple[ActionCard, ...], cid: int, dist: int) -> int:
    ch = _chara(cid)
    return max(attack_value(ch, p, dist)[0] for p, _ in all_plays(cards))


@lru_cache(maxsize=200_000)
def best_def(cards: tuple[ActionCard, ...], cid: int, dist: int) -> int:
    ch = _chara(cid)
    return max(defense_value(ch, p, dist)[0] for p, _ in all_plays(cards))


def _pareto(pairs: list[tuple[int, int]]) -> list[tuple[int, int]]:
    pairs = sorted(set(pairs), reverse=True)
    out, best2 = [], -1
    for a, b in pairs:
        if b > best2:
            out.append((a, b))
            best2 = b
    return out


@lru_cache(maxsize=100_000)
def atk_frontier(cards: tuple[ActionCard, ...], cid: int, dist: int) -> list[tuple[int, int]]:
    """先攻：（這次攻擊值, 之後還能拿出的最大防禦值）的 Pareto 前緣。"""
    ch = _chara(cid)
    return _pareto([(attack_value(ch, p, dist)[0], best_def(_key(r), cid, dist)) for p, r in all_plays(cards)])


@lru_cache(maxsize=100_000)
def def_frontier(cards: tuple[ActionCard, ...], cid: int, dist: int) -> list[tuple[int, int]]:
    """後攻：（這次防禦值, 之後還能拿出的最大攻擊值）的 Pareto 前緣。"""
    ch = _chara(cid)
    return _pareto([(defense_value(ch, p, dist)[0], best_atk(_key(r), cid, dist)) for p, r in all_plays(cards)])


# ---- 敵人預測（快取 CPU 的純函式）----
@lru_cache(maxsize=200_000)
def _cpu_move(hand: tuple[ActionCard, ...], cid: int, dist: int, rank: int):
    return cpu.cpu_move(hand, _chara(cid), dist, rank)


@lru_cache(maxsize=200_000)
def _cpu_attack(hand: tuple[ActionCard, ...], cid: int, dist: int, rank: int):
    p = cpu.cpu_attack(hand, _chara(cid), dist, rank)
    return attack_value(_chara(cid), p, dist)[0], _minus(hand, p)


@lru_cache(maxsize=200_000)
def _cpu_defend(hand: tuple[ActionCard, ...], cid: int, dist: int, rank: int):
    p = cpu.cpu_defend(hand, _chara(cid), dist, rank)
    return defense_value(_chara(cid), p, dist)[0], _minus(hand, p)


def _minus(hand: Sequence[ActionCard], play: Play) -> tuple[ActionCard, ...]:
    used = {c.id for c, _ in play}
    return tuple(c for c in hand if c.id not in used)


class SolverAgent:
    def __init__(self, samples: int = 24, foe_rank: int = 10, kill_bonus: float = 3.0,
                 seed: int | None = None, allow_change: bool = True):
        self.allow_change = allow_change
        self.K = samples
        self.foe_rank = foe_rank
        self.KB = kill_bonus
        self.rng = random.Random(seed)
        self.planned_change: int | None = None

    # ---------- 共用 ----------
    def sample_foe_hands(self, v: View, size: int | None = None) -> list[tuple[ActionCard, ...]]:
        """對手手牌 = k 張未公開的事件卡 + (n−k) 張共用牌庫的牌。"""
        n = v.foe_hand_size if size is None else size
        k = min(v.foe_events_in_hand, n, len(v.foe_event_pool))
        pool = v.unknown_pool()
        out = []
        for _ in range(self.K):
            h = self.rng.sample(v.foe_event_pool, k) if k else []
            m = n - k
            if len(pool) >= m:
                h += self.rng.sample(pool, m)
            else:
                h += pool + self.rng.choices(v.stage_cards, k=m - len(pool))
            out.append(tuple(h))
        return out

    # ---------- 事件卡 ----------
    def events(self, v: View) -> Play:
        me = v.me
        missing = me.current.hp - me.cur_hp
        turns_left = MAX_TURNS - v.turn
        out = []
        for c in me.hand:
            ev = c.event_no
            if ev in EV_CHANCE or ev == EV_CHALICE or ev in FREE_EVENTS:
                out.append((c, True))
            elif ev in EV_HEAL and missing > 0:
                out.append((c, True))
                missing -= EV_HEAL[ev]
            elif ev == EV_VIRUS and me.cur_hp >= 6 and turns_left >= 6:
                out.append((c, True))  # 留著會一直佔手牌位置；血量夠時早點處理掉
        return out

    def _curses(self, v: View) -> Play:
        if v.foe_hand_size == 0:
            return []
        return [(c, True) for c in v.me.hand if c.event_no in EV_CURSE or c.event_no == EV_POISON]

    def _normal(self, hand) -> list[ActionCard]:
        return [c for c in hand if not is_special(c)]

    def _hit(self, atk: int, dfn: int, hp: int) -> tuple[float, float]:
        """（期望傷害含擊殺獎勵, 擊殺機率）"""
        pk = kill_prob(atk, dfn, hp)
        return expected_damage(atk, dfn, hp) + self.KB * pk, pk

    def round_value(self, R: tuple[ActionCard, ...], FR: tuple[ActionCard, ...], dist: int, me_first: bool,
                    me: CharaCard, my_hp: int, foe: CharaCard, foe_hp: int) -> float:
        """移動後這一回合兩次攻防的期望分數（我方視角）。"""
        rk = self.foe_rank
        R = _key(R)
        best = float("-inf")
        if me_first:
            Df, FR2 = _cpu_defend(FR, foe.id, dist, rk)
            Af, _ = _cpu_attack(FR2, foe.id, dist, rk)
            for A, Drest in atk_frontier(R, me.id, dist):
                dealt, pk = self._hit(A, Df, foe_hp)
                taken, _ = self._hit(Af, Drest, my_hp)
                best = max(best, dealt - (1 - pk) * taken)
        else:
            Af, FR2 = _cpu_attack(FR, foe.id, dist, rk)
            Df, _ = _cpu_defend(FR2, foe.id, dist, rk)
            for D, Arest in def_frontier(R, me.id, dist):
                taken, pd = self._hit(Af, D, my_hp)
                dealt, _ = self._hit(Arest, Df, foe_hp)
                best = max(best, (1 - pd) * dealt - taken)
        return best

    # ---------- 移動 ----------
    def move(self, v: View) -> tuple[int, Play]:
        me, foe = v.me, v.foe
        hand = self._normal(me.hand)
        movers = [c for c in hand if c.max_value(MOVE) > 0]
        samples = self.sample_foe_hands(v)
        foe_moves = [_cpu_move(fh, foe.current.id, v.distance, self.foe_rank) for fh in samples]
        bench = [j for j in me.alive() if j != me.cur] if self.allow_change else []

        best, best_score, best_change = (STAY, []), float("-inf"), None
        for n in range(len(movers) + 1):
            for subset in itertools.combinations(movers, n):
                play = [(c, c.value(MOVE, True) >= c.value(MOVE, False)) for c in subset]
                mp = move_points(play)
                R = tuple(c for c in hand if c not in subset)
                options = [(d, None) for d in ((STAY,) if mp == 0 else (FORWARD, STAY, BACKWARD))]
                options += [(CHANGE, j) for j in bench]
                for d, j in options:
                    score = self._eval_move(v, d, mp, R, samples, foe_moves, j)
                    score -= 0.01 * n  # 同分時保留手牌
                    if score > best_score:
                        best, best_score, best_change = (d, play), score, j
        self.planned_change = best_change
        return best

    def _eval_move(self, v: View, d: int, mp: int, R, samples, foe_moves, change_to: int | None = None) -> float:
        me, foe = v.me, v.foe
        ch = me.charas[change_to] if change_to is not None else me.current
        base_hp = me.hp[change_to] if change_to is not None else me.cur_hp
        my_hp = min(base_hp + (1 if d == STAY else 0), ch.hp)
        total = 0.0
        for fh, (fd, fplay) in zip(samples, foe_moves):
            fmp = move_points(fplay)
            FR = _minus(fh, fplay)
            fdir = fd if fd in (FORWARD, BACKWARD) else 0
            mydir = d if d in (FORWARD, BACKWARD) else 0
            det = max(-DISTANCE_MAX, min(DISTANCE_MAX, mydir * mp + fdir * fmp))
            dist = max(1, min(DISTANCE_MAX, v.distance + det))
            foe_hp = min(foe.current.hp, foe.cur_hp + (1 if fd == STAY else 0))
            args = (R, FR, dist)
            if mp > fmp:
                val = self.round_value(*args, True, ch, my_hp, foe.current, foe_hp)
            elif mp < fmp:
                val = self.round_value(*args, False, ch, my_hp, foe.current, foe_hp)
            else:
                val = 0.5 * (self.round_value(*args, True, ch, my_hp, foe.current, foe_hp)
                             + self.round_value(*args, False, ch, my_hp, foe.current, foe_hp))
            total += val
        heal = my_hp - base_hp
        return total / len(samples) + heal

    # ---------- 攻擊 ----------
    def attack(self, v: View) -> Play:
        me, foe, dist = v.me, v.foe, v.distance
        first = v.exchange == 0
        samples = self.sample_foe_hands(v)
        foe_def = [_cpu_defend(fh, foe.current.id, dist, self.foe_rank) for fh in samples]
        foe_atk = [_cpu_attack(r, foe.current.id, dist, self.foe_rank)[0] for _, r in foe_def] if first else []

        best, best_score = [], float("-inf")
        for play, rest in all_plays(self._normal(me.hand)):
            A = attack_value(me.current, play, dist)[0]
            if play and A == 0:
                continue
            Dme = best_def(_key(rest), me.current.id, dist) if first else 0
            total = 0.0
            for i, (Df, _) in enumerate(foe_def):
                dealt, pk = self._hit(A, Df, foe.cur_hp)
                if first:
                    taken, _ = self._hit(foe_atk[i], Dme, me.cur_hp)
                    dealt -= (1 - pk) * taken
                total += dealt
            score = total / len(samples) + 0.01 * len(rest)
            if score > best_score:
                best, best_score = play, score
        return best + self._curses(v)

    # ---------- 防禦 ----------
    def defend(self, v: View) -> Play:
        me, foe, dist = v.me, v.foe, v.distance
        Af = attack_value(foe.current, v.foe_table, dist)[0]
        first = v.exchange == 0  # 先防守，之後還要攻擊
        foe_def = []
        if first:
            foe_def = [_cpu_defend(fh, foe.current.id, dist, self.foe_rank)[0] for fh in self.sample_foe_hands(v)]

        best, best_score = [], float("-inf")
        for play, rest in all_plays(self._normal(me.hand)):
            D = defense_value(me.current, play, dist)[0]
            taken, pd = self._hit(Af, D, me.cur_hp)
            score = -taken
            if first:
                A = best_atk(_key(rest), me.current.id, dist)
                future = sum(self._hit(A, Df, foe.cur_hp)[0] for Df in foe_def) / len(foe_def)
                score += (1 - pd) * future
            score += 0.01 * len(rest)
            if score > best_score:
                best, best_score = play, score
        return best + self._curses(v)

    # ---------- 換角 ----------
    def change(self, v: View) -> int:
        """主動換角就換成移動階段選好的角色；陣亡換角則評估每名存活角色這回合的期望分數。"""
        me, foe = v.me, v.foe
        j, self.planned_change = self.planned_change, None
        if j is not None and j in me.alive() and j != me.cur:
            return j
        alive = me.alive()
        if len(alive) == 1:
            return alive[0]
        samples = self.sample_foe_hands(v)
        R = tuple(self._normal(me.hand))

        def score(i: int) -> float:
            ch, hp = me.charas[i], me.hp[i]
            return sum(0.5 * (self.round_value(R, fh, v.distance, True, ch, hp, foe.current, foe.cur_hp)
                              + self.round_value(R, fh, v.distance, False, ch, hp, foe.current, foe.cur_hp))
                       for fh in samples) / len(samples)

        return max(alive, key=score)
