"""技能發動條件解析（對應 model/feat.rb 的 COND_DIST / COND_CARD）。

條件字串格式：「距離:卡片條件」，例如 "LM:A2+"、"S:D2+,E2+"、"LMS:W*3"。
判斷對象是「桌上朝上那一面」的 (type, value) 列表。
"""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Callable, Sequence

from .data import ARW, DEF, MOVE, SPC, SWD

Face = tuple[int, int]
Pred = Callable[[int, Sequence[Face]], bool]

LETTER = {"S": SWD, "A": ARW, "E": SPC, "D": DEF, "M": MOVE}
_TOKEN = re.compile(
    r"\[(?P<set>[SAEDM]+)\](?P<sv>\d)\+"
    r"|W\*(?P<wn>\d)"
    r"|(?P<t>[SAEDMW])(?P<v>\d)(?P<op>[+\-=])?(?:\*(?P<n>\d))?"
)


def _sum(faces: Sequence[Face], types) -> int:
    return sum(v for t, v in faces if t in types)


def _parse_token(m: re.Match) -> tuple[Pred | None, bool]:
    """回傳 (判斷函式, 是否完整支援)。"""
    if m.group("set"):
        types = {LETTER[c] for c in m.group("set")}
        need = int(m.group("sv"))
        return (lambda d, f: _sum(f, types) >= need), True
    if m.group("wn"):
        need = int(m.group("wn"))
        return (lambda d, f: len(f) >= need), True
    letter, v, op, n = m.group("t"), int(m.group("v")), m.group("op"), int(m.group("n") or 1)
    if letter == "W":
        return (lambda d, f: sum(1 for _, x in f if x == v) >= n), op is None
    t = LETTER[letter]
    if v == 0:
        return (lambda d, f: _sum(f, {t}) == 0), True
    if op == "+":
        return (lambda d, f: _sum(f, {t}) >= v), True
    if op == "-":
        return (lambda d, f: _sum(f, {t}) <= v), True
    # 指定數值（可指定張數），"=" 也當作指定數值處理
    return (lambda d, f: sum(1 for tt, x in f if tt == t and x == v) >= n), op != "="


@lru_cache(maxsize=None)
def compile_condition(cond: str) -> tuple[frozenset[int], Pred, bool]:
    """回傳 (可發動距離, 卡片條件判斷, 是否完整支援)。"""
    dists = frozenset({1, 2, 3})
    body = cond
    if ":" in cond:
        dpart, body = cond.split(":", 1)
        dists = frozenset({"S": 1, "M": 2, "L": 3}[c] for c in dpart if c in "SML")
    preds: list[Pred] = []
    supported = True
    consumed = 0
    wild_min: list[int] = []
    for m in _TOKEN.finditer(body):
        if m.group("t") == "W" and m.group("op") == "+":
            # Revive 新增的形式「W<n>+」：任意種類、數值 n 以上的牌（各門檻要由不同的牌滿足，見下方）
            wild_min += [int(m.group("v"))] * int(m.group("n") or 1)
            consumed += len(m.group(0))
            continue
        p, ok = _parse_token(m)
        supported &= ok
        consumed += len(m.group(0))
        if p:
            preds.append(p)
    if consumed < len(body.replace(",", "").replace(" ", "")):
        supported = False
    if wild_min:
        need = sorted(wild_min, reverse=True)

        def wild(d, f, need=need):
            vals = sorted((v for _, v in f), reverse=True)
            return len(vals) >= len(need) and all(v >= n for v, n in zip(vals, need))
        preds.append(wild)

    def pred(distance: int, faces: Sequence[Face]) -> bool:
        return all(p(distance, faces) for p in preds)

    return dists, pred, supported


def feat_active(feat, distance: int, faces: Sequence[Face]) -> bool:
    dists, pred, _ = compile_condition(feat.condition)
    return distance in dists and pred(distance, faces)
