"""擲骰的精確機率：每點攻擊/防禦擲一顆骰，rand(6) > 3 成功（機率 1/3）。

傷害 = 攻方成功數 − 守方成功數（≤0 不扣血）。
"""
from __future__ import annotations

from functools import lru_cache
from math import comb

P_HIT = 1 / 3


@lru_cache(maxsize=None)
def binom(n: int) -> tuple[float, ...]:
    return tuple(comb(n, k) * P_HIT**k * (1 - P_HIT) ** (n - k) for k in range(n + 1))


@lru_cache(maxsize=None)
def damage_dist(atk: int, dfn: int) -> tuple[float, ...]:
    """回傳 P(傷害 = k)，k = 0..atk。"""
    atk, dfn = max(atk, 0), max(dfn, 0)
    out = [0.0] * (atk + 1)
    for a, pa in enumerate(binom(atk)):
        for d, pd in enumerate(binom(dfn)):
            out[max(a - d, 0)] += pa * pd
    return tuple(out)


@lru_cache(maxsize=None)
def expected_damage(atk: int, dfn: int, cap: int = 99) -> float:
    """期望傷害，傷害上限 cap（目標剩餘 HP）。"""
    return sum(min(k, cap) * p for k, p in enumerate(damage_dist(atk, dfn)))


@lru_cache(maxsize=None)
def kill_prob(atk: int, dfn: int, hp: int) -> float:
    if hp <= 0:
        return 1.0
    return sum(p for k, p in enumerate(damage_dist(atk, dfn)) if k >= hp)
