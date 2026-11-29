"""Batch 6: CharaCardEvent feats (chara_card.rb 6570-7626).

1つの心(54) / ２つの身体(55) / 9の魂(56) / 13の眼(57, EX 325) / ライフドレイン(58) /
ランダムカース(59) / 癒しの声(60) / ダブルアタック(61) / 全体攻撃(62) / ダメージ軽減(63) /
自壊攻撃(64) / 機知(65) / 茨の構え(66) / 解放剣(67) / 一閃(68) / 十閃(69) / 八閃(328) /
百閃(70) / 百閃R(329) / 修羅の構え(71).
"""
from __future__ import annotations

from ..card import MOVE, SPC, SWD
from .. import db as _db
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C


# ===========================================================================
# 1つの心 (FEAT_SINGLE_HEART 54)
# ===========================================================================
@func()
def check_single_heart_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SINGLE_HEART)
    ev.check_feat(C.FEAT_SINGLE_HEART)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_single_heart_feat(ev):
    if ev.feats_enable.get(C.FEAT_SINGLE_HEART):
        ev.use_feat_event(ev.feats[C.FEAT_SINGLE_HEART])
        for _ in range(Feat.pow(ev.feats[C.FEAT_SINGLE_HEART])):
            foe = ev.foe
            if len(foe.cards) > 0:
                idx = 0
                value_max = 0
                for i in range(len(foe.cards)):
                    if value_max < foe.cards[i].get_value_max():
                        value_max = foe.cards[i].get_value_max()
                        idx = i
                ev.steal_deal(foe.cards[idx])
        ev.feats_enable[C.FEAT_SINGLE_HEART] = False


# ===========================================================================
# ２つの身体 (FEAT_DOUBLE_BODY 55)
# ===========================================================================
@func()
def check_double_body_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DOUBLE_BODY)
    ev.check_feat(C.FEAT_DOUBLE_BODY)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_double_body_feat(ev):
    pass


@func()
def finish_double_body_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOUBLE_BODY):
        ev.use_feat_event(ev.feats[C.FEAT_DOUBLE_BODY])


@func()
def use_double_body_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DOUBLE_BODY):
        duel = ev.duel
        if duel.tmp_damage > 0:
            fe = duel.first_entrant()
            hps = [i for i in range(len(fe.hit_points)) if fe.hit_points[i] > 0]
            if Feat.pow(ev.feats[C.FEAT_DOUBLE_BODY]) > 0:
                ev.attribute_party_damage(ev.foe, hps, (duel.tmp_damage + 1) // 2,
                                          C.ATTRIBUTE_REFLECTION, C.TARGET_TYPE_RANDOM)
            else:
                ev.attribute_party_damage(ev.foe, hps, duel.tmp_damage // 2,
                                          C.ATTRIBUTE_REFLECTION, C.TARGET_TYPE_RANDOM)
        ev.feats_enable[C.FEAT_DOUBLE_BODY] = False


# ===========================================================================
# 9の魂 (FEAT_NINE_SOUL 56)
# ===========================================================================
@func()
def check_nine_soul_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_NINE_SOUL)
    ev.check_feat(C.FEAT_NINE_SOUL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_nine_soul_feat(ev):
    if ev.feats_enable.get(C.FEAT_NINE_SOUL):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_NINE_SOUL])


@func()
def finish_nine_soul_feat(ev):
    if ev.feats_enable.get(C.FEAT_NINE_SOUL):
        ev.feats_enable[C.FEAT_NINE_SOUL] = False
        ev.use_feat_event(ev.feats[C.FEAT_NINE_SOUL])
        add_num = 2 if Feat.pow(ev.feats[C.FEAT_NINE_SOUL]) > 10 else 1
        if _db.USE_REVIVE and add_num == 2:
            add_num = 3                         # Revive 版 Ex：HP+1+特殊÷2(尾數進位)
        ev.duel.second_entrant().healed_event((ev.cc.owner.get_battle_table_point(SPC) + add_num) // 2)


# ===========================================================================
# 13の眼 (FEAT_THIRTEEN_EYES 57 / FEAT_EX_THIRTEEN_EYES 325)
# ===========================================================================
def _thirteen_no(ev):
    return C.FEAT_THIRTEEN_EYES if ev.feats.get(C.FEAT_THIRTEEN_EYES) is not None else C.FEAT_EX_THIRTEEN_EYES


@func()
def check_thirteen_eyes_feat(ev):
    f_no = _thirteen_no(ev)
    ev.cc.owner.reset_feat_on_cards(f_no)
    ev.check_feat(f_no)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_thirteen_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES) or ev.feats_enable.get(C.FEAT_EX_THIRTEEN_EYES):
        ev.owner.tmp_power = 13
        ev.foe.tmp_power = 0


@func()
def finish_thirteen_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES) or ev.feats_enable.get(C.FEAT_EX_THIRTEEN_EYES):
        f_id = ev.feats[C.FEAT_THIRTEEN_EYES] if ev.feats.get(C.FEAT_THIRTEEN_EYES) is not None \
            else ev.feats.get(C.FEAT_EX_THIRTEEN_EYES)
        ev.use_feat_event(f_id)
        ev.owner.tmp_power = 13
        ev.foe.tmp_power = 0
        ev.owner.point_rewrite_event()
        ev.foe.point_rewrite_event()


@func()
def use_thirteen_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES) or ev.feats_enable.get(C.FEAT_EX_THIRTEEN_EYES):
        f_no = _thirteen_no(ev)
        ev.feats_enable[f_no] = False
        if Feat.pow(ev.feats[f_no]) > 13:
            duel = ev.duel
            if duel.tmp_damage < 4:
                rec_damage = duel.tmp_damage
                ev.cc.owner.dice_roll_event(duel.battle_result())
                ev.owner.special_message_event("EX_THIRTEEN_EYES", str(duel.tmp_damage))
                duel.tmp_damage += rec_damage


# ===========================================================================
# ライフドレイン (FEAT_LIFE_DRAIN 58)
# ===========================================================================
@func()
def check_life_drain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LIFE_DRAIN)
    ev.check_feat(C.FEAT_LIFE_DRAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_life_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIFE_DRAIN):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_LIFE_DRAIN])


@func()
def finish_life_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIFE_DRAIN):
        ev.use_feat_event(ev.feats[C.FEAT_LIFE_DRAIN])


@func()
def use_life_drain_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LIFE_DRAIN):
        if ev.duel.tmp_damage > 0:
            ev.cc.owner.healed_event(1)
        ev.feats_enable[C.FEAT_LIFE_DRAIN] = False


# ===========================================================================
# ランダムカース (FEAT_RANDOM_CURSE 59)
# ===========================================================================
@func()
def check_random_curse_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RANDOM_CURSE)
    ev.check_feat(C.FEAT_RANDOM_CURSE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_random_curse_feat(ev):
    # Revive 版：殘虐傾向 / Ex殘虐傾向 (252-254) 多了 ATK+2
    if _db.USE_REVIVE and ev.feats_enable.get(C.FEAT_RANDOM_CURSE) and \
            ev.feats[C.FEAT_RANDOM_CURSE] in (252, 253, 254):
        ev.cc.owner.tmp_power += 2


@func()
def finish_random_curse_feat(ev):
    if ev.feats_enable.get(C.FEAT_RANDOM_CURSE):
        ev.use_feat_event(ev.feats[C.FEAT_RANDOM_CURSE])


def _foe_buff(ev, state, power, turn):
    foe = ev.foe
    st = foe.current_chara_card.status
    buffed = ev.set_state(st[state], power, turn)
    if buffed:
        ev.on_buff_event(False, foe.current_chara_card_no, state, st[state][0], st[state][1])
    return buffed


@func()
def use_random_curse_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RANDOM_CURSE):
        if ev.duel.tmp_damage > 0:
            tmp = ev.rand(3)
            p = Feat.pow(ev.feats[C.FEAT_RANDOM_CURSE])
            if tmp == 0:
                _foe_buff(ev, C.STATE_PARALYSIS, 1, p)
            elif tmp == 1:
                _foe_buff(ev, C.STATE_POISON, 1, p)
            else:
                _foe_buff(ev, C.STATE_SEAL, 1, p)
        ev.feats_enable[C.FEAT_RANDOM_CURSE] = False


# ===========================================================================
# 癒しの声 (FEAT_HEAL_VOICE 60)
# ===========================================================================
@func()
def check_heal_voice_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HEAL_VOICE)
    ev.check_feat(C.FEAT_HEAL_VOICE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_heal_voice_feat(ev):
    pass


@func()
def finish_heal_voice_feat(ev):
    if ev.feats_enable.get(C.FEAT_HEAL_VOICE):
        ev.feats_enable[C.FEAT_HEAL_VOICE] = False
        ev.use_feat_event(ev.feats[C.FEAT_HEAL_VOICE])
        ev.duel.second_entrant().healed_event(Feat.pow(ev.feats[C.FEAT_HEAL_VOICE]))


# ===========================================================================
# ダブルアタック (FEAT_DOUBLE_ATTACK 61)
# ===========================================================================
@func()
def check_double_attack_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DOUBLE_ATTACK)
    ev.check_feat(C.FEAT_DOUBLE_ATTACK)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_double_attack_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOUBLE_ATTACK):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DOUBLE_ATTACK])


@func()
def finish_double_attack_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOUBLE_ATTACK):
        ev.feats_enable[C.FEAT_DOUBLE_ATTACK] = False
        ev.use_feat_event(ev.feats[C.FEAT_DOUBLE_ATTACK])
        duel = ev.duel
        rec_damage = duel.tmp_damage
        rec_dice_heads_atk = duel.tmp_dice_heads_atk
        rec_dice_heads_def = duel.tmp_dice_heads_def
        ev.cc.owner.dice_roll_event(duel.battle_result())
        duel.tmp_damage += rec_damage
        duel.tmp_dice_heads_atk += rec_dice_heads_atk
        duel.tmp_dice_heads_def += rec_dice_heads_def


# ===========================================================================
# 全体攻撃 (FEAT_PARTY_DAMAGE 62)
# ===========================================================================
@func()
def check_party_damage_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_PARTY_DAMAGE)
    ev.check_feat(C.FEAT_PARTY_DAMAGE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_party_damage_feat(ev):
    pass


@func()
def finish_party_damage_feat(ev):
    if ev.feats_enable.get(C.FEAT_PARTY_DAMAGE):
        ev.feats_enable[C.FEAT_PARTY_DAMAGE] = False
        ev.use_feat_event(ev.feats[C.FEAT_PARTY_DAMAGE])
        se = ev.duel.second_entrant()
        hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
        ev.attribute_party_damage(ev.foe, hps, Feat.pow(ev.feats[C.FEAT_PARTY_DAMAGE]),
                                  C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)


# ===========================================================================
# ダメージ軽減 (FEAT_GUARD 63)
# ===========================================================================
@func()
def check_guard_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_GUARD)
    ev.check_feat(C.FEAT_GUARD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_guard_feat(ev):
    pass


@func()
def use_guard_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GUARD):
        duel = ev.duel
        if _db.USE_REVIVE and ev.feats[C.FEAT_GUARD] == 111:
            duel.tmp_damage = 3                 # Revive 版 Ex傷隨光逝：將受到的傷害固定為3
        else:
            duel.tmp_damage -= Feat.pow(ev.feats[C.FEAT_GUARD])
            if duel.tmp_damage < 0:
                duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_GUARD] = False


@func()
def finish_guard_feat(ev):
    if ev.feats_enable.get(C.FEAT_GUARD):
        ev.use_feat_event(ev.feats[C.FEAT_GUARD])


# ===========================================================================
# 自壊攻撃 (FEAT_DEATH_CONTROL 64)
# ===========================================================================
@func()
def check_death_control_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DEATH_CONTROL)
    ev.check_feat(C.FEAT_DEATH_CONTROL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_death_control_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEATH_CONTROL):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DEATH_CONTROL])


@func()
def finish_death_control_feat(ev):
    pass


def _revive_death_control_damage(ev):
    """Revive 版：pow 被改掉（Ex律死擊 13、隼鷹標槍全等級 7），改用 feat id 分辨。

    263 Ex律死擊：自壞 4 回合；對手已自壞時吸收 1 回合（同原版 pow15 的流程）。
    1376 Ex隼鷹標槍：自壞 5 回合；攻擊失敗時對手的自壞縮短 2 回合。
    其餘：自壞 5 回合。
    """
    f_id = ev.feats[C.FEAT_DEATH_CONTROL]
    foe = ev.foe
    owner = ev.owner
    fst = foe.current_chara_card.status
    foe_dead_count_num = fst[C.STATE_DEAD_COUNT][1]
    if ev.duel.tmp_damage > 0:
        own_dead_count_num = owner.current_chara_card.status[C.STATE_DEAD_COUNT][1]
        if f_id != 263 or foe_dead_count_num == 0:
            _foe_buff(ev, C.STATE_DEAD_COUNT, 1, 4 if f_id == 263 else 5)
        else:
            if not ((not ev.cc.status_update) and foe_dead_count_num == 1):
                fst[C.STATE_DEAD_COUNT][1] -= 1
            ev.update_buff_event(False, C.STATE_DEAD_COUNT, fst[C.STATE_DEAD_COUNT][0])

            if 0 < own_dead_count_num < 9:
                ev.cc.status[C.STATE_DEAD_COUNT][1] += 1
                ev.update_buff_event(True, C.STATE_DEAD_COUNT, ev.cc.status[C.STATE_DEAD_COUNT][0],
                                     owner.current_chara_card_no, 1)

            if foe_dead_count_num == 1:
                if ev.cc.status_update:
                    ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                      ev.cc.status[C.STATE_DEAD_COUNT][0])
                    fst[C.STATE_DEAD_COUNT][1] = 0
                else:
                    ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                     fst[C.STATE_DEAD_COUNT][0], 0)
                foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
    elif f_id == 1376 and foe_dead_count_num > 0:
        # 攻擊失敗：自壞縮短 2 回合（歸零時的處理比照 b15 的 use_blutkontamina_feat_damage）
        st = fst[C.STATE_DEAD_COUNT]
        if st[1] <= 2:
            ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT, st[0])
            st[1] = 0
            foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
        else:
            st[1] -= 2
            ev.update_buff_event(False, C.STATE_DEAD_COUNT, st[0])


@func()
def use_death_control_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEATH_CONTROL):
        ev.use_feat_event(ev.feats[C.FEAT_DEATH_CONTROL])
        if _db.USE_REVIVE:
            _revive_death_control_damage(ev)
        elif ev.duel.tmp_damage > 0:
            foe = ev.foe
            owner = ev.owner
            fst = foe.current_chara_card.status
            foe_dead_count_num = fst[C.STATE_DEAD_COUNT][1]
            own_dead_count_num = owner.current_chara_card.status[C.STATE_DEAD_COUNT][1]
            p = Feat.pow(ev.feats[C.FEAT_DEATH_CONTROL])
            if p != 15 or foe_dead_count_num == 0:
                foe_dead_count_num = 4 if p >= 15 else 5
                _foe_buff(ev, C.STATE_DEAD_COUNT, 1, foe_dead_count_num)
            else:
                if not ((not ev.cc.status_update) and foe_dead_count_num == 1):
                    fst[C.STATE_DEAD_COUNT][1] -= 1
                ev.update_buff_event(False, C.STATE_DEAD_COUNT, fst[C.STATE_DEAD_COUNT][0])

                if 0 < own_dead_count_num < 9:
                    ev.cc.status[C.STATE_DEAD_COUNT][1] += 1
                    ev.update_buff_event(True, C.STATE_DEAD_COUNT, ev.cc.status[C.STATE_DEAD_COUNT][0],
                                         owner.current_chara_card_no, 1)

                if foe_dead_count_num == 1:
                    if ev.cc.status_update:
                        ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                          ev.cc.status[C.STATE_DEAD_COUNT][0])
                        fst[C.STATE_DEAD_COUNT][1] = 0
                    else:
                        ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                         fst[C.STATE_DEAD_COUNT][0], 0)
                    foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
        ev.feats_enable[C.FEAT_DEATH_CONTROL] = False


# ===========================================================================
# 機知 (FEAT_WIT 65)
# ===========================================================================
@func()
def check_wit_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_WIT)
    ev.check_feat(C.FEAT_WIT)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_wit_feat(ev):
    if ev.feats_enable.get(C.FEAT_WIT):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_WIT])


@func()
def finish_wit_feat(ev):
    if ev.feats_enable.get(C.FEAT_WIT):
        ev.use_feat_event(ev.feats[C.FEAT_WIT])
        ev.feats_enable[C.FEAT_WIT] = False


# ===========================================================================
# 茨の構え (FEAT_THORN_CARE 66)
# ===========================================================================
@func()
def check_thorn_care_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_THORN_CARE)
    ev.check_feat(C.FEAT_THORN_CARE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_thorn_care_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(MOVE) * Feat.pow(ev.feats[C.FEAT_THORN_CARE])


@func()
def finish_thorn_care_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE):
        ev.use_feat_event(ev.feats[C.FEAT_THORN_CARE])


def _self_buff(ev, state, power, turn):
    st = ev.cc.status
    ev.set_state(st[state], power, turn)
    ev.on_buff_event(True, ev.owner.current_chara_card_no, state, st[state][0], st[state][1])


@func()
def use_thorn_care_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE):
        if ev.duel.tmp_damage <= 0:
            buff_pow = 6 if Feat.pow(ev.feats[C.FEAT_THORN_CARE]) > 3 else 3
            _self_buff(ev, C.STATE_ATK_UP, buff_pow, 3)
            _self_buff(ev, C.STATE_DEF_UP, buff_pow, 3)
        ev.feats_enable[C.FEAT_THORN_CARE] = False


# ===========================================================================
# 解放剣 (FEAT_LIBERATING_SWORD 67)
# ===========================================================================
@func()
def check_liberating_sword_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LIBERATING_SWORD)
    ev.check_feat(C.FEAT_LIBERATING_SWORD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_liberating_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_LIBERATING_SWORD])


@func()
def finish_liberating_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD):
        ev.use_feat_event(ev.feats[C.FEAT_LIBERATING_SWORD])


@func()
def use_liberating_sword_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD):
        dmg = 0
        for i in ev.foe.current_chara_card.status:
            if i[1] > 0:
                dmg += 1
        for i in ev.cc.status:
            if i[1] > 0:
                dmg += 1
        if _db.USE_REVIVE:
            is_ex = ev.feats[C.FEAT_LIBERATING_SWORD] == 224    # Revive 版惡魔之尾(607) 的 pow 也是 7
        else:
            is_ex = Feat.pow(ev.feats[C.FEAT_LIBERATING_SWORD]) == 7
        if is_ex:
            dmg = int(dmg * 1.5)
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
        ev.feats_enable[C.FEAT_LIBERATING_SWORD] = False


# ===========================================================================
# 一閃 (FEAT_ONE_SLASH 68)
# ===========================================================================
@func()
def check_one_slash_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ONE_SLASH)
    ev.check_feat(C.FEAT_ONE_SLASH)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_one_slash_feat(ev):
    pass


@func()
def finish_one_slash_feat(ev):
    if ev.feats_enable.get(C.FEAT_ONE_SLASH):
        ev.use_feat_event(ev.feats[C.FEAT_ONE_SLASH])


@func()
def use_one_slash_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ONE_SLASH):
        _self_buff(ev, C.STATE_ATK_UP, Feat.pow(ev.feats[C.FEAT_ONE_SLASH]), 3)
        ev.feats_enable[C.FEAT_ONE_SLASH] = False


# ===========================================================================
# 十閃 (FEAT_TEN_SLASH 69)
# ===========================================================================
@func()
def check_ten_slash_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_TEN_SLASH)
    ev.check_feat(C.FEAT_TEN_SLASH)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_ten_slash_feat(ev):
    pass


@func()
def finish_ten_slash_feat(ev):
    if ev.feats_enable.get(C.FEAT_TEN_SLASH):
        ev.use_feat_event(ev.feats[C.FEAT_TEN_SLASH])
        ev.feats_enable[C.FEAT_TEN_SLASH] = False
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 1))
        _self_buff(ev, C.STATE_DEF_UP, Feat.pow(ev.feats[C.FEAT_TEN_SLASH]), 3)


# ===========================================================================
# 八閃 (FEAT_HASSEN 328)
# ===========================================================================
@func()
def check_hassen_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HASSEN)
    ev.check_feat(C.FEAT_HASSEN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hassen_feat(ev):
    pass


@func()
def finish_hassen_feat(ev):
    if ev.feats_enable.get(C.FEAT_HASSEN):
        ev.use_feat_event(ev.feats[C.FEAT_HASSEN])
        buff_list = [C.STATE_ATK_UP, C.STATE_DEF_UP]
        st = ev.cc.status
        if st[C.STATE_ATK_UP][1] == st[C.STATE_DEF_UP][1]:
            buff_list[:] = ev.duel.rng.shuffle(buff_list)
        elif st[C.STATE_ATK_UP][1] > st[C.STATE_DEF_UP][1]:
            buff_list.reverse()
        buff = buff_list[0]
        _self_buff(ev, buff, Feat.pow(ev.feats[C.FEAT_HASSEN]), 3)
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 1))
        ev.feats_enable[C.FEAT_HASSEN] = False


# ===========================================================================
# 百閃 (FEAT_HANDLED_SLASH 70)
# ===========================================================================
@func()
def check_handled_slash_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HANDLED_SLASH)
    ev.check_feat(C.FEAT_HANDLED_SLASH)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_handled_slash_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH):
        ev.cc.owner.tmp_power += 6
        if _db.USE_REVIVE and ev.feats[C.FEAT_HANDLED_SLASH] == 236:
            # Revive 版 Ex百閃：ATK/DEF 都有增加時 ATK 再 +10，只骰 2 次（pow 覆寫為 2）
            st = ev.cc.status
            if st[C.STATE_ATK_UP][1] > 0 and st[C.STATE_DEF_UP][1] > 0:
                ev.cc.owner.tmp_power += 10


@func()
def finish_handled_slash_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH):
        ev.use_feat_event(ev.feats[C.FEAT_HANDLED_SLASH])


def _extra_rolls(ev, n):
    duel = ev.duel
    tmp_dice_atk = duel.tmp_dice_heads_atk
    tmp_dice_def = duel.tmp_dice_heads_def
    for _ in range(n):
        rec_damage = duel.tmp_damage
        ev.cc.owner.dice_roll_event(duel.battle_result())
        duel.tmp_damage += rec_damage
        tmp_dice_atk += duel.tmp_dice_heads_atk
        tmp_dice_def += duel.tmp_dice_heads_def
    duel.tmp_dice_heads_atk = tmp_dice_atk
    duel.tmp_dice_heads_def = tmp_dice_def


@func()
def use_handled_slash_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH):
        st = ev.cc.status
        if st[C.STATE_ATK_UP][1] > 0 and st[C.STATE_DEF_UP][1] > 0:
            _extra_rolls(ev, Feat.pow(ev.feats[C.FEAT_HANDLED_SLASH]) - 1)
        ev.feats_enable[C.FEAT_HANDLED_SLASH] = False


# ===========================================================================
# 百閃R (FEAT_HANDLED_SLASH_R 329)
# ===========================================================================
@func()
def check_handled_slash_r_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HANDLED_SLASH_R)
    ev.check_feat(C.FEAT_HANDLED_SLASH_R)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_handled_slash_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH_R):
        ev.cc.owner.tmp_power += 5


@func()
def finish_handled_slash_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH_R):
        ev.use_feat_event(ev.feats[C.FEAT_HANDLED_SLASH_R])


@func()
def use_handled_slash_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HANDLED_SLASH_R):
        add_roll = 0
        st = ev.cc.status
        if st[C.STATE_ATK_UP][1] > 0 and st[C.STATE_DEF_UP][1] > 0:
            add_roll = Feat.pow(ev.feats[C.FEAT_HANDLED_SLASH_R]) - 1
        elif st[C.STATE_ATK_UP][1] > 0 or st[C.STATE_DEF_UP][1] > 0:
            add_roll = 1 + ev.rand(2)
        _extra_rolls(ev, add_roll)
        ev.feats_enable[C.FEAT_HANDLED_SLASH_R] = False


@func()
def check_feat_handled_slash_rakushasa_edition(ev):
    # Not referenced anywhere in the original server (dead code); translated for completeness.
    feat_no = C.FEAT_HANDLED_SLASH_R
    cc = ev.cc
    if cc.using:
        if (ev.check_feat_range_free or ev.owner.distance == 1) and \
                cc.status[C.STATE_SEAL][1] <= 0 and \
                cc.special_status[C.SPECIAL_STATE_CAT][1] <= 0 and \
                ev.owner.greater_check(feat_no, SWD, 6):
            if not ev.feats_enable.get(feat_no):
                ev.feats_enable[feat_no] = True
                ev.on_feat_event(feat_no)
        else:
            cc.owner.reset_feat_on_cards(feat_no)
            if ev.feats_enable.get(feat_no):
                ev.feats_enable[feat_no] = False
                ev.off_feat_event(feat_no)
    else:
        cc.owner.reset_feat_on_cards(feat_no)


# ===========================================================================
# 修羅の構え (FEAT_CURSE_CARE 71)
# ===========================================================================
@func()
def check_curse_care_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CURSE_CARE)
    ev.check_feat(C.FEAT_CURSE_CARE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_curse_care_feat(ev):
    pass


@func()
def use_curse_care_feat_heal1(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_CARE):
        ev.reset_flags()
        if ev.curse_care_hp_check():
            ev.curse_care_healing()
            ev.curse_care_play_cutin()


@func()
def use_curse_care_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_CARE):
        ev.curse_care_play_cutin()
        damage = 0 if ev.duel.tmp_damage < 0 else ev.duel.tmp_damage
        if ev.curse_care_hp_check(damage):
            if ev.curse_care_is_ex:
                ev.curse_care_healing()


@func()
def use_curse_care_feat_heal2(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_CARE):
        if ev.curse_care_hp_check():
            if ev.curse_care_is_ex:
                ev.curse_care_healing()


@func()
def use_curse_care_feat_heal3(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_CARE):
        if ev.curse_care_actuate_ex or ev.curse_care_hp_check():
            ev.curse_care_debuffaring()
            if ev.curse_care_is_ex:
                ev.curse_care_healing()
        ev.feats_enable[C.FEAT_CURSE_CARE] = False


@func()
def reset_flags(ev):
    ev.curse_care_healed = False
    ev.curse_care_cutin_played = False
    ev.curse_care_actuate_ex = False
    ev.curse_care_actuate_normal = False
    ev.curse_care_dead_line = 4 if Feat.pow(ev.feats[C.FEAT_CURSE_CARE]) == 7 else 0
    ev.curse_care_is_ex = Feat.pow(ev.feats[C.FEAT_CURSE_CARE]) == 7
    if _db.USE_REVIVE and not ev.curse_care_is_ex:
        ev.curse_care_dead_line = 3             # Revive 版修羅架勢：HP 3 以下時發動


@func()
def curse_care_play_cutin(ev):
    if not ev.curse_care_cutin_played:
        ev.use_feat_event(ev.feats[C.FEAT_CURSE_CARE])
        ev.curse_care_cutin_played = True


@func()
def curse_care_hp_check(ev, dmg=0):
    # NOTE: Ruby `nil + dmg` would raise if reset_flags never ran; heal1 always runs first.
    if ev.cc.owner.hit_point() <= (ev.curse_care_dead_line or 0) + dmg:
        ev.curse_care_actuate_ex = True
        if dmg > 0:
            ev.curse_care_actuate_normal = True
        return True
    return False


@func()
def curse_care_healing(ev):
    if _db.USE_REVIVE and not ev.curse_care_is_ex:
        return                                  # Revive 版普通修羅架勢的門檻是 HP3，但不回復
    if ev.curse_care_actuate_ex and not ev.curse_care_healed and ev.cc.owner.hit_point() > 0:
        ev.owner.healed_event(3)
        ev.curse_care_healed = True


@func()
def curse_care_debuffaring(ev):
    if (ev.curse_care_actuate_normal and not ev.curse_care_is_ex) or \
            (ev.curse_care_actuate_ex and (ev.curse_care_is_ex or _db.USE_REVIVE)):
        p = Feat.pow(ev.feats[C.FEAT_CURSE_CARE])
        _foe_buff(ev, C.STATE_ATK_DOWN, p, 3)
        _foe_buff(ev, C.STATE_DEF_DOWN, p, 3)
        if ev.curse_care_is_ex:
            _foe_buff(ev, C.STATE_MOVE_DOWN, 1, 3)
