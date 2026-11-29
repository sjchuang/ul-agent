"""Batch 19: chara_card.rb 20927-22192（feat 355-375：催眠術〜五彩晩霞、スキル上書き）。"""
from ..card import ARW, BLNK, DEF, SPC, SWD
from ..db import Feat
from ..entrant import (DIRECTION_BACKWARD, DIRECTION_CHARA_CHANGE, DIRECTION_FORWARD, DIRECTION_PEND,
                       DIRECTION_STAY, POINT_CHECK_BATTLE, POINT_CHECK_MOVE)
from ..events import RULES, func
from ..generated import consts as C
from ..generated import rules as R

# chara_card.rb 557-558
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True
# chara_card.rb 562
PHASE_ATTACK = "攻撃"
# weapon_card.rb 178-181
BORNUS_TYPE_SWORD_AP = 0
BORNUS_TYPE_SWORD_DP = 2
BORNUS_TYPE_ARROW_AP = 4
BORNUS_TYPE_ARROW_DP = 6

SHADOW_STITCH_TURNS = [1, 4, 7, 10, 13, 16]
RECALC_FEATS = [C.FEAT_RED_MOON, C.FEAT_EX_RED_MOON, C.FEAT_WHITE_MOON]
COFFIN_DAMAGE = 1264
COFFIN_BAD_STATUS = 1266
COFFIN_ATK = 1265
SKILL_DRAIN_STEAL = 1262  # Ex I Choose You（奪取）
GREGOR = 64


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _prime_q(n):
    if n < 2:
        return False
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return True


def _nn(x):
    """Ruby truthiness"""
    return x is not None and x is not False


# ------------------ 催眠術
@func()
def check_backbeard_feat(ev):
    _check(ev, C.FEAT_BACKBEARD)


@func()
def finish_backbeard_feat(ev):
    if ev.feats_enable.get(C.FEAT_BACKBEARD):
        ev.use_feat_event(ev.feats[C.FEAT_BACKBEARD])


@func()
def use_backbeard_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BACKBEARD):
        if ev.duel.tmp_damage > 0:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), ev.duel.tmp_damage, C.ATTRIBUTE_CONSTANT,
                                      C.TARGET_TYPE_RANDOM)
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_BACKBEARD] = False


# ------------------ 影縫い
@func()
def check_shadow_stitch_feat(ev):
    _check(ev, C.FEAT_SHADOW_STITCH)


@func()
def use_shadow_stitch_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_STITCH):
        ev.cc.owner.tmp_power -= _pow(ev, C.FEAT_SHADOW_STITCH)
        if ev.cc.owner.tmp_power < 0:
            ev.cc.owner.tmp_power = 0


@func()
def finish_shadow_stitch_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_STITCH):
        ev.use_feat_event(ev.feats[C.FEAT_SHADOW_STITCH])


@func()
def use_shadow_stitch_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_STITCH):
        if ev.duel.turn in SHADOW_STITCH_TURNS:
            t = 3 if _pow(ev, C.FEAT_SHADOW_STITCH) > 10 else 2
            fcc = ev.foe.current_chara_card
            buffed = ev.set_state(fcc.status[C.STATE_PARALYSIS], 1, t)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_PARALYSIS,
                                 fcc.status[C.STATE_PARALYSIS][0], fcc.status[C.STATE_PARALYSIS][1])
        ev.feats_enable[C.FEAT_SHADOW_STITCH] = False


# ------------------ ミキストリ
@func()
def check_mextli_feat(ev):
    _check(ev, C.FEAT_MEXTLI, POINT_CHECK_MOVE)


@func()
def use_mextli_feat(ev):
    if ev.feats_enable.get(C.FEAT_MEXTLI):
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE], _pow(ev, C.FEAT_MEXTLI), 1)
        ev.use_feat_event(ev.feats[C.FEAT_MEXTLI])
        ev.on_feat_event(C.FEAT_MEXTLI)


@func()
def finish_mextli_feat(ev):
    ev.off_feat_event(C.FEAT_MEXTLI)
    ev.cc.special_status[C.SPECIAL_STATE_DAMAGE_INSURANCE][1] = 0
    ev.feats_enable[C.FEAT_MEXTLI] = False


# ------------------ リベットアンドサージ
@func()
def check_rivet_and_surge_feat(ev):
    _check(ev, C.FEAT_RIVET_AND_SURGE)


@func()
def use_rivet_and_surge_feat(ev):
    if ev.feats_enable.get(C.FEAT_RIVET_AND_SURGE):
        p = _pow(ev, C.FEAT_RIVET_AND_SURGE)
        add_pt = (p * 2 + 1) if ev.owner.initiative else 0
        ev.cc.owner.tmp_power += (ev.owner.get_effective_weapon_status() * (p - 1) + add_pt)


@func()
def cutin_rivet_and_surge_feat(ev):
    if ev.feats_enable.get(C.FEAT_RIVET_AND_SURGE) and ev.owner.initiative:
        ev.use_feat_event(ev.feats[C.FEAT_RIVET_AND_SURGE])
        ev.on_feat_event(C.FEAT_RIVET_AND_SURGE)


@func()
def finish_rivet_and_surge_feat(ev):
    ev.feats_enable[C.FEAT_RIVET_AND_SURGE] = False
    ev.off_feat_event(C.FEAT_RIVET_AND_SURGE)


# ------------------ ファントマ
@func()
def check_phantomas_feat(ev):
    _check(ev, C.FEAT_PHANTOMAS)


@func()
def finish_phantomas_feat(ev):
    if not ev.feats_enable.get(C.FEAT_PHANTOMAS):
        return
    ev.feats_enable[C.FEAT_PHANTOMAS] = False
    ev.use_feat_event(ev.feats[C.FEAT_PHANTOMAS])

    owner, foe = ev.owner, ev.foe
    stealed = False
    if foe.has_weapon_status():
        owner.reset_current_weapon_bonus()
        owner.set_current_default_weapon_bonus()
        owner.add_current_weapon_bonus(foe.current_weapon_bonus())
        foe.reset_current_weapon_bonus()
        foe.reset_current_default_weapon_bonus()
        stealed = True
    else:
        sh = ev.duel.rng.shuffle(foe.cards)
        ac = sh[0] if sh else None
        up_list = {}
        if ac is not None:
            if ev.discard(foe, ac) == 0:
                return
            for t, v, first in ((ac.u_type, ac.u_value, True), (ac.b_type, ac.b_value, False)):
                if not first and ac.u_type == ac.b_type:
                    break
                if t == SWD:
                    up_list[BORNUS_TYPE_SWORD_AP] = v
                elif t == ARW:
                    up_list[BORNUS_TYPE_ARROW_AP] = v
                elif t == DEF:
                    up_list[BORNUS_TYPE_SWORD_DP] = v
                    up_list[BORNUS_TYPE_ARROW_DP] = v
        else:
            return

        owner.reset_current_weapon_bonus()
        owner.set_current_default_weapon_bonus()

        for _ in range(18):
            bornus = [0, 0, 0, 0, 0, 0, 0, 0, ""]
            under_nine_statuses = []
            for i in [BORNUS_TYPE_SWORD_AP, BORNUS_TYPE_ARROW_AP, BORNUS_TYPE_SWORD_DP, BORNUS_TYPE_ARROW_DP]:
                if owner.current_weapon_bonus_at(i) < 9:
                    under_nine_statuses.append(i)
            discard_statuses = [k for k, v in up_list.items() if v > 0]
            # Ruby Array#& : 左側の順序、重複除去
            risable_states = []
            for k in discard_statuses:
                if k in under_nine_statuses and k not in risable_states:
                    risable_states.append(k)
            if len(risable_states) > 0:
                selected_type = risable_states[ev.rand(len(risable_states))]
                if selected_type in (BORNUS_TYPE_SWORD_DP, BORNUS_TYPE_ARROW_DP):
                    up_list[BORNUS_TYPE_SWORD_DP] -= 1
                    up_list[BORNUS_TYPE_ARROW_DP] -= 1
                else:
                    up_list[selected_type] -= 1
                bornus[selected_type] += 1
                owner.add_current_weapon_bonus([bornus])
                stealed = True
            else:
                break

    if not owner.has_weapon():
        owner.set_dummy_weapon()
    owner.update_weapon_event()
    foe.update_weapon_event()
    if stealed:
        owner.duel_message_event(C.DUEL_MSGDLG_WEAPON_STATUS_UP)
        owner.special_gem_bonus_multi = 3


# ------------------ 危険ドラッグ
@func()
def check_danger_drug_feat(ev):
    _check(ev, C.FEAT_DANGER_DRUG, POINT_CHECK_MOVE)


@func()
def finish_danger_drug_feat(ev):
    if ev.feats_enable.get(C.FEAT_DANGER_DRUG):
        ev.use_feat_event(ev.feats[C.FEAT_DANGER_DRUG])
        ev.feats_enable[C.FEAT_DANGER_DRUG] = False
        st = ev.cc.status
        ev.set_state(st[C.STATE_REGENE], 1, _pow(ev, C.FEAT_DANGER_DRUG))
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_REGENE, st[C.STATE_REGENE][0],
                         st[C.STATE_REGENE][1])
        ev.set_state(st[C.STATE_STONE], 1, _pow(ev, C.FEAT_DANGER_DRUG))
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STONE, st[C.STATE_STONE][0],
                         st[C.STATE_STONE][1])


# ------------------ HP3サンダー
@func()
def check_three_thunder_feat(ev):
    _check(ev, C.FEAT_THREE_THUNDER)


@func()
def use_three_thunder_feat(ev):
    if ev.feats_enable.get(C.FEAT_THREE_THUNDER):
        ev.three_thunder_own_hps = [i for i, hp in enumerate(ev.owner.hit_points) if hp > 0 and hp % 3 == 0]
        ev.three_thunder_foe_hps = [i for i, hp in enumerate(ev.foe.hit_points) if hp > 0 and hp % 3 == 0]


@func()
def finish_three_thunder_feat(ev):
    if ev.feats_enable.get(C.FEAT_THREE_THUNDER):
        ev.feats_enable[C.FEAT_THREE_THUNDER] = False
        ev.use_feat_event(ev.feats[C.FEAT_THREE_THUNDER])
        d = _pow(ev, C.FEAT_THREE_THUNDER)
        if ev.cc.status[C.STATE_CONTROL][1] > 0:
            d += 2
        if len(ev.three_thunder_own_hps) > 0:
            ev.attribute_party_damage(ev.owner, ev.three_thunder_own_hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        if len(ev.three_thunder_foe_hps) > 0:
            ev.attribute_party_damage(ev.foe, ev.three_thunder_foe_hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------ 素数ヒール
@func()
def check_prime_heal_feat(ev):
    _check(ev, C.FEAT_PRIME_HEAL)


@func()
def use_prime_heal_feat(ev):
    if ev.feats_enable.get(C.FEAT_PRIME_HEAL):
        ev.prime_heal_own_hps = [i for i, hp in enumerate(ev.owner.hit_points) if hp > 0 and _prime_q(hp)]
        ev.prime_heal_foe_hps = [i for i, hp in enumerate(ev.foe.hit_points) if hp > 0 and _prime_q(hp)]


@func()
def finish_prime_heal_feat(ev):
    if ev.feats_enable.get(C.FEAT_PRIME_HEAL):
        ev.feats_enable[C.FEAT_PRIME_HEAL] = False
        ev.use_feat_event(ev.feats[C.FEAT_PRIME_HEAL])
        heal_pt = ev.owner.get_battle_table_point(SPC)
        if heal_pt > _pow(ev, C.FEAT_PRIME_HEAL):
            heal_pt = _pow(ev, C.FEAT_PRIME_HEAL)
        for i in ev.prime_heal_own_hps:
            if ev.owner.chara_cards[i].status[C.STATE_DARK][1] > 0:
                ev.attribute_party_damage(ev.owner, i, heal_pt)
            else:
                ev.owner.party_healed_event(i, heal_pt)
        for i in ev.prime_heal_foe_hps:
            if ev.foe.chara_cards[i].status[C.STATE_DARK][1] > 0:
                ev.attribute_party_damage(ev.foe, i, heal_pt)
            else:
                ev.foe.party_healed_event(i, heal_pt)


# ------------------ HP4コメット
@func()
def check_four_comet_feat(ev):
    _check(ev, C.FEAT_FOUR_COMET)


@func()
def use_four_comet_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOUR_COMET):
        ev.four_comet_own_hps = [i for i, hp in enumerate(ev.owner.hit_points) if hp > 0 and hp % 4 == 0]
        ev.four_comet_foe_hps = [i for i, hp in enumerate(ev.foe.hit_points) if hp > 0 and hp % 4 == 0]


@func()
def finish_four_comet_feat(ev):
    if ev.feats_enable.get(C.FEAT_FOUR_COMET):
        ev.feats_enable[C.FEAT_FOUR_COMET] = False
        ev.use_feat_event(ev.feats[C.FEAT_FOUR_COMET])
        d = _pow(ev, C.FEAT_FOUR_COMET)
        if ev.cc.status[C.STATE_CONTROL][1] > 0:
            d += 3
        if len(ev.four_comet_own_hps) > 0:
            ev.attribute_party_damage(ev.owner, ev.four_comet_own_hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        if len(ev.four_comet_foe_hps) > 0:
            ev.attribute_party_damage(ev.foe, ev.four_comet_foe_hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------ クラブジャグ
@func()
def check_club_jugg_feat(ev):
    _check(ev, C.FEAT_CLUB_JUGG)


@func()
def use_club_jugg_feat(ev):
    if ev.feats_enable.get(C.FEAT_CLUB_JUGG):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CLUB_JUGG)


@func()
def use_club_jugg_feat_deal(ev):
    ev.club_jugg_phase_count = ev.club_jugg_phase_count + 1 if _nn(ev.club_jugg_phase_count) else 1
    if ev.feats_enable.get(C.FEAT_CLUB_JUGG):
        ev.use_feat_event(ev.feats[C.FEAT_CLUB_JUGG])
        if ev.club_jugg_phase_count == 2:
            deal_list = []
            for ac in ev.duel.rng.shuffle(ev.owner.battle_table()):
                if ac.u_type == DEF or ac.b_type == DEF:
                    deal_list.append(ac)
                if len(deal_list) > 2:
                    break
            ev.owner.table = []  # owner.battle_table = []
            if deal_list:
                ev.owner.grave_dealed_event(deal_list)
            ev.finish_club_jugg_feat()


@func()
def finish_club_jugg_feat(ev):
    ev.feats_enable[C.FEAT_CLUB_JUGG] = False
    ev.club_jugg_phase_count = None


# ------------------ ナイフジャグ
@func()
def check_knife_jugg_feat(ev):
    _check(ev, C.FEAT_KNIFE_JUGG)


@func()
def use_knife_jugg_feat(ev):
    if ev.feats_enable.get(C.FEAT_KNIFE_JUGG):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_KNIFE_JUGG)


@func()
def use_knife_jugg_feat_deal(ev):
    ev.knife_jugg_phase_count = ev.knife_jugg_phase_count + 1 if _nn(ev.knife_jugg_phase_count) else 1
    if ev.feats_enable.get(C.FEAT_KNIFE_JUGG):
        ev.use_feat_event(ev.feats[C.FEAT_KNIFE_JUGG])
        if ev.knife_jugg_phase_count == 2:
            deal_list = []
            for ac in ev.duel.rng.shuffle(ev.owner.battle_table()):
                if ac.u_type == SWD or ac.b_type == SWD:
                    deal_list.append(ac)
                if len(deal_list) > 2:
                    break
            ev.owner.table = []  # owner.battle_table = []
            if deal_list:
                ev.owner.grave_dealed_event(deal_list)
            ev.finish_knife_jugg_feat()


@func()
def finish_knife_jugg_feat(ev):
    ev.feats_enable[C.FEAT_KNIFE_JUGG] = False
    ev.knife_jugg_phase_count = None


# ------------------ 火吹き
@func()
def check_blowing_fire_feat(ev):
    _check(ev, C.FEAT_BLOWING_FIRE)


@func()
def use_blowing_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLOWING_FIRE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_BLOWING_FIRE)


@func()
def finish_blowing_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLOWING_FIRE):
        ev.use_feat_event(ev.feats[C.FEAT_BLOWING_FIRE])
        dmg = 0
        aca = [c for c in ev.duel.rng.shuffle(ev.foe.cards) if c.u_type == SWD or c.b_type == SWD]
        p = _pow(ev, C.FEAT_BLOWING_FIRE)
        discard_num = 2 if p > 6 else 1
        for a in range(discard_num):
            if a < len(aca):
                if p > 8:
                    dmg += ev.discard(ev.foe, aca[a])
                else:
                    ev.discard(ev.foe, aca[a])
        if dmg > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
    ev.feats_enable[C.FEAT_BLOWING_FIRE] = False


# ------------------ バランスボール
@func()
def check_balance_ball_feat(ev):
    _check(ev, C.FEAT_BALANCE_BALL, POINT_CHECK_MOVE)


@func()
def use_balance_ball_feat(ev):
    if ev.feats_enable.get(C.FEAT_BALANCE_BALL):
        ev.use_feat_event(ev.feats[C.FEAT_BALANCE_BALL])
        od = ev.owner.get_direction()
        fd = ev.foe.get_direction()
        if od == DIRECTION_FORWARD:
            ev.use_feat_event(ev.feats[C.FEAT_BALANCE_BALL])
            if fd == DIRECTION_BACKWARD:
                return
        elif od == DIRECTION_BACKWARD:
            if fd == DIRECTION_FORWARD:
                return
        elif od in (DIRECTION_PEND, DIRECTION_STAY, DIRECTION_CHARA_CHANGE):
            if fd != DIRECTION_FORWARD and fd != DIRECTION_BACKWARD:
                return
        ev.feats_enable[C.FEAT_BALANCE_BALL] = False


@func()
def finish_balance_ball_feat(ev):
    if ev.feats_enable.get(C.FEAT_BALANCE_BALL):
        ev.feats_enable[C.FEAT_BALANCE_BALL] = False
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, _pow(ev, C.FEAT_BALANCE_BALL)))


# ------------------ 劣化ミルク
@func()
def check_bad_milk_feat(ev):
    _check(ev, C.FEAT_BAD_MILK, POINT_CHECK_MOVE)


@func()
def use_bad_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK):
        ev.cc.owner.tmp_power += (ev.foe.chara_cards[ev.foe.current_chara_card_no].ap - _pow(ev, C.FEAT_BAD_MILK)) * 2
        if ev.cc.owner.tmp_power < 0:
            ev.cc.owner.tmp_power = 0


@func()
def use_bad_milk_feat_recalc(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK) and \
            any(k in RECALC_FEATS for k in ev.cc.get_enable_feats(PHASE_ATTACK).keys()):
        ev.cc.owner.tmp_power += (ev.foe.chara_cards[ev.foe.current_chara_card_no].ap - _pow(ev, C.FEAT_BAD_MILK)) * 2
        if ev.cc.owner.tmp_power < 0:
            ev.cc.owner.tmp_power = 0
        ev.owner.point_rewrite_event()


@func()
def use_ex_bad_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK):
        ev.cc.owner.tmp_power += (ev.foe.chara_cards[ev.foe.current_chara_card_no].dp - _pow(ev, C.FEAT_BAD_MILK)) * 2
        if ev.cc.owner.tmp_power < 0:
            ev.cc.owner.tmp_power = 0


@func()
def finish_change_bad_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK):
        if len([h for h in ev.owner.hit_points if h > 0]) <= 1 and ev.owner.direction == DIRECTION_CHARA_CHANGE:
            ev.owner.set_direction(DIRECTION_STAY)


@func()
def finish_bad_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK):
        ev.use_feat_event(ev.feats[C.FEAT_BAD_MILK])
        ev.on_feat_event(C.FEAT_BAD_MILK)


@func()
def finish_turn_bad_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BAD_MILK):
        ev.feats_enable[C.FEAT_BAD_MILK] = False
        ev.off_feat_event(C.FEAT_BAD_MILK)


# ------------------ ミラHP
@func()
def check_mira_hp_feat(ev):
    _check(ev, C.FEAT_MIRA_HP)


@func()
def use_mira_hp_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIRA_HP):
        pass


@func()
def finish_mira_hp_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIRA_HP):
        ev.mira_hp_before_hp = ev.owner.current_hit_point()
        heal_pt = ev.foe.current_hit_point() - ev.owner.current_hit_point()
        if heal_pt > 0:
            ev.cc.owner.healed_event(heal_pt)
        if heal_pt < 0:
            ev.owner.damaged_event(-heal_pt, IS_NOT_HOSTILE_DAMAGE)
        ev.use_feat_event(ev.feats[C.FEAT_MIRA_HP])


@func()
def use_mira_hp_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MIRA_HP):
        if ev.owner.current_hit_point() > ev.mira_hp_before_hp:
            ev.owner.hit_point_changed_event(ev.mira_hp_before_hp)
        ev.feats_enable[C.FEAT_MIRA_HP] = False


# ------------------ スキルドレイン
@func()
def check_skill_drain_feat(ev):
    _check(ev, C.FEAT_SKILL_DRAIN)


@func()
def use_skill_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SKILL_DRAIN):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SKILL_DRAIN)


@func()
def finish_skill_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SKILL_DRAIN) and ev.owner.initiative:
        ev.use_feat_event(ev.feats[C.FEAT_SKILL_DRAIN])


@func()
def use_skill_drain_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SKILL_DRAIN) and ev.owner.initiative:
        ev.skill_drain_target_chara_index = ev.foe.current_chara_card_no if ev.duel.tmp_damage > 0 else None


@func()
def finish_skill_drain_feat_finish(ev):
    idx = ev.skill_drain_target_chara_index
    if ev.feats_enable.get(C.FEAT_SKILL_DRAIN) and _nn(idx):
        ev.feats_enable[C.FEAT_SKILL_DRAIN] = False
        tcc = ev.foe.chara_cards[idx]
        if len(tcc.get_feat_ids()) == 0:
            return
        if tcc.charactor_id == GREGOR:
            ev.owner.current_chara_card.override_my_feats(3, COFFIN_ATK, True)
        else:
            p = _pow(ev, C.FEAT_SKILL_DRAIN)
            from .. import db as _db
            if _db.USE_REVIVE and ev.feats[C.FEAT_SKILL_DRAIN] == SKILL_DRAIN_STEAL:
                # Revive：Ex 版(1262) 的 ATK 加值也改成 +4，不能再用 pow 分辨「禁用」與「奪取」，改看技能 id
                p = 5
            if p == 4:
                ev.owner.current_chara_card.override_my_feats(3, 0, True)
                target_index = ev.rand(len(tcc.feat_inventory_ids))
                tcc.override_my_feats(target_index, COFFIN_BAD_STATUS)
            elif p == 5:
                target_index = ev.rand(len(tcc.feat_inventory_ids))
                fi_id = tcc.feat_inventory_ids[target_index]
                ev.owner.current_chara_card.override_my_feats(3, fi_id, True)
                tcc.override_my_feats(target_index, COFFIN_DAMAGE)


@func()
def get_feat_ids(ev):
    of = ev.override_feats
    ret = []
    for i, fid in enumerate(ev.cc.feat_inventory_ids):
        ret.append(of[i]["feat_id"] if (of is not None and i in of) else fid)
    return ret


def _get_feat_nos(ev):
    """Ruby get_feat_nos（インベントリ順、上書き反映）。"""
    of = ev.override_feats
    ret = []
    for i, fid in enumerate(ev.cc.feat_inventory_ids):
        ret.append(of[i]["feat_no"] if (of is not None and i in of) else Feat.feat_no(fid))
    return ret


@func()
def override_my_feats(ev, index, f_id_src, actor=False):
    if ev.override_feats is None:
        ev.override_feats = {}
    of = ev.override_feats

    f_no_src = 0
    actor_index = ev.owner.current_chara_card_no if actor else None
    sdi = ev.skill_drain_target_chara_index
    foe_index = sdi if (_nn(sdi) and ev.foe.chara_cards[sdi].charactor_id != GREGOR) else None
    other_feats = {}

    if actor:
        if foe_index is not None and len(of) > 0 and _nn(of[3]["foe_index"]):
            if ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL][1] > 0:
                ev.foe.chara_cards[of[3]["foe_index"]].reset_override_my_feats()
                for fno in of[3]["other_feats"]:
                    ev.feats.pop(fno, None)
            other_feats = ev.get_other_feats(foe_index, f_id_src)
    else:
        for _k in list(of.keys()):
            ev.cc.reset_override_my_feats()

    if index < len(ev.cc.feat_inventory_ids):
        ev.get_feat_ids()  # fi_dist（未使用）
        f_no_dist = _get_feat_nos(ev)[index]
        f_no_src = Feat.feat_no(f_id_src)
        if foe_index is not None:
            other_feats = ev.get_other_feats(foe_index, f_id_src)
        ev.feats.pop(f_no_dist, None)
        for fno in other_feats:
            ev.feats.pop(fno, None)
        ev.feats_enable.pop(f_no_dist, None)
        ev.feats[f_no_src] = f_id_src
        for fno, fid in other_feats.items():
            ev.feats[fno] = fid

        ev.delete_feat_hook(f_no_dist)
        ev.regist_feat_hook(f_no_src)

        ev.change_feat_event(ev.cc.index, index, f_id_src, f_no_src)
    if actor:
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL], 1, 3)
    # reset_override_my_feats が @override_feats を新しいハッシュに差し替えている可能性がある
    ev.override_feats[index] = {
        "feat_id": f_id_src,
        "feat_no": f_no_src,
        "owner_index": actor_index,
        "foe_index": foe_index,
        "other_feats": other_feats,
    }


@func()
def get_other_feats(ev, chara_index, feat_id):
    others = {}
    for fid in ev.foe.chara_cards[chara_index].feat_inventory_ids:
        if fid != feat_id:
            others[Feat.feat_no(fid)] = fid
    return others


@func()
def reset_override_my_feats(ev):
    if ev.override_feats is None:
        ev.override_feats = {}
    of = ev.override_feats
    for index in list(of.keys()):
        if index < len(ev.cc.feat_inventory_ids):
            f_no_dist = of[index]["feat_no"]
            f_id_src = ev.cc.feat_inventory_ids[index]
            f_no_src = Feat.feat_no(f_id_src)

            ev.feats.pop(f_no_dist, None)
            if len(of) > 0:
                for fno in of[index]["other_feats"]:
                    ev.feats.pop(fno, None)
            ev.feats_enable.pop(f_no_dist, None)
            ev.feats[f_no_src] = f_id_src

            ev.delete_feat_hook(f_no_dist)
            ev.regist_feat_hook(f_no_src)

            ev.change_feat_event(ev.cc.index, index, f_id_src, f_no_src)
            ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_OVERRIDE_SKILL], 1, 0)
    ev.override_feats = {}


@func()
def delete_feat_hook(ev, f_no):
    for g in R.CHARA_FEAT_EVENT_NO[f_no]:
        rule = RULES[g]
        target = rule.resolve_target(ev)
        if target is None:
            continue
        h = target._hk(rule.hook)
        if rule.kind == "proxy":
            p = h["proxy"]
            if p is not None and p.recv is ev and p.name == rule.func:
                h["proxy"] = None
            continue
        if rule.kind not in ("before", "after"):
            continue
        h[rule.kind][:] = [x for x in h[rule.kind]
                           if not (x.remover_of is None and x.recv is ev and x.name == rule.func)]


@func()
def regist_feat_hook(ev, f_no):
    for g in R.CHARA_FEAT_EVENT_NO[f_no]:
        RULES[g].register(ev.cc.event)


# ------------------ コフィン
@func()
def check_coffin_feat(ev):
    _check(ev, C.FEAT_COFFIN)


@func()
def use_coffin_feat(ev):
    if ev.feats_enable.get(C.FEAT_COFFIN) and _pow(ev, C.FEAT_COFFIN) == 1:
        ev.cc.owner.tmp_power += 10


@func()
def finish_coffin_feat(ev):
    if ev.feats_enable.get(C.FEAT_COFFIN):
        ev.feats_enable[C.FEAT_COFFIN] = False
        if ev.owner.current_chara_card.charactor_id == GREGOR:
            ev.use_feat_event(ev.feats[C.FEAT_COFFIN])
        else:
            ev.off_feat_event(C.FEAT_COFFIN)
        p = _pow(ev, C.FEAT_COFFIN)
        if p == 0:
            ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)
        elif p == 1:
            ev.owner.damaged_event(2, IS_NOT_HOSTILE_DAMAGE)
        elif p == 2:
            st_list = [C.STATE_PARALYSIS, C.STATE_POISON, C.STATE_SEAL, C.STATE_BIND]
            st = st_list[ev.rand(len(st_list))]
            occ = ev.owner.current_chara_card
            buffed = ev.set_state(occ.status[st], 1, 3)
            if buffed:
                ev.on_buff_event(True, ev.owner.current_chara_card_no, st, occ.status[st][0], occ.status[st][1])
        if ev.owner.hit_point() <= 0:
            ev.foe.sealed_event()


# ------------------ 玄青眼
@func()
def check_dark_eyes_feat(ev):
    _check(ev, C.FEAT_DARK_EYES)


@func()
def use_dark_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_EYES):
        ev.owner.tmp_power += _pow(ev, C.FEAT_DARK_EYES)


@func()
def use_dark_eyes_feat_move(ev):
    if ev.feats_enable.get(C.FEAT_DARK_EYES):
        ev.use_feat_event(ev.feats[C.FEAT_DARK_EYES])
        mov_point = -2 if _pow(ev, C.FEAT_DARK_EYES) == 15 else -1
        ev.cc.owner.move_action(mov_point)
        ev.cc.foe.move_action(mov_point)


@func()
def use_dark_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DARK_EYES):
        if not ev.owner.initiative and ev.duel.tmp_damage > 0:
            ev.cc.owner.move_action(1)
            ev.cc.foe.move_action(1)
        ev.feats_enable[C.FEAT_DARK_EYES] = False


# ------------------ 烏爪一転
@func()
def check_crows_claw_feat(ev):
    _check(ev, C.FEAT_CROWS_CLAW)


@func()
def use_crows_claw_feat(ev):
    if ev.feats_enable.get(C.FEAT_CROWS_CLAW):
        ev.feat_crows_clow_level = 0
        o = ev.owner
        if o.get_type_point_table_count(BLNK, 1, True) > 1:
            ev.feat_crows_clow_level += 1
            if o.get_type_point_table_count(BLNK, 2, True) > 1:
                ev.feat_crows_clow_level += 1
                if _pow(ev, C.FEAT_CROWS_CLAW) > 0 and o.get_type_point_table_count(BLNK, 3, True) > 1:
                    ev.feat_crows_clow_level += 1
        from .. import db as _db
        if _db.USE_REVIVE and _pow(ev, C.FEAT_CROWS_CLAW) == 1:
            # Revive 的羅恩格林之門(1275, pow 1)：無1×2 → 20；再加無2×1 → 25；再加無3×1 → 30
            # （1276 pow 2 不在 Revive 資料內，沒有說明可依據，維持原版門檻）
            ev.feat_crows_clow_level = 0
            if o.get_type_point_table_count(BLNK, 1, True) > 1:
                ev.feat_crows_clow_level += 1
                if o.get_type_point_table_count(BLNK, 2, True) > 0:
                    ev.feat_crows_clow_level += 1
                    if o.get_type_point_table_count(BLNK, 3, True) > 0:
                        ev.feat_crows_clow_level += 1
        if ev.feat_crows_clow_level > 0:
            ev.cc.owner.tmp_power = 5 * (3 + ev.feat_crows_clow_level)


@func()
def finish_crows_claw_feat(ev):
    if ev.feats_enable.get(C.FEAT_CROWS_CLAW):
        feat_nos = ev.get_feat_nos()
        if C.FEAT_DARK_EYES in feat_nos and ev.feat_crows_clow_level > 1:
            ev.feats_enable[C.FEAT_DARK_EYES] = True
        if C.FEAT_DARK_EYES in feat_nos and C.FEAT_SUNSET in feat_nos and ev.feat_crows_clow_level > 2:
            ev.feats_enable[C.FEAT_SUNSET] = True
        ev.feats_enable[C.FEAT_CROWS_CLAW] = False
        ev.use_feat_event(ev.feats[C.FEAT_CROWS_CLAW])


# ------------------ 土竜縛符
@func()
def check_mole_feat(ev):
    _check(ev, C.FEAT_MOLE)


@func()
def use_mole_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOLE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_MOLE)


@func()
def finish_mole_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOLE):
        ev.use_feat_event(ev.feats[C.FEAT_MOLE])


@func()
def use_mole_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MOLE):
        if ev.duel.tmp_damage <= 0:
            counter_dmg = _pow(ev, C.FEAT_MOLE) // 2
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, counter_dmg))
            fcc = ev.foe.current_chara_card
            buffed = ev.set_state(fcc.status[C.STATE_MOVE_DOWN], 1, 2)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_MOVE_DOWN,
                                 fcc.status[C.STATE_MOVE_DOWN][0], fcc.status[C.STATE_MOVE_DOWN][1])
        ev.feats_enable[C.FEAT_MOLE] = False


# ------------------ 五彩晩霞
@func()
def check_sunset_feat(ev):
    _check(ev, C.FEAT_SUNSET)


@func()
def use_sunset_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUNSET):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SUNSET)


@func()
def use_sunset_feat_result(ev):
    if ev.feats_enable.get(C.FEAT_SUNSET):
        ev.use_feat_event(ev.feats[C.FEAT_SUNSET])


@func()
def use_sunset_feat_damage_check(ev):
    if ev.feats_enable.get(C.FEAT_SUNSET):
        ev.feat_sunset_damage = ev.duel.tmp_damage


@func()
def use_sunset_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_SUNSET):
        ev.feats_enable[C.FEAT_SUNSET] = False
        se = ev.duel.second_entrant()
        hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0 and i != ev.foe.current_chara_card_no]
        p = _pow(ev, C.FEAT_SUNSET)
        d = p if ev.feat_sunset_damage > p else ev.feat_sunset_damage
        if d > 0:
            ev.attribute_party_damage(ev.foe, hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
