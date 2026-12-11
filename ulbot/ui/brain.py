"""過渡用決策（規則 + 技能條件窮舉）。之後由 ulbot/engine 的精確模擬取代評分部分。

輸入 perception.read_state 的狀態 + 隊伍設定，輸出要出的牌（含是否翻面）與移動方向。
技能條件直接取自原版資料（docs/chara_feats_tcn.csv），所以任何角色都適用。
"""
from __future__ import annotations

import csv
import itertools
import re
from functools import lru_cache
from pathlib import Path

from ..data import ARW, DEF, MOVE, SPC, SWD
from ..feats import compile_condition

CSV = Path(__file__).resolve().parents[2] / "docs" / "chara_feats_tcn.csv"
T = {"SWD": SWD, "ARW": ARW, "DEF": DEF, "MOVE": MOVE, "SPC": SPC}
PHASE_TAG = {"move": "移動", "attack": "攻撃", "defense": "防御"}


@lru_cache(maxsize=None)
def _revive_tables():
    import json
    d = Path(__file__).resolve().parents[2] / "data" / "revive"
    try:
        cards = {c["id"]: c for c in json.loads((d / "CharaCards.json").read_text(encoding="utf-8"))}
        feats = {f["id"]: f for f in json.loads((d / "Feats.json").read_text(encoding="utf-8"))}
    except OSError:
        return {}, {}
    return cards, feats


def _chara_revive(card_id: int) -> dict | None:
    """用遊戲內建的資料（Revive 版）組出角色：數值、技能組合、發動條件都以遊戲為準。"""
    from ..engine import db
    cards, gfeats = _revive_tables()
    c = cards.get(card_id)
    if not c:
        return None
    db.use_revive()                             # 先切到 Revive 資料：原版沒有的角色卡（例如 771–780）這時才查得到
    row = db.get("CharaCards", card_id)
    if row is None:
        return None
    conds = db.feat_conditions()
    info = {"id": card_id, "name": row.get("name_tcn") or row.get("name"), "hp": c["hp"], "atk": c["atk"], "def": c["def"]}
    feats = []
    for fid in c.get("skill") or []:
        g = gfeats.get(fid)
        if not g:
            continue
        if fid in conds:
            cond, pw = conds[fid]["cond"] or "", conds[fid]["pow"] or 0
        else:                                   # 引擎沒有的新技能：只用遊戲的距離條件，卡片條件視為不支援
            cond, pw = "".join("SML"[d] for d in g["distance"]) + ":", 0
        dists, pred, ok = compile_condition(cond)
        feats.append({"name": g["name_tcn"], "phase": ("attack", "defense", "move")[g["phase"]], "dists": dists, "pred": pred,
                      "ok": ok and fid in conds, "pow": int(pw), "desc": (g.get("caption_tcn") or "").replace("\n", " "),
                      "id": fid})
    info["feats"] = feats
    return info


@lru_cache(maxsize=None)
def chara(card_id: int) -> dict:
    r = _chara_revive(card_id)
    if r:
        return r
    feats, info = [], None
    with open(CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if int(r["chara_card_id"]) != card_id:
                continue
            info = {"id": card_id, "name": r["名稱"], "hp": int(r["HP"]), "atk": int(r["ATK"]), "def": int(r["DEF"])}
            desc = r["說明"]
            ph = next((k for k, tag in PHASE_TAG.items() if desc.startswith(f"[{tag}:")), None)
            dists, pred, ok = compile_condition(r["條件"])
            feats.append({"name": r["技能"], "phase": ph, "dists": dists, "pred": pred, "ok": ok,
                          "pow": int(r["pow"] or 0), "desc": desc})
    assert info, f"chara {card_id} not found"
    info["feats"] = feats
    return info


def feat_bonus(f: dict, n_cards: int) -> float:
    """技能的大約價值（以攻防點數計）。"""
    d = f["desc"]
    if "ATK=" in d:                      # 例如蝶舞：ATK = 張數×4
        return min(16, n_cards * 4)
    v = float(max(3, min(12, f["pow"])))
    if any(k in d for k in ("直接傷害", "封印", "回復", "狀態")):
        v += 3
    return v


_AILMENT = re.compile(r"中毒|猛毒|毒｣|麻痺|暈眩|封印|自壞|恐怖|咒縛|詛咒|斷絕|能力降低|能力低下|ATK-|DEF-|MOV-|異常(?!數|總數)|負面")


def inflicts_ailment(ch: dict | None, on_self: bool = False) -> bool:
    """這個角色的技能會不會給人負面狀態（看技能說明）。on_self：只看會加在自己身上的。
    寧可多判：誤判成「會」只是多留一張聖水；辨識不到角色也當作會。"""
    if ch is None:
        return True
    for f in ch.get("feats") or []:
        for clause in re.split(r"[。･\s]+", f.get("desc") or ""):
            if "解除" in clause or not _AILMENT.search(clause):
                continue
            if not on_self or "自身" in clause or "自己" in clause:
                return True
    return False


UTIL = ("DRAW", "HEAL", "CURE", "BREAK")


def is_util(card) -> bool:
    """不屬於攻防 / 移動點數的功能牌（抽牌、補血、解除異常、讓對手棄牌、未知事件卡）：由移動階段另外處理。"""
    e = card.get("event") or ""
    return e in UTIL or e.startswith("EVT?")


def _faces(card) -> list[tuple[bool, tuple[int, int]]]:
    """可用的面：[(是否翻面, (type, value))]。"""
    out = []
    t, v = card["up"]
    if t in T:
        out.append((False, (T[t], v)))
    if card["down"]:
        t, v = card["down"]
        if t in T:
            out.append((True, (T[t], v)))
    return out


EXACT_SAMPLES = 34     # 引擎精算每個候選的取樣次數（擲骰用分層取樣，34 次的誤差比純亂數 200 次還小）
FUTURE = 0.6           # 未來價值的折扣（距離、抽牌都不確定，現在能打出的效果優先）
FUTURE_DEF = 0.35      # 防守時再打折：現在少受的傷害是確定的（HP 在任務中延續），留著的盾牌之後不一定用得上
DRAW_VALUE = 0.3      # 多抽一張新牌的平均價值
HAND_REFILL = 5        # 每回合補到 5 張
POINT_CAP = 9          # 同一階段用得到的點數上限（超過就是重複）


def _feat_ok(f, d, cards, max_k: int = 4) -> bool:
    """手牌中是否存在（最多 max_k 張的）組合能滿足技能條件。"""
    faces_all = [_faces(c) for c in cards]
    idx = [i for i, fs in enumerate(faces_all) if fs]
    for k in range(1, min(max_k, len(idx)) + 1):
        for comb in itertools.combinations(idx, k):
            for fl in itertools.product(*[faces_all[i] for i in comb]):
                if f["pred"](d, [x[1] for x in fl]):
                    return True
    return False


def hand_value(cards, me) -> float:
    """手牌對之後回合的價值：各距離的攻防點數（有上限，重複的牌不加分）＋ 可發動的技能。

    沒有任何攻擊牌就打不出基本攻擊力，所以「至少留一張能攻擊的牌」另外加分。
    距離可以靠移動選擇，所以取「最好的距離」與「平均」各半。
    """
    vals = []
    for d in (1, 2, 3):
        atk_t = SWD if d == 1 else ARW
        atk = sum(max((v for _, (t, v) in _faces(c) if t == atk_t), default=0) for c in cards)
        dfn = sum(max((v for _, (t, v) in _faces(c) if t == DEF), default=0) for c in cards)
        val = min(atk, POINT_CAP) / 3.0 + 0.7 * min(dfn, POINT_CAP) / 3.0
        if atk > 0:
            val += 0.5 * me.get("atk", 6) / 3.0
        for f in me["feats"]:
            if f["phase"] and d in f["dists"] and _feat_ok(f, d, cards):
                val += (feat_bonus(f, 3) / 3.0) * (1.0 if f["phase"] == "attack" else 0.7)
        vals.append(val)
    mv = sum(max((v for _, (t, v) in _faces(c) if t == MOVE), default=0) for c in cards)
    return 0.5 * max(vals) + 0.5 * sum(vals) / 3 + 0.12 * min(mv, 3)


# 留牌價值：主要看牌面「大小 × 種類」，技能條件只算一小部分（下回合會補牌，未必缺這張）。
TYPE_KEEP = {SWD: 0.8, ARW: 0.8, DEF: 0.55, MOVE: 0.6}      # 移動：額度內（3 點）的大牌值得留，超出的小牌打折
SPC_KEEP_FEAT, SPC_KEEP_NONE = 0.55, 0.12      # 特殊牌：角色有需要特殊牌的技能才有價值
FEAT_KEEP = 0.35                                 # 技能條件的邊際價值只算 35%
DUP_KEEP = 0.3                                   # 同類點數已經超過一個階段用得到的上限：重複的牌打折


def _feat_value(cards, me) -> float:
    vals = []
    for d in (1, 2, 3):
        v = 0.0
        for f in me["feats"]:
            if f["phase"] and d in f["dists"] and _feat_ok(f, d, cards):
                v += (feat_bonus(f, 3) / 3.0) * (1.0 if f["phase"] == "attack" else 0.7)
        vals.append(v)
    return 0.5 * max(vals) + 0.5 * sum(vals) / 3


def _uses_spc(me) -> bool:
    return any("4" in str(f.get("cond") or "") or "E" in str(f.get("cond") or "").split(":")[-1] for f in me["feats"])


def keep_values(cards, me) -> dict[int, float]:
    """每張牌留到之後回合的價值。key = id(card)。

    = 牌面價值（最好的那一面）+ 技能條件的邊際價值 × FEAT_KEEP。
    牌面價值：同種類的牌由大到小排，先佔一個階段用得到的點數額度（攻防 9、移動 3）的部分算全額，
    超出額度的部分打 DUP_KEEP 折 —— 所以大牌優先留、重複的小牌優先丟。
    """
    spc_kf = SPC_KEEP_FEAT if _uses_spc(me) else SPC_KEEP_NONE
    face_val = {id(c): 0.0 for c in cards}
    for t in (SWD, ARW, DEF, MOVE, SPC):
        kf = spc_kf if t == SPC else TYPE_KEEP.get(t, 0.1)
        cap = 3 if t == MOVE else POINT_CAP
        tv = sorted(((max((v for _, (tt, v) in _faces(c) if tt == t), default=0), c) for c in cards),
                    key=lambda x: -x[0])
        used = 0
        for v, c in tv:
            if v <= 0:
                continue
            full = min(v, max(0, cap - used))
            used += v
            face_val[id(c)] = max(face_val[id(c)], kf * (full + DUP_KEEP * (v - full)) / 3.0)
    feat_all = _feat_value(cards, me)
    return {id(c): face_val[id(c)] + FEAT_KEEP * max(0.0, feat_all - _feat_value([x for x in cards if x is not c], me))
            for c in cards}


def _draw_credit(n_hand: int, n_played: int) -> float:
    before = max(0, HAND_REFILL - n_hand)
    after = max(0, HAND_REFILL - (n_hand - n_played))
    return DRAW_VALUE * (after - before)


def choose_battle(state: dict, me: dict, phase: str, last_phase: bool, foe_pts: float | None, ctx: dict | None = None) -> dict:
    """攻擊/防守階段：窮舉每張牌（不出 / 正面 / 反面）。回傳 {plays:[(card, flip)], score, feats:[...], pts}。"""
    d = state["dist"] or 2
    cards = [c for c in state["hand"] if not is_util(c)]
    cards = sorted(cards, key=lambda c: -max((v for _, (_, v) in _faces(c)), default=0))[:9]
    valid = ({SWD} if d == 1 else {ARW}) if phase == "attack" else {DEF}
    other = {DEF} if phase == "attack" else ({SWD} if d == 1 else {ARW})
    feats = [f for f in me["feats"] if f["phase"] == phase and d in f["dists"]]
    base = me["atk"] if phase == "attack" else me["def"]
    opts = [[None] + _faces(c) for c in cards]
    keep = keep_values(cards, me) if "_nokeep" not in me else {id(c): 0.0 for c in cards}
    n_hand = len(state["hand"])
    best = {"plays": [], "score": -1e9, "feats": [], "pts": 0}
    groups: dict = {}                 # 引擎精算用的候選：每種（發動技能組合, 點數）留估值最高的一組
    for combo in itertools.product(*opts):
        faces = [o[1] for o in combo if o]
        pts = sum(v for t, v in faces if t in valid)
        act = [f for f in feats if f["pred"](d, faces)]
        fb = sum(feat_bonus(f, len(faces)) for f in act)
        if phase == "attack":
            total = (base + pts + fb) if (pts > 0 or act) else 0
            score = total / 3.0
        else:
            total = base + pts + fb
            cap = (foe_pts + 2) if foe_pts is not None else 99
            score = min(total, cap) / 3.0 + (0.6 * len(act))
        cost = 0.0
        for c, o in zip(cards, combo):
            if not o:
                continue
            if not last_phase:      # 這回合還有另一個攻防階段：別把之後要用的牌出掉
                cost += max((v for _, (t, v) in _faces(c) if t in other), default=0) / 3.0
            used_face = next((f for fl, f in _faces(c) if fl == o[0]), None)
            fut = FUTURE_DEF if (phase == "defense" and used_face and used_face[0] in valid) else FUTURE
            cost += fut * keep.get(id(c), 0.2)   # 之後回合的邊際價值（防守時真的拿來擋的盾牌再打折；純丟牌照常）
        score -= cost
        score += _draw_credit(n_hand, sum(1 for o in combo if o))   # 丟到 5 張以下，下回合可多抽
        if score > best["score"]:
            best = {"plays": [(c, o[0]) for c, o in zip(cards, combo) if o], "score": score,
                    "feats": [f["name"] for f in act], "pts": total}
        if ctx is not None:
            gk = (tuple(sorted(f["name"] for f in act)), int(pts))
            if gk not in groups or score > groups[gk][0]:
                side = score - (total / 3.0 if phase == "attack" else min(total, (foe_pts + 2) if foe_pts is not None else 99) / 3.0 + 0.6 * len(act))
                groups[gk] = (score, side, combo, [f["name"] for f in act], total)
    if ctx is not None and groups:
        exact = _exact_choice(groups, cards, phase, d, ctx)
        if exact is not None:
            best = exact
    if "_nokeep" in me or not best["plays"]:
        return best
    # 修正：邊際價值是逐張估的，一次丟很多張同類牌時會低估（例如把移動牌全丟光）。
    # 對「純棄牌」（沒有貢獻點數、也不是技能條件需要）的牌，用實際剩餘手牌重新檢查是否值得留。
    def contributes(card, flip, plays):
        face = next(f for fl, f in _faces(card) if fl == flip)
        if face[0] in valid and face[1] > 0:
            return True
        others = [next(f for fl, f in _faces(c) if fl == x) for c, x in plays if c is not card]
        act_wo = {f["name"] for f in feats if f["pred"](d, others)}
        return bool(set(best["feats"]) - act_wo)

    plays = list(best["plays"])
    changed = True
    while changed:
        changed = False
        played_ids = {id(c) for c, _ in plays}
        remaining = [c for c in cards if id(c) not in played_ids]
        for card, flip in sorted(plays, key=lambda p: -max((v for _, (_, v) in _faces(p[0])), default=0)):
            if contributes(card, flip, plays):
                continue
            gain = hand_value(remaining + [card], me) - hand_value(remaining, me)
            credit = _draw_credit(n_hand - len(plays) + 1, 1)
            if gain > credit + 1e-6:
                plays = [p for p in plays if p[0] is not card]
                changed = True
                break
    if ctx is not None and "exact" in best and len(plays) != len(best["plays"]):
        # 留牌修正改了出牌：沙盒結果要用最後的出牌重算，否則核對時拿到的是舊組合的數字
        from . import sim
        try:
            fp = [sim.face_card(c, fl) for c, fl in plays]
            ids = {id(c) for c, _ in plays}
            rest = [ci[0] for ci in (sim.card_id(c) for c in cards if id(c) not in ids) if ci]
            if all(fp):
                r = sim.simulate_phase(ctx["my_id"], ctx["foe_id"], d, phase == "attack", fp,
                                       (ctx.get("foe_plays") or []) if phase == "defense" else [],
                                       ctx.get("my_hp"), ctx.get("foe_hp"), rest, samples=ctx.get("samples", EXACT_SAMPLES))
                best["exact"] = {"bp": r["bp"], "shown": r["bp_shown"], "foe_dhp": round(r["foe_dhp"], 2),
                                 "my_dhp": round(r["my_dhp"], 2), "kill": round(r["kill"], 2)}
        except Exception as e:  # noqa: BLE001
            ctx.setdefault("errors", []).append(f"{type(e).__name__}: {e}")
    best["plays"] = plays
    return best


def _exact_choice(groups: dict, cards, phase: str, d: int, ctx: dict, top: int = 18):
    """對估值最高的幾組候選，用原版引擎實際模擬這個階段，以 HP 變化的期望值重新排名。

    side = 該候選的「牌的成本」部分（留牌價值、抽牌補償等，為負的成本或正的補償），與模擬結果相加。
    """
    from . import sim
    cand = sorted(groups.values(), key=lambda g: -g[0])[:top]
    foe_plays = ctx.get("foe_plays") or []
    out = None
    for _, side, combo, names, total in cand:
        plays, rest, ok = [], [], True
        for c, o in zip(cards, combo):
            if o:
                fc = sim.face_card(c, o[0])
                if fc is None:
                    ok = False
                    break
                plays.append(fc)
            else:
                ci = sim.card_id(c)
                if ci is not None:
                    rest.append(ci[0])
        if not ok:
            continue
        try:
            r = sim.simulate_phase(ctx["my_id"], ctx["foe_id"], d, phase == "attack", plays,
                                   foe_plays if phase == "defense" else [], ctx.get("my_hp"), ctx.get("foe_hp"),
                                   rest, samples=ctx.get("samples", EXACT_SAMPLES))
        except Exception as e:  # noqa: BLE001  引擎遇到未支援的情況：退回估算
            ctx.setdefault("errors", []).append(f"{type(e).__name__}: {e}")
            return None
        val = -r["foe_dhp"] + r["my_dhp"] + 3.0 * r["kill"] - 6.0 * r["dead"]
        # side = 留牌成本與抽牌補償（都是「之後回合」才有意義）。對手只剩最後一隻時，打倒就結束戰鬥，
        # 只有沒打倒的情況下這些才算數 → 乘上（1 − 擊倒機率）。
        score = val + (side * (1.0 - r["kill"]) if ctx.get("foe_last") else side)
        if out is None or score > out["score"]:
            out = {"plays": [(c, o[0]) for c, o in zip(cards, combo) if o], "score": score, "feats": names,
                   "pts": total, "exact": {"bp": r["bp"], "shown": r["bp_shown"], "foe_dhp": round(r["foe_dhp"], 2),
                                           "my_dhp": round(r["my_dhp"], 2), "kill": round(r["kill"], 2)}}
    return out


def _potential(cards, me, d) -> float:
    """在距離 d 的攻防潛力（粗估）。"""
    st = {"hand": cards, "dist": d}
    a = choose_battle(st, {k: v for k, v in me.items() if k != "feats"} | {"feats": me["feats"], "_nokeep": 1}, "attack", True, None)
    df = sum(max((v for _, (t, v) in _faces(c) if t == DEF), default=0) for c in cards)
    return a["pts"] / 3.0 + 0.15 * df


def choose_move(state: dict, me: dict) -> dict:
    """移動階段：回傳 {dir: forward/stay/back, plays:[(card, flip)], feats:[...]}。DRAW 卡另外處理。"""
    d = state["dist"] or 2
    cards = [c for c in state["hand"] if not is_util(c)]
    feats = [f for f in me["feats"] if f["phase"] == "move" and d in f["dists"]]
    movers = sorted([(v, i, flip) for i, c in enumerate(cards) for flip, (t, v) in _faces(c) if t == MOVE and v > 0])
    best = {"dir": "stay", "plays": [], "feats": [], "score": -1e9}
    hurt = (state.get("my_hp") or 99) < (state.get("my_max") or 0)
    for target in (1, 2, 3):
        need = abs(target - d)
        used: dict[int, bool] = {}
        got = 0
        for v, i, flip in movers:
            if got >= need:
                break
            if i not in used:
                used[i] = flip
                got += v
        if got < need:
            continue
        rest = [c for i, c in enumerate(cards) if i not in used]
        # 移動技能：在剩下的牌裡找最小組合滿足條件
        fplay, fnames = [], []
        for f in feats:
            found = None
            for k in (1, 2, 3):
                for idxs in itertools.combinations(range(len(rest)), k):
                    for fl in itertools.product(*[[o for o in _faces(rest[i])] for i in idxs]):
                        faces = [x[1] for x in fl] + [(MOVE, v) for v, i, _ in movers if i in used]
                        if f["pred"](d, faces):
                            found = [(rest[i], x[0]) for i, x in zip(idxs, fl)]
                            break
                    if found:
                        break
                if found:
                    break
            if found:
                fplay, fnames = found, [f["name"]]
                break
        for use_feat in ([False, True] if fplay else [False]):
            rem = [c for c in rest if not use_feat or all(c is not p for p, _ in fplay)]
            score = _potential(rem, me, target) + (2.5 if use_feat else 0)
            score += 0.35 if (target == d and hurt) else 0            # 停留回 1 HP
            score -= 0.1 * need
            if score > best["score"]:
                plays = [(cards[i], fl) for i, fl in used.items()] + (fplay if use_feat else [])
                best = {"dir": "stay" if target == d else ("forward" if target < d else "back"),
                        "plays": plays, "feats": fnames if use_feat else [], "score": score, "target": target}
    return best


def want_change(state: dict) -> int | None:
    """血量危險且後備明顯較健康 → 回傳要換上的後備位置（0/1）。"""
    hp = state.get("my_hp")
    res = state.get("res_hp") or []
    alive = [(h, i) for i, h in enumerate(res) if h]
    if hp is None or not alive:
        return None
    h, i = max(alive)
    if hp <= 3 and h >= hp + 3:
        return i
    return None
