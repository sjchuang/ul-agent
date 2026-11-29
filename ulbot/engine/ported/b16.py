"""Batch 16: chara_card.rb 17356-18538（feat 279-302：バタフライSLD〜スタンピード）。"""
from ..card import ARW, DEF, MOVE, SPC, SWD
from ..db import Feat
from ..entrant import DIRECTION_PEND, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C
from . import ext_b16  # noqa: F401  (Entrant.convert_to_arrow)
from .b23 import (TRAP_KEEP_TURN, TRAP_STATE_WAIT, TRAP_STATUS_DISTANCE, TRAP_STATUS_POW,
                  TRAP_STATUS_STATE, TRAP_STATUS_TURN, TRAP_STATUS_VISIBILITY)

# chara_card.rb 557-558
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True


def _t(v):
    """Ruby truthiness."""
    return v is not None and v is not False


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _sort_by_rand(ev, items):
    """Ruby `items.sort_by{rand}`：依序每個元素取一次 rand，再依值排序。"""
    src = list(items)
    keys = [ev.rand() for _ in src]
    order = sorted(range(len(src)), key=lambda i: keys[i])
    return [src[i] for i in order]


def _foe_buff(ev, state, power, turn):
    """buffed = set_state(foe.current_chara_card.status[state], p, t); on_buff_event(false, ...) if buffed"""
    foe = ev.foe
    st = foe.current_chara_card.status[state]
    buffed = ev.set_state(st, power, turn)
    if buffed:
        ev.on_buff_event(False, foe.current_chara_card_no, state, st[0], st[1])
    return buffed


def _self_buff(ev, state, power, turn):
    """set_state(@cc.status[state], p, t); on_buff_event(true, ...)（結果不檢查）"""
    ev.set_state(ev.cc.status[state], power, turn)
    ev.on_buff_event(True, ev.owner.current_chara_card_no, state, ev.cc.status[state][0], ev.cc.status[state][1])


# ------------------ インセクタービア（batafly_sld）
@func()
def check_batafly_sld_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BATAFLY_SLD)
    ev.check_feat(C.FEAT_BATAFLY_SLD)
    owner = ev.owner
    if ev.feats_enable.get(C.FEAT_BATAFLY_SLD):
        owner.table_cards_lock = True
        owner.reset_on_list_by_type_set(C.FEAT_BATAFLY_SLD, "SAD", 1, True)
        owner.point_update_event()
    else:
        if not _t(ev.feats.get(C.FEAT_BATAFLY_DEF)):
            owner.table_cards_lock = False
        owner.clear_feat_battle_table_on_list(C.FEAT_BATAFLY_SLD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_batafly_sld_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_SLD):
        from .. import db as _db
        # Revive：蟲笛 / Ex蟲笛 皆為 DEF+2（原版 DEF+4）
        ev.owner.tmp_power += 2 if _db.USE_REVIVE else 4


@func()
def finish_batafly_sld_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_SLD):
        ev.feats_enable[C.FEAT_BATAFLY_SLD] = False
        ev.use_feat_event(ev.feats[C.FEAT_BATAFLY_SLD])
        owner = ev.owner
        d = ev.batafly_feat_type_to_distance(owner.get_max_value_type("SAD", 1, True))
        pow_ = _pow(ev, C.FEAT_BATAFLY_SLD)
        trap_status = {TRAP_STATUS_DISTANCE: d,
                       TRAP_STATUS_POW: pow_,
                       TRAP_STATUS_TURN: TRAP_KEEP_TURN,
                       TRAP_STATUS_STATE: TRAP_STATE_WAIT,
                       TRAP_STATUS_VISIBILITY: True}
        ev.set_trap(owner, C.FEAT_BATAFLY_SLD, trap_status)
        owner.invincible = False


# ------------------ ベンダーカクテル
@func()
def check_grace_cocktail_feat(ev):
    _check(ev, C.FEAT_GRACE_COCKTAIL)


@func()
def use_grace_cocktail_feat(ev):
    if ev.feats_enable.get(C.FEAT_GRACE_COCKTAIL):
        ev.cc.owner.tmp_power += 4


@func()
def finish_grace_cocktail_feat(ev):
    if ev.feats_enable.get(C.FEAT_GRACE_COCKTAIL):
        ev.use_feat_event(ev.feats[C.FEAT_GRACE_COCKTAIL])
        if _t(ev.feat_grace_cocktail_cnt):
            ev.feat_grace_cocktail_cnt += 1
        else:
            ev.feat_grace_cocktail_cnt = 1

        max_val = ev.feat_grace_cocktail_cnt
        rand_atk = ev.rand(max_val + 1) + max_val
        atk_sign = ev.rand(2)
        rand_def = ev.rand(max_val + 1) + max_val
        def_sign = ev.rand(2)
        status_list = [C.STATE_ATK_UP, C.STATE_ATK_DOWN, C.STATE_DEF_UP, C.STATE_DEF_DOWN]
        on_buff_status = {}

        if atk_sign > 0:
            on_buff_status[C.STATE_ATK_UP] = rand_atk
        else:
            on_buff_status[C.STATE_ATK_DOWN] = rand_atk

        if def_sign > 0:
            on_buff_status[C.STATE_DEF_UP] = rand_def
        else:
            on_buff_status[C.STATE_DEF_DOWN] = rand_def

        cc = ev.cc
        for s in status_list:
            if s in on_buff_status:
                ev.set_state(cc.status[s], on_buff_status[s], 2)
                ev.on_buff_event(True, cc.owner.current_chara_card_no, s, cc.status[s][0], cc.status[s][1])
            elif cc.owner.current_chara_card.status[s][1] > 0:
                ev.off_buff_event(True, ev.owner.current_chara_card_no, s, cc.owner.current_chara_card.status[s][0])
                cc.owner.current_chara_card.status[s][1] = 0


@func()
def use_grace_cocktail_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GRACE_COCKTAIL):
        if ev.duel.tmp_damage > 0:
            _foe_buff(ev, C.STATE_PARALYSIS, 1, 3)
        ev.feats_enable[C.FEAT_GRACE_COCKTAIL] = False


# ------------------ ランドマイン（復活）
@func()
def check_land_mine_r_feat(ev):
    _check(ev, C.FEAT_LAND_MINE_R, POINT_CHECK_MOVE)


@func()
def use_land_mine_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_LAND_MINE_R):
        ev.feats_enable[C.FEAT_LAND_MINE_R] = False
        ev.use_feat_event(ev.feats[C.FEAT_LAND_MINE_R])
        foe = ev.foe
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, _pow(ev, C.FEAT_LAND_MINE_R)))


# ------------------ ナパーム・デス
@func()
def check_napalm_death_feat(ev):
    _check(ev, C.FEAT_NAPALM_DEATH)


@func()
def use_napalm_death_feat(ev):
    if ev.feats_enable.get(C.FEAT_NAPALM_DEATH):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_NAPALM_DEATH)


@func()
def finish_napalm_death_feat(ev):
    if ev.feats_enable.get(C.FEAT_NAPALM_DEATH):
        ev.feats_enable[C.FEAT_NAPALM_DEATH] = False
        ev.use_feat_event(ev.feats[C.FEAT_NAPALM_DEATH])
        total_cnt = ev.feat_grace_cocktail_cnt if _t(ev.feat_grace_cocktail_cnt) else 0
        used_cnt = ev.feat_grace_cocktail_used if _t(ev.feat_grace_cocktail_used) else 0
        new_cocktail = total_cnt - used_cnt
        if new_cocktail > 0:
            foe = ev.foe
            ev.attribute_party_damage(foe, ev.get_hps(foe), 2, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM,
                                      new_cocktail)
            ev.feat_grace_cocktail_used = ev.feat_grace_cocktail_cnt


# ------------------ スーサイダル・F
@func()
def check_suicidal_failure_feat(ev):
    _check(ev, C.FEAT_SUICIDAL_FAILURE)


@func()
def use_suicidal_failure_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUICIDAL_FAILURE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SUICIDAL_FAILURE) * ev.cc.owner.get_battle_table_point(SPC)


@func()
def finish_suicidal_failure_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUICIDAL_FAILURE):
        ev.feats_enable[C.FEAT_SUICIDAL_FAILURE] = False
        ev.use_feat_event(ev.feats[C.FEAT_SUICIDAL_FAILURE])
        btp_spc = int(ev.cc.owner.get_battle_table_point(SPC))
        ev.feat_big_bragg_pow = ev.feat_big_bragg_pow + btp_spc if _t(ev.feat_big_bragg_pow) else btp_spc
        owner = ev.owner
        owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_SELF_INJURY, owner, btp_spc), IS_NOT_HOSTILE_DAMAGE)
        if owner.hit_point() <= 0:
            ev.foe.sealed_event()


# ------------------ ビッグブラッグ(復活)
@func()
def check_big_bragg_r_feat(ev):
    _check(ev, C.FEAT_BIG_BRAGG_R, POINT_CHECK_MOVE)


@func()
def finish_big_bragg_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_BIG_BRAGG_R):
        ev.use_feat_event(ev.feats[C.FEAT_BIG_BRAGG_R])
        ev.feats_enable[C.FEAT_BIG_BRAGG_R] = False
        foe, owner = ev.foe, ev.owner
        bp = ev.feat_big_bragg_pow
        p = _pow(ev, C.FEAT_BIG_BRAGG_R)

        if not _t(bp) or bp < 4:
            _foe_buff(ev, C.STATE_DEF_DOWN, p, 3)
        elif bp < 9:
            _foe_buff(ev, C.STATE_DEF_DOWN, p, 3)
            _foe_buff(ev, C.STATE_ATK_DOWN, 3, 3)
        elif bp < 14:
            _foe_buff(ev, C.STATE_DEF_DOWN, p, 3)
            _foe_buff(ev, C.STATE_ATK_DOWN, p, 3)
            foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, 1))
            owner.healed_event(1)
        else:
            _foe_buff(ev, C.STATE_DEF_DOWN, p + 1, 3)
            _foe_buff(ev, C.STATE_ATK_DOWN, p + 1, 3)
            if bp < 19:
                foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, 2))
                owner.healed_event(2)
            else:
                foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, int(bp // 5)))
                owner.healed_event(int(bp // 5))


# ------------------ レッツナイフ(復活)
@func()
def check_lets_knife_r_feat(ev):
    _check(ev, C.FEAT_LETS_KNIFE_R)


@func()
def use_lets_knife_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_LETS_KNIFE_R):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_LETS_KNIFE_R) * len(ev.cc.owner.battle_table())


@func()
def finish_lets_knife_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_LETS_KNIFE_R):
        ev.feats_enable[C.FEAT_LETS_KNIFE_R] = False
        ev.use_feat_event(ev.feats[C.FEAT_LETS_KNIFE_R])


# ------------------ 捕食
@func()
def check_prey_feat(ev):
    _check(ev, C.FEAT_PREY, POINT_CHECK_MOVE)


@func()
def use_prey_feat(ev):
    if ev.feats_enable.get(C.FEAT_PREY):
        ev.use_feat_event(ev.feats[C.FEAT_PREY])
        ev.feats_enable[C.FEAT_PREY] = False
        foe = ev.foe
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, 2))
        if foe.hit_point() < 1:
            fcc = foe.current_chara_card
            buffed = fcc.set_state(ev.cc.status[C.STATE_CHAOS], 1, _pow(ev, C.FEAT_PREY))
            if buffed:
                fcc.on_buff_event(False, ev.owner.current_chara_card_no, C.STATE_CHAOS,
                                  ev.cc.status[C.STATE_CHAOS][0], ev.cc.status[C.STATE_CHAOS][1])


# ------------------ 反芻
@func()
def check_rumination_feat(ev):
    _check(ev, C.FEAT_RUMINATION, POINT_CHECK_MOVE)


@func()
def use_rumination_feat(ev):
    if ev.feats_enable.get(C.FEAT_RUMINATION):
        ev.use_feat_event(ev.feats[C.FEAT_RUMINATION])
        owner, foe = ev.owner, ev.foe
        ev.feat_rumination_deal_list = None
        if len(owner.battle_table()) > 0:
            ev.feat_rumination_deal_list = list(owner.battle_table())
            owner.table = []  # owner.battle_table = []

        if len(foe.cards) > 0:
            tmp_cards = _sort_by_rand(ev, foe.cards)
            p = _pow(ev, C.FEAT_RUMINATION)
            for c in tmp_cards:
                if ((c.u_type == ARW or c.b_type == ARW or c.u_type == SWD or c.b_type == SWD)
                        and (c.u_value >= p or c.b_value >= p)):
                    ev.steal_deal(c)


@func()
def finish_rumination_feat(ev):
    if ev.feats_enable.get(C.FEAT_RUMINATION):
        if _t(ev.feat_rumination_deal_list):
            ev.foe.grave_dealed_event(ev.feat_rumination_deal_list)
        ev.feats_enable[C.FEAT_RUMINATION] = False


# ------------------ ピルム
@func()
def check_pilum_feat(ev):
    _check(ev, C.FEAT_PILUM)


@func()
def use_pilum_feat(ev):
    if ev.feats_enable.get(C.FEAT_PILUM):
        p = _pow(ev, C.FEAT_PILUM)
        s = ev.owner.get_type_point_table_count(SWD, 5)
        a = ev.owner.get_type_point_table_count(ARW, 5)
        p += s * 3 * _pow(ev, C.FEAT_PILUM) + a * 3 * _pow(ev, C.FEAT_PILUM)
        ev.cc.owner.tmp_power += p


@func()
def finish_pilum_feat(ev):
    if ev.feats_enable.get(C.FEAT_PILUM):
        ev.use_feat_event(ev.feats[C.FEAT_PILUM])


@func()
def use_pilum_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PILUM):
        ev.feats_enable[C.FEAT_PILUM] = False
        if ev.duel.tmp_damage >= ev.foe.hit_point():
            ev.duel.tmp_damage = ev.foe.hit_point() - 1


# ------------------ 地中の路
@func()
def check_road_of_underground_feat(ev):
    _check(ev, C.FEAT_ROAD_OF_UNDERGROUND)


@func()
def use_road_of_underground_feat(ev):
    foe = ev.foe
    if len(foe.trap) > 0 and str(C.FEAT_BATAFLY_ATK) in foe.trap:
        ev.owner.set_direction(DIRECTION_PEND)


@func()
def use_road_of_underground_feat_finish_move(ev):
    foe = ev.foe
    k = str(C.FEAT_BATAFLY_ATK)
    if len(foe.trap) > 0 and k in foe.trap:
        foe.trap[k][TRAP_STATUS_STATE] = TRAP_STATE_WAIT
        foe.trap[k][TRAP_STATUS_TURN] = 1


@func()
def finish_road_of_underground_feat(ev):
    if ev.feats_enable.get(C.FEAT_ROAD_OF_UNDERGROUND):
        _foe_buff(ev, C.STATE_PARALYSIS, 1, 1)
        ev.feats_enable[C.FEAT_ROAD_OF_UNDERGROUND] = False
        ev.use_feat_event(ev.feats[C.FEAT_ROAD_OF_UNDERGROUND])
        d = ev.owner.distance
        trap_status = {TRAP_STATUS_DISTANCE: d,
                       TRAP_STATUS_POW: _pow(ev, C.FEAT_ROAD_OF_UNDERGROUND),
                       TRAP_STATUS_TURN: 2,
                       TRAP_STATUS_STATE: TRAP_STATE_WAIT,
                       TRAP_STATUS_VISIBILITY: False}
        ev.set_trap(ev.foe, C.FEAT_BATAFLY_ATK, trap_status)


# ------------------ 狐分身
@func()
def check_fox_shadow_feat(ev):
    _check(ev, C.FEAT_FOX_SHADOW)


@func()
def use_fox_shadow_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_SHADOW):
        p = _pow(ev, C.FEAT_FOX_SHADOW)
        multi_pt = p if p > 2 else p + 1
        add_pt = p
        ret = ev.owner.get_same_number_both_sides_table_count(1)
        ev.owner.tmp_power += add_pt + multi_pt * ret[0]


@func()
def finish_fox_shadow_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_SHADOW):
        ev.use_feat_event(ev.feats[C.FEAT_FOX_SHADOW])
        ev.feats_enable[C.FEAT_FOX_SHADOW] = False


# ------------------ 狐シュート
@func()
def check_fox_shoot_feat(ev):
    _check(ev, C.FEAT_FOX_SHOOT)


@func()
def use_fox_shoot_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_SHOOT):
        p = _pow(ev, C.FEAT_FOX_SHOOT)
        multi_pt = p if p > 2 else p + 1
        add_pt = p * 2 - 2
        ret = ev.cc.owner.get_same_number_both_sides_table_count(1)
        ev.fox_shoot_feat_paralysis_turn = ret[1]
        ev.fox_shoot_feat_poison_turn = ret[2]
        ev.cc.owner.tmp_power += add_pt + multi_pt * ret[0]


@func()
def finish_fox_shoot_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_SHOOT):
        ev.use_feat_event(ev.feats[C.FEAT_FOX_SHOOT])


@func()
def use_fox_shoot_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FOX_SHOOT):
        ev.feats_enable[C.FEAT_FOX_SHOOT] = False
        if ev.duel.tmp_damage > 0:
            if ev.fox_shoot_feat_paralysis_turn > 0:
                _foe_buff(ev, C.STATE_PARALYSIS, 1, ev.fox_shoot_feat_paralysis_turn)
            if ev.fox_shoot_feat_poison_turn > 0:
                _foe_buff(ev, C.STATE_POISON, 1, ev.fox_shoot_feat_poison_turn)
        ev.fox_shoot_feat_paralysis_turn = 0
        ev.fox_shoot_feat_poison_turn = 0


# ------------------ 狐空間
@func()
def check_fox_zone_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FOX_ZONE)
    if ev.owner.get_battle_table_point(ARW) > 0:
        ev.check_feat(C.FEAT_FOX_ZONE)
    else:
        ev.off_feat_event(C.FEAT_FOX_ZONE)
        ev.feats_enable[C.FEAT_FOX_ZONE] = False
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


def _fox_zone_deal_num(ev):
    if len(ev.fox_zone_arrow_set) == ev.fox_zone_arrow_set_size:
        return int((ev.fox_zone_arrow_set_size + 1) // 2)
    return len(ev.fox_zone_arrow_set)


@func()
def use_fox_zone_feat_attack_deal(ev):
    if ev.feats_enable.get(C.FEAT_FOX_ZONE) and ev.owner.initiative:
        deal_num = _fox_zone_deal_num(ev)
        if deal_num > 0:
            ev.deal_arrow(deal_num, True)


@func()
def use_fox_zone_feat_defense_deal(ev):
    if ev.feats_enable.get(C.FEAT_FOX_ZONE):
        deal_num = _fox_zone_deal_num(ev)
        if deal_num > 0:
            ev.deal_arrow(deal_num)


@func()
def use_fox_zone_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_ZONE):
        ev.fox_zone_arrow_set = ev.owner.convert_to_arrow(ARW)
        ev.fox_zone_arrow_set_size = len(ev.fox_zone_arrow_set)
        ev.use_feat_event(ev.feats[C.FEAT_FOX_ZONE])
        if ev.foe.tmp_power > 0:
            ev.foe.tmp_power -= 1


@func()
def finish_fox_zone_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOX_ZONE):
        ev.feats_enable[C.FEAT_FOX_ZONE] = False


@func()
def deal_arrow(ev, n, pop=False):
    cid = 0
    for _ in range(n):
        s = ev.fox_zone_arrow_set
        if pop:
            cid = s.pop() if s else None
        else:
            cid = s.pop(0) if s else None
        ret = ev.duel.get_event_deck(ev.owner).replace_event_cards(cid, 1, True)
        if ret > 0:
            cards = ev.duel.get_event_deck(ev.owner).draw_cards_event(1)
            for c in cards:
                ev.cc.owner.dealed_event(c)
            ev.cc.owner.special_event_card_dealed_event(cards)


# ------------------ アローレイン
@func()
def check_arrow_rain_feat(ev):
    _check(ev, C.FEAT_ARROW_RAIN)


@func()
def use_arrow_rain_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROW_RAIN):
        ret = ev.cc.owner.get_same_number_both_sides_table_count(1)
        ev.arrow_rain_feat_num = ret[0]


@func()
def finish_arrow_rain_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROW_RAIN):
        ev.feats_enable[C.FEAT_ARROW_RAIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_ARROW_RAIN])
        foe = ev.foe
        rarity = foe.current_chara_card.rarity
        rain_num = ev.arrow_rain_feat_num if ev.arrow_rain_feat_num < rarity else rarity

        if rain_num > 0:
            paralysis_targets = []
            poison_targets = []
            for _ in range(rain_num):
                se = ev.duel.second_entrant()
                hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
                if len(hps) > 0:
                    idx = hps[ev.rand(len(hps))]
                    ev.attribute_party_damage(foe, idx, 1)
                    if ev.feats_enable.get(C.FEAT_FOX_SHOOT):
                        if ev.fox_shoot_feat_paralysis_turn > 0:
                            if idx not in paralysis_targets:
                                paralysis_targets.append(idx)
                            ev.fox_shoot_feat_paralysis_turn -= 1
                        elif ev.fox_shoot_feat_poison_turn > 0:
                            if idx not in poison_targets:
                                poison_targets.append(idx)
                            ev.fox_shoot_feat_poison_turn -= 1

            for i in paralysis_targets:
                st = foe.chara_cards[i].status[C.STATE_PARALYSIS]
                if ev.set_state(st, 1, 1):
                    ev.on_buff_event(False, i, C.STATE_PARALYSIS, st[0], st[1])

            for i in poison_targets:
                st = foe.chara_cards[i].status[C.STATE_POISON]
                if ev.set_state(st, 1, 1):
                    ev.on_buff_event(False, i, C.STATE_POISON, st[0], st[1])


# ------------------ 光輝強迫
@func()
def check_atemwende_feat(ev):
    _check(ev, C.FEAT_ATEMWENDE, POINT_CHECK_MOVE)


@func()
def use_atemwende_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATEMWENDE):
        ev.atemwende_on = True
        ev.use_feat_event(ev.feats[C.FEAT_ATEMWENDE])


@func()
def finish_change_atemwende_feat(ev):
    if _t(ev.atemwende_on):
        ev.feats_enable[C.FEAT_ATEMWENDE] = True
        ev.on_feat_event(C.FEAT_ATEMWENDE)


@func()
def finish_turn_atemwende_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATEMWENDE):
        ev.feats_enable[C.FEAT_ATEMWENDE] = False
        ev.atemwende_on = False


def _atemwende_trigger(ev):
    if ev.feats_enable.get(C.FEAT_ATEMWENDE):
        return 20 * _pow(ev, C.FEAT_ATEMWENDE)
    return 20


# ------------------ 雪の重唱
@func()
def check_fadensonnen_feat(ev):
    _check(ev, C.FEAT_FADENSONNEN)


@func()
def use_fadensonnen_feat(ev):
    if ev.feats_enable.get(C.FEAT_FADENSONNEN):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_FADENSONNEN)


@func()
def finish_fadensonnen_feat(ev):
    if ev.feats_enable.get(C.FEAT_FADENSONNEN):
        ev.use_feat_event(ev.feats[C.FEAT_FADENSONNEN])
        ev.feats_enable[C.FEAT_FADENSONNEN] = False
        const_damage = 4
        trigger = _atemwende_trigger(ev)
        r = ev.rand(100)
        if trigger > r:
            ev.duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, const_damage))


# ------------------ 紡がれる陽
@func()
def check_lichtzwang_feat(ev):
    _check(ev, C.FEAT_LICHTZWANG)


@func()
def use_lichtzwang_feat(ev):
    if ev.feats_enable.get(C.FEAT_LICHTZWANG):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_LICHTZWANG)


@func()
def finish_lichtzwang_feat(ev):
    if ev.feats_enable.get(C.FEAT_LICHTZWANG):
        ev.use_feat_event(ev.feats[C.FEAT_LICHTZWANG])
        atk_count = 3
        const_damage = 3
        trigger = _atemwende_trigger(ev)
        total_const_damage = 0
        for _ in range(atk_count):
            r = ev.rand(100)
            if trigger > r:
                se = ev.duel.second_entrant()
                hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
                if len(hps) > 0:
                    ev.attribute_party_damage(ev.foe, hps[ev.rand(len(hps))], const_damage)
                    if ev.feats_enable.get(C.FEAT_SCHNEEPART):
                        total_const_damage += const_damage
        heal_pt = int(total_const_damage // Feat.pow(ev.feats.get(C.FEAT_SCHNEEPART)))
        if heal_pt > 0:
            ev.owner.healed_event(heal_pt)


@func()
def use_lichtzwang_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LICHTZWANG):
        ev.feats_enable[C.FEAT_LICHTZWANG] = False


# ------------------ 溜息の転換
@func()
def check_schneepart_feat(ev):
    _check(ev, C.FEAT_SCHNEEPART)


@func()
def use_schneepart_feat(ev):
    pass


@func()
def finish_schneepart_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCHNEEPART):
        ev.use_feat_event(ev.feats[C.FEAT_SCHNEEPART])


@func()
def use_schneepart_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SCHNEEPART):
        if ev.duel.tmp_damage > 1 and ev.feats_enable.get(C.FEAT_LICHTZWANG):
            if ev.owner.hit_point() > 0:
                # 原版即寫作 Feat.pow(FEAT_SCHNEEPART)（以 feat_no 當 feat_id 查表），照抄
                ev.cc.owner.healed_event(int(ev.duel.tmp_damage // Feat.pow(C.FEAT_SCHNEEPART)))
        ev.feats_enable[C.FEAT_SCHNEEPART] = False


# ------------------ ハイゲート
@func()
def check_highgate_feat(ev):
    _check(ev, C.FEAT_HIGHGATE, POINT_CHECK_MOVE)


@func()
def use_highgate_feat(ev):
    if ev.feats_enable.get(C.FEAT_HIGHGATE):
        ev.owner.is_highgate = True
        ev.use_feat_event(ev.feats[C.FEAT_HIGHGATE])
        _self_buff(ev, C.STATE_SEAL, 1, 1)
        ev.feats_enable[C.FEAT_HIGHGATE] = False


@func()
def check_harbour(ev):
    owner, duel = ev.owner, ev.duel
    if ev.cc.using and not owner.initiative and owner.is_highgate and duel.tmp_damage > 0:
        se = duel.second_entrant()
        hps = [i for i in range(len(se.hit_points))
               if se.hit_points[i] > 0 and se.chara_cards[i].charactor_id == 4010]
        if len(hps) > 0:
            ev.attribute_party_damage(owner, hps[0], int(duel.tmp_damage // 2))
            duel.tmp_damage = 0
            ev.set_state(owner.chara_cards[hps[0]].status[C.STATE_SEAL], 1, 0)
            ev.off_buff_event(True, hps[0], C.STATE_SEAL, owner.chara_cards[hps[0]].status[C.STATE_SEAL][0])
        owner.is_highgate = False


# ------------------ ドルフルフト
@func()
def check_dorfloft_feat(ev):
    _check(ev, C.FEAT_DORFLOFT)


@func()
def use_dorfloft_feat(ev):
    if ev.feats_enable.get(C.FEAT_DORFLOFT):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_DORFLOFT)


@func()
def use_dorfloft_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DORFLOFT):
        ev.use_feat_event(ev.feats[C.FEAT_DORFLOFT])
        ev.feats_enable[C.FEAT_DORFLOFT] = False
        m = ev.cc.owner.get_battle_table_point(MOVE)
        ev.cc.owner.move_action(-m)
        ev.cc.foe.move_action(-m)
        if ev.owner.distance == 1 and not ev.instant_kill_guard_q(ev.foe):
            _foe_buff(ev, C.STATE_STOP, 1, 1)


# ------------------ ルミネセンス
@func()
def check_lumines_feat(ev):
    _check(ev, C.FEAT_LUMINES)


@func()
def use_lumines_feat(ev):
    if ev.feats_enable.get(C.FEAT_LUMINES):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_LUMINES) + ev.owner.get_battle_table_point(DEF) * 4


@func()
def finish_lumines_feat(ev):
    if ev.feats_enable.get(C.FEAT_LUMINES):
        ev.use_feat_event(ev.feats[C.FEAT_LUMINES])


@func()
def use_lumines_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LUMINES):
        if ev.duel.tmp_damage > 0:
            _foe_buff(ev, C.STATE_SEAL, 1, 2)
        ev.feats_enable[C.FEAT_LUMINES] = False


# ------------------ スーパーヒロイン(復活)
@func()
def check_super_heroine_feat(ev):
    _check(ev, C.FEAT_SUPER_HEROINE, POINT_CHECK_MOVE)


@func()
def finish_super_heroine_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUPER_HEROINE):
        ev.use_feat_event(ev.feats[C.FEAT_SUPER_HEROINE])
        ev.feats_enable[C.FEAT_SUPER_HEROINE] = False
        p = _pow(ev, C.FEAT_SUPER_HEROINE)
        _self_buff(ev, C.STATE_ATK_UP, 6, p)
        _self_buff(ev, C.STATE_DEF_UP, 4, p)
        _self_buff(ev, C.STATE_MOVE_UP, 1, p)


# ------------------ スタンピード
@func()
def check_stampede_feat(ev):
    _check(ev, C.FEAT_STAMPEDE)


@func()
def use_stampede_feat(ev):
    pass


@func()
def finish_stampede_feat(ev):
    if ev.feats_enable.get(C.FEAT_STAMPEDE):
        ev.use_feat_event(ev.feats[C.FEAT_STAMPEDE])


@func()
def use_stampede_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_STAMPEDE):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            buff_list = {C.STATE_PARALYSIS: 2, C.STATE_POISON: 3, C.STATE_SEAL: 2, C.STATE_DEAD_COUNT: 4}
            if foe.current_chara_card.status[C.STATE_DEAD_COUNT][1] > 0:
                buff_list.pop(C.STATE_DEAD_COUNT, None)
            cnt = ev.rand(2) + 1
            shuffled_list = _sort_by_rand(ev, buff_list.items())
            for i, (buff, turn) in enumerate(shuffled_list):
                _foe_buff(ev, buff, 1, turn)
                if i == cnt - 1:
                    break
        ev.feats_enable[C.FEAT_STAMPEDE] = False
