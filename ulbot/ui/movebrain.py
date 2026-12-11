"""移動階段的決策（依使用者指定的思考順序）。

1. 先打出抽牌卡，重讀手牌（由 bot 執行）。
2. 對每個活著的角色，評估這手牌在各距離的價值（能不能發動技能、能打多痛、會被打多痛）。
   別的角色明顯比較適合 → 選換角；換角視窗出現時距離已確定，再依實際距離決定換誰或不換。
3. 不換角 → 選期望價值最高的移動方式（方向 × 移動點數），出移動牌。
4. 出牌後觀察對手蓋了幾張牌（任務怪通常是移動牌），估計最後距離；
   移動點數不夠對抗時收回移動牌，改在「換角」與「停留回血」之間選。

對手（原版 CPU AI）的移動是機率模型（foemodel）：從牌庫抽樣它的手牌，套 CPU 規則
（有移動牌就全出；劍點數多就前進，否則後退），只留「出牌張數 = 對手實際蓋的張數」的樣本。
每個選項依各最後距離的機率加權；在某個距離的威脅只用「會走到那個距離」的手牌去算
（會前進到近距離的對手，手上多半是劍）。
"""
from __future__ import annotations

import os
from functools import lru_cache

import cv2

from . import brain as B
from . import foemodel as FM
from . import sim
from ..data import ARW, DEF, MOVE, SWD


PREFER = int(os.environ.get("ULBOT_PREFER", "0") or 0)


def count_backs(im) -> int:
    """對手蓋在桌上的牌數（上方中央的牌背）。"""
    band = im[92:166, 120:640]
    hsv = cv2.cvtColor(band, cv2.COLOR_BGR2HSV)
    col = ((hsv[..., 0] > 100) & (hsv[..., 0] < 125) & (hsv[..., 1] > 60) & (hsv[..., 2] > 60)).mean(0) > 0.35
    n, i = 0, 0
    while i < len(col):
        if col[i]:
            j = i
            while j < len(col) and col[j]:
                j += 1
            if j - i >= 30:
                n += max(1, round((j - i) / 54))
            i = j
        else:
            i += 1
    return n


FOE_HANDS = 12          # 精算對手攻擊時抽樣的手牌組數（固定種子：各選項比較的是同一批手牌）
FOE_SAMPLES = 3         # 每組手牌的擲骰取樣次數
FIRST_STRIKE = 0.5      # 我方先攻的機率（移動點數比大小，事前不知道）：先攻又擊倒時，對手打不到我
DEATH = 6.0             # 角色被打倒的額外代價（以 HP 計）：之後的戰鬥都少一名角色（和 brain._exact_choice 一致）


@lru_cache(maxsize=4)
def _cpu_attack_pts(d: int) -> float:
    """CPU 在距離 d 平均丟出的攻擊牌點數（從牌庫分布抽樣）。"""
    hands = FM.sample_hands(2000, seed=7)
    return sum(sum((c["down"] if fl else c["up"])[1] for c, fl in FM.attack_plays(h, d)) for h in hands) / len(hands)


def foe_threat(foe: dict | None, me: dict, d: int, sealed: float = 0.0, def_pts: float | None = None) -> float:
    """對手在距離 d 對這個角色的威脅（預期傷害，粗估；沒辦法精算時才用）：
    基本攻擊 + CPU 平均丟出的攻擊牌點數 + 該距離可用的攻擊技能，減去我方防禦（def_pts：含防禦牌，預設只算基本防禦）。
    sealed：對手被封印的機率（封印時技能發不出來）。"""
    if not foe:
        return 1.0
    pts = foe["atk"] + _cpu_attack_pts(d)
    for f in foe["feats"] if sealed < 1.0 else []:
        if f["phase"] == "attack" and d in f["dists"]:
            pts += 0.6 * (1.0 - sealed) * B.feat_bonus(f, 3)
    return max(0.0, (pts - (me["def"] if def_pts is None else def_pts)) / 3.0)


def foe_attack(me: dict, foe: dict, d: int, def_plays: list, my_hp, foe_hp, move_plays: list,
               hands: list | None = None) -> dict | None:
    """用引擎精算對手在距離 d 的攻擊：對手的手牌從牌庫抽樣，依 CPU 規則丟出攻擊牌，
    我方用 def_plays 防守。回傳 {dmg（我方預期掉的 HP）, dead（被打倒的機率）}；引擎不支援時回傳 None。

    hands：指定對手的手牌（例如只取「會移動到 d」的那些）；預設從牌庫抽 FOE_HANDS 組。"""
    hands = FM.sample_hands(FOE_HANDS) if hands is None else hands
    if not hands:
        return None
    dplays = [x for x in (sim.face_card(c, fl) for c, fl in def_plays) if x]
    dmg = dead = 0.0
    for i, h in enumerate(hands):
        fplays = [x for x in (sim.face_card(c, fl) for c, fl in FM.attack_plays(h, d)) if x]
        if not fplays:                        # 這個距離沒有能用的攻擊牌：CPU 不出牌，打不到
            continue
        try:
            r = sim.simulate_phase(me["id"], foe["id"], d, False, dplays, fplays, my_hp, foe_hp,
                                   samples=FOE_SAMPLES, seed=1 + FOE_SAMPLES * i, my_move_plays=move_plays,
                                   strata=(FOE_SAMPLES * i, FOE_SAMPLES * len(hands)))   # 所有手牌合起來是一組分層取樣
        except Exception:  # noqa: BLE001
            return None
        dmg -= r["my_dhp"]
        dead += r["dead"]
    return {"dmg": dmg / len(hands), "dead": dead / len(hands)}


def chara_value(me: dict, foe: dict | None, d: int, cards: list, my_hp, foe_hp, exact: bool = True,
                move_plays: list | None = None, foe_hands: list | None = None) -> dict:
    """角色 me 拿這手牌在距離 d 的價值 = 我方攻擊的預期收益 − 對手攻擊的預期傷害（含被打倒的代價）。

    對手的攻擊用引擎精算：從牌庫抽樣對手手牌、依 CPU 規則出牌，我方用攻擊後剩下的牌防守（foe_attack）。
    foe_hands：指定對手可能的手牌（預設從牌庫抽樣）。

    move_plays：移動階段要出的牌（含移動技能的條件牌）。精算時放進引擎的移動階段，
    技能效果（棍術、封印等）會反映在攻擊結果與對手威脅上。"""
    st = {"hand": cards, "dist": d}
    lite = dict(me, _nokeep=1)
    a = B.choose_battle(st, lite, "attack", True, None)
    atk_val, feats = a["pts"] / 3.0 - (foe["def"] / 3.0 if foe else 1.5), list(a["feats"])
    sealed, kill = 0.0, 0.0
    mplays = [x for x in (sim.face_card(c, fl) for c, fl in (move_plays or [])) if x]
    if exact and foe and "id" in me and (a["plays"] or mplays):
        try:
            plays = [x for x in (sim.face_card(c, fl) for c, fl in a["plays"]) if x]
            r = sim.simulate_phase(me["id"], foe["id"], d, True, plays, [], my_hp, foe_hp, samples=12,
                                   my_move_plays=mplays)
            if a["plays"]:
                atk_val = -r["foe_dhp"] + r["my_dhp"] + 2.0 * r["kill"]
                kill = r["kill"]
            sealed = r.get("foe_sealed", 0.0)
        except Exception:  # noqa: BLE001
            pass
    if not a["plays"]:
        atk_val = 0.0
    used = {id(c) for c, _ in a["plays"]}
    rest = [c for c in cards if id(c) not in used]
    dv = B.choose_battle({"hand": rest, "dist": d}, lite, "defense", True, None)
    fa = foe_attack(me, foe, d, dv["plays"], my_hp, foe_hp, mplays, foe_hands) if exact and foe and "id" in me else None
    if fa is not None:
        threat, dead = fa["dmg"], fa["dead"]
    else:
        threat = foe_threat(foe, me, d, sealed, def_pts=dv["pts"])
        dead = 1.0 if my_hp is not None and my_hp <= threat * 1.5 + 1 else 0.0
    # 我方先攻又擊倒時，對手這回合打不到
    survive = 1.0 - FIRST_STRIKE * kill
    val = atk_val - survive * (threat + DEATH * dead)
    return {"value": val, "atk": atk_val, "threat": threat, "dead": dead, "sealed": sealed,
            "feats": feats + [f"(守){n}" for n in dv["feats"]]}


def movers(cards) -> list:
    return sorted([(v, i, flip) for i, c in enumerate(cards) for flip, (t, v) in B._faces(c) if t == MOVE and v > 0])


NO_MOVE_P = 0.63        # 決策時對手還沒蓋牌：之後也不蓋（不移動）的比例（實戰紀錄 12/19）
FOE_TURNS = 48          # 抽樣的對手回合數
LEFTOVER = 2            # 上回合攻擊後留在對手手上的牌數（用實戰紀錄的移動方向擬合）
MIN_P = 0.1             # 機率太小的最後距離不精算（其餘重新正規化）


@lru_cache(maxsize=64)
def foe_turns(foe_n: int, last_atk: str | None) -> tuple:
    """對手這回合可能的 (位移, 移動後的手牌)。foe_n：對手已經蓋的張數；last_atk：上回合對手攻擊用的類型。

    決策時對手還沒蓋牌（foe_n = 0）時，對手可能真的不動，也可能晚一點才蓋：依 NO_MOVE_P 混合。"""
    kw = {"last_atk": last_atk, "n_left": LEFTOVER} if last_atk else {}
    if foe_n > 0:
        return tuple(FM.sample_turn(FOE_TURNS, foe_n, seed=11, **kw))
    k0 = round(NO_MOVE_P * FOE_TURNS)
    return tuple(FM.sample_turn(k0, 0, seed=12, **kw) + FM.sample_turn(FOE_TURNS - k0, 1, seed=13, **kw))


def final_hands(d: int, mine: int, foe_n: int, last_atk: str | None = None) -> dict[int, list]:
    """我方位移 mine（<0 前進）之後，各最後距離 → 會走到那裡的對手手牌。"""
    out: dict[int, list] = {}
    for shift, rest in foe_turns(foe_n, last_atk):
        out.setdefault(int(min(3, max(1, d + mine + shift))), []).append(rest)
    return out or {int(min(3, max(1, d + mine))): []}


def dist_probs(d: int, mine: int, foe_n: int, last_atk: str | None = None) -> dict[int, float]:
    g = final_hands(d, mine, foe_n, last_atk)
    n = sum(len(v) for v in g.values()) or 1
    return {f: (len(v) / n if n else 1.0) for f, v in sorted(g.items())}


def likely_distance(d: int, dir_: str, mp: int, foe_n: int, last_atk: str | None = None) -> int:
    mine = {"forward": -mp, "back": mp}.get(dir_, 0)
    p = dist_probs(d, mine, foe_n, last_atk)
    return max(p, key=lambda f: (p[f], -abs(f - (d + mine))))


def expected_value(me: dict, foe: dict | None, d: int, mine: int, foe_n: int, last_atk: str | None,
                   cards: list, my_hp, foe_hp, exact: bool = True, move_plays: list | None = None) -> dict:
    """chara_value 依最後距離的機率加權。回傳的 detail 另含 probs（各最後距離的機率）。"""
    g = final_hands(d, mine, foe_n, last_atk)
    n = sum(len(v) for v in g.values())
    probs = {f: (len(v) / n if n else 1.0) for f, v in g.items()}
    keep = {f: p for f, p in probs.items() if p >= MIN_P} or probs
    z = sum(keep.values())
    out = {"value": 0.0, "atk": 0.0, "threat": 0.0, "dead": 0.0, "sealed": 0.0, "feats": []}
    best_p = -1.0
    for f, p in sorted(keep.items()):
        w = p / z
        cv = chara_value(me, foe, f, cards, my_hp, foe_hp, exact, move_plays=move_plays,
                         foe_hands=g[f][:FOE_HANDS] or None)
        for k in ("value", "atk", "threat", "dead", "sealed"):
            out[k] += w * cv[k]
        if p > best_p:
            best_p, out["feats"] = p, cv["feats"]
    out["probs"] = {f: round(p, 2) for f, p in sorted(probs.items())}
    return out


def hp_preserve(me_hp, me_max, r_hp, r_max) -> float:
    """HP 在任務中延續：目前角色血量偏低、後備比較健康時，換角的加分（分攤傷害、避免主力被打倒）。"""
    if not me_hp or not me_max or not r_hp or not r_max:
        return 0.0
    mine, theirs = me_hp / me_max, r_hp / r_max
    if mine > 0.5:
        return 0.0
    return 2.5 * max(0.0, theirs - mine)


def stay_heal(st: dict, dir_: str) -> float:
    """停留會回 1 HP。血越少，這 1 HP 越重要（HP 在任務中延續）。"""
    hp, mx = st.get("my_hp"), st.get("my_max")
    if dir_ != "stay" or not hp or not mx or hp >= mx:
        return 0.0
    return 0.35 + 0.9 * (1.0 - hp / mx)


CHANGE_MARGIN = 1.0    # 換角要比移動 / 停留好這麼多才換（估值有誤差，避免來回換）


def change_margin(st: dict, move_dir: str | None) -> float:
    """換角的門檻。滿血時停留回不了血：不打算移動的話，停留本身沒有好處，
    直接比換上的角色在這個距離是不是比較好（換角分數裡已經扣了 0.3）。"""
    hp, mx = st.get("my_hp"), st.get("my_max")
    if move_dir == "stay" and hp and mx and hp >= mx:
        return 0.0
    return CHANGE_MARGIN


def plan_move(st: dict, me: dict, foe: dict | None, reserves: list[dict], exact: bool = True,
              foe_n: int = 0, last_atk: str | None = None) -> dict:
    """reserves：[{slot, hp, chara(dict 或 None)}]（活著的後備）。回傳決策與各選項分數。

    foe_n：對手已經蓋在桌上的牌數；last_atk：上回合對手攻擊用的類型（"SWD"/"ARW"，不知道就 None）。
    選項 = 停留，或往前 / 往後出 1、2、… 張移動牌（由小到大）。每個選項依對手位移的機率分布，
    以各最後距離的價值加權（expected_value）；target 是最可能的最後距離。
    """
    d = st["dist"] or 2
    cards = [c for c in st["hand"] if not B.is_util(c)]
    mv = movers(cards)
    mfeats = [f for f in me["feats"] if f["phase"] == "move" and d in f["dists"]]
    actions = [("stay", 0, {})]
    for dir_ in ("forward", "back"):
        used, got, last_probs = {}, 0, dist_probs(d, 0, foe_n, last_atk)
        for v, i, flip in mv:
            if i in used:
                continue
            used[i] = flip
            got += v
            probs = dist_probs(d, got if dir_ == "back" else -got, foe_n, last_atk)
            if probs == last_probs:          # 多出的移動點數改變不了結果（已經頂到邊界）
                continue
            actions.append((dir_, got, dict(used)))
            last_probs = probs
    options = []
    for dir_, got, used in actions:
        mine = {"forward": -got, "back": got}.get(dir_, 0)
        target = likely_distance(d, dir_, got, foe_n, last_atk)
        rest = [c for i, c in enumerate(cards) if i not in used]
        fplay, fnames = [], []
        for f in mfeats:
            found = B_find_feat(f, d, rest, [(MOVE, v) for v, i, _ in mv if i in used], me, target)
            if found:
                fplay, fnames = found, [f["name"]]
                break
        for use_feat in ([False, True] if fplay else [False]):
            rem = [c for c in rest if not use_feat or all(c is not p for p, _ in fplay)]
            mplays = [(cards[i], fl) for i, fl in used.items()] + (fplay if use_feat else [])
            cv = expected_value(me, foe, d, mine, foe_n, last_atk, rem, st.get("my_hp"), st.get("foe_hp"), exact,
                                move_plays=mplays)
            # 移動技能的效果：精算時已經由引擎反映在攻擊與威脅上，只加一點點；沒有精算才用固定加分
            feat_bonus = (0.3 if exact and "id" in me else 1.5) if use_feat else 0.0
            score = cv["value"] + feat_bonus + stay_heal(st, dir_) - 0.1 * len(used)
            options.append({"kind": "move", "target": target, "score": score, "mp": got, "dir": dir_,
                            "plays": [(cards[i], fl) for i, fl in used.items()] + (fplay if use_feat else []),
                            "move_plays": [(cards[i], fl) for i, fl in used.items()],
                            "feat_plays": fplay if use_feat else [],
                            "feats": (fnames if use_feat else []) + cv["feats"], "detail": cv})
    best_move = max(options, key=lambda o: o["score"]) if options else None
    # 換角：換上的角色在對手位移後的距離作戰（換角時我方不移動）
    changes = []
    for r in reserves:
        if not r.get("chara") or not r.get("hp"):
            continue
        cv = expected_value(r["chara"], foe, d, 0, foe_n, last_atk, cards, r["hp"], st.get("foe_hp"), exact)
        bias = 50.0 if PREFER and r["chara"].get("id") == PREFER else 0.0     # 測試用：ULBOT_PREFER=<角色卡 id> 強制換上
        keep = hp_preserve(st.get("my_hp"), st.get("my_max") or me.get("hp"), r["hp"], r["chara"].get("hp"))
        changes.append({"kind": "change", "slot": r["slot"], "name": r["chara"]["name"],
                        "score": cv["value"] - 0.3 + keep + bias, "hp_bonus": round(keep, 2),
                        "target": likely_distance(d, "stay", 0, foe_n, last_atk), "feats": cv["feats"], "detail": cv})
    best_change = max(changes, key=lambda o: o["score"]) if changes else None
    choice = best_move
    if best_change and (best_move is None or best_change["score"] > best_move["score"] + change_margin(st, best_move["dir"])):
        choice = best_change
    return {"choice": choice, "moves": options, "changes": changes, "dist": d,
            "stay_probs": dist_probs(d, 0, foe_n, last_atk)}


def B_find_feat(f, d, rest, extra_faces, me=None, target=None):
    """湊出技能條件的牌組合。挑「最便宜」的：拿掉後對之後的價值損失最小，
    且盡量不用到移動後攻擊要用的牌（目標距離的攻擊類型）。同樣便宜時用張數少的。"""
    import itertools
    keep = B.keep_values(rest, me) if me else {id(c): 0.0 for c in rest}
    atk_t = (SWD if target == 1 else ARW) if target else None

    def atk_pts(cards):          # 移動後這回合攻擊能用的點數（同一階段有上限，超過的重複牌不算）
        return min(B.POINT_CAP, sum(max((v for _, (t, v) in B._faces(c) if t == atk_t), default=0) for c in cards))
    full = atk_pts(rest) if atk_t is not None else 0
    best = None
    for k in (1, 2, 3):
        for idxs in itertools.combinations(range(len(rest)), k):
            for fl in itertools.product(*[B._faces(rest[i]) for i in idxs]):
                if not f["pred"](d, [x[1] for x in fl] + list(extra_faces)):
                    continue
                cost = 0.05 * k + sum(keep.get(id(rest[i]), 0.0) for i in idxs)
                if atk_t is not None:
                    left = [c for j, c in enumerate(rest) if j not in idxs]
                    cost += (full - atk_pts(left)) / 3.0
                if best is None or cost < best[0]:
                    best = (cost, [(rest[i], x[0]) for i, x in zip(idxs, fl)])
    return best[1] if best else None
