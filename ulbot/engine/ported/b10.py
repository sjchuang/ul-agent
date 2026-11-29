"""Batch 10: chara_card.rb 10829-11766.

Feats 140-161: パーフェクトデッド / 破壊の歯車 / パワーシフト / キルショット / ディフレクト /
炎の供物 / 黄金の手 / 焔の監獄 / 時間停止 / 即死防御 / 奇数即死 / 善悪の彼岸 / 道連れ / 偶数即死 /
幽冥の夜 / 人形の軍勢 / 混沌の渦 / プロミネンス / バトルアックス / MOAB / オーバーヒート / 蒼き薔薇
"""
from __future__ import annotations

from ..card import ARW
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# chara_card.rb 557-564
IS_NOT_HOSTILE_DAMAGE = True


def _draw_and_deal(ev, n):
    """@cc.owner.special_dealed_event(duel.deck.draw_cards_event(n).each{ |c| @cc.owner.dealed_event(c)})"""
    cards = ev.duel.deck.draw_cards_event(n)
    for c in cards:
        ev.cc.owner.dealed_event(c)
    ev.cc.owner.special_dealed_event(cards)


def _check(ev, feat_no, point):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(point)


def _finish(ev, feat_no):
    if ev.feats_enable.get(feat_no):
        ev.use_feat_event(ev.feats[feat_no])


# ------------------ パーフェクトデッド (140) ------------------
@func()
def check_perfect_dead_feat(ev):
    _check(ev, C.FEAT_PERFECT_DEAD, POINT_CHECK_BATTLE)


@func()
def use_perfect_dead_feat(ev):
    pass


@func()
def finish_perfect_dead_feat(ev):
    _finish(ev, C.FEAT_PERFECT_DEAD)


@func()
def use_perfect_dead_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PERFECT_DEAD):
        if ev.owner.hit_point() <= ev.duel.tmp_damage:
            ev.duel.first_entrant().damaged_event(
                ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.foe, ev.duel.tmp_damage))
        ev.feats_enable[C.FEAT_PERFECT_DEAD] = False


# ------------------ 破壊の歯車 (141) ------------------
@func()
def check_destruct_gear_feat(ev):
    _check(ev, C.FEAT_DESTRUCT_GEAR, POINT_CHECK_BATTLE)


@func()
def use_destruct_gear_feat(ev):
    pass


@func()
def finish_destruct_gear_feat(ev):
    _finish(ev, C.FEAT_DESTRUCT_GEAR)


@func()
def use_destruct_gear_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DESTRUCT_GEAR):
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage = ev.duel.tmp_damage * Feat.pow(ev.feats[C.FEAT_DESTRUCT_GEAR])
        ev.owner.damaged_event(ev.owner.hit_point() - ev.owner.hit_point() // 2, IS_NOT_HOSTILE_DAMAGE)
        ev.feats_enable[C.FEAT_DESTRUCT_GEAR] = False


# ------------------ パワーシフト (142) ------------------
@func()
def check_power_shift_feat(ev):
    _check(ev, C.FEAT_POWER_SHIFT, POINT_CHECK_BATTLE)


@func()
def use_power_shift_feat(ev):
    pass


@func()
def finish_power_shift_feat(ev):
    _finish(ev, C.FEAT_POWER_SHIFT)


@func()
def use_power_shift_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_POWER_SHIFT):
        if ev.duel.tmp_damage > 0:
            se = ev.duel.second_entrant()
            hps = [i for i in range(len(se.hit_points))
                   if i != se.current_chara_card_no and se.hit_points[i] > 0]
            if len(hps) > 0:
                ev.attribute_party_damage(ev.owner, hps, ev.duel.tmp_damage, C.ATTRIBUTE_CONSTANT,
                                          C.TARGET_TYPE_RANDOM)
            else:
                se.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.owner, ev.duel.tmp_damage))
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_POWER_SHIFT] = False


# ------------------ キルショット (143) ------------------
@func()
def check_kill_shot_feat(ev):
    _check(ev, C.FEAT_KILL_SHOT, POINT_CHECK_BATTLE)


@func()
def use_kill_shot_feat(ev):
    if ev.feats_enable.get(C.FEAT_KILL_SHOT):
        ev.cc.owner.tmp_power = ev.foe.tmp_power


@func()
def finish_kill_shot_feat(ev):
    _finish(ev, C.FEAT_KILL_SHOT)


@func()
def use_kill_shot_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_KILL_SHOT):
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage = ev.duel.tmp_damage * Feat.pow(ev.feats[C.FEAT_KILL_SHOT])
        ev.feats_enable[C.FEAT_KILL_SHOT] = False


# ------------------ ディフレクト (144) ------------------
@func()
def check_defrect_feat(ev):
    _check(ev, C.FEAT_DEFRECT, POINT_CHECK_BATTLE)


@func()
def use_defrect_feat(ev):
    pass


@func()
def finish_defrect_feat(ev):
    _finish(ev, C.FEAT_DEFRECT)


@func()
def use_defrect_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEFRECT):
        if ev.duel.tmp_damage > 0:
            if ev.duel.tmp_damage > Feat.pow(ev.feats[C.FEAT_DEFRECT]):
                ev.duel.tmp_damage = Feat.pow(ev.feats[C.FEAT_DEFRECT])
        ev.feats_enable[C.FEAT_DEFRECT] = False


# ------------------ 炎の供物 (145) ------------------
@func()
def check_flame_offering_feat(ev):
    _check(ev, C.FEAT_FLAME_OFFERING, POINT_CHECK_MOVE)


@func()
def use_flame_offering_feat(ev):
    if ev.feats_enable.get(C.FEAT_FLAME_OFFERING):
        ev.use_feat_event(ev.feats[C.FEAT_FLAME_OFFERING])
        if len(ev.owner.cards) > 0:
            ct = 0
            tmp_cards = list(ev.owner.cards)
            for c in tmp_cards:
                if c.u_type == ARW or c.b_type == ARW:
                    ct += ev.discard(ev.owner, c)
            if ct > 0:
                _draw_and_deal(ev, ct)
        ev.feats_enable[C.FEAT_FLAME_OFFERING] = False


# ------------------ 黄金の手 (146) ------------------
@func()
def check_drain_hand_feat(ev):
    _check(ev, C.FEAT_DRAIN_HAND, POINT_CHECK_BATTLE)


@func()
def use_drain_hand_feat(ev):
    if ev.feats_enable.get(C.FEAT_DRAIN_HAND):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DRAIN_HAND])


@func()
def finish_drain_hand_feat(ev):
    _finish(ev, C.FEAT_DRAIN_HAND)


@func()
def use_drain_hand_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DRAIN_HAND):
        if ev.duel.tmp_damage > 0:
            ev.cc.owner.healed_event(ev.duel.tmp_damage)
        ev.feats_enable[C.FEAT_DRAIN_HAND] = False


# ------------------ 焔の監獄 (147) ------------------
@func()
def check_fire_prizon_feat(ev):
    _check(ev, C.FEAT_FIRE_PRIZON, POINT_CHECK_MOVE)


@func()
def use_fire_prizon_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_PRIZON):
        ev.use_feat_event(ev.feats[C.FEAT_FIRE_PRIZON])
        p = Feat.pow(ev.feats[C.FEAT_FIRE_PRIZON])
        if len(ev.foe.cards) > p:
            ct = 0
            tmp_cards = ev.duel.rng.shuffle(ev.foe.cards)
            for i in range(len(tmp_cards)):
                ct += ev.discard(ev.foe, tmp_cards[i])
                if not (len(ev.foe.cards) > p):
                    break
            _draw_and_deal(ev, ct)
        ev.feats_enable[C.FEAT_FIRE_PRIZON] = False


# ------------------ 時間停止 (148) ------------------
@func()
def check_time_stop_feat(ev):
    _check(ev, C.FEAT_TIME_STOP, POINT_CHECK_MOVE)


@func()
def finish_time_stop_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_STOP):
        ev.use_feat_event(ev.feats[C.FEAT_TIME_STOP])
        ev.feats_enable[C.FEAT_TIME_STOP] = False
        if not ev.instant_kill_guard_q(ev.foe):
            st = ev.foe.current_chara_card.status
            buffed = ev.set_state(st[C.STATE_STOP], 1, Feat.pow(ev.feats[C.FEAT_TIME_STOP]))
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_STOP,
                                 st[C.STATE_STOP][0], st[C.STATE_STOP][1])


# ------------------ 即死防御 (149) ------------------
@func()
def check_dead_guard_feat(ev):
    _check(ev, C.FEAT_DEAD_GUARD, POINT_CHECK_BATTLE)


@func()
def use_dead_guard_feat(ev):
    pass


@func()
def use_dead_guard_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_GUARD):
        if ev.duel.tmp_damage >= ev.cc.owner.hit_point() + Feat.pow(ev.feats[C.FEAT_DEAD_GUARD]):
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_DEAD_GUARD] = False


@func()
def finish_dead_guard_feat(ev):
    _finish(ev, C.FEAT_DEAD_GUARD)


# ------------------ 奇数即死 (150) ------------------
@func()
def check_dead_blue_feat(ev):
    _check(ev, C.FEAT_DEAD_BLUE, POINT_CHECK_BATTLE)


@func()
def use_dead_blue_feat(ev):
    pass


@func()
def finish_dead_blue_feat(ev):
    _finish(ev, C.FEAT_DEAD_BLUE)


@func()
def use_dead_blue_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_BLUE):
        if ev.foe.current_chara_card.level % 2 == 1:
            ev.duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.foe))
        ev.feats_enable[C.FEAT_DEAD_BLUE] = False


# ------------------ 善悪の彼岸 (151) ------------------
@func()
def check_evil_guard_feat(ev):
    _check(ev, C.FEAT_EVIL_GUARD, POINT_CHECK_BATTLE)


@func()
def use_evil_guard_feat(ev):
    if ev.feats_enable.get(C.FEAT_EVIL_GUARD):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_EVIL_GUARD])


@func()
def finish_evil_guard_feat(ev):
    _finish(ev, C.FEAT_EVIL_GUARD)


@func()
def use_evil_guard_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_EVIL_GUARD):
        if ev.duel.tmp_damage < 0 and ev.foe.tmp_power > 0:
            fe = ev.duel.first_entrant()
            hps = [i for i in range(len(fe.hit_points)) if fe.hit_points[i] > 0]
            ev.attribute_party_damage(ev.foe, hps, 2, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
        ev.feats_enable[C.FEAT_EVIL_GUARD] = False


# ------------------ 道連れ (152) ------------------
@func()
def check_abyss_eyes_feat(ev):
    _check(ev, C.FEAT_ABYSS_EYES, POINT_CHECK_BATTLE)


@func()
def use_abyss_eyes_feat(ev):
    pass


@func()
def finish_abyss_eyes_feat(ev):
    _finish(ev, C.FEAT_ABYSS_EYES)


@func()
def use_abyss_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ABYSS_EYES):
        if ev.duel.tmp_damage >= ev.cc.owner.hit_point():
            ev.duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_DYING, ev.foe, 1))
        ev.feats_enable[C.FEAT_ABYSS_EYES] = False


# ------------------ 偶数即死 (153) ------------------
@func()
def check_dead_red_feat(ev):
    _check(ev, C.FEAT_DEAD_RED, POINT_CHECK_BATTLE)


@func()
def use_dead_red_feat(ev):
    pass


@func()
def finish_dead_red_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_RED):
        ev.feats_enable[C.FEAT_DEAD_RED] = False
        ev.use_feat_event(ev.feats[C.FEAT_DEAD_RED])
        if ev.foe.current_chara_card.level % 2 == 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.foe))


# ------------------ 幽冥の夜 (154) ------------------
@func()
def check_night_ghost_feat(ev):
    _check(ev, C.FEAT_NIGHT_GHOST, POINT_CHECK_BATTLE)


@func()
def use_night_ghost_feat(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_GHOST):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_NIGHT_GHOST])


@func()
def finish_night_ghost_feat(ev):
    _finish(ev, C.FEAT_NIGHT_GHOST)


@func()
def use_night_ghost_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_GHOST):
        if ev.duel.tmp_damage > 0:
            ev.owner.cards_max = ev.owner.cards_max + 1
        ev.feats_enable[C.FEAT_NIGHT_GHOST] = False


# ------------------ 人形の軍勢 (155) ------------------
@func()
def check_avatar_war_feat(ev):
    _check(ev, C.FEAT_AVATAR_WAR, POINT_CHECK_BATTLE)


@func()
def use_avatar_war_feat(ev):
    pass


@func()
def finish_avatar_war_feat(ev):
    _finish(ev, C.FEAT_AVATAR_WAR)


@func()
def use_avatar_war_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_AVATAR_WAR):
        p = Feat.pow(ev.feats[C.FEAT_AVATAR_WAR])
        for s in (C.STATE_PARALYSIS, C.STATE_DEAD_COUNT, C.STATE_STONE):
            st = ev.foe.current_chara_card.status
            buffed = ev.set_state(st[s], 1, p)
            if buffed:
                st = ev.foe.current_chara_card.status
                ev.on_buff_event(False, ev.foe.current_chara_card_no, s, st[s][0], st[s][1])
        ev.feats_enable[C.FEAT_AVATAR_WAR] = False


# ------------------ 混沌の渦 (156) ------------------
@func()
def check_confuse_pool_feat(ev):
    _check(ev, C.FEAT_CONFUSE_POOL, POINT_CHECK_BATTLE)


@func()
def use_confuse_pool_feat(ev):
    pass


@func()
def finish_confuse_pool_feat(ev):
    _finish(ev, C.FEAT_CONFUSE_POOL)


@func()
def use_confuse_pool_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CONFUSE_POOL):
        aca = ev.duel.rng.shuffle(ev.owner.cards)
        dmg = 0
        for i in range(len(aca)):
            if aca[i] is not None and aca[i] is not False:
                dmg += ev.discard(ev.owner, aca[i])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
        ev.feats_enable[C.FEAT_CONFUSE_POOL] = False


# ------------------ プロミネンス (157) ------------------
@func()
def check_prominence_feat(ev):
    _check(ev, C.FEAT_PROMINENCE, POINT_CHECK_MOVE)


@func()
def use_prominence_feat(ev):
    if ev.feats_enable.get(C.FEAT_PROMINENCE):
        ev.use_feat_event(ev.feats[C.FEAT_PROMINENCE])
        ev.feats_enable[C.FEAT_PROMINENCE] = False
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe,
                                                 Feat.pow(ev.feats[C.FEAT_PROMINENCE])))
        if ev.owner.hit_point() > 0:
            ev.owner.healed_event(Feat.pow(ev.feats[C.FEAT_PROMINENCE]))


@func()
def finish_prominence_feat(ev):
    if ev.feats_enable.get(C.FEAT_PROMINENCE):
        _draw_and_deal(ev, Feat.pow(ev.feats[C.FEAT_PROMINENCE]))


# ------------------ バトルアックス (158) ------------------
@func()
def check_battle_axe_feat(ev):
    _check(ev, C.FEAT_BATTLE_AXE, POINT_CHECK_BATTLE)


@func()
def use_battle_axe_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATTLE_AXE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BATTLE_AXE])


@func()
def finish_battle_axe_feat(ev):
    _finish(ev, C.FEAT_BATTLE_AXE)


@func()
def use_battle_axe_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BATTLE_AXE):
        if ev.cc.status[C.STATE_PARALYSIS][1] > 0:
            ev.duel.tmp_damage = ev.duel.tmp_damage * 2
        ev.feats_enable[C.FEAT_BATTLE_AXE] = False


# ------------------ MOAB (159) ------------------
@func()
def check_moab_feat(ev):
    _check(ev, C.FEAT_MOAB, POINT_CHECK_BATTLE)


@func()
def use_moab_feat(ev):
    pass


@func()
def finish_moab_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOAB):
        ev.feats_enable[C.FEAT_MOAB] = False
        ev.use_feat_event(ev.feats[C.FEAT_MOAB])
        hps = [i for i, v in enumerate(ev.foe.hit_points) if v > 0]
        ev.attribute_party_damage(ev.foe, hps, Feat.pow(ev.feats[C.FEAT_MOAB]), C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_ALL)
        ev.duel.first_entrant().damaged_event(Feat.pow(ev.feats[C.FEAT_MOAB]), IS_NOT_HOSTILE_DAMAGE)


# ------------------ オーバーヒート (160) ------------------
@func()
def check_over_heat_feat(ev):
    _check(ev, C.FEAT_OVER_HEAT, POINT_CHECK_MOVE)


@func()
def finish_over_heat_feat(ev):
    if ev.feats_enable.get(C.FEAT_OVER_HEAT):
        ev.use_feat_event(ev.feats[C.FEAT_OVER_HEAT])
        ev.feats_enable[C.FEAT_OVER_HEAT] = False
        para_turn = 3 if Feat.pow(ev.feats[C.FEAT_OVER_HEAT]) == 8 else 9
        ev.set_state(ev.cc.status[C.STATE_PARALYSIS], 1, para_turn)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_PARALYSIS,
                         ev.cc.status[C.STATE_PARALYSIS][0], ev.cc.status[C.STATE_PARALYSIS][1])
        ev.set_state(ev.cc.status[C.STATE_DEF_UP], Feat.pow(ev.feats[C.FEAT_OVER_HEAT]), 9)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_DEF_UP,
                         ev.cc.status[C.STATE_DEF_UP][0], ev.cc.status[C.STATE_DEF_UP][1])


# ------------------ 蒼き薔薇 (161) ------------------
@func()
def check_blue_rose_feat(ev):
    _check(ev, C.FEAT_BLUE_ROSE, POINT_CHECK_BATTLE)


@func()
def use_blue_rose_feat(ev):
    def_max = 99
    if ev.feats_enable.get(C.FEAT_BLUE_ROSE):
        tmp = ev.foe.hit_point() + Feat.pow(ev.feats[C.FEAT_BLUE_ROSE])
        ev.cc.owner.tmp_power += def_max if tmp > def_max else tmp


@func()
def finish_blue_rose_feat(ev):
    _finish(ev, C.FEAT_BLUE_ROSE)


@func()
def use_blue_rose_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLUE_ROSE):
        if ev.duel.tmp_damage <= 0:
            fe = ev.duel.first_entrant()
            d = ev.attribute_damage(C.ATTRIBUTE_HALF, fe)
            fe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_SPECIAL_COUNTER, fe, d))
        ev.feats_enable[C.FEAT_BLUE_ROSE] = False
