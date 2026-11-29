"""批次 9：chara_card.rb 9767-10828（焼滅 〜 残像剣，feat_no 117-139）。"""
from __future__ import annotations

from ..card import SWD
from ..db import Feat
from ..entrant import (DIRECTION_CHARA_CHANGE, DIRECTION_PEND, DIRECTION_STAY,
                       POINT_CHECK_BATTLE, POINT_CHECK_MOVE)
from ..events import func
from ..generated import consts as C


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


# ------------------
# 焼滅
# ------------------
@func()
def check_fire_disappear_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FIRE_DISAPPEAR)
    ev.check_feat(C.FEAT_FIRE_DISAPPEAR)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_fire_disappear_feat(ev):
    pass


@func()
def use_after_fire_disappear_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_DISAPPEAR):
        ev.use_feat_event(ev.feats[C.FEAT_FIRE_DISAPPEAR])
        dmg = 0
        aca = ev.duel.rng.shuffle(ev.foe.cards)
        for a in range(len(aca)):
            if aca[a] is not None and aca[a] is not False:
                dmg += ev.discard(ev.foe, aca[a])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe,
                                                 dmg * _pow(ev, C.FEAT_FIRE_DISAPPEAR)))
    ev.feats_enable[C.FEAT_FIRE_DISAPPEAR] = False


@func()
def finish_fire_disappear_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_DISAPPEAR):
        pass


# ------------------
# ダークホール
# ------------------
@func()
def check_dark_hole_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DARK_HOLE)
    ev.check_feat(C.FEAT_DARK_HOLE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_dark_hole_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_HOLE):
        ev.owner.tmp_power = _pow(ev, C.FEAT_DARK_HOLE)


@func()
def finish_dark_hole_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_HOLE):
        ev.feats_enable[C.FEAT_DARK_HOLE] = False
        ev.use_feat_event(ev.feats[C.FEAT_DARK_HOLE])


# ------------------
# タンホイザーゲート
# ------------------
@func()
def check_tannhauser_gate_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_TANNHAUSER_GATE)
    ev.check_feat(C.FEAT_TANNHAUSER_GATE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_tannhauser_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_TANNHAUSER_GATE):
        ev.use_feat_event(ev.feats[C.FEAT_TANNHAUSER_GATE])
        for _ in range(_pow(ev, C.FEAT_TANNHAUSER_GATE)):
            if len(ev.foe.cards) > 0:
                ev.steal_deal(ev.foe.cards[ev.rand(len(ev.foe.cards))])
        ref_val = 55 if _pow(ev, C.FEAT_TANNHAUSER_GATE) > 2 else 50
        r = ev.rand(100)
        if r < ref_val and C.FEAT_DARK_HOLE in ev.get_feat_nos():
            ev.feats_enable[C.FEAT_DARK_HOLE] = True


@func()
def finish_tannhauser_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_TANNHAUSER_GATE):
        ev.feats_enable[C.FEAT_TANNHAUSER_GATE] = False


# ------------------
# シュバルトブリッツ
# ------------------
@func()
def check_schwar_blitz_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SCHWAR_BLITZ)
    ev.check_feat(C.FEAT_SCHWAR_BLITZ)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_schwar_blitz_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCHWAR_BLITZ):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SCHWAR_BLITZ)


@func()
def finish_schwar_blitz_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCHWAR_BLITZ):
        ev.use_feat_event(ev.feats[C.FEAT_SCHWAR_BLITZ])


@func()
def use_schwar_blitz_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SCHWAR_BLITZ):
        pow_ = 1
        turn = 5
        if ev.owner.current_chara_card.charactor_id == 68:
            pow_ = 2
            turn = 3
        from .. import db as _db
        if _db.USE_REVIVE and ev.feats[C.FEAT_SCHWAR_BLITZ] in (423, 424):
            turn = 3                            # Revive 版：普通版「MOV-1」改為 3 回合（Ex 仍為 5 回合）
        fs = ev.foe.current_chara_card.status
        buffed = ev.set_state(fs[C.STATE_MOVE_DOWN], pow_, turn)
        if buffed:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_MOVE_DOWN,
                             fs[C.STATE_MOVE_DOWN][0], fs[C.STATE_MOVE_DOWN][1])
        ev.feats_enable[C.FEAT_SCHWAR_BLITZ] = False


# ------------------
# ハイランダー
# ------------------
@func()
def check_hi_rounder_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HI_ROUNDER)
    ev.check_feat(C.FEAT_HI_ROUNDER)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hi_rounder_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_ROUNDER):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_HI_ROUNDER)


@func()
def finish_hi_rounder_feat(ev):
    if ev.feats_enable.get(C.FEAT_HI_ROUNDER):
        ev.use_feat_event(ev.feats[C.FEAT_HI_ROUNDER])


@func()
def use_hi_rounder_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_HI_ROUNDER):
        ev.feats_enable[C.FEAT_HI_ROUNDER] = False
        hps = []
        # 原版使用 duel.second_entrant（非 foe），照抄
        se = ev.duel.second_entrant()
        for i in range(len(se.hit_points)):
            if se.hit_points[i] > 0:
                hps.append(i)
        dmg = _pow(ev, C.FEAT_HI_ROUNDER)
        from .. import db as _db
        if _db.USE_REVIVE:
            # Revive 版：ATK 加值與固定傷害脫鉤（普通 ATK+5/傷害 3，Ex ATK+6/傷害 4）
            dmg = {426: 3, 428: 4}.get(ev.feats[C.FEAT_HI_ROUNDER], dmg)
        ev.attribute_party_damage(ev.foe, hps, dmg, C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_RANDOM)


# ------------------
# ブラッドレッティング
# ------------------
@func()
def check_blood_retting_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BLOOD_RETTING)
    ev.check_feat(C.FEAT_BLOOD_RETTING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_blood_retting_feat(ev):
    pass


@func()
def finish_blood_retting_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLOOD_RETTING):
        ev.use_feat_event(ev.feats[C.FEAT_BLOOD_RETTING])


@func()
def use_blood_retting_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLOOD_RETTING):
        if ev.duel.tmp_damage > 0 and ev.foe.tmp_power > 0:
            own = ev.cc.owner
            for i in range(len(own.hit_points)):
                if i != own.current_chara_card_no and own.hit_points[i] > 0:
                    own.party_healed_event(i, ev.duel.tmp_damage)
        ev.feats_enable[C.FEAT_BLOOD_RETTING] = False


# ------------------
# アキュパンクチャー
# ------------------
@func()
def check_acupuncture_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ACUPUNCTURE)
    ev.check_feat(C.FEAT_ACUPUNCTURE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_acupuncture_feat(ev):
    if ev.feats_enable.get(C.FEAT_ACUPUNCTURE):
        ev.use_feat_event(ev.feats[C.FEAT_ACUPUNCTURE])
        ev.feats_enable[C.FEAT_ACUPUNCTURE] = False
        fs = ev.foe.current_chara_card.status
        buffed = ev.set_state(fs[C.STATE_MOVE_DOWN], 1, 3)
        if buffed:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_MOVE_DOWN,
                             fs[C.STATE_MOVE_DOWN][0], fs[C.STATE_MOVE_DOWN][1])
        if _pow(ev, C.FEAT_ACUPUNCTURE) > 1:
            if ev.foe.direction == DIRECTION_STAY or ev.foe.direction == DIRECTION_CHARA_CHANGE:
                ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 2))
        if ev.foe.get_direction() == 0:
            ev.foe.set_direction(DIRECTION_PEND)


# ------------------
# ディセクション
# ------------------
@func()
def check_dissection_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DISSECTION)
    ev.check_feat(C.FEAT_DISSECTION)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_dissection_feat(ev):
    if ev.feats_enable.get(C.FEAT_DISSECTION):
        pass


@func()
def use_dissection_feat_guard(ev):
    if ev.feats_enable.get(C.FEAT_DISSECTION):
        ev.use_feat_event(ev.feats[C.FEAT_DISSECTION])
        if _pow(ev, C.FEAT_DISSECTION) > 1:
            if ev.duel.tmp_damage < 1:
                p = 2 if _pow(ev, C.FEAT_DISSECTION) == 2 else 4
                own = ev.cc.owner
                for i in range(len(own.hit_points)):
                    if i != own.current_chara_card_no and own.hit_points[i] > 0:
                        own.party_healed_event(i, p)


@func()
def use_dissection_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DISSECTION):
        if ev.duel.tmp_damage >= ev.cc.owner.hit_point():
            ev.owner.cards_max = ev.owner.cards_max + 1
        ev.feats_enable[C.FEAT_DISSECTION] = False


# ------------------
# ユーサネイジア
# ------------------
@func()
def check_euthanasia_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_EUTHANASIA)
    ev.check_feat(C.FEAT_EUTHANASIA)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_euthanasia_feat(ev):
    if ev.feats_enable.get(C.FEAT_EUTHANASIA):
        ev.cc.owner.tmp_power = 0


@func()
def finish_euthanasia_feat(ev):
    if ev.feats_enable.get(C.FEAT_EUTHANASIA):
        ev.use_feat_event(ev.feats[C.FEAT_EUTHANASIA])


@func()
def use_euthanasia_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_EUTHANASIA):
        fp = _pow(ev, C.FEAT_EUTHANASIA)
        p = 7 if fp == 3 else 3
        for st, pw in ((C.STATE_ATK_DOWN, p), (C.STATE_DEF_DOWN, p), (C.STATE_DEAD_COUNT, 1)):
            fs = ev.foe.current_chara_card.status
            buffed = ev.set_state(fs[st], pw, fp)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, st, fs[st][0], fs[st][1])
        ev.feats_enable[C.FEAT_EUTHANASIA] = False


# ------------------
# 憤怒の爪
# ------------------
@func()
def check_anger_nail_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ANGER_NAIL)
    ev.check_feat(C.FEAT_ANGER_NAIL)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_anger_nail_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_NAIL):
        ev.use_feat_event(ev.feats[C.FEAT_ANGER_NAIL])
        ev.feats_enable[C.FEAT_ANGER_NAIL] = False
        s = ev.cc.status[C.STATE_STIGMATA]
        if s[1] > 0:
            s[1] += _pow(ev, C.FEAT_ANGER_NAIL)
            if s[1] > 9:
                s[1] = 9
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, s[0], s[1])
        else:
            ev.set_state(s, 1, _pow(ev, C.FEAT_ANGER_NAIL))
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, s[0], s[1])


# ------------------
# 静謐な背中
# ------------------
@func()
def check_calm_back_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CALM_BACK)
    ev.check_feat(C.FEAT_CALM_BACK)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_calm_back_feat(ev):
    if ev.feats_enable.get(C.FEAT_CALM_BACK):
        pass


@func()
def finish_calm_back_feat(ev):
    if ev.feats_enable.get(C.FEAT_CALM_BACK):
        ev.use_feat_event(ev.feats[C.FEAT_CALM_BACK])


@func()
def use_calm_back_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CALM_BACK):
        s = ev.cc.status[C.STATE_STIGMATA]
        if s[1] > 0:
            fp = _pow(ev, C.FEAT_CALM_BACK)
            damage_bonus = fp if fp > 1 else 0
            ev.duel.tmp_damage += s[1] + damage_bonus
            s[1] -= 1
            if s[1] < 0:
                s[1] = 0
            ev.update_buff_event(True, C.STATE_STIGMATA, s[0])
        ev.feats_enable[C.FEAT_CALM_BACK] = False


# ------------------
# 慈悲の青眼
# ------------------
@func()
def check_blue_eyes_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BLUE_EYES)
    ev.check_feat(C.FEAT_BLUE_EYES)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_blue_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLUE_EYES):
        ev.cc.owner.tmp_power = 0


@func()
def finish_blue_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLUE_EYES):
        ev.use_feat_event(ev.feats[C.FEAT_BLUE_EYES])
        stigma = _pow(ev, C.FEAT_BLUE_EYES)
        if stigma == 3 and ev.owner.get_battle_table_point(SWD) < 8:
            stigma -= 1
        s = ev.cc.status[C.STATE_STIGMATA]
        if s[1] > 0:
            s[1] += stigma
            if s[1] > 9:
                s[1] = 9
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, s[0], s[1])
        else:
            ev.set_state(s, 1, stigma)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STIGMATA, s[0], s[1])
        heal_pt = _pow(ev, C.FEAT_BLUE_EYES)
        if heal_pt == 3 and ev.owner.get_battle_table_point(SWD) < 8:
            heal_pt -= 1
        ev.owner.healed_event(heal_pt)
        ev.feats_enable[C.FEAT_BLUE_EYES] = False


# ------------------
# 戦慄の狼牙
# ------------------
@func()
def check_wolf_fang_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_WOLF_FANG)
    ev.check_feat(C.FEAT_WOLF_FANG)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_wolf_fang_feat(ev):
    if ev.feats_enable.get(C.FEAT_WOLF_FANG):
        pass


@func()
def finish_wolf_fang_feat(ev):
    if ev.feats_enable.get(C.FEAT_WOLF_FANG):
        ev.use_feat_event(ev.feats[C.FEAT_WOLF_FANG])
        stigma_pow = ev.cc.status[C.STATE_STIGMATA][1]
        fp = _pow(ev, C.FEAT_WOLF_FANG)
        if fp > 1 and stigma_pow > 0:
            stigma_pow += fp
        dmg = ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, stigma_pow)
        ev.owner.healed_event(stigma_pow)
        ev.foe.damaged_event(dmg)
        ev.owner.cured_event()
        ev.foe.cured_event()
        ev.feats_enable[C.FEAT_WOLF_FANG] = False


# ------------------
# 葉隠れ
# ------------------
@func()
def check_hagakure_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HAGAKURE)
    ev.check_feat(C.FEAT_HAGAKURE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hagakure_feat(ev):
    pass


@func()
def finish_hagakure_feat(ev):
    if ev.feats_enable.get(C.FEAT_HAGAKURE):
        ev.use_feat_event(ev.feats[C.FEAT_HAGAKURE])


@func()
def use_hagakure_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HAGAKURE):
        if ev.duel.tmp_damage > 0:
            if _pow(ev, C.FEAT_HAGAKURE) > 0:
                ev.duel.tmp_damage = (ev.duel.tmp_damage + 1) // 2
            else:
                ev.duel.tmp_damage = ev.duel.tmp_damage // 2
        ev.feats_enable[C.FEAT_HAGAKURE] = False


# ------------------
# 烈風
# ------------------
@func()
def check_reppu_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_REPPU)
    ev.check_feat(C.FEAT_REPPU)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_reppu_feat(ev):
    if ev.feats_enable.get(C.FEAT_REPPU):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_REPPU)


@func()
def finish_reppu_feat(ev):
    if ev.feats_enable.get(C.FEAT_REPPU):
        ev.foe.set_direction(DIRECTION_CHARA_CHANGE)


@func()
def finish_effect_reppu_feat(ev):
    if ev.feats_enable.get(C.FEAT_REPPU):
        ev.use_feat_event(ev.feats[C.FEAT_REPPU])
        ret = []
        for i in range(len(ev.foe.hit_points)):
            if ev.foe.hit_points[i] > 0 and ev.foe.current_chara_card_no != i:
                ret.append(i)
        # Ruby: rand(0) は Float を返し、空配列[Float] は nil
        idx = int(ev.rand(len(ret)))
        ev.foe.chara_change_index = ret[idx] if idx < len(ret) else None


@func()
def finish_change_reppu_feat(ev):
    if ev.feats_enable.get(C.FEAT_REPPU):
        pass


@func()
def finish_turn_reppu_feat(ev):
    if ev.feats_enable.get(C.FEAT_REPPU):
        ev.feats_enable[C.FEAT_REPPU] = False


# ------------------
# 燕飛
# ------------------
@func()
def check_enpi_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ENPI)
    ev.check_feat(C.FEAT_ENPI)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_enpi_feat(ev):
    if ev.feats_enable.get(C.FEAT_ENPI):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_ENPI)


@func()
def finish_enpi_feat(ev):
    if ev.feats_enable.get(C.FEAT_ENPI):
        ev.use_feat_event(ev.feats[C.FEAT_ENPI])


@func()
def use_enpi_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ENPI):
        fp = _pow(ev, C.FEAT_ENPI)
        fcc = ev.foe.current_chara_card
        from .. import db as _db
        ex_margin = 2 if _db.USE_REVIVE else 3      # Revive 版：Ex 為「最大值-2 以上」
        if (fcc.hp == ev.foe.hit_point() and fp < 7) or \
                (fcc.hp - ex_margin <= ev.foe.hit_point() and fp >= 7):
            rec_damage = ev.duel.tmp_damage
            rec_dice_heads_atk = ev.duel.tmp_dice_heads_atk
            rec_dice_heads_def = ev.duel.tmp_dice_heads_def
            ev.cc.owner.dice_roll_event(ev.duel.battle_result())
            ev.duel.tmp_damage += rec_damage
            ev.duel.tmp_dice_heads_atk += rec_dice_heads_atk
            ev.duel.tmp_dice_heads_def += rec_dice_heads_def
        ev.feats_enable[C.FEAT_ENPI] = False


# ------------------
# 三日月
# ------------------
@func()
def check_mikazuki_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MIKAZUKI)
    ev.check_feat(C.FEAT_MIKAZUKI)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_mikazuki_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIKAZUKI):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_MIKAZUKI)


EX_MIKAZUKI_STATE_LIST = [
    C.STATE_ATK_UP,
    C.STATE_DEF_UP,
    C.STATE_MOVE_UP,
    C.STATE_UNDEAD,
    C.STATE_CHAOS,
    C.STATE_STIGMATA,
    C.STATE_STICK,
]


@func()
def finish_mikazuki_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIKAZUKI):
        ev.use_feat_event(ev.feats[C.FEAT_MIKAZUKI])
        fs = ev.foe.current_chara_card.status
        for i in range(len(fs)):
            if _pow(ev, C.FEAT_MIKAZUKI) == 10:
                if i not in EX_MIKAZUKI_STATE_LIST:
                    continue
            if fs[i][1] > 0 and i != C.STATE_CONTROL:
                ev.cc.status[i][0] = fs[i][0]
                ev.cc.status[i][1] = fs[i][1]
                ev.on_buff_event(True, ev.owner.current_chara_card_no, i, ev.cc.status[i][0],
                                 ev.cc.status[i][1])
            if _pow(ev, C.FEAT_MIKAZUKI) == 10:
                ev.foe.current_chara_card.status[i][1] = 0
                ev.off_buff_event(False, ev.foe.current_chara_card_no, i,
                                  ev.foe.current_chara_card.status[i][0])
        if _pow(ev, C.FEAT_MIKAZUKI) != 10:
            ev.foe.cured_event()
        ev.feats_enable[C.FEAT_MIKAZUKI] = False


# ------------------
# カサブランカの風
# ------------------
@func()
def check_casablanca_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CASABLANCA)
    ev.check_feat(C.FEAT_CASABLANCA)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_casablanca_feat(ev):
    if ev.feats_enable.get(C.FEAT_CASABLANCA):
        ev.use_feat_event(ev.feats[C.FEAT_CASABLANCA])
        ev.feats_enable[C.FEAT_CASABLANCA] = False
        from .. import db as _db
        if _db.USE_REVIVE and ev.feats[C.FEAT_CASABLANCA] == 598:
            mov_up = 2                          # Revive 版「魂之行進」Lv3：固定 MOV+2（3 回合）
            up_turn = 3
        else:
            mov_up = ev.rand(_pow(ev, C.FEAT_CASABLANCA)) + 1
            up_turn = 4 if _pow(ev, C.FEAT_CASABLANCA) > 1 else 3
        s = ev.cc.status[C.STATE_MOVE_UP]
        if s[1] > 0:
            ev.set_state(s, s[0] + mov_up, up_turn)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_MOVE_UP, s[0], s[1])
        else:
            ev.set_state(s, mov_up, up_turn)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_MOVE_UP, s[0], s[1])


# ------------------
# ローデシアの海
# ------------------
@func()
def check_rhodesia_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RHODESIA)
    ev.check_feat(C.FEAT_RHODESIA)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_rhodesia_feat(ev):
    if ev.feats_enable.get(C.FEAT_RHODESIA):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_RHODESIA)


@func()
def finish_rhodesia_feat(ev):
    if ev.feats_enable.get(C.FEAT_RHODESIA):
        ev.use_feat_event(ev.feats[C.FEAT_RHODESIA])


@func()
def use_rhodesia_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RHODESIA):
        if ev.duel.tmp_damage > 0:
            r = ev.rand(100)
            ref = 43 if _pow(ev, C.FEAT_RHODESIA) > 8 else 33
            if r < ref:
                ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_RHODESIA] = False


# ------------------
# マドリプールの雑踏
# ------------------
@func()
def check_madripool_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MADRIPOOL)
    ev.check_feat(C.FEAT_MADRIPOOL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_madripool_feat(ev):
    pass


@func()
def finish_madripool_feat(ev):
    if ev.feats_enable.get(C.FEAT_MADRIPOOL):
        ev.feats_enable[C.FEAT_MADRIPOOL] = False
        ev.use_feat_event(ev.feats[C.FEAT_MADRIPOOL])
        hps = ev.get_hps(ev.foe)
        fp = _pow(ev, C.FEAT_MADRIPOOL)
        if fp == 99:
            ev.attribute_party_damage(ev.foe, hps, 1, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM, 2)
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe),
                                      1 + (ev.cc.status[C.STATE_MOVE_UP][0] // 3),
                                      C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
        else:
            if len(hps) > 0:
                ev.attribute_party_damage(ev.foe, hps, 1, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM, fp)


# ------------------
# エイジャの曙光
# ------------------
@func()
def check_asia_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ASIA)
    ev.check_feat(C.FEAT_ASIA)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_asia_feat(ev):
    pass


@func()
def finish_asia_feat(ev):
    if ev.feats_enable.get(C.FEAT_ASIA):
        ev.feats_enable[C.FEAT_ASIA] = False
        ev.use_feat_event(ev.feats[C.FEAT_ASIA])
        hps = [i for i, v in enumerate(ev.foe.hit_points) if v > 0]
        if len(hps) > 0:
            ev.attribute_party_damage(ev.foe, hps, _pow(ev, C.FEAT_ASIA), C.ATTRIBUTE_CONSTANT,
                                      C.TARGET_TYPE_ALL)
        from .. import db as _db
        if _db.USE_REVIVE and ev.feats[C.FEAT_ASIA] == 480:
            # Revive 版 Ex：對手「暈眩」(1 回合)。說明中「捨棄手牌／捨棄的牌回到手中」語意不明，尚未實作。
            if ev.foe.hit_point() > 0 and not ev.instant_kill_guard_q(ev.foe):
                fs = ev.foe.current_chara_card.status
                if ev.set_state(fs[C.STATE_STOP], 1, 1):
                    ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_STOP,
                                     fs[C.STATE_STOP][0], fs[C.STATE_STOP][1])


# ------------------
# デモニック
# ------------------
@func()
def check_demonic_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DEMONIC)
    ev.check_feat(C.FEAT_DEMONIC)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_demonic_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEMONIC):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_DEMONIC)


@func()
def finish_demonic_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEMONIC):
        ev.use_feat_event(ev.feats[C.FEAT_DEMONIC])


@func()
def use_demonic_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEMONIC):
        ev.foe.cured_event()
        ev.feats_enable[C.FEAT_DEMONIC] = False


# ------------------
# 残像剣
# ------------------
@func()
def check_shadow_sword_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SHADOW_SWORD)
    ev.check_feat(C.FEAT_SHADOW_SWORD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_shadow_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_SWORD):
        if _pow(ev, C.FEAT_SHADOW_SWORD) == 1:
            ev.cc.owner.tmp_power = 0


@func()
def finish_shadow_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_SWORD):
        ev.feats_enable[C.FEAT_SHADOW_SWORD] = False
        ev.use_feat_event(ev.feats[C.FEAT_SHADOW_SWORD])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_HALF, ev.foe))
        if _pow(ev, C.FEAT_SHADOW_SWORD) == 3:
            n = _pow(ev, C.FEAT_SHADOW_SWORD)
            for ent in (ev.cc.owner, ev.foe):
                cards = ev.duel.deck.draw_cards_event(n)
                for c in cards:
                    ent.dealed_event(c)
                ent.special_dealed_event(cards)
