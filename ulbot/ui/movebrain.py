"""移動階段的決策（依使用者指定的思考順序）。

1. 先打出抽牌卡，重讀手牌（由 bot 執行）。
2. 對每個活著的角色，評估這手牌在各距離的價值（能不能發動技能、能打多痛、會被打多痛）。
   別的角色明顯比較適合 → 選換角；換角視窗出現時距離已確定，再依實際距離決定換誰或不換。
3. 不換角 → 選對自己有利（或讓對手不利）、且當前角色能開技能的目標距離，出移動牌。
4. 出牌後觀察對手蓋了幾張牌（任務怪通常是移動牌），估計最後距離；
   移動點數不夠對抗時收回移動牌，改在「換角」與「停留回血」之間選。
"""
from __future__ import annotations

import os

import cv2
import numpy as np

from . import brain as B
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


def foe_threat(foe: dict | None, me: dict, d: int, sealed: float = 0.0) -> float:
    """對手在距離 d 對這個角色的威脅（預期傷害，粗估）：基本攻擊 + 該距離可用的攻擊技能。
    sealed：對手被封印的機率（封印時技能發不出來）。"""
    if not foe:
        return 1.0
    pts = foe["atk"] + 4.0
    for f in foe["feats"] if sealed < 1.0 else []:
        if f["phase"] == "attack" and d in f["dists"]:
            pts += 0.6 * (1.0 - sealed) * B.feat_bonus(f, 3)
    return max(0.0, (pts - me["def"] - 2.0) / 3.0)


def foe_pref_distance(foe: dict | None, me: dict) -> int:
    if not foe:
        return 1
    return max((1, 2, 3), key=lambda d: (foe_threat(foe, me, d), -d))


def chara_value(me: dict, foe: dict | None, d: int, cards: list, my_hp, foe_hp, exact: bool = True,
                move_plays: list | None = None) -> dict:
    """角色 me 拿這手牌在距離 d 的價值 = 我方攻擊的預期收益 − 對手的威脅 + 防守技能的緩解。

    move_plays：移動階段要出的牌（含移動技能的條件牌）。精算時放進引擎的移動階段，
    技能效果（棍術、封印等）會反映在攻擊結果與對手威脅上。"""
    st = {"hand": cards, "dist": d}
    lite = dict(me, _nokeep=1)
    a = B.choose_battle(st, lite, "attack", True, None)
    atk_val, feats = a["pts"] / 3.0 - (foe["def"] / 3.0 if foe else 1.5), list(a["feats"])
    sealed = 0.0
    mplays = [x for x in (sim.face_card(c, fl) for c, fl in (move_plays or [])) if x]
    if exact and foe and "id" in me and (a["plays"] or mplays):
        try:
            plays = [x for x in (sim.face_card(c, fl) for c, fl in a["plays"]) if x]
            r = sim.simulate_phase(me["id"], foe["id"], d, True, plays, [], my_hp, foe_hp, samples=12,
                                   my_move_plays=mplays)
            if a["plays"]:
                atk_val = -r["foe_dhp"] + r["my_dhp"] + 2.0 * r["kill"]
            sealed = r.get("foe_sealed", 0.0)
        except Exception:  # noqa: BLE001
            pass
    if not a["plays"]:
        atk_val = 0.0
    used = {id(c) for c, _ in a["plays"]}
    rest = [c for c in cards if id(c) not in used]
    dv = B.choose_battle({"hand": rest, "dist": d}, lite, "defense", True, None)
    threat = foe_threat(foe, me, d, sealed)
    mitig = min(threat, max(0.0, (dv["pts"] - me["def"]) / 3.0))
    val = atk_val - threat + mitig
    if my_hp is not None and my_hp <= threat * 1.5 + 1:
        val -= 2.5                                    # 很可能被打死
    return {"value": val, "atk": atk_val, "threat": threat, "sealed": sealed,
            "feats": feats + [f"(守){n}" for n in dv["feats"]]}


def movers(cards) -> list:
    return sorted([(v, i, flip) for i, c in enumerate(cards) for flip, (t, v) in B._faces(c) if t == MOVE and v > 0])


def foe_shift(d: int, foe_n: int, foe_pref: int, hist: list | None) -> int:
    """對手這回合預計的位移（不含我方）：用 predict_distance 以「我方停留」反推。"""
    return predict_distance(d, "stay", 0, foe_n, foe_pref, hist) - d if foe_n else 0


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


def plan_move(st: dict, me: dict, foe: dict | None, reserves: list[dict], exact: bool = True,
              foe_n: int = 0, foe_pref: int | None = None, hist: list | None = None) -> dict:
    """reserves：[{slot, hp, chara(dict 或 None)}]（活著的後備）。回傳決策與各選項分數。

    foe_n / foe_pref / hist：對手已經蓋在桌上的牌數、偏好距離、過去的移動紀錄。對手在移動階段先出牌，
    所以決策時就能估計對手的位移；每個選項都以「我方移動 + 對手位移」後的最後距離來評估，
    並且出足夠的移動點數去抵銷對手（不夠就不列入）。
    """
    d = st["dist"] or 2
    cards = [c for c in st["hand"] if not B.is_util(c)]
    hurt = (st.get("my_hp") or 99) < (st.get("my_max") or 0)
    mv = movers(cards)
    pref = foe_pref if foe_pref is not None else foe_pref_distance(foe, me)
    mfeats = [f for f in me["feats"] if f["phase"] == "move" and d in f["dists"]]
    options = []
    seen = set()
    for target in (1, 2, 3):
        # 最少要出多少移動點數，才能在對手預計的位移之後停在 target
        best_used = None
        for dir_ in ("stay", "forward", "back"):
            used, got = {}, 0
            for v, i, flip in ([] if dir_ == "stay" else mv) + [(None, None, None)]:
                final = predict_distance(d, dir_, got, foe_n, pref, hist) if foe_n else int(min(3, max(1, d + {"forward": -got, "back": got}.get(dir_, 0))))
                if final == target and (dir_ == "stay" or got > 0):
                    if best_used is None or got < best_used[1]:
                        best_used = (dir_, got, dict(used))
                    break
                if v is None:
                    break
                if i not in used:
                    used[i] = flip
                    got += v
        if best_used is None:
            continue
        dir_, got, used = best_used
        key = (target, dir_)
        if key in seen:
            continue
        seen.add(key)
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
            cv = chara_value(me, foe, target, rem, st.get("my_hp"), st.get("foe_hp"), exact, move_plays=mplays)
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
    d_change = int(min(3, max(1, d + foe_shift(d, foe_n, pref, hist))))
    changes = []
    for r in reserves:
        if not r.get("chara") or not r.get("hp"):
            continue
        cv = chara_value(r["chara"], foe, d_change, cards, r["hp"], st.get("foe_hp"), exact)
        bias = 50.0 if PREFER and r["chara"].get("id") == PREFER else 0.0     # 測試用：ULBOT_PREFER=<角色卡 id> 強制換上
        keep = hp_preserve(st.get("my_hp"), st.get("my_max") or me.get("hp"), r["hp"], r["chara"].get("hp"))
        changes.append({"kind": "change", "slot": r["slot"], "name": r["chara"]["name"],
                        "score": cv["value"] - 0.3 + keep + bias, "hp_bonus": round(keep, 2), "target": d_change,
                        "feats": cv["feats"], "detail": cv})
    best_change = max(changes, key=lambda o: o["score"]) if changes else None
    choice = best_move
    if best_change and (best_move is None or best_change["score"] > best_move["score"] + 1.0):
        choice = best_change
    return {"choice": choice, "moves": options, "changes": changes, "dist": d, "foe_shift": d_change - d}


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


def predict_distance(d: int, my_dir: str, my_mp: int, foe_cards: int, foe_pref: int, hist: list | None = None) -> int:
    """依對手蓋牌張數估計移動後的距離。

    hist：這個對手之前幾回合實際的移動 [(蓋牌張數, 位移)]（位移 <0 靠近、>0 遠離），由 bot 從結算後的距離反推。
    有紀錄就用紀錄（方向取平均、每張牌的點數取平均）；沒有才用技能資料猜的偏好距離，每張牌估 1.5 點。
    """
    mine = {"forward": -my_mp, "back": my_mp}.get(my_dir, 0)
    if foe_cards <= 0:
        return int(min(3, max(1, d + mine)))
    seen = [(n, mv) for n, mv in (hist or []) if n > 0]
    if seen:
        per = sum(abs(mv) / n for n, mv in seen) / len(seen)
        mean = sum(mv for _, mv in seen) / len(seen)
        foe = int(round(per * foe_cards)) * (1 if mean > 0.25 else -1 if mean < -0.25 else 0)
    else:
        foe_mp = int(round(1.5 * foe_cards))
        foe = -foe_mp if foe_pref < d else (foe_mp if foe_pref > d else 0)
        if foe_pref == d:                      # 對手想維持距離：只會抵消我的移動
            foe = -mine if abs(mine) <= foe_mp else -int(np.sign(mine)) * foe_mp
    return int(min(3, max(1, d + mine + foe)))
