"""Batch 3: chara_card.rb 3565-4499（狀態：聖痕〜アクスガード、狀態汎用、フィールド、技 1-4/184/232/235/237/342/357/370 相關）。"""
from ..card import ARW, SWD
from ..db import Feat
from ..entrant import (DIRECTION_BACKWARD, DIRECTION_CHARA_CHANGE, DIRECTION_FORWARD, DIRECTION_PEND,
                       DIRECTION_STAY, FIELD_STATUS, POINT_CHECK_BATTLE)
from ..events import func
from ..generated import consts as C

# chara_card.rb: CONSTRAINT_FORWARD,CONSTRAINT_BACKWARD,CONSTRAINT_STAY,CONSTRAINT_CHARA_CHANGE=[1,2,4,8]
CONSTRAINT_FORWARD, CONSTRAINT_BACKWARD, CONSTRAINT_STAY, CONSTRAINT_CHARA_CHANGE = 1, 2, 4, 8


def _cur(ev):
    return ev.cc and ev.cc.index == ev.owner.current_chara_card_no


# ------------------ 聖痕
@func()
def check_stigmata_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_STIGMATA][1] > 0 and ev.owner.tmp_power > 0:
        ev.owner.tmp_power += ev.cc.status[C.STATE_STIGMATA][1]


@func()
def finish_stigmata_state(ev):
    pass


# ------------------ 能力低下
@func()
def check_state_down_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_STATE_DOWN][1] > 0 and ev.owner.tmp_power > 0:
        ev.owner.tmp_power -= ev.cc.status[C.STATE_STATE_DOWN][1]
        if ev.owner.tmp_power < 0:
            ev.owner.tmp_power = 0


@func()
def finish_state_down_state(ev):
    pass


# ------------------ 詛呪
@func()
def check_curse_attack_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_CURSE][1] > 0 and ev.owner.initiative and ev.duel.tmp_damage > 0:
        damage_cap = 10 - ev.cc.status[C.STATE_CURSE][1]
        if ev.instant_kill_guard_q(ev.owner) and damage_cap < 5:
            damage_cap = 5
        if ev.duel.tmp_damage > damage_cap:
            ev.duel.tmp_damage = damage_cap


# ------------------ 臨界
@func()
def check_bless_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_BLESS][1] > 0 and ev.owner.tmp_power > 0:
        v = ev.cc.status[C.STATE_BLESS][1]
        if 1 <= v <= 2:
            ev.owner.tmp_power += v
        elif v == 3:
            ev.owner.tmp_power += v + 2


# ------------------ 結界
@func()
def check_barrier_state(ev):
    if ev.owner.invincible and not ev.owner.initiative and ev.duel.tmp_damage > 0:
        ev.duel.tmp_damage = 0


# ------------------ 棍術
@func()
def check_attack_stick_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_STICK][0] == 1 and ev.cc.status[C.STATE_STICK][1] > 0 \
            and ev.owner.initiative and ev.owner.tmp_power > 0:
        ev.owner.tmp_power *= 2


@func()
def check_deffence_stick_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_STICK][0] == 2 and ev.cc.status[C.STATE_STICK][1] > 0 \
            and not ev.owner.initiative:
        ev.owner.tmp_power *= 2


@func()
def finish_stick_state(ev):
    pass


@func()
def change_stick_state(ev):
    s = ev.cc.status[C.STATE_STICK]
    if s[0] == 1:
        s[0] = 2
    elif s[0] == 2:
        s[0] = 1


# ------------------ 猫状態
@func()
def check_cat_state_attack(ev):
    if _cur(ev) and ev.cc.special_status[C.SPECIAL_STATE_CAT][1] > 0 and ev.owner.initiative \
            and ev.owner.tmp_power > 0:
        ev.owner.tmp_power = 13


@func()
def check_cat_state_defence(ev):
    if _cur(ev) and ev.cc.special_status[C.SPECIAL_STATE_CAT][1] > 0 and not ev.owner.initiative:
        ev.owner.tmp_power = 7


@func()
def finish_cat_state(ev):
    if _cur(ev) and ev.cc.special_status[C.SPECIAL_STATE_CAT][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_CAT][1] -= 1
        if ev.cc.special_status[C.SPECIAL_STATE_CAT][1] == 0:
            ev.off_transform_sequence(True)
        else:
            ev.update_cat_state_event(True, ev.owner.current_chara_card_no, True)


# ------------------ 人形
@func()
def finish_doll_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_DOLL][1] > 0:
        if ev.cc.status_update:
            ev.cc.status[C.STATE_DOLL][1] -= 1
        ev.update_buff_event(True, C.STATE_DOLL, ev.cc.status[C.STATE_DOLL][0])


# ------------------ 断絶
@func()
def finish_dark_state(ev):
    if _cur(ev) and ev.cc.status[C.STATE_DARK][1] > 0:
        if ev.cc.status_update:
            ev.cc.status[C.STATE_DARK][1] -= 1
        ev.update_buff_event(True, C.STATE_DARK, ev.cc.status[C.STATE_DARK][0])


@func("is_dark_q")
def is_dark_q(ev):
    return ev.cc.status[C.STATE_DARK][1] > 0


# ------------------ Anti Septic
@func()
def check_antiseptic_state_change(ev):
    if ev.feats_enable.get(C.FEAT_ANTISEPTIC):
        ev.on_feat_event(C.FEAT_ANTISEPTIC)
    else:
        ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC][1] = 0


@func()
def finish_antiseptic_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC][1] -= 1
        if ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC][1] > 0:
            ev.feats_enable[C.FEAT_ANTISEPTIC] = True
            ev.on_feat_event(C.FEAT_ANTISEPTIC)


# ------------------ 磁場
@func()
def finish_magnetic_field_state(ev):
    if _cur(ev) and ev.cc.special_status[C.SPECIAL_STATE_MAGNETIC_FIELD][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_MAGNETIC_FIELD][1] -= 1


@func("is_magnetic_q")
def is_magnetic_q(ev):
    return ev.cc.special_status[C.SPECIAL_STATE_MAGNETIC_FIELD][1] > 0


# ------------------ シャープンエッジ
@func()
def check_sharpen_edge_state_change(ev):
    if ev.feats_enable.get(C.FEAT_SHARPEN_EDGE):
        ev.on_feat_event(C.FEAT_SHARPEN_EDGE)
    else:
        ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] = 0


@func()
def use_sharpen_edge_state_damage(ev):
    if _cur(ev) and not ev.owner.initiative and \
            ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] > 0 and \
            ev.feats_enable.get(C.FEAT_SHARPEN_EDGE):
        if ev.duel.tmp_damage > 0:
            ev.owner.duel_message_event(C.DUEL_MSGDLG_AVOID_DAMAGE, ev.duel.tmp_damage)
            ev.duel.tmp_damage = 0
            ss = ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE]
            ev.set_state(ss, 1, ss[1] - 1)
            if ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] == 0:
                ev.finish_sharpen_edge_feat()


@func()
def finish_sharpen_edge_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] > 0:
        ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] = 0
        ev.finish_sharpen_edge_feat()


# ------------------ ドロー枚数制限
@func()
def check_dealing_restriction_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION][1] > 0:
        ev.foe.cards_max = ev.foe.cards_max - ev.cc.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION][0]


@func()
def finish_dealing_restriction_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION][1] > 0:
        ev.foe.cards_max = ev.foe.cards_max + ev.cc.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION][0]
        ev.cc.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION][1] = 0


# ------------------ 行動制限
@func()
def check_constraint_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][1] > 0:
        ev.owner.constraint_event(ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][0])


@func()
def finish_constraint_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][1] > 0:
        ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][1] = 0
        ev.owner.constraint_event(0)


@func("forbidden_direction_q")
def forbidden_direction_q(ev, dir_):
    if dir_ == DIRECTION_PEND:
        return False
    if ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][1] == 0:
        return False
    flg = ev.cc.special_status[C.SPECIAL_STATE_CONSTRAINT][0]
    const_bit = 0
    if dir_ == DIRECTION_FORWARD:
        const_bit = CONSTRAINT_FORWARD
    elif dir_ == DIRECTION_BACKWARD:
        const_bit = CONSTRAINT_BACKWARD
    elif dir_ == DIRECTION_STAY:
        const_bit = CONSTRAINT_STAY
    elif dir_ == DIRECTION_CHARA_CHANGE:
        const_bit = CONSTRAINT_CHARA_CHANGE
    return (flg & const_bit) == const_bit


# ------------------ ダメージ追加 (クライド)
@func()
def check_damage_insurance_change(ev):
    if ev.feats_enable.get(C.FEAT_MEXTLI):
        ev.on_feat_event(C.FEAT_MEXTLI)
    else:
        ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE][1] = 0


@func()
def use_damage_insurance_damage(ev):
    if _cur(ev) and ev.owner.initiative and \
            ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE][1] > 0 and \
            ev.feats_enable.get(C.FEAT_MEXTLI):
        if ev.owner.tmp_power > 0 and ev.duel.tmp_damage <= 0:
            if ev.owner.distance == 1:
                dmg = ev.owner.current_weapon_bonus_at(0)
                if ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE][0] > 1:
                    dmg += ev.owner.current_weapon_bonus_at(4)
            else:
                dmg = ev.owner.current_weapon_bonus_at(4)
                if ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE][0] > 1:
                    dmg += ev.owner.current_weapon_bonus_at(0)
            if dmg < 1:
                dmg = 0
            else:
                dmg = (dmg + 1) // 2
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
        ev.finish_mextli_feat()


# ------------------ スキル上書き (グレゴール)
@func()
def finish_override_skill_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL][1] -= 1
        if ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL][1] <= 0:
            ev.reset_override_feats()


def _ofget(d, k):
    # Ruby の symbol キー（:foe_index）。翻訳側で文字列キーを使う前提だが両方許容する。
    if not isinstance(d, dict):
        return None
    return d.get(k)


@func()
def reset_override_feats(ev):
    of = ev.override_feats
    if of and 3 in of and _ofget(of[3], "foe_index") is not None and _ofget(of[3], "foe_index") is not False:
        ev.foe.chara_cards[_ofget(of[3], "foe_index")].reset_override_my_feats()
    if of and 3 in of:
        ev.owner.chara_cards[_ofget(of[3], "owner_index")].reset_override_my_feats()
    ev.override_feats = {}


# ------------------ ヌイグルミ
@func()
def check_stuffed_toys_state_damage(ev):
    if ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] > 0 and ev.owner.initiative \
            and ev.owner.tmp_power > 0:
        ev.owner.duel_message_event(C.DUEL_MSGDLG_DOLL_ATK)
        for _ in range(ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1]):
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 1))


@func()
def finish_stuffed_toys_state_damage(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] > 0 \
            and ev.duel.tmp_damage > 0:
        ev.foe.duel_message_event(C.DUEL_MSGDLG_DOLL_CRASH)
        ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] -= 1
        ev.stuffed_toys_set_event(True, ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1])


# ------------------ 監視
@func()
def use_monitoring_state_before_check(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_MONITORING][1] > 0:
        ev.monitoring_feat_before_hp = ev.owner.hit_points[ev.owner.current_chara_card_no]


@func()
def use_monitoring_state_after_check(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_MONITORING][1] > 0 and \
            ev.monitoring_feat_before_hp < ev.owner.hit_points[ev.owner.current_chara_card_no]:
        heal_pt = ev.owner.hit_points[ev.owner.current_chara_card_no] - ev.monitoring_feat_before_hp
        if heal_pt > 0:
            ev.foe.healed_event(heal_pt)


@func()
def finish_monitoring_state(ev):
    if ev.cc and ev.cc.using and ev.cc.special_status[C.SPECIAL_STATE_MONITORING][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_MONITORING][1] -= 1
        ev.owner.monitoring = False


# ------------------ 時差ドロー
@func()
def finish_time_lag_draw_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_DROW][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_DROW][1] -= 1
        if ev.owner.initiative:
            cards = ev.duel.deck.draw_cards_event(4)
            for c in cards:
                ev.owner.dealed_event(c)
            ev.owner.special_dealed_event(cards)


# ------------------ 時差バフ
@func()
def finish_time_lag_buff_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_BUFF][1] > 0:
        if ev.cc.status_update:
            ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_BUFF][1] -= 1
        if not ev.cc.using:
            return
        pw = ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_BUFF][0]
        buffed = ev.set_state(ev.cc.status[C.STATE_ATK_UP], pw, 1)
        if buffed:
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP,
                             ev.cc.status[C.STATE_ATK_UP][0], ev.cc.status[C.STATE_ATK_UP][1])
        fst = ev.foe.current_chara_card.status
        buffed = ev.set_state(fst[C.STATE_DEF_DOWN], pw, 1)
        if buffed:
            fst = ev.foe.current_chara_card.status
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_DEF_DOWN,
                             fst[C.STATE_DEF_DOWN][0], fst[C.STATE_DEF_DOWN][1])


# ------------------ マシンセル (エイダR)
@func()
def check_machine_cell_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL][1] > 0:
        if ev.owner.tmp_power < 1:
            ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL][1] = 0


@func()
def use_machine_cell_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL][1] > 0 and ev.owner.initiative:
        if ev.owner.distance > 1:
            ev.duel.tmp_damage += 2


@func()
def finish_machine_cell_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL][1] > 0:
        ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL][1] -= 1


# ------------------ アクスガード (フロレンスR)
@func()
def check_ax_guard_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] > 0:
        if ev.owner.tmp_power < 1:
            ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] = 0


@func()
def use_ax_guard_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] > 0 and not ev.owner.initiative:
        ev.duel.tmp_damage = ev.duel.tmp_damage // 2


@func()
def finish_ax_guard_state(ev):
    if ev.cc and ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] > 0:
        ev.cc.special_status[C.SPECIAL_STATE_AX_GUARD][1] -= 1


# ------------------ ステータス汎用
@func()
def state_adjust(ev, player, index, id_, value, turn):
    target = ev.owner if player else ev.foe
    tmp_value = value
    tmp_turn = turn
    tcc = target.chara_cards[index]
    if tcc.event.passives_enable.get(C.PASSIVE_CURSE_SIGN) and turn > 0:
        if id_ in (C.STATE_STOP, C.STATE_STIGMATA, C.STATE_STATE_DOWN, C.STATE_STICK, C.STATE_CURSE,
                   C.STATE_BLESS, C.STATE_TARGET):
            pass
        else:
            tmp_turn = turn + 1
            if tmp_turn > 9:
                tmp_turn = 9
            if tmp_turn > turn:
                tcc.status[id_][1] = tmp_turn
    return [tmp_value, tmp_turn]


@func()
def check_exclusive_state(ev, player, index, id_, value, turn):
    target = ev.owner if player else ev.foe
    st = target.chara_cards[index].status
    if id_ == C.STATE_POISON:
        if st[C.STATE_POISON2][1] > 0:
            st[C.STATE_POISON2][1] = 0
            ev.off_buff_event(player, index, C.STATE_POISON2, st[C.STATE_POISON2][0])
    elif id_ == C.STATE_POISON2:
        if st[C.STATE_POISON][1] > 0:
            st[C.STATE_POISON][1] = 0
            ev.off_buff_event(player, index, C.STATE_POISON, st[C.STATE_POISON][0])


# ------------------ フィールド状態
@func()
def check_field_status_finish_turn(ev):
    if ev.cc and ev.cc.using:
        owner, foe = ev.owner, ev.foe
        for i, val in enumerate(list(owner.field_status)):
            if val[1] > 0:
                val[1] -= 1
                if i == FIELD_STATUS["FOG"]:
                    foe.move_action(0)
                    owner.move_action(0)
                    owner.set_field_status_event(i, val[0], val[1])
                elif i == FIELD_STATUS["AC_LOCK"]:
                    owner.set_field_status(i, val[0], val[1])
        # Ruby: CharaCard#check_feat_range_free= は method_missing で CharaCardEvent に転送される
        foe.current_chara_card.event.check_feat_range_free = False
        foe.bp_calc_range_free = False
        owner.clear_card_locks_event()
        foe.clear_card_locks_event()


# ------------------ 技の共通パターン
def _check(ev, no):
    ev.cc.owner.reset_feat_on_cards(no)
    ev.check_feat(no)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


def _use_pow(ev, no):
    if ev.feats_enable.get(no):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[no])


def _finish_off(ev, no):
    if ev.feats_enable.get(no):
        ev.feats_enable[no] = False
        ev.use_feat_event(ev.feats[no])


def _finish_keep(ev, no):
    if ev.feats_enable.get(no):
        ev.use_feat_event(ev.feats[no])


# 強打
@func()
def check_smash_feat(ev):
    _check(ev, C.FEAT_SMASH)


@func()
def use_smash_feat(ev):
    _use_pow(ev, C.FEAT_SMASH)


@func()
def finish_smash_feat(ev):
    _finish_off(ev, C.FEAT_SMASH)


# ブラッディハウル
@func()
def check_bloody_howl_feat(ev):
    _check(ev, C.FEAT_BLOODY_HOWL)


@func()
def use_bloody_howl_feat(ev):
    _use_pow(ev, C.FEAT_BLOODY_HOWL)


@func()
def finish_bloody_howl_feat(ev):
    _finish_keep(ev, C.FEAT_BLOODY_HOWL)


@func()
def use_bloody_howl_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLOODY_HOWL):
        ev.feats_enable[C.FEAT_BLOODY_HOWL] = False
        tmp_hp_before = ev.foe.hit_point()
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.owner.tmp_power // 10))
        tmp_hp_after = ev.foe.hit_point()
        ev.owner.healed_event(tmp_hp_before - tmp_hp_after)


# 精密射撃
@func()
def check_aiming_feat(ev):
    _check(ev, C.FEAT_AIMING)


@func()
def use_aiming_feat(ev):
    _use_pow(ev, C.FEAT_AIMING)


@func()
def finish_aiming_feat(ev):
    _finish_off(ev, C.FEAT_AIMING)


# 精密射撃(復活)
@func()
def check_precision_fire_feat(ev):
    _check(ev, C.FEAT_PRECISION_FIRE)


@func()
def use_precision_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_PRECISION_FIRE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_PRECISION_FIRE])
        ev.precision_fire_arrow_const = ev.cc.owner.get_table_max_value(ARW)


@func()
def finish_precision_fire_feat(ev):
    _finish_keep(ev, C.FEAT_PRECISION_FIRE)


@func()
def use_precision_fire_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PRECISION_FIRE):
        ev.feats_enable[C.FEAT_PRECISION_FIRE] = False
        if ev.foe.distance == 3 and ev.precision_fire_arrow_const > 2:
            ev.duel.second_entrant().damaged_event(
                ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.precision_fire_arrow_const - 2))


# 雷撃
@func()
def check_strike_feat(ev):
    _check(ev, C.FEAT_STRIKE)


@func()
def use_strike_feat(ev):
    _use_pow(ev, C.FEAT_STRIKE)


@func()
def finish_strike_feat(ev):
    _finish_keep(ev, C.FEAT_STRIKE)


@func()
def use_strike_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_STRIKE):
        if ev.duel.tmp_damage > 0:
            aca = ev.duel.rng.shuffle(ev.foe.cards)
            for a in range(ev.duel.tmp_damage):
                if a < len(aca) and aca[a] is not None:
                    ev.discard(ev.foe, aca[a])
        ev.feats_enable[C.FEAT_STRIKE] = False


# 連続技
@func()
def check_combo_feat(ev):
    _check(ev, C.FEAT_COMBO)


@func()
def use_combo_feat(ev):
    _use_pow(ev, C.FEAT_COMBO)
    from .. import db as _db
    if _db.USE_REVIVE and ev.feats_enable.get(C.FEAT_COMBO) and ev.feats[C.FEAT_COMBO] == 45:
        # Revive 版 Ex幻影劍舞：ATK+6，再加上場上劍卡張數×2
        ev.cc.owner.tmp_power += ev.owner.get_type_table_count(SWD) * 2


@func()
def finish_combo_feat(ev):
    _finish_off(ev, C.FEAT_COMBO)


# ソードダンス(復活)
@func()
def check_sword_dance_feat(ev):
    _check(ev, C.FEAT_SWORD_DANCE)


@func()
def use_sword_dance_feat(ev):
    if ev.feats_enable.get(C.FEAT_SWORD_DANCE):
        ev.cc.owner.tmp_power += ev.owner.get_type_table_count(SWD) * Feat.pow(ev.feats[C.FEAT_SWORD_DANCE])
        s = ev.sword_dance_card_set = ev.owner.get_card_points_set(SWD)
        if s[0] and s[2] and s[4] and s[6]:
            ev.cc.owner.tmp_power *= 3
        elif s[0] and s[2] and s[4]:
            ev.cc.owner.tmp_power *= 2


@func()
def finish_sword_dance_feat(ev):
    _finish_keep(ev, C.FEAT_SWORD_DANCE)


@func()
def use_sword_dance_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SWORD_DANCE):
        ev.feats_enable[C.FEAT_SWORD_DANCE] = False
        for i, a in enumerate(ev.sword_dance_card_set):
            if not a:
                break
            if i > 0:
                ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, i))
