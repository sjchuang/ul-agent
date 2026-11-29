"""批次 0：chara_card.rb 421-1742（屬性傷害、隊伍傷害、被動 1-25）。"""
from __future__ import annotations

import copy
import time

from ..card import ARW, DEF, SPC
from ..db import Feat, PassiveSkill
from ..events import func
from ..generated import consts as C


def _truthy(v):
    """Ruby 真假值：只有 nil / false 為假。"""
    return v is not None and v is not False


# ---------------------------------------------------------------------------
# 屬性傷害
# ---------------------------------------------------------------------------
@func()
def attribute_damage(ev, attribute, target, d=0):
    ret = 0

    # 完全無效化の類
    tcc = target.current_chara_card
    if tcc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] > 0 and d > 0:
        if attribute in (C.ATTRIBUTE_DEATH, C.ATTRIBUTE_DIFF):
            pass
        else:
            ev.set_state(tcc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE], 1,
                         tcc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] - 1)
            # 原版此處判斷的是 @cc（自己）而非 target，照抄
            if ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] == 0:
                target.current_chara_card.finish_sharpen_edge_feat()
            target.duel_message_event(C.DUEL_MSGDLG_AVOID_DAMAGE, d)
            return ret

    if attribute == C.ATTRIBUTE_DEATH:
        if ev.instant_kill_guard_q(target):
            ev.owner.attribute_regist_message_event("ATTRIBUTE_REGIST_MESSAGE_DEATH")
            ret = target.instant_kill_damage
        else:
            ret = 99

    elif attribute == C.ATTRIBUTE_HALF:
        if ev.instant_kill_guard_q(target):
            ev.owner.attribute_regist_message_event("ATTRIBUTE_REGIST_MESSAGE_HALF")
            ret = int(target.instant_kill_damage * 0.5)
        else:
            ret = target.hit_point() // 2

    elif attribute == C.ATTRIBUTE_CONSTANT:
        if target.invincible:
            ret = 0
        elif target.is_indomitable:
            dmg = target.hit_point() - 1 if target.hit_point() - d < 1 else d
            ret = 0 if dmg < 0 else dmg
        elif target.const_damage_guard:
            ev.use_volition_deflect_feat_damage(d)
            ret = 0
        elif (target.current_chara_card.special_status[C.SPECIAL_STATE_CONST_COUNTER][1] > 0
              and target.current_chara_card.special_status[C.SPECIAL_STATE_CONST_COUNTER][0] >= d):
            ev.owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.owner, d))
            ret = 0
        elif target.current_chara_card.status[C.STATE_UNDEAD2][1] > 0:
            ret = 0
        else:
            ret = d

    elif attribute == C.ATTRIBUTE_DYING:
        if ev.instant_kill_guard_q(target):
            ev.owner.attribute_regist_message_event("ATTRIBUTE_REGIST_MESSAGE_DYING")
            ret = target.instant_kill_damage - d
        else:
            ret = target.hit_point() - d
        if ret < 0:
            ret = 0

    elif attribute == C.ATTRIBUTE_ZAKURO:
        if d == 99:
            ret = d if ev.instant_kill_guard_q(target) else d - target.hit_point()
        else:
            ret = target.instant_kill_damage * (8 - d) if ev.instant_kill_guard_q(target) \
                else target.hit_point() - d

    elif attribute == C.ATTRIBUTE_HP_EXCHANGE:
        if ev.instant_kill_guard_q(target):
            ev.owner.attribute_regist_message_event("ATTRIBUTE_REGIST_MESSAGE_EXCHANGE")
            ret = ev.owner.current_hit_point_max() - ev.owner.hit_point()
        else:
            ret = d

    elif attribute == C.ATTRIBUTE_DIFF:
        dmg = target.current_hit_point_max() - d
        if ev.instant_kill_guard_q(target):
            ev.owner.attribute_regist_message_event("ATTRIBUTE_REGIST_MESSAGE_DIFF")
            ret = target.instant_kill_damage - d
        elif target.is_indomitable:
            dmg = target.hit_point() - 1 if target.hit_point() - dmg < 1 else dmg
            ret = 0 if dmg < 0 else dmg
        else:
            ret = target.current_hit_point_max() - d

    elif attribute == C.ATTRIBUTE_SELF_INJURY:
        dmg = 0 if target.current_chara_card.status[C.STATE_UNDEAD2][1] > 0 else d
        ret = dmg

    elif attribute in (C.ATTRIBUTE_REFLECTION, C.ATTRIBUTE_COUNTER):
        dmg = 0 if target.current_chara_card.status[C.STATE_UNDEAD2][1] > 0 else d
        dmg = dmg * 7 if _truthy(target.current_chara_card.is_senkou_q()) else dmg
        dmg = dmg * 5 if _truthy(target.current_chara_card.in_carapace_q()) else dmg
        ret = dmg

    elif attribute == C.ATTRIBUTE_SPECIAL_COUNTER:
        dmg = d * 7 if _truthy(target.current_chara_card.is_senkou_q()) else d
        dmg = dmg * 5 if _truthy(target.current_chara_card.in_carapace_q()) else dmg
        ret = dmg

    ret += ev.owner.tmp_focus
    ret *= target.magnification_hurt_const_damage
    if target is ev.foe:
        ret *= ev.owner.magnification_cause_const_damage
        if _truthy(ev.maltipl_damage_q(target)):
            ret *= ev.gen_multipler_num(PassiveSkill.pow(ev.passives.get(C.PASSIVE_DAMAGE_MULTIPLIER)))
        if _truthy(ev.carapace_break_q(ev.foe)):
            ret *= ev.get_carapace_multi_num()
        if _truthy(ev.rock_crusher_q(ev.foe)):
            ret *= ev.get_rock_crusher_multi_num()

    return ret


@func()
def attribute_party_damage(ev, target, indexies, damage, attribute=C.ATTRIBUTE_CONSTANT,
                           type=C.TARGET_TYPE_SINGLE, attack_times=1, is_not_hostile=False):
    idxs = indexies if isinstance(indexies, list) else [indexies]

    if len(idxs) == 0:
        return None

    if type == C.TARGET_TYPE_SINGLE:
        for _ in range(attack_times):
            ev.damage_to_index(target, idxs[0], damage, attribute, type, is_not_hostile)

    elif type == C.TARGET_TYPE_RANDOM:
        for _ in range(attack_times):
            target_index = idxs[ev.rand(len(idxs))]
            ev.damage_to_index(target, target_index, damage, attribute, type, is_not_hostile)
            if target.hit_points[target_index] < 1:
                idxs[:] = [x for x in idxs if x != target_index]
            if len(idxs) == 0:
                break

    elif type == C.TARGET_TYPE_ALL:
        for _ in range(attack_times):
            for i in idxs:
                ev.damage_to_index(target, i, damage, attribute, type, is_not_hostile)

    elif type == C.TARGET_TYPE_HP_MIN:
        hps = []
        for i in idxs:
            hps.append([i, target.hit_points[i]])
        for _ in range(attack_times):
            ev.damage_to_index(target, sorted(hps, key=lambda a: a[1])[0][0], damage, attribute, type,
                               is_not_hostile)
    return None


@func()
def damage_to_index(ev, target, index, damage, attribute, type, is_not_hostile):
    if type == C.TARGET_TYPE_ALL:
        pass
    else:
        if (target.hit_point() > 0
                and _truthy(target.current_chara_card.event.passives_enable.get(C.PASSIVE_LOYALTY))
                and index == ev.get_last_index(target)
                and not _truthy(is_not_hostile)):
            index = target.current_chara_card_no

    if index == target.current_chara_card_no:
        return target.damaged_event(ev.attribute_damage(attribute, ev.foe, damage), is_not_hostile)
    else:
        if not (target.chara_cards[index].status[C.STATE_UNDEAD2][1] > 0):
            return target.party_damaged_event(index, damage, is_not_hostile)
    return None


@func()
def get_last_index(ev, target):
    return len(target.hit_points) - 1


def _draw_and_deal(ev, entrant, n):
    """owner.special_dealed_event(duel.deck.draw_cards_event(n).each{ |c| owner.dealed_event(c)})"""
    cards = ev.duel.deck.draw_cards_event(n)
    for c in cards:
        entrant.dealed_event(c)
    return entrant.special_dealed_event(cards)


# ---------------------------------------------------------------------------
# 追加ドロー
# ---------------------------------------------------------------------------
@func()
def check_additional_draw_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_ADDITIONAL_DRAW)


@func()
def finish_additional_draw_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_ADDITIONAL_DRAW):
        _draw_and_deal(ev, ev.owner, PassiveSkill.pow(ev.passives.get(C.PASSIVE_ADDITIONAL_DRAW)))
        ev.off_passive_event(True, C.PASSIVE_ADDITIONAL_DRAW)
    ev.passives_enable[C.PASSIVE_ADDITIONAL_DRAW] = False


# ---------------------------------------------------------------------------
# 不屈
# ---------------------------------------------------------------------------
@func()
def check_indomitable_mind_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.owner.distance != 2 \
            and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_INDOMITABLE_MIND)


@func()
def use_indomitable_mind_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_INDOMITABLE_MIND):
        pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_INDOMITABLE_MIND))
        if ev.cc.owner.hit_point() - ev.duel.tmp_damage < pw:
            ev.duel.tmp_damage = ev.cc.owner.hit_point() - pw
            if ev.duel.tmp_damage < 0:
                ev.duel.tmp_damage = 0


@func()
def finish_indomitable_mind_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_INDOMITABLE_MIND):
        ev.off_passive_event(True, C.PASSIVE_INDOMITABLE_MIND)
        ev.passives_enable[C.PASSIVE_INDOMITABLE_MIND] = False


# ---------------------------------------------------------------------------
# 精神の器
# ---------------------------------------------------------------------------
@func()
def check_drain_soul_passive(ev):
    if ev.cc.using:
        ev.check_and_on_passive(C.PASSIVE_DRAIN_SOUL)


@func()
def finish_drain_soul_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_DRAIN_SOUL):
        foe, owner = ev.foe, ev.owner
        if foe.current_chara_card.kind in (C.CC_KIND_MONSTAR, C.CC_KIND_BOSS_MONSTAR, C.CC_KIND_PROFOUND_BOSS):
            drain_cond = True
            pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_DRAIN_SOUL)) + 2
        else:
            drain_cond = owner.get_type_cards_count_both_faces(SPC) <= foe.get_type_cards_count_both_faces(SPC)
            pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_DRAIN_SOUL))

        if len(foe.cards) > 0 and drain_cond:
            # foe.cards.dup.sort_by{rand}：依序每張牌取一次 rand，再依值排序
            src = list(foe.cards)
            keys = [ev.rand() for _ in src]
            tmp_cards = [c for _, c in sorted(zip(keys, range(len(src))), key=lambda kv: kv[0])]
            tmp_cards = [src[i] for i in tmp_cards]
            tmp_count = 0
            for c in tmp_cards:
                if c.u_type == SPC or c.b_type == SPC:
                    ev.steal_deal(c)
                    tmp_count += 1
                if tmp_count >= pw:
                    break
        ev.off_passive_event(True, C.PASSIVE_DRAIN_SOUL)
    ev.passives_enable[C.PASSIVE_DRAIN_SOUL] = False


# ---------------------------------------------------------------------------
# 封印攻撃
# ---------------------------------------------------------------------------
@func()
def check_sealing_attack_passive(ev):
    if ev.cc.using and ev.owner.initiative and ev.cc.owner.distance == 1 and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_SEALING_ATTACK)


@func()
def finish_sealing_attack_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_SEALING_ATTACK):
        if ev.foe.is_transforming:
            ev.off_transform_sequence(False)
        ev.foe.current_chara_card.reset_override_feats()
        ev.foe.current_chara_card.reset_special_status()
        ev.foe.current_chara_card.remove_singlton_method_rakshasa_stance_feat()
        ev.foe.sealed_event()
        ev.off_passive_event(True, C.PASSIVE_SEALING_ATTACK)
    ev.passives_enable[C.PASSIVE_SEALING_ATTACK] = False


# ---------------------------------------------------------------------------
# 千古不朽
# ---------------------------------------------------------------------------
@func()
def check_instant_kill_guard_passive(ev):
    if ev.cc.using:
        ev.cc.owner.instant_kill_damage = PassiveSkill.pow(ev.passives.get(C.PASSIVE_INSTANT_KILL_GUARD))
        ev.force_on_passive(C.PASSIVE_INSTANT_KILL_GUARD)


@func()
def instant_kill_guard_q(ev, target):
    ret = False
    tcc = target.current_chara_card
    for pid in tcc.passive_ids:
        pno = PassiveSkill.passive_skill_no(pid)
        if pno in (C.PASSIVE_INSTANT_KILL_GUARD, C.PASSIVE_LINKAGE, C.PASSIVE_CREATOR):
            tcc.set_instant_kill_base_damage(target, pno)
            return True
    return ret


@func()
def set_instant_kill_base_damage(ev, target, passive_skill_no):
    target.instant_kill_damage = PassiveSkill.pow(ev.passives.get(passive_skill_no))


# ---------------------------------------------------------------------------
# レイジ
# ---------------------------------------------------------------------------
@func()
def check_rage_against_passive(ev):
    profound_id = getattr(ev.duel, "profound_id", None)
    if ev.cc.using and _truthy(profound_id):
        from .. import db
        chara_set = db.ProfoundLog.get_chara_ranking_no_set(
            profound_id, PassiveSkill.pow(ev.passives.get(C.PASSIVE_RAGE_AGAINST)))
        if ev.foe.current_chara_card.charactor_id in chara_set:
            if not ev.passives_enable.get(C.PASSIVE_RAGE_AGAINST):
                ev.on_passive_event(True, C.PASSIVE_RAGE_AGAINST)
            ev.passives_enable[C.PASSIVE_RAGE_AGAINST] = True
            ev.on_rage_against_event(chara_set)
        else:
            if ev.passives_enable.get(C.PASSIVE_RAGE_AGAINST):
                ev.off_passive_event(True, C.PASSIVE_RAGE_AGAINST)
            ev.passives_enable[C.PASSIVE_RAGE_AGAINST] = False
    else:
        if ev.passives_enable.get(C.PASSIVE_RAGE_AGAINST):
            ev.passives_enable[C.PASSIVE_RAGE_AGAINST] = False
        ev.off_passive_event(True, C.PASSIVE_RAGE_AGAINST)


@func()
def check_rage_against_only_first_turn_passive(ev):
    if ev.duel.turn == 0:
        ev.check_rage_against_passive()


@func()
def finish_rage_against_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_RAGE_AGAINST):
        if ev.owner.tmp_power > 0:
            ev.owner.tmp_power += ev.cc.ap


# ---------------------------------------------------------------------------
# 創造主
# ---------------------------------------------------------------------------
@func()
def check_creator_passive(ev):
    if ev.cc.using:
        ev.cc.owner.transformable = True
        ev.cc.owner.instant_kill_damage = PassiveSkill.pow(ev.passives.get(C.PASSIVE_CREATOR))
        if not ev.passives_enable.get(C.PASSIVE_CREATOR):
            ev.on_passive_event(True, C.PASSIVE_CREATOR)
        ev.passives_enable[C.PASSIVE_CREATOR] = True
        if ev.duel.turn == 18 and ev.owner.chara_cards[ev.owner.current_chara_card_no].id != 20011:
            ev.transform_of_fire()


@func()
def finish_creator_passive(ev):
    if not ev.cc.using:
        ev.cc.owner.transformable = False
        ev.cc.owner.instant_kill_damage = 0
        if ev.passives_enable.get(C.PASSIVE_CREATOR):
            ev.off_passive_event(True, C.PASSIVE_CREATOR)
        ev.passives_enable[C.PASSIVE_CREATOR] = False


@func()
def use_creator_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CREATOR):
        if ev.cc.owner.hit_point() <= 0 and ev.owner.chara_cards[ev.owner.current_chara_card_no].id != 20011:
            ev.transform_of_fire()


# ---------------------------------------------------------------------------
# バウンスバック
# ---------------------------------------------------------------------------
@func()
def check_bounce_back_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_BOUNCE_BACK)


@func()
def use_bounce_back_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_BOUNCE_BACK):
        if ev.duel.tmp_damage > 0:
            _draw_and_deal(ev, ev.cc.owner,
                           ev.duel.tmp_damage + PassiveSkill.pow(ev.passives.get(C.PASSIVE_BOUNCE_BACK)))


@func()
def finish_bounce_back_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_BOUNCE_BACK):
        ev.off_passive_event(True, C.PASSIVE_BOUNCE_BACK)
        ev.passives_enable[C.PASSIVE_BOUNCE_BACK] = False


# ---------------------------------------------------------------------------
# リンケージ
# ---------------------------------------------------------------------------
@func()
def check_linkage_passive(ev):
    if ev.cc.using:
        ev.cc.owner.instant_kill_damage = PassiveSkill.pow(ev.passives.get(C.PASSIVE_LINKAGE))
        if not ev.passives_enable.get(C.PASSIVE_LINKAGE):
            ev.on_passive_event(True, C.PASSIVE_LINKAGE)
        ev.passives_enable[C.PASSIVE_LINKAGE] = True


# ---------------------------------------------------------------------------
# リベレーション
# ---------------------------------------------------------------------------
@func()
def use_liberation_passive(ev):
    if ev.cc.using:
        if ev.rand(99) < 5:
            ev.force_on_passive(C.PASSIVE_LIBERATION)
            if ev.cc.status[C.STATE_SEAL][1] > 0:
                ev.cc.status[C.STATE_SEAL][1] = 0
                ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_SEAL, ev.cc.status[C.STATE_SEAL][0])


@func()
def finish_liberation_passive(ev):
    if ev.cc.using and ev.passives_enable.get(C.PASSIVE_LIBERATION):
        ev.off_passive_event(True, C.PASSIVE_LIBERATION)
        ev.passives_enable[C.PASSIVE_LIBERATION] = False


# ---------------------------------------------------------------------------
# ハーデン（原版依實際時間的分鐘數判定）
# ---------------------------------------------------------------------------
def _now_min():
    return time.localtime().tm_min


@func()
def check_harden_passive(ev):
    if ev.cc.using:
        m = _now_min()
        if 10 <= m <= 19 or 40 <= m <= 49:
            ev.force_on_passive(C.PASSIVE_HARDEN)


@func()
def use_harden_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_HARDEN) and not ev.owner.initiative:
        ats = ev.duel.dice_attributes
        if "special" in ats and "physical" not in ats:
            ev.duel.tmp_damage *= 2
        elif "special" not in ats:
            ev.duel.tmp_damage = ev.duel.tmp_damage // 4


@func()
def finish_harden_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HARDEN):
        ev.off_passive_event(True, C.PASSIVE_HARDEN)
        ev.passives_enable[C.PASSIVE_HARDEN] = False


# ---------------------------------------------------------------------------
# アブソープ
# ---------------------------------------------------------------------------
@func()
def check_absorp_passive(ev):
    if ev.cc.using:
        m = _now_min()
        if 20 <= m <= 29 or 50 <= m <= 59:
            if not ev.passives_enable.get(C.PASSIVE_HARDEN):
                ev.force_on_passive(C.PASSIVE_ABSORP)


@func()
def use_absorp_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_ABSORP) and not ev.owner.initiative:
        ats = ev.duel.dice_attributes
        heal_pt = 5 if ev.duel.tmp_damage > 5 else ev.duel.tmp_damage
        if "special" in ats and "physical" not in ats:
            ev.owner.healed_event(heal_pt)
            ev.duel.tmp_damage = 0
        elif "special" in ats and "physical" in ats:
            ev.owner.healed_event(heal_pt)
        else:
            ev.duel.tmp_damage *= 2


@func()
def finish_absorp_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_ABSORP):
        ev.off_passive_event(True, C.PASSIVE_ABSORP)
        ev.passives_enable[C.PASSIVE_ABSORP] = False


# ---------------------------------------------------------------------------
# 幻月
# ---------------------------------------------------------------------------
@func()
def check_moondog_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_MOONDOG)


@func()
def use_moondog_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_MOONDOG):
        ev.owner.tmp_power += PassiveSkill.pow(ev.passives.get(C.PASSIVE_MOONDOG)) * ev.owner.distance \
            * ev.owner.get_type_table_count(DEF)


@func()
def finish_moondog_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_MOONDOG):
        ev.off_passive_event(True, C.PASSIVE_MOONDOG)
        ev.passives_enable[C.PASSIVE_MOONDOG] = False


# ---------------------------------------------------------------------------
# 跳躍
# ---------------------------------------------------------------------------
@func()
def check_jump_passive(ev):
    if not _truthy(ev.jump_passive_reduce):
        ev.jump_passive_reduce = 0
    owner = ev.owner
    spc_num = owner.get_type_table_count_both_faces(SPC) + owner.get_type_cards_count_both_faces(SPC)
    r = ev.rand(100)
    jump_r = (spc_num * 15) + 5 - ev.jump_passive_reduce
    r_cap = 100 - ev.jump_passive_reduce * 2
    if jump_r > r_cap:
        jump_r = r_cap
    if ev.cc.using and not owner.initiative and r < jump_r and ev.check_passive(C.PASSIVE_JUMP):
        ev.passives_enable[C.PASSIVE_JUMP] = True
        ev.jump_passive_pre_hp = owner.hit_point()
        ev.jump_passive_pre_status = copy.deepcopy(owner.current_chara_card.status)
        ev.jump_passive_pre_cards_max = owner.cards_max


@func()
def use_jump_passive(ev):
    owner = ev.owner
    if ev.passives_enable.get(C.PASSIVE_JUMP) and owner.hit_point() < 1:
        ev.on_passive_event(True, C.PASSIVE_JUMP)
        ev.off_transform_sequence(True)
        ev.jump_passive_restore()
        owner.change_need_ = False          # owner.change_need=(false)
        owner.change_done_ = True           # owner.change_done=(true)
        if owner.cards_max != ev.jump_passive_pre_cards_max:
            owner.cards_max = ev.jump_passive_pre_cards_max   # owner.cards_max= 會觸發 cards_max_update_event
            owner.cards_max_update_event()
        ev.jump_passive_reduce += 15
        ev.jump_passive_card_reset()


@func()
def finish_jump_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_JUMP):
        ev.off_passive_event(True, C.PASSIVE_JUMP)
        ev.passives_enable[C.PASSIVE_JUMP] = False


@func()
def jump_passive_restore(ev):
    owner = ev.owner
    owner.hit_point_changed_event(ev.jump_passive_pre_hp)
    pre = ev.jump_passive_pre_status
    st = ev.cc.status
    for i in range(len(pre)):
        if st[i][0] != pre[i][0] or st[i][1] != pre[i][1]:
            if pre[i][1] == 0:
                ev.off_buff_event(True, owner.current_chara_card_no, i, st[i][0])
                st[i][0] = pre[i][0]
                st[i][1] = pre[i][1]
            else:
                st[i][0] = pre[i][0]
                st[i][1] = pre[i][1]
                ev.on_buff_event(True, owner.current_chara_card_no, i, st[i][0], st[i][1])


@func()
def jump_passive_card_reset(ev):
    owner = ev.owner
    ex_num = (len(owner.cards) + 1) // 2
    aca = []
    for c in ev.duel.rng.shuffle(owner.cards):
        aca.append(c)
    before_cards_num = len(owner.cards)
    for a in range(ex_num):
        if a < len(aca) and _truthy(aca[a]):
            ev.discard(owner, aca[a])
    if len(owner.cards) != before_cards_num:
        _draw_and_deal(ev, owner, ex_num)


# ---------------------------------------------------------------------------
# プロテクティブエイム
# ---------------------------------------------------------------------------
@func()
def check_protection_aim_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_PROTECTION_AIM)


@func()
def use_protection_aim_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_PROTECTION_AIM):
        arrow_ap = ev.owner.get_battle_table_point(ARW)
        if arrow_ap > 0:
            ev.owner.tmp_power += arrow_ap + 3


@func()
def finish_protection_aim_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_PROTECTION_AIM):
        ev.off_passive_event(True, C.PASSIVE_PROTECTION_AIM)
        ev.passives_enable[C.PASSIVE_PROTECTION_AIM] = False


# ---------------------------------------------------------------------------
# ミステイク
# ---------------------------------------------------------------------------
@func()
def check_mistake_passive(ev):
    if ev.cc.using and not ev.owner.initiative and not (ev.cc.status[C.STATE_UNDEAD2][1] > 0):
        cnt = ev.passive_mistake_count if _truthy(ev.passive_mistake_count) else 0
        mistake_r = 100
        if cnt > 0:
            mistake_r = ev.cc.owner.hit_point() * 2 // ev.cc.owner.current_hit_point() * 100
            r_cap = 100 - (ev.passive_mistake_count * 30)
            if mistake_r > r_cap:
                mistake_r = r_cap
        r = ev.rand(100)
        if r >= mistake_r or not ev.check_passive(C.PASSIVE_MISTAKE):
            return None
        ev.passives_enable[C.PASSIVE_MISTAKE] = True


@func()
def use_mistake_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_MISTAKE):
        cc = ev.cc
        if ev.duel.tmp_damage >= cc.owner.hit_point() and not (cc.status[C.STATE_UNDEAD][1] > 0):
            ev.on_passive_event(True, C.PASSIVE_MISTAKE)
            ev.duel.tmp_damage = 0
            pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_MISTAKE))
            no = ev.owner.current_chara_card_no
            ev.set_state(cc.status[C.STATE_ATK_UP], 7, pw)
            ev.on_buff_event(True, no, C.STATE_ATK_UP, cc.status[C.STATE_ATK_UP][0], cc.status[C.STATE_ATK_UP][1])
            ev.set_state(cc.status[C.STATE_UNDEAD2], 1, pw)
            ev.on_buff_event(True, no, C.STATE_UNDEAD2, cc.status[C.STATE_UNDEAD2][0], cc.status[C.STATE_UNDEAD2][1])
            ev.set_state(cc.status[C.STATE_DEAD_COUNT], 1, pw)
            ev.on_buff_event(True, no, C.STATE_DEAD_COUNT, cc.status[C.STATE_DEAD_COUNT][0],
                             cc.status[C.STATE_DEAD_COUNT][1])
            if _truthy(ev.passive_mistake_count):
                ev.passive_mistake_count += 1
            else:
                ev.passive_mistake_count = 1


@func()
def finish_mistake_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_MISTAKE):
        ev.off_passive_event(True, C.PASSIVE_MISTAKE)
        ev.passives_enable[C.PASSIVE_MISTAKE] = False


# ---------------------------------------------------------------------------
# 状態抵抗 妖蛆
# ---------------------------------------------------------------------------
@func()
def check_status_resistance_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_STATE_RESISTANCE)
        ev.cc.status[C.STATE_STONE][2] = 100
        ev.cc.status[C.STATE_POISON][2] = 50
        ev.cc.status[C.STATE_PARALYSIS][2] = 75
        ev.cc.status[C.STATE_SEAL][2] = 90


# ---------------------------------------------------------------------------
# 潜行する災厄
# ---------------------------------------------------------------------------
@func()
def check_senkou_passive(ev):
    o = ev.owner
    if ev.cc.using and o.current_hit_point_max() * 3 // 5 >= o.hit_point() > o.current_hit_point_max() * 2 // 5:
        ev.force_on_passive(C.PASSIVE_SENKOU)


@func()
def use_senkou_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_SENKOU):
        ev.owner.tmp_power += PassiveSkill.pow(ev.passives.get(C.PASSIVE_SENKOU))


@func()
def finish_senkou_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_SENKOU):
        ev.off_passive_event(True, C.PASSIVE_SENKOU)
        ev.passives_enable[C.PASSIVE_SENKOU] = False


@func()
def is_senkou_q(ev):
    return ev.passives_enable.get(C.PASSIVE_SENKOU)


# ---------------------------------------------------------------------------
# 果てる路
# ---------------------------------------------------------------------------
@func()
def check_hate_passive(ev):
    if not ev.cc.using:
        return
    o, f = ev.owner, ev.foe
    pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_HATE))
    if (pw == 7 and o.current_hit_point_max() * 2 // 5 >= o.hit_point()) or \
            (pw == 5 and o.current_hit_point_max() // 2 >= o.hit_point()
             and f.current_hit_point_max() // 2 >= f.hit_point()):
        ev.force_on_passive(C.PASSIVE_HATE)


@func()
def use_hate_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HATE):
        ev.owner.tmp_power += PassiveSkill.pow(ev.passives.get(C.PASSIVE_HATE))


@func()
def use_hate_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_HATE):
        if ev.cc and ev.cc.index == ev.owner.current_chara_card_no and not ev.owner.initiative:
            ev.duel.tmp_damage = ev.duel.tmp_damage * 2


@func()
def finish_hate_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_HATE):
        ev.off_passive_event(True, C.PASSIVE_HATE)
        ev.passives_enable[C.PASSIVE_HATE] = False


# ---------------------------------------------------------------------------
# リトルプリンセス
# ---------------------------------------------------------------------------
@func()
def check_little_princess_passive(ev):
    if ev.cc.using and ev.owner.hit_point() >= 5 and not ev.passives_enable.get(C.PASSIVE_CRIMSON_WITCH):
        ev.check_and_on_passive(C.PASSIVE_LITTLE_PRINCESS)


@func()
def use_little_princess_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_LITTLE_PRINCESS) and not ev.owner.initiative:
        if ev.duel.tmp_damage > 0:
            trigger = 20 * Feat.pow(ev.feats.get(C.FEAT_ATEMWENDE)) if ev.feats_enable.get(C.FEAT_ATEMWENDE) else 20
            r = ev.rand(100)
            if trigger > r:
                ev.duel.tmp_damage = 0
                ev.owner.duel_message_event(C.DUEL_MSGDLG_LITTLE_PRINCESS)


@func()
def finish_little_princess_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_LITTLE_PRINCESS):
        ev.off_passive_event(True, C.PASSIVE_LITTLE_PRINCESS)
        ev.passives_enable[C.PASSIVE_LITTLE_PRINCESS] = False


# ---------------------------------------------------------------------------
# 深紅の魔女
# ---------------------------------------------------------------------------
@func()
def check_crimson_witch_passive(ev):
    if ev.cc.using and ev.owner.hit_point() < 5 and not ev.passives_enable.get(C.PASSIVE_LITTLE_PRINCESS):
        ev.check_and_on_passive(C.PASSIVE_CRIMSON_WITCH)


@func()
def use_crimson_witch_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CRIMSON_WITCH) and ev.owner.initiative:
        if ev.duel.tmp_damage > 0:
            trigger = 20 * Feat.pow(ev.feats.get(C.FEAT_ATEMWENDE)) if ev.feats_enable.get(C.FEAT_ATEMWENDE) else 20
            r = ev.rand(100)
            if trigger > r:
                ev.duel.tmp_damage *= 2
                ev.owner.duel_message_event(C.DUEL_MSGDLG_CRIMSON_WITCH)


@func()
def finish_crimson_witch_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_CRIMSON_WITCH):
        ev.off_passive_event(True, C.PASSIVE_CRIMSON_WITCH)
        ev.passives_enable[C.PASSIVE_CRIMSON_WITCH] = False


# ---------------------------------------------------------------------------
# イージス
# ---------------------------------------------------------------------------
@func()
def check_aegis_passive(ev):
    if ev.cc.using and not ev.owner.initiative and ev.cc.status[C.STATE_STOP][1] == 0:
        ev.check_and_on_passive(C.PASSIVE_AEGIS)


@func()
def use_aegis_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_AEGIS):
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage -= 2
            if ev.duel.tmp_damage < 0:
                ev.duel.tmp_damage = 0


@func()
def finish_aegis_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_AEGIS):
        ev.off_passive_event(True, C.PASSIVE_AEGIS)
        ev.passives_enable[C.PASSIVE_AEGIS] = False


# ---------------------------------------------------------------------------
# 溟海符
# ---------------------------------------------------------------------------
@func()
def check_ocean_passive(ev):
    if ev.cc.using and ev.duel.turn % PassiveSkill.pow(ev.passives.get(C.PASSIVE_OCEAN)) == 0:
        ev.force_on_passive(C.PASSIVE_OCEAN)
    elif ev.passives_enable.get(C.PASSIVE_OCEAN):
        ev.force_off_passive(C.PASSIVE_OCEAN)


@func()
def finish_ocean_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_OCEAN):
        if ev.duel.turn % PassiveSkill.pow(ev.passives.get(C.PASSIVE_OCEAN)) == 0 and ev.owner.hit_point() > 0:
            ev.owner.healed_event(1)
        ev.off_passive_event(True, C.PASSIVE_OCEAN)
        ev.passives_enable[C.PASSIVE_OCEAN] = False


# ---------------------------------------------------------------------------
# 状態抵抗 スキュラ
# ---------------------------------------------------------------------------
@func()
def check_resist_skylla_passive(ev):
    if ev.cc.using and ev.duel.turn < 2:
        ev.force_on_passive(C.PASSIVE_RESIST_SKYLLA)
        ev.cc.status[C.STATE_BERSERK][2] = 50
        ev.cc.status[C.STATE_PARALYSIS][2] = 80
        ev.cc.status[C.STATE_SEAL][2] = 90


# ---------------------------------------------------------------------------
# 立ち込める夜霧
# ---------------------------------------------------------------------------
@func()
def check_night_fog_passive(ev):
    if ev.cc.using and ev.owner.current_hit_point_max() // 2 >= ev.owner.hit_point():
        ev.force_on_passive(C.PASSIVE_NIGHT_FOG)
        ev.owner.magnification_hurt_const_damage = 2


@func()
def use_night_fog_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_NIGHT_FOG):
        ev.owner.magnification_hurt_const_damage = 1


@func()
def use_night_fog_passive_damage(ev):
    if ev.passives_enable.get(C.PASSIVE_NIGHT_FOG):
        if ev.cc and ev.cc.index == ev.owner.current_chara_card_no and not ev.owner.initiative:
            pw = PassiveSkill.pow(ev.passives.get(C.PASSIVE_NIGHT_FOG))
            if ev.duel.tmp_damage > pw:
                ev.duel.tmp_damage = pw


@func()
def finish_night_fog_passive(ev):
    if ev.passives_enable.get(C.PASSIVE_NIGHT_FOG):
        ev.off_passive_event(True, C.PASSIVE_NIGHT_FOG)
        ev.passives_enable[C.PASSIVE_NIGHT_FOG] = False
