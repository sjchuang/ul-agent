"""批次 2：chara_card.rb 2696-3564（目覚めしもの〜生命の守り人の被動、基本狀態 1-17/23-25）。"""
from ..card import DEF
from ..db import Charactor, PassiveSkill
from ..events import func
from ..generated import consts as C

# chara_card.rb:558 / 575 / 581
IS_NOT_HOSTILE_DAMAGE = True
ROCK_SPIRITS_ID = list(range(30125, 30128 + 1))
TARGET_TYPE_SINGLE = 0


def _cur(ev):
    """Ruby: @cc && @cc.index == owner.current_chara_card_no"""
    return ev.cc is not None and ev.cc.index == ev.owner.current_chara_card_no


def _not_stopped(ev):
    return ev.cc.status[C.STATE_STOP][1] == 0


def _off(ev, pno):
    if ev.passives_enable.get(pno):
        ev.off_passive_event(True, pno)
        ev.passives_enable[pno] = False


# ------------------
# 目覚めしもの
# ------------------
@func()
def check_awakening_one_passive(ev):
    if ev.cc.using and ev.owner.initiative and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_AWAKENING_ONE)


@func()
def finish_awakening_one_passive(ev):
    _off(ev, C.PASSIVE_AWAKENING_ONE)


# ------------------
# サーボスカル
# ------------------
@func()
def check_servo_skull_passive(ev):
    if ev.cc.using and ev.owner.initiative and ev.owner.current_hit_point_max() // 2 <= ev.owner.hit_point():
        ev.force_on_passive(C.PASSIVE_SERVO_SKULL)
    else:
        ev.force_off_passive(C.PASSIVE_SERVO_SKULL)


@func()
def use_servo_skull_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_SERVO_SKULL):
        pow_ = PassiveSkill.pow(ev.passives[C.PASSIVE_SERVO_SKULL])
        ev.owner.tmp_power += pow_


@func()
def finish_servo_skull_passive(ev):
    _off(ev, C.PASSIVE_SERVO_SKULL)


# ------------------
# 2016,12イベント(raid)
# ------------------
@func()
def check_ev201612_passive(ev):
    if ev.cc.using and ev.owner.initiative and ev.foe.current_chara_card.kind == C.CC_KIND_PROFOUND_BOSS:
        ev.force_on_passive(C.PASSIVE_EV201612)
    else:
        ev.force_off_passive(C.PASSIVE_EV201612)


@func()
def use_ev201612_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_EV201612):
        pow_ = PassiveSkill.pow(ev.passives[C.PASSIVE_EV201612])
        ev.owner.tmp_power += pow_


@func()
def finish_ev201612_passive(ev):
    _off(ev, C.PASSIVE_EV201612)


# ------------------
# ハイプロテクション
# ------------------
@func()
def check_high_protection_passive(ev):
    if ev.cc.using and not ev.owner.initiative and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_HIGH_PROTECTION)


@func()
def use_high_protection_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HIGH_PROTECTION):
        ev.high_protection_def_card_point = ev.cc.owner.table_point_check(DEF)
        ev.owner.tmp_power += ev.high_protection_def_card_point * PassiveSkill.pow(ev.passives[C.PASSIVE_HIGH_PROTECTION])


@func()
def finish_high_protection_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HIGH_PROTECTION) and ev.high_protection_def_card_point > 0:
        st = ev.cc.status[C.STATE_DEF_DOWN]
        ev.set_state(st, ev.high_protection_def_card_point * 2, 2)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_DEF_DOWN, st[0], st[1])
    ev.off_passive_event(True, C.PASSIVE_HIGH_PROTECTION)
    ev.passives_enable[C.PASSIVE_HIGH_PROTECTION] = False


# ------------------
# パペットマスター
# ------------------
@func()
def check_puppet_master_passive(ev):
    if ev.cc.using and not ev.owner.initiative and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_PUPPET_MASTER)


@func()
def use_puppet_master_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_PUPPET_MASTER):
        foe = ev.foe
        if foe.current_chara_card.status[C.STATE_BIND][1] == 0:
            return
        # 相手の手札を奪う
        for _ in range(PassiveSkill.pow(ev.passives[C.PASSIVE_PUPPET_MASTER])):
            if len(foe.cards) == 0:
                break
            ev.steal_deal(foe.cards[ev.rand(len(foe.cards))])
        # 相手の使用カードを奪う
        for _ in range(PassiveSkill.pow(ev.passives[C.PASSIVE_PUPPET_MASTER])):
            tbl = foe.battle_table()
            if len(tbl) == 0:
                return
            ev.cc.owner.grave_dealed_event([tbl.pop(ev.rand(len(tbl)))])


@func()
def finish_puppet_master_passive(ev):
    _off(ev, C.PASSIVE_PUPPET_MASTER)


# ------------------
# 精密射撃+（武器用）
# ------------------
@func()
def check_aiming_plus_passive(ev):
    if ev.cc.using and ev.owner.initiative and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_AIMING_PLUS)


@func()
def use_aiming_plus_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_AIMING_PLUS) and ev.feats_enable.get(C.FEAT_AIMING):
        ev.cc.owner.tmp_power += PassiveSkill.pow(ev.passives[C.PASSIVE_AIMING_PLUS])


@func()
def finish_aiming_plus_passive(ev):
    _off(ev, C.PASSIVE_AIMING_PLUS)


# ------------------
# AC条件緩和
# ------------------
@func()
def check_easing_card_condition_passive(ev):
    if ev.cc.using:
        ev.force_on_passive(C.PASSIVE_EASING_CARD_CONDITION)
        if not ev.easing_card_condition_passive_used:
            ev.easing_card_condition(PassiveSkill.pow(ev.passives[C.PASSIVE_EASING_CARD_CONDITION]))
            ev.easing_card_condition_passive_used = True


# ------------------
# 岩石割り
# ------------------
@func()
def check_rock_crusher_passive(ev):
    if ev.cc.using and ev.foe.current_chara_card.id in ROCK_SPIRITS_ID:
        ev.check_and_on_passive(C.PASSIVE_ROCK_CRUSHER)


@func()
def use_rock_crusher_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_ROCK_CRUSHER) and ev.owner.initiative:
        if ev.duel.tmp_damage > 0 and ev.foe.current_chara_card.id in ROCK_SPIRITS_ID:
            ev.duel.tmp_damage = int(ev.duel.tmp_damage * ev.get_rock_crusher_multi_num())


@func()
def finish_rock_crusher_passive(ev):
    _off(ev, C.PASSIVE_ROCK_CRUSHER)


@func()
def rock_crusher_q(ev, target):
    # Ruby: include?(...) && @passives_enable[...]（回傳後者的值）
    if target.current_chara_card.id in ROCK_SPIRITS_ID:
        return ev.passives_enable.get(C.PASSIVE_ROCK_CRUSHER)
    return False


@func()
def get_rock_crusher_multi_num(ev):
    p = PassiveSkill.pow(ev.passives[C.PASSIVE_ROCK_CRUSHER])
    return 1.5 if p == 1 else p


# ------------------
# 荊棘符
# ------------------
@func()
def check_brambles_card_passive(ev):
    if ev.cc.using:
        ev.force_on_passive(C.PASSIVE_BRAMBLES_CARD)


@func()
def use_brambles_card_passive(ev):
    if _cur(ev) and ev.passives_enable.get(C.PASSIVE_BRAMBLES_CARD):
        owner, foe = ev.owner, ev.foe
        dmg = 2 if owner.move_point_abs() > 2 else owner.move_point_abs()
        owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, dmg), IS_NOT_HOSTILE_DAMAGE)
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, dmg))


@func()
def finish_brambles_card_passive(ev):
    _off(ev, C.PASSIVE_BRAMBLES_CARD)


# ------------------
# オーガアーム
# ------------------
@func()
def check_ogre_arm_passive(ev):
    if ev.cc.using and ev.owner.initiative and _not_stopped(ev) and ev.owner.distance == 1:
        ev.check_and_on_passive(C.PASSIVE_OGRE_ARM)


@func()
def use_ogre_arm_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_OGRE_ARM) and ev.owner.initiative:
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage = int(ev.duel.tmp_damage * PassiveSkill.pow(ev.passives[C.PASSIVE_OGRE_ARM]))


@func()
def finish_ogre_arm_passive(ev):
    _off(ev, C.PASSIVE_OGRE_ARM)


# ------------------
# 紅の意志
# ------------------
@func()
def check_crimson_will_passive(ev):
    if ev.cc.using and not ev.owner.initiative and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_CRIMSON_WILL)


@func()
def use_crimson_will_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_CRIMSON_WILL):
        if 1 <= ev.duel.tmp_damage <= PassiveSkill.pow(ev.passives[C.PASSIVE_CRIMSON_WILL]):
            st = ev.cc.status[C.STATE_BERSERK]
            ev.set_state(st, 1, 1)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BERSERK, st[0], st[1])


@func()
def finish_crimson_will_passive(ev):
    _off(ev, C.PASSIVE_CRIMSON_WILL)


# ------------------
# 生命の守り人
# ------------------
@func()
def check_guardian_of_life_passive(ev):
    if ev.cc.using and _not_stopped(ev):
        ev.check_and_on_passive(C.PASSIVE_GUARDIAN_OF_LIFE)


def _guardian_stigmata(ev):
    st = ev.cc.status[C.STATE_STIGMATA]
    pow_ = PassiveSkill.pow(ev.passives[C.PASSIVE_GUARDIAN_OF_LIFE])
    if st[1] > 0:
        st[1] += pow_
        if st[1] > 9:
            st[1] = 9
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, st[0], st[1])
    else:
        ev.set_state(st, 1, pow_)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, st[0], st[1])


@func()
def use_guardian_of_life_passive_defense(ev):
    if ev.passives_enable.get(C.PASSIVE_GUARDIAN_OF_LIFE) and not ev.owner.initiative:
        if ev.duel.tmp_damage > 0:
            _guardian_stigmata(ev)


@func()
def use_guardian_of_life_passive_attack(ev):
    if ev.passives_enable.get(C.PASSIVE_GUARDIAN_OF_LIFE) and ev.owner.initiative:
        if ev.duel.tmp_damage <= 0:
            _guardian_stigmata(ev)


@func()
def finish_guardian_of_life_passive(ev):
    _off(ev, C.PASSIVE_GUARDIAN_OF_LIFE)


# ===========================================
# ステータス関連のイベント
# ===========================================
def _countdown(ev, state_no):
    """共通：@cc.status[X][1] -= 1 if status_update; update_buff_event(true, X, power)"""
    st = ev.cc.status[state_no]
    if ev.cc.status_update:
        st[1] -= 1
    ev.update_buff_event(True, state_no, st[0])


def _active(ev, state_no):
    return _cur(ev) and ev.cc.status[state_no][1] > 0


# 毒
@func()
def check_poison_state(ev):
    if _active(ev, C.STATE_POISON):
        pass


@func()
def finish_poison_state(ev):
    if _active(ev, C.STATE_POISON):
        if ev.owner.hit_point() > 0:
            ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)
        _countdown(ev, C.STATE_POISON)


# 猛毒
@func()
def check_poison2_state(ev):
    if _active(ev, C.STATE_POISON2):
        pass


@func()
def finish_poison2_state(ev):
    if _active(ev, C.STATE_POISON2):
        if ev.owner.hit_point() > 0:
            ev.owner.damaged_event(2, IS_NOT_HOSTILE_DAMAGE)
        _countdown(ev, C.STATE_POISON2)


# 麻痺
@func()
def check_paralysis_state(ev):
    if _active(ev, C.STATE_PARALYSIS):
        ev.owner.move_point = 0


@func()
def finish_paralysis_state(ev):
    if _active(ev, C.STATE_PARALYSIS):
        _countdown(ev, C.STATE_PARALYSIS)


# ATKアップ
@func()
def check_attack_up_state(ev):
    if _active(ev, C.STATE_ATK_UP) and ev.owner.initiative and ev.owner.tmp_power > 0:
        ev.owner.tmp_power += ev.cc.status[C.STATE_ATK_UP][0]


@func()
def finish_attack_up_state(ev):
    if _active(ev, C.STATE_ATK_UP):
        _countdown(ev, C.STATE_ATK_UP)


# ATKダウン
@func()
def check_attack_down_state(ev):
    if _active(ev, C.STATE_ATK_DOWN) and ev.owner.initiative and ev.owner.tmp_power > 0:
        ev.owner.tmp_power -= ev.cc.status[C.STATE_ATK_DOWN][0]


@func()
def finish_attack_down_state(ev):
    if _active(ev, C.STATE_ATK_DOWN):
        _countdown(ev, C.STATE_ATK_DOWN)


# DEFアップ
@func()
def check_deffence_up_state(ev):
    if _active(ev, C.STATE_DEF_UP) and not ev.owner.initiative:
        ev.owner.tmp_power += ev.cc.status[C.STATE_DEF_UP][0]


@func()
def finish_deffence_up_state(ev):
    if _active(ev, C.STATE_DEF_UP):
        _countdown(ev, C.STATE_DEF_UP)


# DEFダウン
@func()
def check_deffence_down_state(ev):
    if _active(ev, C.STATE_DEF_DOWN) and not ev.owner.initiative:
        ev.owner.tmp_power -= ev.cc.status[C.STATE_DEF_DOWN][0]


@func()
def finish_deffence_down_state(ev):
    if _active(ev, C.STATE_DEF_DOWN):
        _countdown(ev, C.STATE_DEF_DOWN)


# MOVEアップ
@func()
def check_move_up_state(ev):
    if _active(ev, C.STATE_MOVE_UP):
        ev.owner.tmp_power += ev.cc.status[C.STATE_MOVE_UP][0]


@func()
def finish_move_up_state(ev):
    if _active(ev, C.STATE_MOVE_UP):
        _countdown(ev, C.STATE_MOVE_UP)


# MOVEダウン
@func()
def check_move_down_state(ev):
    if _active(ev, C.STATE_MOVE_DOWN):
        owner = ev.owner
        if owner.tmp_power > 0:
            owner.tmp_power -= ev.cc.status[C.STATE_MOVE_DOWN][0]
            if owner.tmp_power < 0:
                owner.tmp_power = 0
        elif owner.tmp_power < 0:
            owner.tmp_power += ev.cc.status[C.STATE_MOVE_DOWN][0]
            if owner.tmp_power > 0:
                owner.tmp_power = 0


@func()
def finish_move_down_state(ev):
    if _active(ev, C.STATE_MOVE_DOWN):
        _countdown(ev, C.STATE_MOVE_DOWN)


# バーサーク
@func()
def check_berserk_state(ev):
    if _active(ev, C.STATE_BERSERK):
        ev.duel.tmp_damage = ev.duel.tmp_damage * 2


@func()
def finish_berserk_state(ev):
    if _active(ev, C.STATE_BERSERK):
        _countdown(ev, C.STATE_BERSERK)


# 停止
@func()
def check_attack_stop_state(ev):
    if _active(ev, C.STATE_STOP):
        ev.owner.attack_done()  # 即決定


@func()
def check_deffence_stop_state(ev):
    if _active(ev, C.STATE_STOP):
        ev.owner.deffence_done()  # 即決定


@func()
def finish_stop_state(ev):
    if _active(ev, C.STATE_STOP):
        _countdown(ev, C.STATE_STOP)


# 封印
@func()
def check_seal_state(ev):
    if _active(ev, C.STATE_SEAL):
        pass


@func()
def finish_seal_state(ev):
    if _active(ev, C.STATE_SEAL):
        _countdown(ev, C.STATE_SEAL)


# 自壊
@func()
def check_dead_count_state(ev):
    if _active(ev, C.STATE_DEAD_COUNT):
        pass


@func()
def finish_dead_count_state(ev):
    if _active(ev, C.STATE_DEAD_COUNT):
        st = ev.cc.status[C.STATE_DEAD_COUNT]
        if ev.cc.status_update:
            st[1] -= 1
        if st[1] <= 0:
            ev.cc.owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.owner), IS_NOT_HOSTILE_DAMAGE)
        ev.update_buff_event(True, C.STATE_DEAD_COUNT, st[0])


# 操想
@func()
def check_control_state(ev):
    if _active(ev, C.STATE_CONTROL):
        pass


@func()
def finish_control_state(ev):
    cc = ev.cc
    if cc is not None and cc.status[C.STATE_CONTROL][1] > 0 \
            and "revisers" not in Charactor.attribute(cc.charactor_id):
        st = cc.status[C.STATE_CONTROL]
        if cc.status_update:
            st[1] -= 1
        if st[1] <= 0:
            ev.attribute_party_damage(ev.owner, cc.index, 99, C.ATTRIBUTE_DEATH, TARGET_TYPE_SINGLE, 1,
                                      IS_NOT_HOSTILE_DAMAGE)
        if cc.index == ev.owner.current_chara_card_no:
            ev.update_buff_event(True, C.STATE_CONTROL, st[0])
        else:
            ev.update_buff_event(True, C.STATE_CONTROL, st[0], cc.index)


# 不死
@func()
def check_undead_state(ev):
    if _active(ev, C.STATE_UNDEAD) and not ev.owner.initiative:
        ev.duel.tmp_damage = 0


@func()
def finish_undead_state(ev):
    if _active(ev, C.STATE_UNDEAD):
        _countdown(ev, C.STATE_UNDEAD)


# 不死2
@func()
def check_undead2_state(ev):
    if _active(ev, C.STATE_UNDEAD2) and not ev.owner.initiative:
        ev.duel.tmp_damage = 0


@func()
def finish_undead2_state(ev):
    if _active(ev, C.STATE_UNDEAD2):
        _countdown(ev, C.STATE_UNDEAD2)


# 石化
@func()
def check_stone_state(ev):
    if _active(ev, C.STATE_STONE):
        owner, foe = ev.owner, ev.foe
        if (foe.current_chara_card.event.passives_enable.get(C.PASSIVE_AWAKENING_ONE) and not owner.initiative) or \
                (owner.current_chara_card.event.passives_enable.get(C.PASSIVE_AWAKENING_ONE) and owner.initiative):
            return
        ev.duel.tmp_damage = int(ev.duel.tmp_damage * 0.5)


@func()
def finish_stone_state(ev):
    if _active(ev, C.STATE_STONE):
        _countdown(ev, C.STATE_STONE)


# リジェネ
@func()
def check_regene_state(ev):
    pass


@func()
def finish_regene_state(ev):
    if _active(ev, C.STATE_REGENE):
        ev.owner.healed_event(1)
        _countdown(ev, C.STATE_REGENE)


# 呪縛
@func()
def check_bind_state(ev):
    if _active(ev, C.STATE_BIND):
        owner = ev.owner
        dmg = 2 if owner.move_point_abs() > 2 else owner.move_point_abs()
        p = ev.cc.status[C.STATE_BIND][0]
        add_dmg = p - 1 if p > 1 else 0
        owner.damaged_event(dmg + add_dmg, IS_NOT_HOSTILE_DAMAGE)


@func()
def finish_bind_state(ev):
    if _active(ev, C.STATE_BIND):
        _countdown(ev, C.STATE_BIND)


# 混沌
@func()
def check_chaos_state(ev):
    if _active(ev, C.STATE_CHAOS):
        ev.owner.tmp_power *= 2


@func()
def finish_chaos_state(ev):
    if _active(ev, C.STATE_CHAOS):
        _countdown(ev, C.STATE_CHAOS)
