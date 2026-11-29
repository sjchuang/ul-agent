"""Batch 18: chara_card.rb 19797-20926（feat 334-354：水鏡〜リノベートアトランダム）。"""
from ..card import DEF
from ..db import Feat
from .. import db as _db
from ..entrant import (DIRECTION_BACKWARD, DIRECTION_CHARA_CHANGE, POINT_CHECK_BATTLE,
                       POINT_CHECK_MOVE)
from ..events import FUNCS, func
from ..generated import consts as C

# chara_card.rb 557-563
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True
PHASE_ATTACK = "攻撃"
PHASE_DEFENSE = "防御"

# chara_card.rb 3843
CONSTRAINT_FORWARD, CONSTRAINT_BACKWARD, CONSTRAINT_STAY, CONSTRAINT_CHARA_CHANGE = [1, 2, 4, 8]

# chara_card.rb 20855
BAD_STATUS_REVOVARE = [
    [C.STATE_MOVE_DOWN, C.STATE_BIND],  # HIGH
    [C.STATE_PARALYSIS, C.STATE_ATK_DOWN, C.STATE_DEF_DOWN, C.STATE_POISON, C.STATE_SEAL,
     C.STATE_DARK],  # MID
    [C.STATE_BERSERK, C.STATE_STONE],  # LOW
]


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _recheck_battle_point(tev, target, phase):
    """recheck_battle_point（chara_card.rb 19730，屬於別批）；別批未載入時的後備實作。"""
    fn = FUNCS.get("recheck_battle_point")
    if fn is not None:
        return fn(tev, target, phase)
    feats = tev.get_feats_list_as_for(target, phase)
    for f in feats:
        target.reset_feat_on_cards(f)
        target.current_chara_card.check_feat(f)
    tr = tev.target_range
    target.bp_calc_unenabled = (not tr or len(tr) == 0) or (tev.foe.distance not in tr)
    target.point_check(POINT_CHECK_BATTLE)


# ------------------ 水鏡
@func()
def check_mikagami_feat(ev):
    _check(ev, C.FEAT_MIKAGAMI)


@func()
def use_mikagami_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIKAGAMI):
        owner, foe = ev.owner, ev.foe
        if ev.my_table_size is None or len(owner.battle_table()) < 2:
            ev.my_table_size = 0
            ev.mikagami_match_cnt = 0

        bt = owner.battle_table()
        if ev.my_table_size == len(bt):
            pass
        elif ev.my_table_size + 1 == len(bt):
            pac = bt[-1]
            for fac in foe.battle_table():
                if ev.same_card_q(pac, fac):
                    ev.mikagami_match_cnt += 1
        else:
            ev.mikagami_match_cnt = 0
            for pac in bt:
                for fac in foe.battle_table():
                    if ev.same_card_q(pac, fac):
                        ev.mikagami_match_cnt += 1

        ev.my_table_size = len(owner.battle_table())
        if _db.USE_REVIVE:
            # Revive 版：DEF+相同張數×2+2（1131/Ex 1132 為 +3），沒有相同的牌時不加
            if ev.mikagami_match_cnt > 0:
                ev.cc.owner.tmp_power += ev.mikagami_match_cnt * 2 + \
                    (2 if ev.feats[C.FEAT_MIKAGAMI] == 1130 else 3)
        else:
            ev.cc.owner.tmp_power += ev.mikagami_match_cnt * 5


@func()
def same_card_q(ev, pac, fac):
    if _db.USE_REVIVE:
        # Revive 版：只比上下數值（不看種類）；Ex(1132) 只比上下數值合計
        if ev.feats[C.FEAT_MIKAGAMI] == 1132:
            return pac.u_value + pac.b_value == fac.u_value + fac.b_value
        return (pac.u_value == fac.u_value and pac.b_value == fac.b_value) or \
               (pac.u_value == fac.b_value and pac.b_value == fac.u_value)
    return ((pac.u_type == fac.u_type and pac.b_type == fac.b_type)
            and (pac.u_value == fac.u_value and pac.b_value == fac.b_value)) or \
           ((pac.u_type == fac.b_type and pac.b_type == fac.u_type)
            and (pac.u_value == fac.b_value and pac.b_value == fac.u_value))


@func()
def finish_mikagami_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIKAGAMI):
        ev.use_feat_event(ev.feats[C.FEAT_MIKAGAMI])
        if ev.duel.tmp_damage < 1 and ev.mikagami_match_cnt > 0:
            dmg = ev.mikagami_match_cnt + _pow(ev, C.FEAT_MIKAGAMI)
            if _db.USE_REVIVE:
                # Revive 版：相同張數÷2（1131/Ex 1132 為 (相同張數+1)÷2），尾數進位
                extra = 0 if ev.feats[C.FEAT_MIKAGAMI] == 1130 else 1
                dmg = (ev.mikagami_match_cnt + extra + 1) // 2
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, dmg))
        ev.feats_enable[C.FEAT_MIKAGAMI] = False


# ------------------ 落花流水
@func()
def check_mutual_love_feat(ev):
    _check(ev, C.FEAT_MUTUAL_LOVE)


@func()
def use_mutual_love_feat(ev):
    if ev.feats_enable.get(C.FEAT_MUTUAL_LOVE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_MUTUAL_LOVE)


@func()
def finish_mutual_love_feat(ev):
    if ev.feats_enable.get(C.FEAT_MUTUAL_LOVE):
        ev.use_feat_event(ev.feats[C.FEAT_MUTUAL_LOVE])


@func()
def use_mutual_love_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MUTUAL_LOVE):
        if ev.feats_enable.get(C.FEAT_KIRIGAKURE) and ev.duel.tmp_damage > 0:
            ev.mutual_love_damage = ev.duel.tmp_damage
            se = ev.duel.second_entrant()
            hps = []
            for i in range(len(se.hit_points)):
                if i != se.current_chara_card_no and se.hit_points[i] > 0:
                    hps.append(i)
            ev.duel.tmp_damage = 0
        else:
            ev.mutual_love_damage = 0


@func()
def use_mutual_love_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_MUTUAL_LOVE):
        if ev.passives_enable.get(C.PASSIVE_ROCK_CRUSHER):
            ev.passives_enable[C.PASSIVE_ROCK_CRUSHER] = False
        if ev.passives_enable.get(C.PASSIVE_DAMAGE_MULTIPLIER):
            ev.passives_enable[C.PASSIVE_DAMAGE_MULTIPLIER] = False
        if ev.mutual_love_damage and ev.mutual_love_damage > 0:
            hps = ev.get_hps(ev.foe, True)
            if len(hps) > 0:
                ev.attribute_party_damage(ev.foe, hps, ev.mutual_love_damage, C.ATTRIBUTE_CONSTANT,
                                          C.TARGET_TYPE_RANDOM)
            else:
                ev.duel.second_entrant().damaged_event(
                    ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.mutual_love_damage))
        ev.feats_enable[C.FEAT_MUTUAL_LOVE] = False
        ev.mutual_love_damage = 0


# ------------------ 鏡花水月
@func()
def check_mere_shadow_feat(ev):
    _check(ev, C.FEAT_MERE_SHADOW)


@func()
def use_mere_shadow_feat(ev):
    if ev.feats_enable.get(C.FEAT_MERE_SHADOW):
        atk_pt = 5 + _pow(ev, C.FEAT_MERE_SHADOW) if ev.feats_enable.get(C.FEAT_KIRIGAKURE) else 5
        ev.cc.owner.tmp_power += atk_pt


@func()
def finish_mere_shadow_feat(ev):
    if ev.feats_enable.get(C.FEAT_MERE_SHADOW):
        ev.use_feat_event(ev.feats[C.FEAT_MERE_SHADOW])
        if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
            num = 3 if _pow(ev, C.FEAT_MERE_SHADOW) > 10 else 1
            aca = ev.duel.rng.shuffle(ev.foe.battle_table())
            for a in range(num):
                if a < len(aca) and aca[a]:
                    ev.foe.discard_table_event(aca[a])
            fcc = ev.foe.current_chara_card
            _recheck_battle_point(fcc.event, ev.foe, PHASE_DEFENSE)


@func()
def finish_mere_shadow_feat_dice_attr(ev):
    if ev.feats_enable.get(C.FEAT_MERE_SHADOW):
        ev.foe.point_rewrite_event()
        ev.feats_enable[C.FEAT_MERE_SHADOW] = False


# ------------------ 亀占い
@func()
def check_scapulimancy_feat(ev):
    _check(ev, C.FEAT_SCAPULIMANCY, POINT_CHECK_MOVE)


@func()
def finish_scapulimancy_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCAPULIMANCY):
        ev.use_feat_event(ev.feats[C.FEAT_SCAPULIMANCY])
        ev.feats_enable[C.FEAT_SCAPULIMANCY] = False
        cid = C.TORTO_EVENT_CARDS[ev.rand(len(C.TORTO_EVENT_CARDS))]
        p = _pow(ev, C.FEAT_SCAPULIMANCY)
        ret = ev.duel.get_event_deck(ev.owner).replace_event_cards(cid, p, True)
        if ret > 0:
            cards = ev.duel.get_event_deck(ev.owner).draw_cards_event(ret)
            for c in cards:
                ev.cc.owner.dealed_event(c)
            ev.cc.owner.special_event_card_dealed_event(cards)

        ret = ev.duel.get_event_deck(ev.foe).replace_event_cards(cid, p, True)
        if ret > 0:
            cards = ev.duel.get_event_deck(ev.foe).draw_cards_event(ret)
            for c in cards:
                ev.foe.dealed_event(c)
            ev.foe.special_event_card_dealed_event(cards)


# ------------------ 土盾
@func()
def check_soil_guard_feat(ev):
    _check(ev, C.FEAT_SOIL_GUARD)


@func()
def use_soil_guard_feat(ev):
    if ev.feats_enable.get(C.FEAT_SOIL_GUARD):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(DEF) * _pow(ev, C.FEAT_SOIL_GUARD)


@func()
def use_soil_guard_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SOIL_GUARD):
        ev.use_feat_event(ev.feats[C.FEAT_SOIL_GUARD])
        fcc = ev.foe.current_chara_card
        fcc.set_state(ev.cc.status[C.STATE_PARALYSIS], 1, 1)
        fcc.on_buff_event(False, ev.owner.current_chara_card_no, C.STATE_PARALYSIS,
                          ev.cc.status[C.STATE_PARALYSIS][0], ev.cc.status[C.STATE_PARALYSIS][1])
        ev.feats_enable[C.FEAT_SOIL_GUARD] = False


# ------------------ 甲羅スピン
@func()
def check_carapace_spin_feat(ev):
    _check(ev, C.FEAT_CARAPACE_SPIN)


@func()
def use_carapace_spin_feat(ev):
    pass


@func()
def finish_carapace_spin_feat(ev):
    if ev.feats_enable.get(C.FEAT_CARAPACE_SPIN):
        ev.feats_enable[C.FEAT_CARAPACE_SPIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_CARAPACE_SPIN])
        ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), _pow(ev, C.FEAT_CARAPACE_SPIN),
                                  C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------ リタリエイション
@func()
def check_vendetta_feat(ev):
    _check(ev, C.FEAT_VENDETTA)


@func()
def use_vendetta_feat(ev):
    if ev.feats_enable.get(C.FEAT_VENDETTA):
        ev.cc.owner.tmp_power += ev.owner.before_damage * _pow(ev, C.FEAT_VENDETTA)


@func()
def finish_vendetta_feat(ev):
    if ev.feats_enable.get(C.FEAT_VENDETTA):
        ev.feats_enable[C.FEAT_VENDETTA] = False
        ev.use_feat_event(ev.feats[C.FEAT_VENDETTA])


# ------------------ マリスデザイア
@func()
def check_avengers_feat(ev):
    _check(ev, C.FEAT_AVENGERS)


@func()
def use_avengers_feat(ev):
    if ev.feats_enable.get(C.FEAT_AVENGERS):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_AVENGERS)


@func()
def finish_avengers_feat(ev):
    if ev.feats_enable.get(C.FEAT_AVENGERS):
        ev.use_feat_event(ev.feats[C.FEAT_AVENGERS])
        div = 5 if ev.cc.status[C.STATE_CONTROL][1] > 0 else 10
        if ev.foe.tmp_power >= div:
            buff_pow = ev.foe.tmp_power // div
            hps = list(range(len(ev.duel.second_entrant().hit_points)))
            owner = ev.owner
            for i in range(len(hps)):
                st = owner.chara_cards[i].status[C.STATE_ATK_UP]
                pow_ = st[0] + buff_pow if st[1] > 0 else buff_pow
                turn = 3 if i == owner.current_chara_card_no else 2
                ev.set_state(st, pow_, turn)
                ev.on_buff_event(True, i, C.STATE_ATK_UP, st[0], st[1])
            if _db.USE_REVIVE and ev.feats[C.FEAT_AVENGERS] == 1156:
                # Revive 版 Ex深邃狂怒：防禦成功時自己的 ATK 增加值再 +1。
                # 這裡還沒擲骰，等 battle_result_phase 結束後再判定。
                ev.avengers_ex_pending = (owner.current_chara_card_no, ev.duel.turn)
                lst = ev.duel.__dict__.setdefault("_listeners", {}).setdefault("battle_result_phase", [])
                if _avengers_ex_after_result not in lst:
                    lst.append(_avengers_ex_after_result)
        ev.feats_enable[C.FEAT_AVENGERS] = False


def _avengers_ex_after_result(duel, _ret=None):
    """Revive 版 Ex深邃狂怒(1156)：防禦成功（傷害 0 以下）時，自己的 ATK UP 數值再 +1。"""
    for ent in duel.entrants:
        for i, cc in enumerate(ent.chara_cards):
            ev = cc.event
            if ev.avengers_ex_pending is None:
                continue
            idx, turn = ev.avengers_ex_pending
            ev.avengers_ex_pending = None
            # 只認「記下旗標的那一次防禦」：同一回合、自己是防禦方、仍是場上角色
            if not _db.USE_REVIVE or idx != i or duel.tmp_damage > 0 or turn != duel.turn \
                    or ent is not duel.second_entrant() or ent.current_chara_card_no != i:
                continue
            st = cc.status[C.STATE_ATK_UP]
            if st[1] > 0:
                st[0] = min(st[0] + 1, 9)
                ev.on_buff_event(True, i, C.STATE_ATK_UP, st[0], st[1])


# ------------------ ホロウメモリー
@func()
def check_sharpen_edge_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SHARPEN_EDGE)
    if ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] < 1:
        ev.check_feat(C.FEAT_SHARPEN_EDGE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_sharpen_edge_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHARPEN_EDGE):
        ccc = ev.owner.current_chara_card
        st = ccc.status[C.STATE_ATK_UP]
        p = _pow(ev, C.FEAT_SHARPEN_EDGE)
        pow_ = st[0] + p if st[1] > 0 else p
        ev.set_state(st, pow_, 3)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP, st[0], st[1])
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE], 1, p)
        ev.use_feat_event(ev.feats[C.FEAT_SHARPEN_EDGE])
        ev.on_feat_event(C.FEAT_SHARPEN_EDGE)


@func()
def finish_sharpen_edge_feat(ev):
    ev.off_feat_event(C.FEAT_SHARPEN_EDGE)
    ev.feats_enable[C.FEAT_SHARPEN_EDGE] = False


# ------------------ ブラックマゲイア(hacknine)
@func()
def check_hacknine_feat(ev):
    _check(ev, C.FEAT_HACKNINE)


@func()
def use_hacknine_feat(ev):
    if ev.feats_enable.get(C.FEAT_HACKNINE):
        pass


@func()
def finish_hacknine_feat(ev):
    if ev.feats_enable.get(C.FEAT_HACKNINE):
        ev.use_feat_event(ev.feats[C.FEAT_HACKNINE])
        limit_hp_at_control = 0 if _pow(ev, C.FEAT_HACKNINE) < 13 else 1
        aim_hp = 0
        if ev.cc.status[C.STATE_CONTROL][1] > 0:
            aim_hp = limit_hp_at_control
        else:
            aim_hp = _pow(ev, C.FEAT_HACKNINE) - ev.owner.damaged_times
            if aim_hp < 1:
                aim_hp = 1
        if ev.foe.hit_point() > aim_hp:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DYING, ev.foe, aim_hp))
        ev.feats_enable[C.FEAT_HACKNINE] = False


# ------------------ ブラックマゲイア
@func()
def check_black_mageia_feat(ev):
    _check(ev, C.FEAT_BLACK_MAGEIA)


@func()
def finish_black_mageia_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLACK_MAGEIA):
        ev.feats_enable[C.FEAT_BLACK_MAGEIA] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLACK_MAGEIA])
        hps_f = ev.get_hps(ev.owner, True)
        hps_s = ev.get_hps(ev.foe)
        p = _pow(ev, C.FEAT_BLACK_MAGEIA)
        if len(hps_f) > 0:
            ev.attribute_party_damage(ev.owner, hps_f, p, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM,
                                      1, IS_NOT_HOSTILE_DAMAGE)
        elif len(hps_s) > 0:
            ev.attribute_party_damage(ev.foe, hps_s, p, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)


# ------------------ コープスドレイン
@func()
def check_corps_drain_feat(ev):
    _check(ev, C.FEAT_CORPS_DRAIN)


@func()
def finish_corps_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_CORPS_DRAIN):
        ev.use_feat_event(ev.feats[C.FEAT_CORPS_DRAIN])


@func()
def use_corps_drain_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CORPS_DRAIN):
        ev.feats_enable[C.FEAT_CORPS_DRAIN] = False
        owner, foe = ev.owner, ev.foe
        hps = []
        for i in range(len(owner.hit_points)):
            if owner.current_chara_card_no != i and owner.hit_points[i] <= 0:
                hps.append(i)
        for i in range(len(foe.hit_points)):
            if foe.hit_points[i] <= 0:
                hps.append(i)
        tmp_hp_before = foe.hit_point()
        if len(hps) > 0:
            foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, len(hps)))
        tmp_hp_after = foe.hit_point()
        owner.healed_event(tmp_hp_before - tmp_hp_after)


# ------------------ インヴァート
@func()
def check_invert_feat(ev):
    _check(ev, C.FEAT_INVERT)


@func()
def finish_invert_feat(ev):
    if ev.feats_enable.get(C.FEAT_INVERT):
        ev.feats_enable[C.FEAT_INVERT] = False
        ev.use_feat_event(ev.feats[C.FEAT_INVERT])
        owner = ev.owner
        if owner.current_chara_card.hp // 2 > owner.hit_point():
            heal_pt = owner.current_chara_card.hp - owner.hit_point() * 2
            if owner.hit_point() > 0:
                ev.duel.second_entrant().healed_event(heal_pt)


# ------------------ 追跡する夜鷹
@func()
def check_night_hawk_feat(ev):
    _check(ev, C.FEAT_NIGHT_HAWK, POINT_CHECK_MOVE)


@func()
def use_night_hawk_feat(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_HAWK):
        mp = _pow(ev, C.FEAT_NIGHT_HAWK)
        if mp > 1:
            mp -= 1
        ev.cc.owner.tmp_power += mp


@func()
def use_night_hawk_feat_det_mp_before1(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_HAWK):
        ev.use_feat_event(ev.feats[C.FEAT_NIGHT_HAWK])
        fcc = ev.foe.current_chara_card
        if fcc.status[C.STATE_TARGET][1] == 0:
            buffed = ev.set_state(fcc.status[C.STATE_TARGET], 1, 1)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_TARGET,
                                 fcc.status[C.STATE_TARGET][0], fcc.status[C.STATE_TARGET][1])
            ev.night_hawk_already_targeted = False
        else:
            ev.night_hawk_already_targeted = True


@func()
def use_night_hawk_feat_det_mp_before2(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_HAWK) and ev.night_hawk_already_targeted:
        if ev.owner.initiative_q():
            ev.foe.set_direction(DIRECTION_CHARA_CHANGE)


@func()
def use_night_hawk_feat_change(ev):
    if ev.feats_enable.get(C.FEAT_NIGHT_HAWK) and ev.night_hawk_already_targeted:
        if ev.owner.initiative_q():
            foe = ev.foe
            hps = []
            for i, c in enumerate(foe.chara_cards):
                if i != foe.current_chara_card_no and c.status[C.STATE_TARGET][1] == 0 \
                        and foe.hit_points[i] > 0:
                    hps.append(i)
            if len(hps) > 0:
                foe.chara_change_index = hps[ev.rand(len(hps))]
            if len(hps) == 1:
                foe.chara_change_force = True
    ev.feats_enable[C.FEAT_NIGHT_HAWK] = False
    ev.night_hawk_already_targeted = False


@func()
def finish_night_hawk_feat_change(ev):
    ev.foe.chara_change_index = None
    ev.foe.chara_change_force = None
    # Ruby: `@night_hawk_already_targeted == false`（比較，無作用）


# ------------------ 幽幻の剛弾
@func()
def check_phantom_barrett_feat(ev):
    _check(ev, C.FEAT_PHANTOM_BARRETT)


@func()
def use_phantom_barrett_feat(ev):
    if ev.feats_enable.get(C.FEAT_PHANTOM_BARRETT):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_PHANTOM_BARRETT)


@func()
def finish_phantom_barrett_feat(ev):
    if ev.feats_enable.get(C.FEAT_PHANTOM_BARRETT):
        ev.feats_enable[C.FEAT_PHANTOM_BARRETT] = False
        ev.use_feat_event(ev.feats[C.FEAT_PHANTOM_BARRETT])
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            hps = []
            for i, c in enumerate(foe.chara_cards):
                if c.status[C.STATE_TARGET][1] > 0 and foe.hit_points[i] > 0:
                    hps.append(i)
            if len(hps) == 0:
                return
            dmg = (ev.duel.tmp_damage + len(hps) - 1) // len(hps)
            if foe.current_chara_card_no in hps:
                ev.duel.tmp_damage = dmg
                hps = [h for h in hps if h != foe.current_chara_card_no]
            else:
                ev.duel.tmp_damage = 0
            if len(hps) > 0:
                ev.attribute_party_damage(foe, hps, dmg, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------ 惑わしの一幕
@func()
def check_one_act_feat(ev):
    _check(ev, C.FEAT_ONE_ACT)


@func()
def use_one_act_feat(ev):
    if ev.feats_enable.get(C.FEAT_ONE_ACT):
        ev.cc.owner.tmp_power += 4
        ev.one_act_card_types = [t for t in ev.cc.owner.get_table_card_types() if t != DEF]


@func()
def finish_one_act_feat(ev):
    if ev.feats_enable.get(C.FEAT_ONE_ACT):
        ev.use_feat_event(ev.feats[C.FEAT_ONE_ACT])
        ev.feats_enable[C.FEAT_ONE_ACT] = False
        if len(ev.one_act_card_types) == 0:
            return
        foe = ev.foe
        if len(foe.battle_table()) > 0:
            foe_card_types = [t for t in foe.get_table_card_types() if t != DEF]
            target_type = []
            for t in ev.one_act_card_types:
                if t in foe_card_types and t not in target_type:
                    target_type.append(t)
            if len(target_type) == 0:
                return
            target_type = target_type[ev.rand(len(target_type))]
            aca = []
            for c in ev.duel.rng.shuffle(foe.battle_table()):
                if c.current_type() == target_type:
                    aca.append(c)
            for n in range(_pow(ev, C.FEAT_ONE_ACT)):
                if n < len(aca) and aca[n]:
                    foe.discard_table_event(aca[n])
            feats = ev.get_feats_list_as_for(foe, PHASE_ATTACK)
            for f in feats:
                foe.reset_feat_on_cards(f)
                foe.current_chara_card.check_feat(f)
            foe.point_check(POINT_CHECK_BATTLE)
            foe.point_rewrite_event()


# ------------------ 終極の烈弾
@func()
def check_final_barrett_feat(ev):
    _check(ev, C.FEAT_FINAL_BARRETT)


@func()
def use_final_barrett_feat(ev):
    pass


@func()
def finish_final_barrett_feat(ev):
    if ev.feats_enable.get(C.FEAT_FINAL_BARRETT):
        ev.feats_enable[C.FEAT_FINAL_BARRETT] = False
        ev.use_feat_event(ev.feats[C.FEAT_FINAL_BARRETT])
        foe = ev.foe
        target_count = 0
        hps = []
        for i, c in enumerate(foe.chara_cards):
            if c.status[C.STATE_TARGET][1] > 0:
                target_count += 1
                if foe.hit_points[i] > 0:
                    hps.append(i)
        dmg = _pow(ev, C.FEAT_FINAL_BARRETT)
        if target_count == len(foe.chara_cards):
            # Revive 版 Ex終極的烈彈(1192)：基本 3（pow 覆寫），全員標靶時追加 3
            dmg += 3 if _db.USE_REVIVE and ev.feats[C.FEAT_FINAL_BARRETT] == 1192 else 1
        if len(hps) > 0:
            ev.attribute_party_damage(foe, hps, dmg, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------ グリムデッド
@func()
def check_grimmdead_feat(ev):
    _check(ev, C.FEAT_GRIMMDEAD, POINT_CHECK_MOVE)


@func()
def use_grimmdead_feat_calc(ev):
    if ev.feats_enable.get(C.FEAT_GRIMMDEAD):
        if ev.owner.direction == DIRECTION_BACKWARD:
            ev.cc.owner.tmp_power += 1


@func()
def use_grimmdead_feat(ev):
    if ev.feats_enable.get(C.FEAT_GRIMMDEAD):
        ev.use_feat_event(ev.feats[C.FEAT_GRIMMDEAD])


@func()
def use_grimmdead_feat_move_before(ev):
    if ev.feats_enable.get(C.FEAT_GRIMMDEAD):
        ev.grimmdead_tmp_dist = ev.owner.distance


@func()
def use_grimmdead_feat_move_after(ev):
    if ev.feats_enable.get(C.FEAT_GRIMMDEAD):
        dmg = ev.owner.distance - ev.grimmdead_tmp_dist
        if dmg > 0:
            dmg += _pow(ev, C.FEAT_GRIMMDEAD)
        if dmg > 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))


@func()
def finish_grimmdead_feat(ev):
    if ev.feats_enable.get(C.FEAT_GRIMMDEAD):
        ev.feats_enable[C.FEAT_GRIMMDEAD] = False


# ------------------ ヴンダーカンマー
@func()
def check_wunderkammer_feat(ev):
    _check(ev, C.FEAT_WUNDERKAMMER)


@func()
def use_wunderkammer_feat(ev):
    if ev.feats_enable.get(C.FEAT_WUNDERKAMMER):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_WUNDERKAMMER)


@func()
def finish_wunderkammer_feat(ev):
    if ev.feats_enable.get(C.FEAT_WUNDERKAMMER):
        ev.use_feat_event(ev.feats[C.FEAT_WUNDERKAMMER])


@func()
def use_wunderkammer_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_WUNDERKAMMER):
        if ev.duel.tmp_damage > 0:
            pow_ = 0
            is_ex = _pow(ev, C.FEAT_WUNDERKAMMER) > 6
            if _db.USE_REVIVE and ev.feats[C.FEAT_WUNDERKAMMER] in (1196, 1197):
                is_ex = False               # Revive 版普通版 ATK+6/+7（pow 覆寫），不是 Ex
            if ev.cc.status[C.STATE_CONTROL][1] > 0:
                c = 1 if is_ex else 0
                pow_ = (ev.foe.cards_max + c) // 2
            else:
                pow_ = 2 if is_ex else 1
            ev.set_state(ev.owner.current_chara_card.special_status[C.SPECIAL_STATE_DEALING_RESTRICTION],
                         pow_, 1)
        ev.feats_enable[C.FEAT_WUNDERKAMMER] = False


# ------------------ コンストレイント
@func()
def check_constraint_feat(ev):
    _check(ev, C.FEAT_CONSTRAINT)


@func()
def use_constraint_feat(ev):
    if ev.feats_enable.get(C.FEAT_CONSTRAINT):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CONSTRAINT)


@func()
def finish_constraint_feat(ev):
    if ev.feats_enable.get(C.FEAT_CONSTRAINT):
        ev.use_feat_event(ev.feats[C.FEAT_CONSTRAINT])


@func()
def use_constraint_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CONSTRAINT):
        if ev.duel.tmp_damage <= 0:
            p = _pow(ev, C.FEAT_CONSTRAINT)
            if p == 7:
                c_num = 2
            elif p == 12:
                c_num = 3
            else:
                c_num = 1
            bits = 0
            c_list = [CONSTRAINT_FORWARD, CONSTRAINT_BACKWARD, CONSTRAINT_STAY, CONSTRAINT_CHARA_CHANGE]
            if len(ev.get_hps(ev.foe)) == 1:
                c_list = [x for x in c_list if x != CONSTRAINT_CHARA_CHANGE]
            for _ in range(c_num):
                constraint_type = c_list.pop(ev.rand(len(c_list)))
                bits |= constraint_type
            fcc = ev.foe.current_chara_card
            fcc.special_status[C.SPECIAL_STATE_CONSTRAINT][0] = bits
            fcc.special_status[C.SPECIAL_STATE_CONSTRAINT][1] = 1
            ev.foe.duel_message_event(C.DUEL_MSGDLG_CONSTRAINT, bits)
        ev.feats_enable[C.FEAT_CONSTRAINT] = False


# ------------------ リノベートアトランダム
@func()
def check_renovate_atrandom_feat(ev):
    _check(ev, C.FEAT_RENOVATE_ATRANDOM)


@func()
def use_renovate_atrandom_feat(ev):
    if ev.feats_enable.get(C.FEAT_RENOVATE_ATRANDOM):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_RENOVATE_ATRANDOM)


@func()
def finish_renovate_atrandom_feat(ev):
    if ev.feats_enable.get(C.FEAT_RENOVATE_ATRANDOM):
        ev.use_feat_event(ev.feats[C.FEAT_RENOVATE_ATRANDOM])
        ev.cc.owner.move_action(-3)
        ev.cc.foe.move_action(-3)


@func()
def use_renovate_atrandom_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RENOVATE_ATRANDOM):
        rng = ev.duel.rng
        status_list = []
        status_list.extend(rng.shuffle(BAD_STATUS_REVOVARE[0]))
        status_list.extend(rng.shuffle(BAD_STATUS_REVOVARE[1]))
        status_list.extend(rng.shuffle(BAD_STATUS_REVOVARE[2]))

        owner, foe = ev.owner, ev.foe
        other_members = [i for i in range(len(owner.hit_points)) if owner.current_chara_card_no != i]
        proc_order = [owner.current_chara_card_no]
        other_members[:] = rng.shuffle(other_members)
        proc_order.extend(other_members)

        if ev.cc.status[C.STATE_CONTROL][1] == 0:
            done = False
            for s in status_list:
                for i in proc_order:
                    ost = owner.chara_cards[i].status[s]
                    if ost[1] > 0:
                        fst = foe.current_chara_card.status[s]
                        fst[0] = ost[0]
                        fst[1] = ost[1]
                        ev.on_buff_event(False, foe.current_chara_card_no, s, fst[0], fst[1])
                        ost[1] = 0
                        ev.off_buff_event(True, i, s, ost[0])
                        done = True
                        break
                if done:
                    break
        else:
            proc_list = {}
            for s in status_list:
                proc_list[s] = [1, 0]
            for s in status_list:
                for i in proc_order:
                    ost = owner.chara_cards[i].status[s]
                    if ost[1] > 0:
                        if proc_list[s][0] < ost[0]:
                            proc_list[s][0] = ost[0]
                        if proc_list[s][1] < ost[1]:
                            proc_list[s][1] = ost[1]
                        ost[1] = 0
                        ev.off_buff_event(True, i, s, ost[0])
            for s, val in proc_list.items():
                if val[1] > 0:
                    fst = foe.current_chara_card.status[s]
                    fst[0] = val[0]
                    fst[1] = val[1]
                    ev.on_buff_event(False, foe.current_chara_card_no, s, fst[0], fst[1])

        ev.feats_enable[C.FEAT_RENOVATE_ATRANDOM] = False
