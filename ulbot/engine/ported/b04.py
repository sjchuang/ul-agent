"""Batch 4: chara_card.rb 4500-5576（技：茨の森〜影撃ち2）。"""
from ..card import MOVE, SPC, SWD
from .. import db as _db
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# Entrant::TABLE_BATTLE
TABLE_BATTLE = 2


def _deal(ev, n):
    """@cc.owner.special_dealed_event(duel.deck.draw_cards_event(n).each{ |c| @cc.owner.dealed_event(c)})"""
    cards = ev.duel.deck.draw_cards_event(n)
    for c in cards:
        ev.cc.owner.dealed_event(c)
    ev.cc.owner.special_dealed_event(cards)


def _check(ev, feat_no, point=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(point)


def _buff(ev, entrant_is_owner, entrant, state_no):
    st = entrant.current_chara_card.status[state_no]
    ev.on_buff_event(entrant_is_owner, entrant.current_chara_card_no, state_no, st[0], st[1])


# ------------------ 茨の森
@func()
def check_thorn_feat(ev):
    _check(ev, C.FEAT_THORN)


@func()
def use_thorn_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_THORN])


@func()
def finish_thorn_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN):
        ev.use_feat_event(ev.feats[C.FEAT_THORN])


@func()
def use_thorn_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THORN):
        duel = ev.duel
        if duel.tmp_damage <= 0 and ev.foe.tmp_power > 0:
            d = duel.tmp_dice_heads_def - duel.tmp_dice_heads_atk
            if d > 0:
                duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, d))
        ev.feats_enable[C.FEAT_THORN] = False


# ------------------ 紫電
@func()
def check_purple_lightning_feat(ev):
    _check(ev, C.FEAT_PURPLE_LIGHTNING)


@func()
def use_purple_lightning_feat(ev):
    if ev.feats_enable.get(C.FEAT_PURPLE_LIGHTNING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_PURPLE_LIGHTNING])


@func()
def finish_purple_lightning_feat(ev):
    if ev.feats_enable.get(C.FEAT_PURPLE_LIGHTNING):
        ev.use_feat_event(ev.feats[C.FEAT_PURPLE_LIGHTNING])


@func()
def use_purple_lightning_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PURPLE_LIGHTNING):
        duel = ev.duel
        foe = ev.foe
        if duel.tmp_damage > 0:
            foe_cards_cnt = len(foe.cards)
            aca = duel.rng.shuffle(foe.cards)
            for a in range(duel.tmp_damage):
                if a < len(aca) and aca[a] is not None:
                    ev.discard(foe, aca[a])
            deal_count = duel.tmp_damage
            kind = foe.current_chara_card.kind
            if kind != C.CC_KIND_MONSTAR and kind != C.CC_KIND_BOSS_MONSTAR and kind != C.CC_KIND_PROFOUND_BOSS:
                if duel.tmp_damage > foe_cards_cnt:
                    deal_count = foe_cards_cnt
            _deal(ev, deal_count)
        ev.feats_enable[C.FEAT_PURPLE_LIGHTNING] = False


# ------------------ 突撃
@func()
def check_charge_feat(ev):
    _check(ev, C.FEAT_CHARGE)


@func()
def use_charge_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHARGE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_CHARGE])


@func()
def finish_charge_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHARGE):
        ev.feats_enable[C.FEAT_CHARGE] = False
        ev.use_feat_event(ev.feats[C.FEAT_CHARGE])
        ev.cc.owner.move_action(-1)
        ev.cc.foe.move_action(-1)


# ------------------ チャージドスラスト
@func()
def check_charged_thrust_feat(ev):
    _check(ev, C.FEAT_CHARGED_THRUST)


@func()
def use_charged_thrust_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHARGED_THRUST):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_CHARGED_THRUST])


@func()
def finish_charged_thrust_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHARGED_THRUST):
        ev.feats_enable[C.FEAT_CHARGED_THRUST] = False
        ev.use_feat_event(ev.feats[C.FEAT_CHARGED_THRUST])
        ev.cc.owner.move_action(-ev.cc.owner.get_battle_table_point(MOVE))
        ev.cc.foe.move_action(-ev.cc.owner.get_battle_table_point(MOVE))


# ------------------ 砂漠の蜃気楼
@func()
def check_move_mirage_feat(ev):
    if not ev.mirage_checked and ev.cc.owner.initiative is False:
        ev.cc.owner.reset_feat_on_cards(C.FEAT_MIRAGE)
        ev.check_feat(C.FEAT_MIRAGE)
        ev.mirage_checked = True
        ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def check_mirage_feat(ev):
    _check(ev, C.FEAT_MIRAGE)


@func()
def use_mirage_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIRAGE) and ev.cc.owner.initiative is False:
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_MIRAGE])


@func()
def finish_mirage_feat(ev):
    ev.mirage_checked = False
    if ev.feats_enable.get(C.FEAT_MIRAGE) and ev.cc.owner.initiative is False:
        ev.feats_enable[C.FEAT_MIRAGE] = False
        ev.use_feat_event(ev.feats[C.FEAT_MIRAGE])


# ------------------ 狂気の眼窩
@func()
def check_frenzy_eyes_feat(ev):
    _check(ev, C.FEAT_FRENZY_EYES)


@func()
def use_frenzy_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRENZY_EYES):
        if _db.USE_REVIVE and ev.feats[C.FEAT_FRENZY_EYES] == 215:
            return                              # Revive 版「通往混沌的邀請」：沒有 DEF 加值，只丟棄手牌
        ev.cc.owner.tmp_power += 3


@func()
def finish_frenzy_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRENZY_EYES):
        ev.use_feat_event(ev.feats[C.FEAT_FRENZY_EYES])


@func()
def use_frenzy_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FRENZY_EYES):
        foe = ev.foe
        aca = ev.duel.rng.shuffle(foe.cards)
        for i in range(Feat.pow(ev.feats[C.FEAT_FRENZY_EYES])):
            if i < len(aca) and aca[i] is not None:
                ev.discard(foe, aca[i])
        ev.feats_enable[C.FEAT_FRENZY_EYES] = False


# ------------------ 深淵
@func()
def check_abyss_feat(ev):
    _check(ev, C.FEAT_ABYSS)


@func()
def use_abyss_feat(ev):
    if ev.feats_enable.get(C.FEAT_ABYSS):
        ev.feat_abyss_bornus_damage = 0


@func()
def finish_abyss_feat(ev):
    if ev.feats_enable.get(C.FEAT_ABYSS):
        ev.feats_enable[C.FEAT_ABYSS] = False
        ev.use_feat_event(ev.feats[C.FEAT_ABYSS])
        if ev.feat_abyss_bornus_damage is None or ev.feat_abyss_bornus_damage is False:
            ev.feat_abyss_bornus_damage = 0
        d = (ev.cc.owner.get_battle_table_point(SPC) + 1) // 2 + ev.feat_abyss_bornus_damage
        if Feat.pow(ev.feats[C.FEAT_ABYSS]) > 0:
            ev.duel.first_entrant().healed_event(d)
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ------------------ 神速の剣
@func()
def check_rapid_sword_feat(ev):
    _check(ev, C.FEAT_RAPID_SWORD)


@func()
def use_rapid_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPID_SWORD):
        if Feat.pow(ev.feats[C.FEAT_RAPID_SWORD]) == 2:
            ev.cc.owner.tmp_power += (ev.cc.owner.get_battle_table_point(SWD) + 1) // 2
        else:
            ev.cc.owner.tmp_power += ev.cc.owner.get_battle_table_point(SWD)


@func()
def finish_rapid_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPID_SWORD):
        ev.feats_enable[C.FEAT_RAPID_SWORD] = False
        ev.use_feat_event(ev.feats[C.FEAT_RAPID_SWORD])


# ------------------ 神速の剣(復活)
@func()
def check_rapid_sword_r2_feat(ev):
    _check(ev, C.FEAT_RAPID_SWORD_R2)


@func()
def use_rapid_sword_r2_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPID_SWORD_R2):
        ev.cc.owner.tmp_power += ev.cc.owner.get_battle_table_point(SWD) + Feat.pow(ev.feats[C.FEAT_RAPID_SWORD_R2])


@func()
def finish_rapid_sword_r2_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPID_SWORD_R2):
        ev.feats_enable[C.FEAT_RAPID_SWORD_R2] = False
        ev.use_feat_event(ev.feats[C.FEAT_RAPID_SWORD_R2])


# ------------------ 怒りの一撃
@func()
def check_anger_feat(ev):
    _check(ev, C.FEAT_ANGER)


@func()
def use_anger_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER):
        mod = (ev.cc.hp - ev.cc.owner.current_hit_point()) * 2
        mod_max = Feat.pow(ev.feats[C.FEAT_ANGER])
        ev.cc.owner.tmp_power += mod_max if mod > mod_max else mod


@func()
def finish_anger_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER):
        ev.feats_enable[C.FEAT_ANGER] = False
        ev.use_feat_event(ev.feats[C.FEAT_ANGER])


# ------------------ 必殺の構え
@func()
def check_power_stock_feat(ev):
    _check(ev, C.FEAT_POWER_STOCK, POINT_CHECK_MOVE)


@func()
def finish_power_stock_feat(ev):
    if ev.feats_enable.get(C.FEAT_POWER_STOCK):
        ev.use_feat_event(ev.feats[C.FEAT_POWER_STOCK])
        ev.feats_enable[C.FEAT_POWER_STOCK] = False
        st = ev.cc.status[C.STATE_ATK_UP]
        ev.set_state(st, Feat.pow(ev.feats[C.FEAT_POWER_STOCK]), 1)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP, st[0], st[1])


# ------------------ 必殺の構え(復活)
@func()
def check_mortal_style_feat(ev):
    _check(ev, C.FEAT_MORTAL_STYLE, POINT_CHECK_MOVE)


@func()
def finish_mortal_style_feat(ev):
    if ev.feats_enable.get(C.FEAT_MORTAL_STYLE):
        ev.use_feat_event(ev.feats[C.FEAT_MORTAL_STYLE])
        ev.feats_enable[C.FEAT_MORTAL_STYLE] = False

        s = ev.cc.status
        no = ev.owner.current_chara_card_no
        pw = Feat.pow(ev.feats[C.FEAT_MORTAL_STYLE])
        r = ev.rand(2) + 1
        s[C.STATE_ATK_UP][0] = s[C.STATE_ATK_UP][0] + r if s[C.STATE_ATK_UP][1] > 0 else pw
        s[C.STATE_DEF_UP][0] = s[C.STATE_DEF_UP][0] + r if s[C.STATE_DEF_UP][1] > 0 else pw

        if s[C.STATE_ATK_UP][0] > 9 and s[C.STATE_ATK_DOWN][1] > 0:
            rem = s[C.STATE_ATK_UP][0] - 9
            if rem >= s[C.STATE_ATK_DOWN][0]:
                s[C.STATE_ATK_DOWN][1] = 0
                ev.off_buff_event(True, no, C.STATE_ATK_DOWN, s[C.STATE_ATK_DOWN][0])
            else:
                ev.set_state(s[C.STATE_ATK_DOWN], s[C.STATE_ATK_DOWN][0] - rem, s[C.STATE_ATK_DOWN][1])
                ev.on_buff_event(True, no, C.STATE_ATK_DOWN, s[C.STATE_ATK_DOWN][0], s[C.STATE_ATK_DOWN][1])

        if s[C.STATE_DEF_UP][0] > 9 and s[C.STATE_DEF_DOWN][1] > 0:
            rem = s[C.STATE_DEF_UP][0] - 9
            if rem >= s[C.STATE_DEF_DOWN][0]:
                s[C.STATE_DEF_DOWN][1] = 0
                ev.off_buff_event(True, no, C.STATE_DEF_DOWN, s[C.STATE_DEF_DOWN][0])
            else:
                buffed = ev.set_state(s[C.STATE_DEF_DOWN], s[C.STATE_DEF_DOWN][0] - rem, s[C.STATE_DEF_DOWN][1])
                if buffed:
                    ev.on_buff_event(True, no, C.STATE_DEF_DOWN, s[C.STATE_DEF_DOWN][0], s[C.STATE_DEF_DOWN][1])

        ev.set_state(s[C.STATE_ATK_UP], s[C.STATE_ATK_UP][0], 3)
        ev.on_buff_event(True, no, C.STATE_ATK_UP, s[C.STATE_ATK_UP][0], s[C.STATE_ATK_UP][1])
        ev.set_state(s[C.STATE_DEF_UP], s[C.STATE_DEF_UP][0], 3)
        ev.on_buff_event(True, no, C.STATE_DEF_UP, s[C.STATE_DEF_UP][0], s[C.STATE_DEF_UP][1])


# ------------------ 影撃ち
@func()
def check_shadow_shot_feat(ev):
    _check(ev, C.FEAT_SHADOW_SHOT)


@func()
def use_shadow_shot_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_SHOT):
        pass


@func()
def finish_shadow_shot_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_SHOT):
        ev.use_feat_event(ev.feats[C.FEAT_SHADOW_SHOT])


@func()
def use_shadow_shot_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_SHOT):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            buffed = ev.set_state(foe.current_chara_card.status[C.STATE_PARALYSIS], 1,
                                  Feat.pow(ev.feats[C.FEAT_SHADOW_SHOT]))
            if buffed:
                _buff(ev, False, foe, C.STATE_PARALYSIS)
        ev.feats_enable[C.FEAT_SHADOW_SHOT] = False


# ------------------ 赫い牙
@func()
def check_red_fang_feat(ev):
    _check(ev, C.FEAT_RED_FANG)


@func()
def use_red_fang_feat(ev):
    if ev.feats_enable.get(C.FEAT_RED_FANG):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_RED_FANG])


@func()
def finish_red_fang_feat(ev):
    if ev.feats_enable.get(C.FEAT_RED_FANG):
        ev.use_feat_event(ev.feats[C.FEAT_RED_FANG])


@func()
def use_red_fang_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RED_FANG):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            # Revive 版「強毒針」(1557-1559)：改為「麻痺」3 回合，不再是「毒」
            st_no = C.STATE_POISON
            if _db.USE_REVIVE and ev.feats[C.FEAT_RED_FANG] in (1557, 1558, 1559):
                st_no = C.STATE_PARALYSIS
            buffed = ev.set_state(foe.current_chara_card.status[st_no], 1, 3)
            if buffed:
                _buff(ev, False, foe, st_no)
        ev.feats_enable[C.FEAT_RED_FANG] = False


# ------------------ 血の恵み
@func()
def check_blessing_blood_feat(ev):
    _check(ev, C.FEAT_BLESSING_BLOOD)


@func()
def use_blessing_blood_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLESSING_BLOOD):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BLESSING_BLOOD])


@func()
def finish_blessing_blood_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLESSING_BLOOD):
        ev.use_feat_event(ev.feats[C.FEAT_BLESSING_BLOOD])


@func()
def use_blessing_blood_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLESSING_BLOOD):
        duel = ev.duel
        if duel.tmp_damage <= 0 and ev.foe.tmp_power > 0:
            d = duel.tmp_dice_heads_def - duel.tmp_dice_heads_atk
            if d > 0:
                ev.cc.owner.healed_event(d)
        ev.feats_enable[C.FEAT_BLESSING_BLOOD] = False


# ------------------ 反撃の狼煙
@func()
def check_counter_preparation_feat(ev):
    _check(ev, C.FEAT_COUNTER_PREPARATION)


@func()
def finish_counter_preparation_feat(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_PREPARATION):
        ev.use_feat_event(ev.feats[C.FEAT_COUNTER_PREPARATION])


@func()
def use_counter_preparation_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_PREPARATION):
        if ev.duel.tmp_damage > 0:
            n = ev.duel.tmp_damage + Feat.pow(ev.feats[C.FEAT_COUNTER_PREPARATION])
            if _db.USE_REVIVE:
                # Revive 版：「如果這回合 HP 低於 0（Ex 版：低於 3），再抽 3 張」。
                # 此時傷害尚未扣除，以「目前 HP - 本次傷害」判斷。
                # 遊戲說明的「HP低於N」一律是「N 以下」：同樣寫「HP低於0」的技能（FEAT_MISFIT、
                # FEAT_DISSECTION、FEAT_PERFECT_DEAD、FEAT_REGRETTABLE_JUDGMENT）程式都是
                # tmp_damage >= hit_point（剛好歸零也算），所以這裡用 <=。
                limit = 3 if ev.feats[C.FEAT_COUNTER_PREPARATION] == 57 else 0
                if ev.cc.owner.current_hit_point() - ev.duel.tmp_damage <= limit:
                    n += 3
            _deal(ev, n)
        ev.feats_enable[C.FEAT_COUNTER_PREPARATION] = False


# ------------------ 因果の刻
@func()
def check_karmic_time_feat(ev):
    _check(ev, C.FEAT_KARMIC_TIME)


@func()
def use_karmic_time_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_TIME):
        ev.feats_enable[C.FEAT_KARMIC_TIME] = False
        ev.use_feat_event(ev.feats[C.FEAT_KARMIC_TIME])
        tmp_table = list(ev.foe.battle_table())
        ev.foe.table = []  # foe.battle_table = []
        if Feat.pow(ev.feats[C.FEAT_KARMIC_TIME]) > 0:
            tmp_table = tmp_table + list(ev.owner.battle_table())
            ev.owner.table = []  # owner.battle_table = []
        ev.cc.owner.grave_dealed_event(tmp_table)


# ------------------ 因果の輪
@func()
def check_karmic_ring_feat(ev):
    _check(ev, C.FEAT_KARMIC_RING)


@func()
def use_karmic_ring_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_RING):
        ev.use_feat_event(ev.feats[C.FEAT_KARMIC_RING])
        foe = ev.foe
        if Feat.pow(ev.feats[C.FEAT_KARMIC_RING]) > 0:
            for a in foe.battle_table():
                foe.event_card_rotate_action(a.id, TABLE_BATTLE, 0, False if a.up_q() else True)
        else:
            for a in foe.battle_table():
                foe.event_card_rotate_action(a.id, TABLE_BATTLE, 0, True if ev.rand(2) == 1 else False)
        ev.feats_enable[C.FEAT_KARMIC_RING] = False


@func()
def finish_karmic_ring_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_RING):
        ev.feats_enable[C.FEAT_KARMIC_RING] = False


# ------------------ 因果の糸
@func()
def check_karmic_string_feat(ev):
    _check(ev, C.FEAT_KARMIC_STRING, POINT_CHECK_MOVE)


@func()
def use_karmic_string_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_STRING):
        ev.use_feat_event(ev.feats[C.FEAT_KARMIC_STRING])
        foe = ev.foe
        for _ in range(Feat.pow(ev.feats[C.FEAT_KARMIC_STRING])):
            if len(foe.cards) > 0:
                ev.steal_deal(foe.cards[ev.rand(len(foe.cards))])
        ev.feats_enable[C.FEAT_KARMIC_STRING] = False


# ------------------ 強打2 (未使用)
@func()
def check_hi_smash_feat(ev):
    _check(ev, C.FEAT_HI_SMASH)


@func()
def use_hi_smash_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_SMASH):
        ev.cc.owner.tmp_power += 5


@func()
def finish_hi_smash_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_SMASH):
        ev.feats_enable[C.FEAT_HI_SMASH] = False
        ev.use_feat_event(ev.feats[C.FEAT_HI_SMASH])


# ------------------ 必殺の構え2（未使用）
@func()
def check_hi_power_stock_feat(ev):
    _check(ev, C.FEAT_HI_POWER_STOCK, POINT_CHECK_MOVE)


@func()
def finish_hi_power_stock_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_POWER_STOCK):
        ev.use_feat_event(ev.feats[C.FEAT_HI_POWER_STOCK])
        ev.feats_enable[C.FEAT_HI_POWER_STOCK] = False
        s = ev.cc.status
        no = ev.owner.current_chara_card_no
        ev.set_state(s[C.STATE_ATK_UP], 5, 1)
        ev.on_buff_event(True, no, C.STATE_ATK_UP, s[C.STATE_ATK_UP][0], s[C.STATE_ATK_UP][1])
        ev.set_state(s[C.STATE_DEF_UP], 2, 1)
        ev.on_buff_event(True, no, C.STATE_DEF_UP, s[C.STATE_DEF_UP][0], s[C.STATE_DEF_UP][1])


# ------------------ 精密射撃2（未使用）
@func()
def check_hi_aiming_feat(ev):
    _check(ev, C.FEAT_HI_AIMING)


@func()
def use_hi_aiming_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_AIMING):
        ev.cc.owner.tmp_power += 3


@func()
def finish_hi_aiming_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_AIMING):
        ev.feats_enable[C.FEAT_HI_AIMING] = False
        ev.use_feat_event(ev.feats[C.FEAT_HI_AIMING])


# ------------------ 神速の剣2（未使用）
@func()
def check_hi_rapid_sword_feat(ev):
    _check(ev, C.FEAT_HI_RAPID_SWORD)


@func()
def use_hi_rapid_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_RAPID_SWORD):
        ev.cc.owner.tmp_power += int((ev.cc.owner.get_battle_table_point(SWD) + 1) * 0.75)


@func()
def finish_hi_rapid_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_RAPID_SWORD):
        ev.feats_enable[C.FEAT_HI_RAPID_SWORD] = False
        ev.use_feat_event(ev.feats[C.FEAT_HI_RAPID_SWORD])


# ------------------ 因果の糸2（未使用）
@func()
def check_hi_karmic_string_feat(ev):
    _check(ev, C.FEAT_HI_KARMIC_STRING, POINT_CHECK_MOVE)


@func()
def use_hi_karmic_string_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_KARMIC_STRING):
        ev.use_feat_event(ev.feats[C.FEAT_HI_KARMIC_STRING])
        foe = ev.foe
        if len(foe.cards) > 0:
            ev.steal_deal(foe.cards[ev.rand(len(foe.cards))])
        ev.feats_enable[C.FEAT_HI_KARMIC_STRING] = False
        buffed = ev.set_state(foe.current_chara_card.status[C.STATE_ATK_DOWN], 2, 1)
        if buffed:
            _buff(ev, False, foe, C.STATE_ATK_DOWN)


# ------------------ 狂気の眼窩2（未使用）
@func()
def check_hi_frenzy_eyes_feat(ev):
    _check(ev, C.FEAT_HI_FRENZY_EYES)


@func()
def use_hi_frenzy_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_FRENZY_EYES):
        ev.cc.owner.tmp_power += 3


@func()
def finish_hi_frenzy_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_FRENZY_EYES):
        ev.use_feat_event(ev.feats[C.FEAT_HI_FRENZY_EYES])


@func()
def use_hi_frenzy_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HI_FRENZY_EYES):
        foe = ev.foe
        aca = ev.duel.rng.shuffle(foe.cards)
        if aca:
            ev.discard(foe, aca[0])
        aca = ev.duel.rng.shuffle(foe.cards)
        if aca:
            ev.discard(foe, aca[0])
        ev.feats_enable[C.FEAT_HI_FRENZY_EYES] = False


# ------------------ 影撃ち2（未使用）
@func()
def check_hi_shadow_shot_feat(ev):
    _check(ev, C.FEAT_HI_SHADOW_SHOT)


@func()
def use_hi_shadow_shot_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_SHADOW_SHOT):
        ev.cc.owner.tmp_power += 3


@func()
def finish_hi_shadow_shot_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_SHADOW_SHOT):
        ev.use_feat_event(ev.feats[C.FEAT_HI_SHADOW_SHOT])


@func()
def use_hi_shadow_shot_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HI_SHADOW_SHOT):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            buffed = ev.set_state(foe.current_chara_card.status[C.STATE_PARALYSIS], 1, 2)
            if buffed:
                _buff(ev, False, foe, C.STATE_PARALYSIS)
        ev.feats_enable[C.FEAT_HI_SHADOW_SHOT] = False
