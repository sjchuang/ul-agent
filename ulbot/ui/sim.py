"""用移植的原版引擎（ulbot/engine）精確模擬「一個攻防階段」。

給定雙方角色卡、距離、雙方出的牌，建立一場沙盒對局跑到該階段，回傳：
  bp（攻擊點數 / 防禦點數，含所有技能與被動的修正）、發動的技能、HP 變化的期望值（擲骰取樣）。
身上的異常狀態由 STATES 帶入（bot 從遊戲讀到）；武器的攻防加成由 WEAPONS 帶入；場上的陷阱由 TRAPS 帶入；武器被動尚未帶入。
"""
from __future__ import annotations

from functools import lru_cache

from ..engine import db
from ..engine.generated.consts import STATE_SEAL as C_STATE_SEAL
from ..engine.card import ARW, DEF, MOVE, SPC, SWD
from ..engine.duel import MultiDuel

db.use_revive()          # 實戰沙盒用 Revive 版的角色數值 / 技能組合 / 技能條件

T = {"SWD": SWD, "ARW": ARW, "DEF": DEF, "MOVE": MOVE, "SPC": SPC}
DRAW_IDS = [835, 871, 889, 907, 925]
DIRECTION_STAY = 0
# chara_card_id → [(引擎狀態編號, 強度, 回合/層數)]；每次決策前由 bot 更新（gamestate.engine_states）
STATES: dict[int, list[tuple[int, int, int]]] = {}
# chara_card_id → {"sword_ap", "arrow_ap", "sword_dp", "arrow_dp"}：武器的攻防加成（gamestate.weapon_bonus）
WEAPONS: dict[int, dict] = {}
# 場上的陷阱（bot 從遊戲讀到）：[{on: "me"|"foe"（陷阱在誰腳下）, kind: feat_no, dist, turn, effects:[{id, ext}]}]
TRAPS: list[dict] = []
# 設置陷阱那一方的隊伍角色卡（找技能 id / pow 用）：{"me": [...], "foe": [...]}
TEAMS: dict[str, list[int]] = {}
# 現在的回合數（bot 從遊戲讀到）。沙盒的對戰預設從第 1 回合開始；看回合數的技能（時間追獵：對手攻擊 −回合數）要用真的回合
TURN: int = 1
_BOMB_EFFECT = {1: ("revive_chase", 396), 2: ("revive_panic", 397), 3: ("revive_seal", 398)}


def _team_feat(team: list[int], feat_no: int):
    fc, inv = db.feat_conditions(), db.feat_inventories()
    for cid in team:
        for fid in inv.get(cid, []):
            if fid in fc and fc[fid]["feat_no"] == feat_no:
                return fid
    return None


def trap_status(t: dict, setter_team: list[int]) -> dict | None:
    """遊戲讀到的陷阱 → 引擎的陷阱狀態（entrant.trap[str(kind)] 的內容）。"""
    kind = t["kind"]
    if not t.get("turn") or t["turn"] < 1:
        return None
    fid = _team_feat(setter_team, kind)
    st = {"distance": t["dist"], "pow": db.Feat.pow(fid) if fid else 1, "turn": t["turn"],
          "state": "ready", "visibility": kind == 279}
    if kind == 278 and fid == 949:                       # Revive 版 Ex蜂巢
        st["pow"], st["revive_stone_turn"] = 3, 5
    for e in t.get("effects") or []:
        key, fno = _BOMB_EFFECT.get(e.get("id"), (None, None))
        if not key:
            continue
        efid = _team_feat(setter_team, fno)
        st[key] = True if key == "revive_seal" else efid
        if e.get("ext") and st[key]:
            st.setdefault("revive_ext", {})[key] = 1
    return st


def _apply_traps(a, b, my_id: int, foe_id: int):
    for t in TRAPS:
        victim = a if t["on"] == "me" else b
        own, other = (TEAMS.get("me") or [my_id], TEAMS.get("foe") or [foe_id])
        # 蟲笛（279）設在自己腳下，其餘都是對方設的
        setter = (own if t["on"] == "me" else other) if t["kind"] == 279 else (other if t["on"] == "me" else own)
        st = trap_status(t, setter)
        if st:
            victim.trap[str(t["kind"])] = st


class _Weapon:
    sword_ap = sword_dice_bonus = sword_dp = sword_deffence_dice_bonus = 0
    arrow_ap = arrow_dice_bonus = arrow_dp = arrow_deffence_dice_bonus = 0
    passive_ids: list = []

    def __init__(self, bonus: dict):
        for k, v in bonus.items():
            setattr(self, k, v)


def _weapons(cid: int):
    return [[_Weapon(WEAPONS[cid])]] if WEAPONS.get(cid) else None


@lru_cache(maxsize=1)
@lru_cache(maxsize=1)
def _index() -> dict:
    idx: dict = {}
    for r in sorted(db.table("ActionCards").values(), key=lambda r: r.id):
        if r.event_no:
            continue
        idx.setdefault((r.u_type, r.u_value, r.b_type, r.b_value), r.id)
    return idx


def card_id(card: dict) -> tuple[int, bool] | None:
    """perception 的牌 → (ActionCard id, 目前朝上的是否為資料的 u 面)。"""
    if card.get("event") == "DRAW":
        v = card["up"][1]
        return (DRAW_IDS[v - 1], True) if 1 <= v <= 5 else None
    t, v = card["up"]
    if t not in T:
        return None
    if card["down"] is None:
        k = (T[t], v, T[t], v)
        return (_index()[k], True) if k in _index() else None
    t2, v2 = card["down"]
    if t2 not in T:
        return None
    k = (T[t], v, T[t2], v2)
    if k in _index():
        return _index()[k], True
    k = (T[t2], v2, T[t], v)
    if k in _index():
        return _index()[k], False
    i = _synth((T[t], v, T[t2], v2))        # 資料表沒有這種牌（Revive 的怪物牌組有）：補一張
    _index()[(T[t], v, T[t2], v2)] = i
    _same_faces()[i] = [i]
    return i, True


# 遊戲裡有、資料表沒有的牌：補一張只有面值的牌（一般牌沒有和 id 綁定的效果）。
# 兩種情況：資料表沒有這種面值組合（例如 ARW2/DEF1），或同一局要用的同面值牌比資料表裡的多
# （怪物牌組常有兩張一樣的）。少了這張牌，對手攻擊點數會少算；重複 id 會讓翻面錯亂。
SYNTH_ID = 9_000_000
_SYNTH: dict[int, tuple[int, int, int, int]] = {}      # 補的牌 id → (u_type, u_value, b_type, b_value)


def _put(i: int):
    u_t, u_v, b_t, b_v = _SYNTH[i]
    db.table("ActionCards")[i] = db.Row(id=i, u_type=u_t, u_value=u_v, b_type=b_t, b_value=b_v, event_no=0,
                                        caption=None, image=None)


def _synth(faces: tuple[int, int, int, int]) -> int:
    i = SYNTH_ID + len(_SYNTH)
    _SYNTH[i] = faces
    _put(i)
    return i


@lru_cache(maxsize=1)
def _same_faces() -> dict:
    """ActionCard id → 兩面完全相同的所有 id（遊戲牌庫裡同樣的牌有好幾張）。"""
    groups: dict = {}
    for r in sorted(db.table("ActionCards").values(), key=lambda r: r.id):
        groups.setdefault((r.u_type, r.u_value, r.b_type, r.b_value, r.event_no or 0), []).append(r.id)
    return {i: g for g in groups.values() for i in g}


def _distinct(ids: list[int], used: set) -> list[int]:
    """card_id() 對面值相同的牌都回傳同一個 id；同一局裡重複的 id 會被引擎當成同一張牌（點數重複計算），
    所以把重複的換成另一張面值相同的牌。"""
    out = []
    for cid in ids:
        if cid in used:
            grp = _same_faces().setdefault(cid, [cid])
            nxt = next((x for x in grp if x not in used), None)
            r = db.get("ActionCards", cid)
            if nxt is None and r is not None and not r.event_no:
                nxt = _synth((r.u_type, r.u_value, r.b_type, r.b_value))
                grp.append(nxt)
                _same_faces()[nxt] = grp
            cid = nxt if nxt is not None else cid
        used.add(cid)
        out.append(cid)
    return out


def _apply_states(a, b, my_id: int, foe_id: int):
    """身上的異常狀態（由 bot 從遊戲讀到）帶進引擎。"""
    for e, cid in ((a, my_id), (b, foe_id)):
        for idx, power, turn in STATES.get(cid, ()):
            st = e.current_chara_card.status[idx]
            st[0], st[1] = power, turn


def _deal(duel, e, ids):
    from ..engine.card import ActionCard
    out = []
    for cid in ids:
        if cid in _SYNTH and db.get("ActionCards", cid) is None:   # 資料表重新載入過（切換原版 / Revive）
            _put(cid)
        c = ActionCard(cid, duel.deck, duel)
        e.dealed_event(c)
        out.append(c)
    return out


PHI = 0.6180339887498949      # 黃金比例的小數部分：分層取樣第二個座標用


def _successes(n: int, u: float) -> int:
    """擲 n 顆骰的成功數分佈（每顆 1/3）在累積機率 u 的位置。"""
    from .. import dice
    acc = 0.0
    for k, p in enumerate(dice.binom(n)):
        acc += p
        if u < acc:
            return k
    return n


class _Duel(MultiDuel):
    """攻防擲骰改用指定的結果（分層取樣）。

    原本每次取樣各自隨機擲骰，20 次的平均誤差很大（擊倒機率可以差到 0.2 以上），
    而且在一堆候選裡挑「看起來最好」的時候會偏向高估。改成把攻方、守方的成功數分佈各切成等分，
    每次取樣取其中一格（plan = 兩個 [0,1) 的位置），同樣的次數就接近精確的期望值。
    只指定第一次擲骰；技能造成的重擲照常用亂數。
    """
    plan: tuple[float, float] | None = None

    def battle_result(self):
        if self.plan is not None:
            ua, ud = self.plan
            self.plan = None
            dice = []
            for n, u in ((self.bp[self.initi[0]], ua), (self.bp[self.initi[1]], ud)):
                n = max(n, 0)
                k = _successes(n, u)
                dice += [5] * k + [2] * (n - k)          # >3 算成功
            self.rng.dice = dice
        return super().battle_result()


def simulate_phase(my_id: int, foe_id: int, dist: int, i_attack: bool,
                   my_plays: list[tuple[int, bool]], foe_plays: list[tuple[int, bool]],
                   my_hp: int | None = None, foe_hp: int | None = None,
                   my_rest: list[int] = (), samples: int = 24, seed: int = 1,
                   my_move_plays: list[tuple[int, bool]] = (), strata: tuple[int, int] | None = None) -> dict:
    """my_plays / foe_plays：[(ActionCard id, u 面朝上?)]。回傳 bp 與 HP 變化期望值。

    擲骰結果用分層取樣（見 _Duel）：預設把這次呼叫的 samples 次當成一整組。
    strata=(起點, 總數)：這次呼叫只是一大組取樣的其中一段（例如每組對手手牌各取幾次）。
    strata=(0, 0) 關閉分層（純亂數擲骰）。

    my_move_plays：移動階段出的牌（移動牌與移動技能的條件牌）。有給的話會在引擎的移動階段實際出牌，
    讓移動技能的效果（狀態、封印等）帶進之後的攻防；距離仍固定為 dist。
    回傳另含 foe_sealed：移動階段後對手被封印的比例。
    """
    my_max = db.get("CharaCards", my_id).hp
    foe_max = db.get("CharaCards", foe_id).hp
    used: set = set()
    ids = _distinct([c for c, _ in my_plays] + list(my_rest) + [c for c, _ in my_move_plays], used)
    n_p, n_r = len(my_plays), len(list(my_rest))
    my_plays = [(i, u) for i, (_, u) in zip(ids, my_plays)]
    my_move_plays = [(i, u) for i, (_, u) in zip(ids[n_p + n_r:], my_move_plays)]
    my_rest = ids[n_p:n_p + n_r]
    foe_plays = [(i, u) for i, (_, u) in zip(_distinct([c for c, _ in foe_plays], used), foe_plays)]
    res = {"my_dhp": 0.0, "foe_dhp": 0.0, "bp": None, "bp_shown": None, "feats": set(), "kill": 0.0, "dead": 0.0, "n": 0,
           "foe_sealed": 0.0}
    off, total = strata if strata is not None else (0, samples)
    for s in range(samples):
        d = _Duel([my_id], [foe_id], seed=seed + s,
                  hp1_set=[max(0, my_max - my_hp) if my_hp else 0],
                  hp2_set=[max(0, foe_max - foe_hp) if foe_hp else 0],
                  weapons1=_weapons(my_id), weapons2=_weapons(foe_id))
        if total > 0:
            i = off + s
            d.plan = ((i + 0.5) / total, (0.5 + i * PHI) % 1.0)
        for ed in d.event_decks:
            ed.deck_cards = []
        a, b = d.alpha, d.beta
        a.distance = b.distance = dist
        d.start_turn_phase()
        if TURN > 1:
            d.turn = TURN
        _deal(d, a, [cid for cid, _ in my_plays] + list(my_rest) + [cid for cid, _ in my_move_plays])
        _deal(d, b, [cid for cid, _ in foe_plays])
        if my_move_plays:                                  # 移動技能會改狀態：狀態要在移動階段之前帶入
            _apply_states(a, b, my_id, foe_id)
        for e in (a, b):
            e.move_phase_init_event()
        d.move_card_drop_phase()
        for cid, up in my_move_plays:
            a.move_card_add_action([cid], [up])
        for e in (a, b):
            e.set_direction_action(DIRECTION_STAY)
            e.init_done_action()
        hp0 = (a.hit_points[0], b.hit_points[0])
        d.determine_move_phase()
        d.finish_move_phase()
        d.determine_chara_change_phase()
        # 停留會回 1 HP、距離可能被被動改動：還原成指定的局面
        a.hit_points[0], b.hit_points[0] = hp0
        a.distance = b.distance = dist
        if not my_move_plays:
            _apply_states(a, b, my_id, foe_id)
        res["foe_sealed"] += b.current_chara_card.status[C_STATE_SEAL][1] > 0
        a.trap.clear()
        b.trap.clear()
        _apply_traps(a, b, my_id, foe_id)
        d.set_initiative(i_attack)
        atk, dfn = (a, b) if i_attack else (b, a)
        ap, dp = (my_plays, foe_plays) if i_attack else (foe_plays, my_plays)
        n0 = len(d.log)
        d.attack_card_drop_phase()
        if ap:
            atk.attack_card_add_action([c for c, _ in ap], [u for _, u in ap])
        atk.attack_done_action()
        d.deffence_card_drop_phase()
        if dp:
            dfn.deffence_card_add_action([c for c, _ in dp], [u for _, u in dp])
        dfn.deffence_done_action()
        # 遊戲畫面上的攻防合計是這個時候的值：防守方改對手攻擊的技能（時間追獵、因果之輪…）
        # 要到 determine_battle_point 才生效，畫面上看不到（2026-12-08，86 次防守技能全部對得上）
        shown = (atk.tmp_power, dfn.tmp_power)
        d.determine_battle_point_phase()
        bp = (d.bp[d.initi[0]], d.bp[d.initi[1]])
        if a.current_live_q() and b.current_live_q():
            d.battle_result_phase()
        if a.current_live_q() and b.current_live_q():
            d.damage_phase()
        res["bp"] = bp
        res["bp_shown"] = shown
        res["feats"] |= {(x["side"], x["feat_id"]) for x in d.log[n0:] if x.get("event") == "use_feat"}
        res["my_dhp"] += a.hit_points[0] - hp0[0]
        res["foe_dhp"] += b.hit_points[0] - hp0[1]
        res["kill"] += b.hit_points[0] <= 0
        res["dead"] += a.hit_points[0] <= 0
        res["n"] += 1
    n = res["n"]
    for k in ("my_dhp", "foe_dhp", "kill", "dead", "foe_sealed"):
        res[k] /= n
    return res


def face_card(card: dict, flip: bool) -> tuple[int, bool] | None:
    """要打出的那一面 → (ActionCard id, u 面朝上?)。

    整張牌對得上資料就用原牌；對不上（讀值有誤或資料沒有這個組合）時，改用「兩面都是這個面」的牌代替，
    對這個階段的點數與技能條件而言效果相同。
    """
    ci = card_id(card)
    if ci is not None:
        cid, up_is_u = ci
        return cid, (up_is_u != flip)
    face = card["down"] if (flip and card.get("down")) else card["up"]
    t, v = face
    if t in T and (T[t], v, T[t], v) in _index():
        return _index()[(T[t], v, T[t], v)], True
    return None
