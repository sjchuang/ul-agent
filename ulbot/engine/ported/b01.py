"""Batch 1：chara_card.rb 1743-2695（被動技能：2つの身体 ～ 劫火）。"""
from __future__ import annotations

import math

from ..card import ARW, DEF, SPC, SWD
from ..db import PassiveSkill
from ..events import func
from ..generated import consts as C

# chara_card.rb 573
TURTLES_ID = list(range(30036, 30040)) + list(range(30119, 30122))
# chara_card.rb 578
NOICHROME_ID = 57
# chara_card.rb 582
TARGET_TYPE_RANDOM = 1
# constants/locale_constants.rb_sb 408, 411
EVENT_LEADERS201606 = [18, 50, 74]
EVENT_LEADERS201609 = [76, 77]
# constants/common_constants.rb 1671
CHARA_GROUP_MEMBERS_LONSBROUGH = [3, 20, 27, 48]
# constants/constants.rb 250-258
MOVE_EVENT_CARD1, MOVE_EVENT_CARD2, MOVE_EVENT_CARD3, MOVE_EVENT_CARD4, MOVE_EVENT_CARD5 = 95, 96, 97, 98, 99
# constants/common_constants.rb 1118-1119
DUEL_MSGDLG_SWORD_DEF_UP = 24
DUEL_MSGDLG_ARROW_DEF_UP = 25


def _truthy(v):
    return v is not None and v is not False


def _rb_to_i(s: str) -> int:
    """Ruby String#to_i：取開頭的整數部分，失敗為 0。"""
    s = s.lstrip()
    i, sign = 0, 1
    if s[:1] in ("-", "+"):
        sign = -1 if s[0] == "-" else 1
        i = 1
    j = i
    while j < len(s) and s[j].isdigit():
        j += 1
    return sign * int(s[i:j]) if j > i else 0


# ------------------
# 2つの身体(パッシブ)
# ------------------
@func()
def check_double_boddy_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_DOUBLE_BODDY)


@func()
def use_double_boddy_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DOUBLE_BODDY) and not ev.owner.initiative:
        if ev.duel.tmp_damage > 0:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), int(ev.duel.tmp_damage // 2),
                                      C.ATTRIBUTE_REFLECTION, TARGET_TYPE_RANDOM)


@func()
def finish_double_boddy_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DOUBLE_BODDY):
        ev.off_passive_event(True, C.PASSIVE_DOUBLE_BODDY)
        ev.passives_enable[C.PASSIVE_DOUBLE_BODDY] = False


# ------------------
# 機知
# ------------------
@func()
def check_wit_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_WIT)


WIT_PASSIVE_RATES = [[0, 3, 6, 15], [1, 5, 11, 35], [9, 19, 34, 69], [19, 39, 59, 79]]


@func()
def use_wit_passive_draw(ev):
    if ev.passives_enable.get(C.PASSIVE_WIT):
        if ev.owner.hit_point() <= 4:
            rate = WIT_PASSIVE_RATES[4 - ev.owner.hit_point()]
            for _ in range(2):
                r = ev.rand(100)
                if 0 <= r <= rate[0]:
                    card = MOVE_EVENT_CARD5
                elif rate[0] + 1 <= r <= rate[1]:
                    card = MOVE_EVENT_CARD4
                elif rate[1] + 1 <= r <= rate[2]:
                    card = MOVE_EVENT_CARD3
                elif rate[2] + 1 <= r <= rate[3]:
                    card = MOVE_EVENT_CARD2
                else:
                    card = MOVE_EVENT_CARD1
                ret = ev.duel.get_event_deck(ev.owner).replace_event_cards(card, 1, True)
                if ret > 0:
                    cards = ev.duel.get_event_deck(ev.owner).draw_cards_event(1)
                    for c in cards:
                        ev.cc.owner.dealed_event(c)
                    ev.cc.owner.special_event_card_dealed_event(cards)


@func()
def use_wit_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_WIT):
        ev.cc.owner.tmp_power += PassiveSkill.pow(ev.passives[C.PASSIVE_WIT])
        if ev.owner.hit_point() < 3:
            ev.cc.owner.tmp_power += 1


@func()
def finish_wit_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_WIT):
        ev.off_passive_event(True, C.PASSIVE_WIT)
    ev.passives_enable[C.PASSIVE_WIT] = False


# ------------------
# 修羅
# ------------------
@func()
def check_curse_care_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_CURSE_CARE)
        ev.healed = False
        ev.debuffed = False


@func()
def recover_curse_care_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CURSE_CARE) and not ev.owner.initiative:
        if not _truthy(ev.healed) and ev.owner.hit_point() < 5:
            if ev.owner.hit_point() > 0:
                ev.owner.healed_event(3)
            ev.healed = True
            if ev.owner.hit_point() < 1:
                ev.debuff_curse_care_passive()
                ev.debuffed = True


@func()
def use_curse_care_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CURSE_CARE) and not ev.owner.initiative:
        if _truthy(ev.healed) and not _truthy(ev.debuffed):
            ev.debuff_curse_care_passive()


@func()
def finish_curse_care_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CURSE_CARE):
        ev.off_passive_event(True, C.PASSIVE_CURSE_CARE)
        ev.passives_enable[C.PASSIVE_CURSE_CARE] = False


@func()
def debuff_curse_care_passive(ev):
    pw = PassiveSkill.pow(ev.passives[C.PASSIVE_CURSE_CARE])
    for st, p in ((C.STATE_ATK_DOWN, pw), (C.STATE_DEF_DOWN, pw), (C.STATE_MOVE_DOWN, 1)):
        fcc = ev.foe.current_chara_card
        buffed = ev.set_state(fcc.status[st], p, 2)
        if _truthy(buffed):
            fcc = ev.foe.current_chara_card
            ev.on_buff_event(False, ev.foe.current_chara_card_no, st, fcc.status[st][0], fcc.status[st][1])


# ------------------
# 白晄
# ------------------
@func()
def check_white_light_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_WHITE_LIGHT)


@func()
def finish_white_light_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_WHITE_LIGHT):
        if ev.foe.current_chara_card.hp == ev.foe.hit_point():
            num = 1 + PassiveSkill.pow(ev.passives[C.PASSIVE_WHITE_LIGHT])
        else:
            num = 1
        cards = ev.duel.deck.draw_cards_event(num)
        for c in cards:
            ev.owner.dealed_event(c)
        ev.owner.special_dealed_event(cards)
        ev.off_passive_event(True, C.PASSIVE_WHITE_LIGHT)
    ev.passives_enable[C.PASSIVE_WHITE_LIGHT] = False


# ------------------
# 甲羅割り
# ------------------
@func()
def check_carapace_break_passive(ev):
    if ev.cc.using and ev.foe.current_chara_card.id in TURTLES_ID:
        ev.check_and_on_passive(C.PASSIVE_CARAPACE_BREAKE)


@func()
def use_carapace_break_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CARAPACE_BREAKE) and ev.owner.initiative:
        if ev.duel.tmp_damage > 0 and ev.foe.current_chara_card.id in TURTLES_ID:
            ev.duel.tmp_damage = int(ev.duel.tmp_damage * ev.get_carapace_multi_num())


@func()
def finish_carapace_break_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CARAPACE_BREAKE):
        ev.off_passive_event(True, C.PASSIVE_CARAPACE_BREAKE)
        ev.passives_enable[C.PASSIVE_CARAPACE_BREAKE] = False


@func()
def carapace_break_q(ev, target):
    return (target.current_chara_card.id in TURTLES_ID) and ev.passives_enable.get(C.PASSIVE_CARAPACE_BREAKE)


@func()
def get_carapace_multi_num(ev):
    p = PassiveSkill.pow(ev.passives[C.PASSIVE_CARAPACE_BREAKE])
    return 1.5 if p == 1 else p


# ------------------
# 身隠し
# ------------------
@func()
def check_carapace_passive(ev):
    if ev.cc.using and ev.owner.current_hit_point_max() // 3 >= ev.owner.hit_point():
        ev.force_on_passive(C.PASSIVE_CARAPACE)


@func()
def use_carapace_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CARAPACE):
        ev.owner.tmp_power += PassiveSkill.pow(ev.passives[C.PASSIVE_CARAPACE])


@func()
def finish_carapace_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CARAPACE):
        ev.off_passive_event(True, C.PASSIVE_CARAPACE)
        ev.passives_enable[C.PASSIVE_CARAPACE] = False


@func()
def in_carapace_q(ev):
    return ev.passives_enable.get(C.PASSIVE_CARAPACE)


# ------------------
# 状態抵抗 かめ
# ------------------
@func()
def check_resist_kamuy_passive(ev):
    if ev.cc.using:
        ev.force_on_passive(C.PASSIVE_RESIST_KAMUY)
        ev.cc.status[C.STATE_SEAL][2] = 92


@func()
def check_chara_resist_kamuy_passive(ev):
    favor_chara = 10
    if ev.cc.using and ev.foe.current_chara_card.charactor_id == favor_chara:
        ev.cc.status[C.STATE_SEAL][2] = 75


@func()
def restore_resist_kamuy_passive(ev):
    favor_chara = 10
    if ev.cc.using and ev.foe.current_chara_card.charactor_id == favor_chara:
        ev.cc.status[C.STATE_SEAL][2] = 92


# ------------------
# リバイザーズ
# ------------------
@func()
def check_revisers_passive(ev):
    if ev.cc.using and ev.contains_deck_charactor(ev.owner, NOICHROME_ID):
        ev.force_on_passive(C.PASSIVE_REVISERS)


@func()
def contains_deck_charactor(ev, entrant, cid):
    for c in entrant.chara_cards:
        if c.charactor_id == cid:
            return True
    return False


# ------------------
# レジストウォール
# ------------------
@func()
def check_resist_wall_passive(ev):
    if ev.cc.using:
        ev.check_resist_wall_passive_move()


@func()
def check_resist_wall_passive_move(ev):
    if ev.cc.using and ev.owner.distance != 1:
        ev.check_and_on_passive(C.PASSIVE_RESIST_WALL)
        ev.set_all_resist()
    else:
        ev.passives_enable[C.PASSIVE_RESIST_WALL] = False
        ev.off_passive_event(True, C.PASSIVE_RESIST_WALL)
        ev.crear_all_resist()


@func()
def set_all_resist(ev):
    if ev.cc.using and ev.cc.status is not None:
        for i, s in enumerate(ev.cc.status):
            if i != C.STATE_CONTROL:
                s[2] = 100


@func()
def crear_all_resist(ev):
    if ev.cc.using and ev.cc.status is not None:
        for i, s in enumerate(ev.cc.status):
            if i != C.STATE_CONTROL:
                s[2] = 0


# ------------------
# 呪印符
# ------------------
@func()
def check_curse_sign_passive(ev):
    if ev.cc.using:
        ev.force_on_passive(C.PASSIVE_CURSE_SIGN)


@func()
def finish_curse_sign_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CURSE_SIGN):
        ev.off_passive_event(True, C.PASSIVE_CURSE_SIGN)
        ev.passives_enable[C.PASSIVE_CURSE_SIGN] = False


# ------------------
# 従者の忠誠
# ------------------
@func()
def check_loyalty_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_LOYALTY)


@func()
def finish_loyalty_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_LOYALTY):
        ev.off_passive_event(True, C.PASSIVE_LOYALTY)
        ev.passives_enable[C.PASSIVE_LOYALTY] = False


# ------------------
# 収穫
# ------------------
@func()
def check_harvest_passive(ev):
    if ev.cc.using and ev.owner.current_hit_point_max() // 2 >= ev.owner.hit_point():
        ev.check_and_on_passive(C.PASSIVE_HARVEST)


@func()
def finish_harvest_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HARVEST):
        dealed_cards = []
        num = PassiveSkill.pow(ev.passives[C.PASSIVE_HARVEST])
        cards = ev.duel.deck.draw_cards_event(num)
        for c in cards:
            dealed_cards.append(c)
            ev.owner.dealed_event(c)
        ev.owner.special_dealed_event(cards)
        ev.off_passive_event(True, C.PASSIVE_HARVEST)
        for c in dealed_cards:
            if c.u_type != ARW and c.b_type != ARW:
                ev.foe.current_chara_card.steal_deal(c)
    ev.passives_enable[C.PASSIVE_HARVEST] = False


# ------------------
# T.D.
# ------------------
@func()
def check_td_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_TD)


@func()
def finish_td_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_TD):
        ev.passives_enable[C.PASSIVE_TD] = False
        r = ev.rand(3)
        pw = PassiveSkill.pow(ev.passives[C.PASSIVE_TD])
        st = None
        if r == 0:
            st = C.STATE_ATK_UP
            ev.set_state(ev.cc.status[st], 5, pw)
        elif r == 1:
            st = C.STATE_DEF_UP
            ev.set_state(ev.cc.status[st], 5, pw)
        elif r == 2:
            st = C.STATE_MOVE_UP
            ev.set_state(ev.cc.status[st], 1, pw)
        if st is not None:
            ev.on_buff_event(True, ev.owner.current_chara_card_no, st, ev.cc.status[st][0], ev.cc.status[st][1])
        ev.off_passive_event(True, C.PASSIVE_TD)


# ------------------
# ムーンシャイン(passive)
# ------------------
@func()
def check_moon_shine_passive(ev):
    if ev.cc.using and ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_MOON_SHINE)


@func()
def finish_moon_shine_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_MOON_SHINE) and ev.owner.tmp_power > 0:
        dmg = 0
        aca = []
        for c in ev.duel.rng.shuffle(ev.foe.cards):
            if c.u_type == SPC or c.b_type == SPC:
                aca.append(c)
        for a in range(PassiveSkill.pow(ev.passives[C.PASSIVE_MOON_SHINE])):
            if a < len(aca) and aca[a] is not None:
                dmg += ev.discard(ev.foe, aca[a])
        if dmg > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
        ev.off_passive_event(True, C.PASSIVE_MOON_SHINE)
    ev.passives_enable[C.PASSIVE_MOON_SHINE] = False


# ------------------
# 豊穣
# ------------------
@func()
def check_fertility_passive(ev):
    if ev.cc.using:
        ev.force_on_passive(C.PASSIVE_FERTILITY)


@func()
def finish_fertility_passive_pre(ev):
    if ev.passives_enable.get(C.PASSIVE_FERTILITY):
        ev.fertility_reserved_cards = list(ev.owner.cards)


@func()
def finish_fertility_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_FERTILITY):
        new_card_count = 0
        for c in ev.owner.cards:
            if ARW in c.get_types() and not any(x is c for x in ev.fertility_reserved_cards):
                new_card_count += 1
        if new_card_count > 0:
            ev.set_state(ev.cc.status[C.STATE_ATK_UP], (new_card_count + 1) // 2, 1)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP,
                             ev.cc.status[C.STATE_ATK_UP][0], ev.cc.status[C.STATE_ATK_UP][1])
        ev.off_passive_event(True, C.PASSIVE_FERTILITY)
    ev.passives_enable[C.PASSIVE_FERTILITY] = False
    ev.fertility_reserved_cards = []


# ------------------
# 状態抵抗 クエカボチャ
# ------------------
@func()
def check_resist_pumpkin_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_RESIST_PUMPKIN)
        ev.cc.status[C.STATE_SEAL][2] = 70


# ------------------
# AWCS
# ------------------
@func()
def check_awcs_passive(ev):
    if ev.cc.using:
        if ev.awcs_stack is None:
            ev.awcs = [2, 3]
            ev.awcs_stack = 0
        ev.awcs_stack += 1
        ev.force_on_passive(C.PASSIVE_AWCS)
        if ev.rand(11 - ev.awcs_stack) < 3:
            ev.awcs = [1] if ev.awcs == [2, 3] else [2, 3]
            ev.awcs_stack = 0
            if ev.awcs == [1]:
                ev.owner.duel_message_event(DUEL_MSGDLG_SWORD_DEF_UP)
            else:
                ev.owner.duel_message_event(DUEL_MSGDLG_ARROW_DEF_UP)
        elif ev.duel.turn == 0:
            ev.owner.duel_message_event(DUEL_MSGDLG_ARROW_DEF_UP)


@func()
def use_awcs_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_AWCS):
        if ev.cc is not None and ev.cc.index == ev.owner.current_chara_card_no and not ev.owner.initiative:
            if ev.owner.distance not in ev.awcs:
                ev.duel.tmp_damage = ev.duel.tmp_damage * 2


# ------------------
# 状態抵抗 DW
# ------------------
@func()
def check_resist_dw_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_RESIST_DW)
        ev.cc.status[C.STATE_POISON][2] = 100
        ev.cc.status[C.STATE_POISON2][2] = 100
        ev.cc.status[C.STATE_PARALYSIS][2] = 70
        ev.cc.status[C.STATE_SEAL][2] = 90


# ------------------
# ロンズブラウイベント
# ------------------
@func()
def check_lonsbrough_event_passive(ev):
    if ev.cc.using:
        if ev.foe.current_chara_card.charactor_id in CHARA_GROUP_MEMBERS_LONSBROUGH:
            ev.force_on_passive(C.PASSIVE_LONSBROUGH_EVENT)
        else:
            ev.force_off_passive(C.PASSIVE_LONSBROUGH_EVENT)


@func()
def use_lonsbrough_event_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_LONSBROUGH_EVENT):
        if ev.cc is not None and ev.cc.index == ev.owner.current_chara_card_no and not ev.owner.initiative:
            ev.duel.tmp_damage = math.ceil(ev.duel.tmp_damage * 1.5)


# ------------------
# 交錯する影
# ------------------
@func()
def check_projection_passive(ev):
    if ev.cc.using and ev.owner.hit_point() > 0 and ev.foe.hit_point() > 0 \
            and ev.foe.hit_point() > ev.owner.hit_point():
        ev.force_on_passive(C.PASSIVE_PROJECTION)
        ev.owner.healed_event(ev.foe.hit_point() - ev.owner.hit_point())


@func()
def finish_projection_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_PROJECTION):
        ev.force_off_passive(C.PASSIVE_PROJECTION)


@func()
def damage_multiplier(ev):
    return None


# ------------------
# ダメージ乗算
# ------------------
@func()
def check_damage_multiplier_passive(ev):
    if ev.cc.using and ev.gen_target_charactor_id(PassiveSkill.pow(ev.passives[C.PASSIVE_DAMAGE_MULTIPLIER])) \
            == ev.foe.current_chara_card.unlight_charactor_id:
        ev.check_and_on_passive(C.PASSIVE_DAMAGE_MULTIPLIER)


@func()
def use_damage_multiplier_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DAMAGE_MULTIPLIER) and ev.owner.initiative:
        pw = PassiveSkill.pow(ev.passives[C.PASSIVE_DAMAGE_MULTIPLIER])
        if ev.duel.tmp_damage > 0 and ev.gen_target_charactor_id(pw) == ev.foe.current_chara_card.unlight_charactor_id:
            ev.duel.tmp_damage = int(ev.duel.tmp_damage * ev.gen_multipler_num(pw))


@func()
def finish_damage_multiplier_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DAMAGE_MULTIPLIER):
        ev.off_passive_event(True, C.PASSIVE_DAMAGE_MULTIPLIER)
        ev.passives_enable[C.PASSIVE_DAMAGE_MULTIPLIER] = False


@func()
def gen_target_charactor_id(ev, pow_):
    return _rb_to_i(str(pow_)[:-1])


@func()
def gen_multipler_num(ev, pow_):
    s = str(pow_)
    n = _rb_to_i(s[len(s) - 1])
    return 1.5 if n == 1 else n


@func()
def maltipl_damage_q(ev, target):
    return ev.passives_enable.get(C.PASSIVE_DAMAGE_MULTIPLIER) and \
        ev.gen_target_charactor_id(PassiveSkill.pow(ev.passives[C.PASSIVE_DAMAGE_MULTIPLIER])) \
        == target.current_chara_card.unlight_charactor_id


# ------------------
# 2016,6イベント
# ------------------
@func()
def check_ev201606_passive(ev):
    if ev.cc.using and ev.foe.current_chara_card.unlight_charactor_id in EVENT_LEADERS201606:
        ev.force_on_passive(C.PASSIVE_EV201606)
    else:
        ev.force_off_passive(C.PASSIVE_EV201606)


@func()
def use_ev201606_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_EV201606) and not ev.owner.initiative and ev.foe.tmp_power > 0:
        ev.foe.tmp_power += PassiveSkill.pow(ev.passives[C.PASSIVE_EV201606])


@func()
def finish_ev201606_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_EV201606):
        ev.off_passive_event(True, C.PASSIVE_EV201606)
        ev.passives_enable[C.PASSIVE_EV201606] = False


# ------------------
# 状態抵抗 妖蛆
# ------------------
@func()
def check_status_resistance_aquamarine_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_STATE_RESISTANCE_AQUAMARINE)
        ev.cc.status[C.STATE_BIND][2] = 75
        ev.cc.status[C.STATE_PARALYSIS][2] = 80
        ev.cc.status[C.STATE_SEAL][2] = 90


# ------------------
# 爽涼符
# ------------------
@func()
def check_cooly_passive(ev):
    if ev.cc.using:
        if not ev.passives_enable.get(C.PASSIVE_COOLY):
            ev.init_cooly()
            ev.force_on_passive(C.PASSIVE_COOLY)


def _collect(ev, lst, t):
    for c in list(ev.owner.battle_table()):
        if (c.u_type == t or c.b_type == t) and 1 <= c.id <= 60:
            lst.append(c)


@func()
def use_cooly_passive_move(ev):
    if ev.passives_enable.get(C.PASSIVE_COOLY):
        _collect(ev, ev.passive_cooly_card_list, DEF)


@func()
def use_cooly_passive_attack(ev):
    if ev.passives_enable.get(C.PASSIVE_COOLY) and ev.owner.initiative:
        _collect(ev, ev.passive_cooly_card_list, DEF)


def _grave_pick(ev, lst):
    ev.owner.table = []  # owner.battle_table = []
    for c in ev.duel.rng.shuffle(lst):
        if not ev.duel.deck.exist_q(c) and not any(x is c for x in ev.foe.cards) \
                and not any(x is c for x in ev.owner.cards):
            ev.owner.grave_dealed_event([c])
            break


@func()
def use_cooly_passive_defense(ev):
    if ev.passives_enable.get(C.PASSIVE_COOLY) and not ev.owner.initiative:
        _grave_pick(ev, ev.passive_cooly_card_list)
        ev.force_off_passive(C.PASSIVE_COOLY)


@func()
def init_cooly(ev):
    ev.passive_cooly_card_list = []


# ------------------
# 余焔符
# ------------------
@func()
def check_burning_embers_passive(ev):
    if ev.cc.using:
        if not ev.passives_enable.get(C.PASSIVE_BURNING_EMBERS):
            ev.init_burning_embers()
            ev.force_on_passive(C.PASSIVE_BURNING_EMBERS)


@func()
def use_burning_embers_passive_move(ev):
    if ev.passives_enable.get(C.PASSIVE_BURNING_EMBERS):
        _collect(ev, ev.passive_burning_embers_card_list, SWD)


@func()
def use_burning_embers_passive_attack(ev):
    if ev.passives_enable.get(C.PASSIVE_BURNING_EMBERS) and not ev.owner.initiative:
        _collect(ev, ev.passive_burning_embers_card_list, SWD)


@func()
def use_burning_embers_passive_defense(ev):
    if ev.passives_enable.get(C.PASSIVE_BURNING_EMBERS) and ev.owner.initiative:
        _grave_pick(ev, ev.passive_burning_embers_card_list)
        ev.force_off_passive(C.PASSIVE_BURNING_EMBERS)


@func()
def init_burning_embers(ev):
    ev.passive_burning_embers_card_list = []


# ------------------
# 2016,9イベント(raid:Byakhee)
# ------------------
@func()
def check_ev201609_passive(ev):
    if ev.cc.using and ev.foe.current_chara_card.unlight_charactor_id in EVENT_LEADERS201609:
        ev.force_on_passive(C.PASSIVE_EV201609)
    else:
        ev.force_off_passive(C.PASSIVE_EV201609)


@func()
def use_ev201609_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_EV201609) and not ev.owner.initiative and ev.foe.tmp_power > 0:
        ev.foe.tmp_power += PassiveSkill.pow(ev.passives[C.PASSIVE_EV201609])


@func()
def finish_ev201609_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_EV201609):
        ev.off_passive_event(True, C.PASSIVE_EV201609)
        ev.passives_enable[C.PASSIVE_EV201609] = False


# ------------------
# 状態抵抗 Byakhee
# ------------------
@func()
def check_resist_byakhee_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_RESIST_BYAKHEE)
        ev.cc.status[C.STATE_POISON][2] = 100
        ev.cc.status[C.STATE_POISON2][2] = 100
        ev.cc.status[C.STATE_BIND][2] = 70
        ev.cc.status[C.STATE_SEAL][2] = 90


# ------------------
# 劫火(passive)
# ------------------
@func()
def check_disaster_flame_passive(ev):
    if ev.cc.using and ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_DISASTER_FLAME)


@func()
def finish_disaster_flame_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DISASTER_FLAME) and ev.owner.tmp_power > 0:
        aca = list(ev.duel.rng.shuffle(ev.foe.cards))
        for a in range(PassiveSkill.pow(ev.passives[C.PASSIVE_DISASTER_FLAME])):
            if a < len(aca) and aca[a] is not None:
                ev.discard(ev.foe, aca[a])
    ev.off_passive_event(True, C.PASSIVE_DISASTER_FLAME)
    ev.passives_enable[C.PASSIVE_DISASTER_FLAME] = False
