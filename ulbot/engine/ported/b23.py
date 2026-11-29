"""Batch 23: CharaCardEvent infrastructure tail (chara_card.rb 25336-26387).

Feats: スタンプ(443) / アクセラレーション(444) / FOAB(445) / 白き玉桂(446) / 憤怒の背中(447),
trap helpers, transform / field-effect helpers, skip_check_feat, feat-range helpers,
condition easing, and a port of Feat.condition_check_gen (feat.rb).
"""
from __future__ import annotations

import re
from functools import lru_cache

from .. import db
from ..card import ARW, BLNK, DEF, EVT, FCS, MOVE, SPC, SWD
from ..db import Charactor, Feat
from ..entrant import FIELD_STATUS, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import FUNCS, func
from ..generated import consts as C

# chara_card.rb 557-564
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True
PHASE_ATTACK = "攻撃"
PHASE_DEFENSE = "防御"
PHASE_MOVE = "移動"


def _t(v):
    """Ruby truthiness."""
    return v is not None and v is not False


# ===========================================================================
# スタンプ (FEAT_STAMP 443)
# ===========================================================================
@func()
def check_stamp_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_STAMP)
    ev.check_feat(C.FEAT_STAMP)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_stamp_feat(ev):
    if ev.feats_enable.get(C.FEAT_STAMP):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_STAMP])


@func()
def finish_stamp_feat(ev):
    if ev.feats_enable.get(C.FEAT_STAMP):
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD], 1, 1)
        ev.use_feat_event(ev.feats[C.FEAT_STAMP])
        ev.feats_enable[C.FEAT_STAMP] = False


# ===========================================================================
# アクセラレーション (FEAT_ACCELERATION 444)
# ===========================================================================
@func()
def check_acceleration_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ACCELERATION)
    ev.check_feat(C.FEAT_ACCELERATION)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_acceleration_feat(ev):
    if ev.feats_enable.get(C.FEAT_ACCELERATION):
        ev.cc.owner.tmp_power = 0


@func()
def finish_acceleration_feat(ev):
    if ev.feats_enable.get(C.FEAT_ACCELERATION):
        ev.use_feat_event(ev.feats[C.FEAT_ACCELERATION])
        ev.feats_enable[C.FEAT_ACCELERATION] = False
        st = ev.cc.status
        ev.set_state(st[C.STATE_MOVE_UP], 2, 3)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_MOVE_UP,
                         st[C.STATE_MOVE_UP][0], st[C.STATE_MOVE_UP][1])
        ev.set_state(st[C.STATE_DEF_UP], 6, 3)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_DEF_UP,
                         st[C.STATE_DEF_UP][0], st[C.STATE_DEF_UP][1])


# ===========================================================================
# FOAB (FEAT_FOAB 445)
# ===========================================================================
@func()
def check_foab_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FOAB)
    ev.check_feat(C.FEAT_FOAB)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_foab_feat(ev):
    return None


@func()
def finish_foab_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOAB):
        ev.feats_enable[C.FEAT_FOAB] = False
        ev.use_feat_event(ev.feats[C.FEAT_FOAB])
        hps = [i for i, v in enumerate(ev.foe.hit_points) if v > 0]
        ev.attribute_party_damage(ev.foe, hps, Feat.pow(ev.feats[C.FEAT_FOAB]), C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_ALL)
        p = Feat.pow(ev.feats[C.FEAT_FOAB])
        own_dmg = p // 2 if ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] > 0 else p
        ev.duel.first_entrant().damaged_event(own_dmg, IS_NOT_HOSTILE_DAMAGE)


# ===========================================================================
# 白き玉桂 (FEAT_WHITE_MOON 446)
# ===========================================================================
@func()
def check_white_moon_feat(ev):
    f_no = ev.feats.get(C.FEAT_WHITE_MOON)  # noqa: F841 (unused in original too)
    ev.cc.owner.reset_feat_on_cards(C.FEAT_WHITE_MOON)
    ev.check_feat(C.FEAT_WHITE_MOON)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_white_moon_feat(ev):
    if ev.feats_enable.get(C.FEAT_WHITE_MOON):
        if not _t(ev.lock):
            f_id = ev.feats[C.FEAT_WHITE_MOON]
            ev.cc.owner.tmp_power += ev.foe.tmp_power + Feat.pow(f_id)
            ev.lock = True
            ev.locked_value = ev.foe.tmp_power + Feat.pow(f_id)
        else:
            ev.cc.owner.tmp_power += ev.locked_value


@func()
def use_white_moon_feat_dice_attr(ev):
    if ev.feats_enable.get(C.FEAT_WHITE_MOON):
        f_id = ev.feats[C.FEAT_WHITE_MOON]
        owner = ev.owner
        ev.cc.owner.tmp_power = owner.battle_point_calc(owner.attack_type(), owner.attack_point()) \
            + ev.foe.tmp_power + Feat.pow(f_id)
        ev.lock = False
        owner.point_rewrite_event()


@func()
def finish_white_moon_feat(ev):
    if ev.feats_enable.get(C.FEAT_WHITE_MOON):
        f_id = ev.feats[C.FEAT_WHITE_MOON]
        ev.use_feat_event(f_id)
        owner = ev.owner
        if ev.cc.owner.get_battle_table_point(SPC) >= owner.hit_point() and ev.cc.status[C.STATE_BERSERK][1] > 0:
            ev.duel.first_entrant().damaged_event(owner.hit_point() - 1, IS_NOT_HOSTILE_DAMAGE)
        else:
            ev.duel.first_entrant().damaged_event(ev.cc.owner.get_battle_table_point(SPC), IS_NOT_HOSTILE_DAMAGE)
        ev.duel.second_entrant().damaged_event(
            ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.cc.owner.get_battle_table_point(SPC)))


@func()
def use_white_moon_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_WHITE_MOON):
        f_no = C.FEAT_WHITE_MOON
        ev.feats_enable[f_no] = False


# ===========================================================================
# 憤怒の背中 (FEAT_ANGER_BACK 447)
# ===========================================================================
@func()
def check_anger_back_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ANGER_BACK)
    ev.check_feat(C.FEAT_ANGER_BACK)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_anger_back_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_BACK):
        s = ev.cc.owner.get_battle_table_point(SPC)
        if s > 6:
            s = 6
        if s > 0:
            st = ev.cc.status[C.STATE_STIGMATA]
            if st[1] > 0:
                st[1] = s
                ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, st[0], st[1])
            else:
                ev.set_state(st, 1, s)
                ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, st[0], st[1])


@func()
def finish_anger_back_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_BACK):
        ev.use_feat_event(ev.feats[C.FEAT_ANGER_BACK])


@func()
def use_anger_back_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_BACK):
        st = ev.cc.status[C.STATE_STIGMATA]
        if st[1] > 0:
            damage_bonus = Feat.pow(ev.feats[C.FEAT_ANGER_BACK])
            ev.duel.tmp_damage += st[1] + damage_bonus
            st[1] -= 1
            if st[1] < 0:
                st[1] = 0
            ev.update_buff_event(True, C.STATE_STIGMATA, st[0])
        ev.feats_enable[C.FEAT_ANGER_BACK] = False


# ===========================================================================
# トラップ
# ===========================================================================
TRAP_KEEP_TURN = 3
TRAP_STATUS_KIND = "kind"
TRAP_STATUS_TURN = "turn"
TRAP_STATUS_DISTANCE = "distance"
TRAP_STATUS_VISIBILITY = "visibility"
TRAP_STATUS_POW = "pow"
TRAP_STATUS_STATE = "state"
TRAP_STATE_WAIT = "wait"
TRAP_STATE_READY = "ready"

STABLE_TRAP_KINDS = [C.FEAT_BATAFLY_SLD]
INSTANT_TRAP_KINDS = [C.FEAT_BATAFLY_ATK, C.FEAT_BATAFLY_DEF, C.FEAT_BATAFLY_MOV, C.FEAT_CLAYMORE]
TRAP_KINDS = STABLE_TRAP_KINDS + INSTANT_TRAP_KINDS


@func()
def open_trap_check(ev):
    owner = ev.owner
    if ev.cc.using and ev.cc.index == owner.current_chara_card_no:
        # 常設型
        for kind in STABLE_TRAP_KINDS:
            if kind == C.FEAT_BATAFLY_SLD:
                if ev.check_trap_state(owner, C.FEAT_BATAFLY_SLD, owner.distance, TRAP_STATE_READY):
                    if not _t(owner.invincible):
                        owner.trap_action_event(kind, owner.distance)
                        _open_trap(ev, kind, owner.trap[str(kind)])
                else:
                    owner.invincible = False
        # 揮発型
        for kind in INSTANT_TRAP_KINDS:
            if str(kind) in owner.trap:
                if ev.check_trap_state(owner, kind, owner.distance, TRAP_STATE_READY):
                    owner.trap_update_event(kind, owner.distance, 0, False)
                    owner.trap_action_event(kind, owner.distance)
                    _open_trap(ev, kind, owner.trap[str(kind)])
        # 場に残っており、有効状態のものを再通知する
        for kind, status in list(owner.trap.items()):
            if status[TRAP_STATUS_TURN] > 0 and status[TRAP_STATUS_STATE] == TRAP_STATE_READY:
                owner.trap_update_event(int(kind), status[TRAP_STATUS_DISTANCE], status[TRAP_STATUS_TURN],
                                        status[TRAP_STATUS_VISIBILITY])


@func()
def progress_trap(ev):
    owner = ev.owner
    _revive_restore_cards(ev)
    if ev.cc.using and ev.cc.index == owner.current_chara_card_no:
        ev.trap_updated = False
        trap = owner.trap
        if len(trap) == 0:
            return
        delete_list = []
        for kind, status in list(trap.items()):
            trap[str(kind)][TRAP_STATUS_TURN] -= 1
            if status[TRAP_STATUS_TURN] < 1:
                delete_list.append(kind)
            if status[TRAP_STATUS_STATE] == TRAP_STATE_WAIT:
                trap[str(kind)][TRAP_STATUS_STATE] = TRAP_STATE_READY
            t = trap[str(kind)]
            owner.trap_update_event(int(kind), t[TRAP_STATUS_DISTANCE], t[TRAP_STATUS_TURN], t[TRAP_STATUS_VISIBILITY])
        for kind in delete_list:
            trap.pop(kind, None)
        owner.invincible = False


@func()
def set_trap(ev, target, kind, status):
    trap = target.trap
    k = str(kind)
    if status[TRAP_STATUS_STATE] == TRAP_STATE_WAIT and k in trap and trap[k][TRAP_STATUS_TURN] > 0:
        target.trap_update_event(int(kind), trap[k][TRAP_STATUS_DISTANCE], 0, trap[k][TRAP_STATUS_VISIBILITY])
    trap[k] = status


@func()
def check_trap_state(ev, target, kind, distance, state):
    trap = target.trap
    k = str(kind)
    return (k in trap and trap[k][TRAP_STATUS_DISTANCE] == distance and trap[k][TRAP_STATUS_TURN] > 0
            and trap[k][TRAP_STATUS_STATE] == state)


@func()
def set_trap_status(ev, target, kind, status_name, state):
    if str(kind) in target.trap:
        target.trap[str(kind)][str(status_name)] = state


@func()
def get_trap_status(ev, target, kind, status_name):
    if str(kind) in target.trap:
        return target.trap[str(kind)].get(str(status_name))
    return None


@func()
def update_trap_all(ev, target):
    trap = target.trap
    for kind in list(trap.keys()):
        t = trap[str(kind)]
        target.trap_update_event(int(kind), t[TRAP_STATUS_DISTANCE], t[TRAP_STATUS_TURN], t[TRAP_STATUS_VISIBILITY])


def _open_trap(ev, kind, status):
    """Ruby CharaCardEvent#open_trap(kind, status) (chara_card.rb 25706).

    open_trap is listed in "skip" (core), but core CharaCardEvent.open_trap is only the
    OpenTrapEvent placeholder (`return a`), so the real body lives here and open_trap_check
    calls it directly.
    """
    owner, foe = ev.owner, ev.foe
    k = int(kind)
    if k == C.FEAT_BATAFLY_MOV:
        buffed = foe.current_chara_card.set_state(ev.cc.status[C.STATE_SEAL], 1, status[TRAP_STATUS_POW])
        if _t(buffed):
            foe.current_chara_card.on_buff_event(False, owner.current_chara_card_no, C.STATE_SEAL,
                                                 ev.cc.status[C.STATE_SEAL][0], ev.cc.status[C.STATE_SEAL][1])
    elif k == C.FEAT_BATAFLY_ATK:
        owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, status[TRAP_STATUS_POW]))
    elif k == C.FEAT_BATAFLY_DEF:
        buffed = foe.current_chara_card.set_state(ev.cc.status[C.STATE_STONE], 1, status.get("revive_stone_turn", 2))   # Revive 版 Ex蜂巢：5 回合
        if _t(buffed):
            foe.current_chara_card.on_buff_event(False, owner.current_chara_card_no, C.STATE_STONE,
                                                 ev.cc.status[C.STATE_STONE][0], ev.cc.status[C.STATE_STONE][1])
        aca = ev.duel.rng.shuffle(owner.cards)
        for a in range(status[TRAP_STATUS_POW]):
            if a < len(aca) and _t(aca[a]):
                ev.discard(owner, aca[a])
    elif k == C.FEAT_BATAFLY_SLD:
        owner.invincible = True
    elif k == C.FEAT_CLAYMORE and db.USE_REVIVE:
        _revive_claymore(ev, status)
    elif k == C.FEAT_CLAYMORE:
        owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, status[TRAP_STATUS_POW]))
        swd_num = foe.get_type_cards_count_both_faces(SWD)
        arw_num = foe.get_type_cards_count_both_faces(ARW)
        if swd_num > arw_num:
            d = -1
        elif swd_num < arw_num:
            d = 1
        else:
            d = ev.duel.rng.shuffle([-1, 1])[-1]
        owner.move_action(d)
        foe.move_action(d)
        if d == -1:
            foe.current_chara_card.use_trap_chase_feat_chain()
        else:
            foe.current_chara_card.use_panic_feat_chain()
    if not _t(status[TRAP_STATUS_VISIBILITY]):
        ev.close_trap(owner, kind)


def _revive_claymore(ev, status):
    """Revive 版地雷發動（ev = 踩到陷阱那一方的角色）。

    說明：「陷阱發動時，給予對手 N 點傷害，依照必殺技發動能給予的效果，
    並於該回合中將自身的行動卡數值變更為(8 或 9 - 行動卡數值)」。
    - 不再隨機移動距離，設置者也不再棄牌。
    - 「依照必殺技發動能給予的效果」= 陷阱追擊／恐慌榴彈／槍彈反擊在已設置陷阱時掛到陷阱上的效果
      （status 的 revive_* 鍵），由設置方的拉烏爾結算；不論他是否在場上。
    - 行動卡數值：設置方手上的一般行動卡（id 1-60）兩面各改成 N - 數值（0 的面不動），回合結束還原。
      N：地雷 Lv1（pow 1）= 8，其餘 = 9。
    """
    owner, foe = ev.owner, ev.foe          # owner = 踩到的人；foe = 設置者
    owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, status[TRAP_STATUS_POW]))
    setter = None
    for cc in foe.chara_cards:
        if cc.charactor_id == C.CHARACTOR_ID_RAUL and foe.hit_points[cc.index] > 0:
            setter = cc
            break
    if setter is None:
        setter = foe.current_chara_card
    setter.use_trap_chase_feat_chain()
    setter.use_panic_feat_chain()
    n = 8 if status[TRAP_STATUS_POW] <= 1 else 9
    saved = ev.duel.__dict__.setdefault("revive_trap_cards", [])
    for c in foe.cards:
        if not (1 <= c.id <= 60):
            continue
        before = (c.u_value, c.b_value, c.rewritten)
        if c.u_value > 0:
            c.rewrite_u_value(max(0, n - c.u_value))
        if c.b_value > 0:
            c.rewrite_b_value(max(0, n - c.b_value))
        if (c.u_value, c.b_value) != before[:2]:
            saved.append((c, before, (c.u_value, c.b_value)))


def _revive_restore_cards(ev):
    """回合結束：把地雷改過數值的牌還原（已被其他效果再改過的不動）。"""
    saved = ev.duel.__dict__.get("revive_trap_cards")
    if not saved:
        return
    ev.duel.__dict__["revive_trap_cards"] = []
    for c, before, after in saved:
        if (c.u_value, c.b_value) == after:
            c.u_value, c.b_value, c.rewritten = before


@func()
def close_trap(ev, target, kind):
    target.trap.pop(str(kind), None)


@func()
def batafly_feat_type_to_distance(ev, types):
    if len(types) == 0:
        return 0
    t = types[ev.rand(len(types))]
    if t == SWD:
        return 1
    if t == ARW:
        return 3
    return 2


# ===========================================================================
# 特殊イベント
# ===========================================================================
TRANSFORM_TYPE_STANDARD = 0
TRANSFORM_TYPE_CAT = 1


@func()
def on_transform_sequence(ev, player, type=TRANSFORM_TYPE_STANDARD):  # noqa: A002
    ev.on_transform_event(player, type)
    target = ev.owner if player else ev.foe
    ev.update_trap_all(target)


@func()
def off_transform_sequence(ev, player):
    target = ev.owner if player else ev.foe
    ev.off_transform_status_reset(target)
    ev.off_transform_event(player)
    ev.update_trap_all(target)


@func()
def off_transform_status_reset(ev, target):
    target.current_chara_card.special_status[C.SPECIAL_STATE_CAT][1] = 0


@func()
def off_field_effect(ev, player):
    target = ev.owner if player else ev.foe
    for i, val in enumerate(target.field_status):
        if val[1] > 0:
            if i == FIELD_STATUS["FOG"]:
                ev.off_lost_in_the_fog_event(player)
                target.set_field_status_event(i, val[0], 0)
            elif i == FIELD_STATUS["AC_LOCK"]:
                ev.owner.clear_card_locks_event()
                ev.foe.clear_card_locks_event()
                target.set_field_status_event(i, val[0], 0)


# ===========================================================================
# 技チェック補助
# ===========================================================================
@func()
def skip_check_feat(ev, feat_no):
    if ev.move_feat_forbidden_q(feat_no):
        return True
    owner, foe = ev.owner, ev.foe
    if feat_no == C.FEAT_CARAPACE_SPIN:
        return not _t(ev.passives_enable.get(C.PASSIVE_CARAPACE))
    if feat_no == C.FEAT_ASIA:
        return ev.duel.turn % Feat.pow(ev.feats[C.FEAT_ASIA]) != 0
    if feat_no == C.FEAT_SMILE:
        return "female" not in Charactor.attribute(foe.current_chara_card.charactor_id)
    if feat_no == C.FEAT_COLD_EYES:
        return "male" not in Charactor.attribute(foe.current_chara_card.charactor_id)
    if feat_no == C.FEAT_INVERT:
        return owner.current_chara_card.hp <= owner.hit_point() * 2
    if feat_no == C.FEAT_ONE_ACT:
        types = [t for t in owner.get_table_card_types() if t != DEF]
        return len(types) != 1
    if feat_no == C.FEAT_FOX_ZONE:
        return ARW not in owner.get_table_card_types()
    if feat_no == C.FEAT_SCRATCH_FIRE:
        return SWD not in owner.get_table_card_types()
    if feat_no == C.FEAT_BLUE_RUIN:
        return ARW not in owner.get_table_card_types()
    if feat_no == C.FEAT_KEEPER:
        return SPC not in owner.get_table_card_types()
    if feat_no == C.FEAT_THREE_CARD:
        ret = True
        for type_ in range(SWD, SPC + 1):
            if owner.get_type_point_table_count(type_, 1, True) > 2 or owner.get_type_point_table_count(type_, 2, True) > 2:
                ret = False
                break
        return ret
    return None


@func()
def get_feats_range(ev, entrant, phase):
    target = ev.owner if _t(entrant) else ev.foe
    rng = []
    now_on_feats = target.current_chara_card.get_enable_feats(phase)
    for key in now_on_feats:
        fid = ev.feats[key]
        rng = rng + ai_dist_condition(fid)
    out = []
    for r in rng:
        if r not in out:
            out.append(r)
    if len(out) > 0:
        out.sort()
    return out


@func()
def get_battle_table_range(ev, entrant):
    target = ev.owner if _t(entrant) else ev.foe
    rng = []
    if target.initiative:
        swd_pt = target.get_battle_table_point(SWD)
        arw_pt = target.get_battle_table_point(ARW)
        if swd_pt + arw_pt > 0:
            rng = C.AI_RANGE_SWORD if swd_pt >= arw_pt else C.AI_RANGE_ARROW
    else:
        if target.get_battle_table_point(DEF) > 0:
            rng = C.AI_RANGE_ALL
        else:
            rng = C.AI_RANGE_NOTHING
    return rng


@func()
def finish_state_proc(ev, kind):
    if kind == C.STATE_DEAD_COUNT:
        ev.foe.current_chara_card.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.owner))


@func()
def transform_of_fire(ev):
    from . import ext_b23
    ext_b23.apply()
    owner, foe = ev.owner, ev.foe
    owner.cured_event()
    owner.chara_change_force = True
    owner.chara_change_index = owner.current_chara_card_no
    owner.current_chara_card.remove_event()
    owner.change_current_chara_card(20011)
    ev.change_chara_card_event(20011)
    ev.duel.init_chara_card(owner.current_chara_card, owner, foe, owner.current_chara_card_no)
    ev.use_passive_event(ev.passives.get(C.PASSIVE_CREATOR))


# ===========================================================================
# 条件緩和
# ===========================================================================
EX_FEATS = {C.FEAT_RAZORS_EDGE: C.FEAT_EX_RAZORS_EDGE}


@func()
def easing_card_condition(ev, f_no, pow=-1):  # noqa: A002
    if f_no in EX_FEATS and EX_FEATS[f_no] in ev.feats:
        f_no = EX_FEATS[f_no]
    elif f_no not in ev.feats:
        return None
    f_id = ev.feats[f_no]
    if ev.easing_feat_list is None:
        ev.easing_feat_list = {}
    if f_id not in ev.easing_feat_list:
        eased_condition = ev.easing_condition_all_type(_feat_condition(f_id), pow)
        condition_check = condition_check_gen(eased_condition).replace("__FEAT__", str(f_no))
        ev.update_feat_condition_event(True, ev.owner.current_chara_card_no,
                                       ev.get_feat_inventories_index(f_id), eased_condition)
        ev.easing_feat_list[f_id] = {"f_no": f_no, "pow": pow, "condition": condition_check}
    return ev.create_easing_check_feat(f_id, f_no)


@func()
def create_easing_check_feat(ev, f_id, f_no):
    # Ruby defines a singleton check_feat_core that evaluates easing_feat_list[f_id][:condition]
    # for eased feats; core CharaCardEvent.check_feat_core already dispatches to
    # FUNCS["eval_easing_condition"] whenever ev.easing_feat_list contains fid.
    return None


@func()
def eval_easing_condition(ev, fid, target, range_free=False):
    # Ruby: instance_eval(condition) inside the singleton check_feat_core; `owner` there is
    # the CharaCardEvent#owner method (@cc.owner), range_free is the method's local.
    return _code_fn(ev.easing_feat_list[fid]["condition"])(ev.owner, bool(range_free))


@func()
def get_feat_inventories_index(ev, feat_id):
    ret = 0
    for _no, id_ in ev.feats.items():
        if id_ == feat_id:
            break
        ret += 1
    return ret


COND_PTN = re.compile(r"([ASDMEW]|\[.*\])(\d?)([+=-]?)(?:\*(\d))?")
REDUCTION_TYPE_PRIORITY = ["D", "M", "S", "A", "E", "W"]


@func()
def easing_condition_all_type(ev, condition, num=-1):
    if condition == "":
        return ""
    parts = condition.split(":")
    while parts and parts[-1] == "":   # Ruby String#split drops trailing empty fields
        parts.pop()
    dist_cond = parts[0] if len(parts) > 0 else None
    ac_cond = parts[1] if len(parts) > 1 else None

    ac_cond_list = {}
    for i, c_str in enumerate(_rb_split_comma(ac_cond)):
        ma = COND_PTN.search(c_str)
        ac_cond_list[i] = {"type_sign": ma.group(1), "value": int(ma.group(2) or 0),
                           "op": ma.group(3), "num": ma.group(4)}

    if len([1 for cond in ac_cond_list.values() if cond["value"] > 1]) == 0:
        for t in REDUCTION_TYPE_PRIORITY:
            if any(cond["type_sign"] == t for cond in ac_cond_list.values()):
                for i, cond in list(ac_cond_list.items()):
                    if cond["type_sign"] == t:
                        del ac_cond_list[i]
                        break
                break
    else:
        for cond in ac_cond_list.values():
            if cond["type_sign"] != "W":
                if num < 0 and cond["value"] > 1:
                    cond["value"] += (-1 * num if cond["op"] == "-" else num)
                    if cond["value"] < 1:
                        cond["value"] = 1
                    if cond["value"] > 9:
                        cond["value"] = 9

    out = []
    for cond in ac_cond_list.values():
        if cond["type_sign"] == "W" and cond["num"] is not None:
            out.append(((cond["type_sign"] + "1+,") * int(cond["num"]))[:-1])
        else:
            out.append(str(cond["type_sign"]) + str(cond["value"]) + str(cond["op"]))
    return dist_cond + ":" + ",".join(out)


def _rb_split_comma(s):
    if s is None:
        raise TypeError("undefined method `split' for nil")  # same failure as Ruby
    parts = s.split(",")
    while parts and parts[-1] == "":
        parts.pop()
    return parts


def _feat_condition(f_id):
    """Feat[f_id].condition"""
    fc = db.feat_conditions().get(f_id)
    if fc is not None and fc.get("cond") is not None:
        return fc["cond"]
    r = db.get("Feats", f_id)
    return (r.condition if r else "") or ""


# ===========================================================================
# Feat.condition_check_gen / ai_dist_cond_gen (feat.rb)
# ===========================================================================
_M = re.M  # Ruby ^ = start of line
COND_DIST = [
    (re.compile(r"^S:", _M), "owner.distance == 1", [1]),
    (re.compile(r"^M:", _M), "owner.distance == 2", [2]),
    (re.compile(r"^L:", _M), "owner.distance == 3", [3]),
    (re.compile(r"(^LM:)|(^ML:)", _M), "owner.distance != 1", [2, 3]),
    (re.compile(r"(^MS:)|(^SM:)", _M), "owner.distance != 3", [1, 2]),
    (re.compile(r"(^LS:)|(^SL:)", _M), "owner.distance != 2", [1, 3]),
    (re.compile(r"(^LMS:)|(^MLS:)", _M), "", [1, 2, 3]),
]

_TY = {"S": "SWD", "A": "ARW", "E": "SPC", "D": "DEF", "M": "MOVE"}


def _cc(pat, rep):
    return (re.compile(pat, _M), rep)


COND_CARD = (
    [_cc(rf"{k}([1-9])[+]", rf"owner.greater_check(__FEAT__,ActionCard::{v},\1)") for k, v in _TY.items()]
    + [_cc(r"(\[([SAEDM]+)\])([1-9])[+]", r'owner.greater_check_type_set(__FEAT__,"\2",\3)')]
    + [_cc(rf"{k}([1-9])[-]", rf"owner.below_check(__FEAT__,ActionCard::{v},\1)") for k, v in _TY.items()]
    + [_cc(rf"{k}([1-9])([^+\-*]|\Z)", rf"owner.search_check(__FEAT__,ActionCard::{v},\1)") for k, v in _TY.items()]
    + [_cc(r"W([1-9])([^+\-*]|\Z)", r"owner.search_check_wld_card(__FEAT__,\1)")]
    + [_cc(rf"{k}([1-9])[^+\-]([1-9])", rf"owner.search_check(__FEAT__,ActionCard::{v},\1,\2)") for k, v in _TY.items()]
    + [_cc(r"W([1-9])[^+\-]([1-9])", r"owner.search_check_wld_card(__FEAT__,\1,\2)")]
    + [_cc(r"W[*]([1-9])", r"owner.table_count >= \1")]
    + [_cc(rf"{k}([0])", rf"!(owner.greater_check(__FEAT__,ActionCard::{v},1))") for k, v in _TY.items()]
)

WILD_TYPE_AND_CERTAIN_VALUE = 23
WILD_CARD = 31


def _sub1(pat, rep, s):
    return pat.sub(rep, s, count=1)


def condition_check_gen(cond_str):
    """Feat.condition_check_gen(str) — returns the same Ruby condition string as the original."""
    s = []
    for pat, rep, _rng in COND_DIST:
        m = pat.search(cond_str)
        s.append(m.group(0) if m else None)
        if s[-1] is not None:
            s[-1] = _sub1(pat, rep, s[-1])
            if len(s[-1].strip()) > 0:
                s[-1] = "(range_free || " + s[-1] + ")"
    for pat, rep in COND_CARD:
        m = pat.search(cond_str)
        s.append(m.group(0) if m else None)
        if s[-1] is not None:
            another_wild_cards = 1 if (len(s) == WILD_CARD + 1 and s[WILD_TYPE_AND_CERTAIN_VALUE] is not None) else 0
            cond = rep + "+" + str(another_wild_cards) if another_wild_cards > 0 else rep
            s[-1] = _sub1(pat, cond, s[-1])
        rest = cond_str[m.end():] if m else None
        while m is not None:
            m = pat.search(rest)
            s.append(m.group(0) if m else None)
            if s[-1] is not None:
                s[-1] = _sub1(pat, rep, s[-1])
            if m:
                rest = rest[m.end():]
    s = [x for x in s if x is not None and x != ""]
    return " && ".join(s)


def ai_dist_condition(fid, range_free=False):
    """Feat.ai_dist_condition_f#{fid}(range_free) — evaluated result of ai_dist_cond_gen."""
    cond = _feat_condition(fid)
    hits = [rng for pat, _r, rng in COND_DIST if pat.search(cond)]
    if not hits:
        raise TypeError("no implicit conversion of true into Array")  # Ruby: range += true
    if len(hits) > 1:
        raise SyntaxError(f"ai_dist_cond_gen: multiple distance prefixes in {cond!r}")
    rng = hits[0]
    if rng != [1, 2, 3] and range_free:
        return [1, 2, 3]
    return list(rng)


@lru_cache(maxsize=None)
def _code_fn(code):
    """Same Ruby→Python translation as db._cond_fn, for an arbitrary condition string."""
    code = code or "True"
    py = (code.replace("&&", " and ").replace("||", " or ").replace("!(", " not (")
          .replace("ActionCard::", "").replace("true", "True").replace("false", "False"))
    # Entrant#table_count is a method in Python (Ruby calls it without parentheses)
    py = re.sub(r"owner\.table_count\b(?!\s*\()", "owner.table_count()", py)
    ns = {"SWD": SWD, "ARW": ARW, "DEF": DEF, "MOVE": MOVE, "SPC": SPC, "EVT": EVT, "FCS": FCS, "BLNK": BLNK}
    return eval(f"lambda owner, range_free: bool({py})", ns)  # noqa: S307


def verify_condition_check_gen():
    """Compare condition_check_gen with feat_conditions.json (Ruby output) for all feats."""
    bad = []
    for fid, v in db.feat_conditions().items():
        got = condition_check_gen(v["cond"] or "").replace("__FEAT__", str(v["feat_no"]))
        if got != (v["code"] or ""):
            bad.append((fid, v["cond"], v["code"], got))
    return bad


FUNCS.setdefault("condition_check_gen", lambda ev, s: condition_check_gen(s))
