"""Batch 14: chara_card.rb 15045-16174（feat 230-258：ChrNum〜Ex呪剣）。"""
from ..card import SWD
from .. import db as _db
from ..db import Feat
from ..entrant import DIRECTION_PEND, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# chara_card.rb 557-558
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True

PRIME_TURNS = [2, 3, 5, 7, 11, 13, 17]


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _buff_foe(ev, state_no, buffed):
    if buffed:
        st = ev.foe.current_chara_card.status[state_no]
        ev.on_buff_event(False, ev.foe.current_chara_card_no, state_no, st[0], st[1])


def _buff_self_cc(ev, state_no):
    st = ev.cc.status[state_no]
    ev.on_buff_event(True, ev.owner.current_chara_card_no, state_no, st[0], st[1])


def _add_foe_curse(ev, add_pt):
    fs = ev.foe.current_chara_card.status[C.STATE_CURSE]
    if fs[1] > 0:
        buffed = ev.set_state(fs, 1, fs[1] + add_pt)
    else:
        buffed = ev.set_state(fs, 1, add_pt)
    _buff_foe(ev, C.STATE_CURSE, buffed)


# ------------------ ChrNum
@func()
def check_chr_num_feat(ev):
    _check(ev, C.FEAT_CHR_NUM)


@func()
def use_chr_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHR_NUM):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CHR_NUM)


# chara_card.rb: DRAIN_STATE_SET
DRAIN_STATE_SET = [[C.STATE_ATK_UP, C.STATE_ATK_DOWN, 3],
                   [C.STATE_DEF_UP, C.STATE_DEF_DOWN, 3],
                   [C.STATE_MOVE_UP, C.STATE_MOVE_DOWN, 1]]


@func()
def finish_chr_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_CHR_NUM):
        ev.feats_enable[C.FEAT_CHR_NUM] = False
        ds = DRAIN_STATE_SET[ev.rand(3)]
        ev.use_feat_event(ev.feats[C.FEAT_CHR_NUM])
        os_ = ev.owner.current_chara_card.status[ds[0]]
        ev.set_state(os_, ds[2], 5)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, ds[0], os_[0], os_[1])
        buffed = ev.set_state(ev.foe.current_chara_card.status[ds[1]], ds[2], 5)
        _buff_foe(ev, ds[1], buffed)


# ------------------ WilNum
@func()
def check_wil_num_feat(ev):
    _check(ev, C.FEAT_WIL_NUM)


@func()
def use_wil_num_feat(ev):
    pass


# chara_card.rb: POWER_UP_STATE_SET
POWER_UP_STATE_SET = [C.STATE_ATK_UP, C.STATE_ATK_DOWN, C.STATE_DEF_UP, C.STATE_DEF_DOWN,
                      C.STATE_MOVE_UP, C.STATE_MOVE_DOWN]


_WIL_NUM_UP_STATES = (C.STATE_ATK_UP, C.STATE_DEF_UP, C.STATE_MOVE_UP)


@func()
def finish_wil_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_WIL_NUM):
        ev.feats_enable[C.FEAT_WIL_NUM] = False
        ev.use_feat_event(ev.feats[C.FEAT_WIL_NUM])
        ev.duel.second_entrant().damaged_event(
            ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, _pow(ev, C.FEAT_WIL_NUM)))
        # Revive 版 Ex Wil-846(783)：只強化自己的「上昇」與對手的「下降」狀態
        rv_ex = _db.USE_REVIVE and ev.feats[C.FEAT_WIL_NUM] == 783
        for p in POWER_UP_STATE_SET:
            os_ = ev.owner.current_chara_card.status[p]
            if os_[1] > 0 and not (rv_ex and p not in _WIL_NUM_UP_STATES):
                ev.set_state(os_, 9, os_[1])
                ev.on_buff_event(True, ev.owner.current_chara_card_no, p, os_[0], os_[1])
            fs = ev.foe.current_chara_card.status[p]
            if fs[1] > 0 and not (rv_ex and p in _WIL_NUM_UP_STATES):
                buffed = ev.set_state(fs, 9, fs[1])
                _buff_foe(ev, p, buffed)


# ------------------ クトネシリカ
@func()
def check_kutunesirka_feat(ev):
    _check(ev, C.FEAT_KUTUNESIRKA)


@func()
def use_kutunesirka_feat(ev):
    if ev.feats_enable.get(C.FEAT_KUTUNESIRKA):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_KUTUNESIRKA)


@func()
def finish_kutunesirka_feat(ev):
    if ev.feats_enable.get(C.FEAT_KUTUNESIRKA):
        ev.use_feat_event(ev.feats[C.FEAT_KUTUNESIRKA])


@func()
def use_kutunesirka_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_KUTUNESIRKA):
        turn = 5 if _pow(ev, C.FEAT_KUTUNESIRKA) > 6 else 3
        buffed = ev.set_state(ev.foe.current_chara_card.status[C.STATE_BIND], 1, turn)
        _buff_foe(ev, C.STATE_BIND, buffed)
        ev.feats_enable[C.FEAT_KUTUNESIRKA] = False


# ------------------ ヘルメスの靴
# NOTE: check_feet_of_hermes_feat is in this batch's line range (chara_card.rb 15186, indented with
# 2 spaces so batches.json missed it); translated here because nothing else defines it.
@func()
def check_feet_of_hermes_feat(ev):
    _check(ev, C.FEAT_FEET_OF_HERMES)


@func()
def use_feet_of_hermes_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEET_OF_HERMES):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_FEET_OF_HERMES)


@func()
def use_feet_of_hermes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FEET_OF_HERMES):
        ev.use_feat_event(ev.feats[C.FEAT_FEET_OF_HERMES])
        ev.feats_enable[C.FEAT_FEET_OF_HERMES] = False
        if _pow(ev, C.FEAT_FEET_OF_HERMES) == 9 and ev.foe.current_chara_card.status[C.STATE_BIND][1] > 0:
            ev.foe.current_chara_card.status[C.STATE_BIND][0] += 1
        ev.cc.owner.move_action(-3)
        ev.cc.foe.move_action(-3)
        if _pow(ev, C.FEAT_FEET_OF_HERMES) == 9 and ev.foe.current_chara_card.status[C.STATE_BIND][1] > 0:
            ev.foe.current_chara_card.status[C.STATE_BIND][0] -= 1


# ------------------ イージスの翼
@func()
def check_aegis_wing_feat(ev):
    _check(ev, C.FEAT_AEGIS_WING)


@func()
def use_aegis_wing_feat(ev):
    if ev.feats_enable.get(C.FEAT_AEGIS_WING):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_AEGIS_WING)


@func()
def finish_aegis_wing_feat(ev):
    if ev.feats_enable.get(C.FEAT_AEGIS_WING):
        ev.use_feat_event(ev.feats[C.FEAT_AEGIS_WING])


@func()
def use_aegis_wing_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_AEGIS_WING):
        ev.cc.owner.move_action(2)
        ev.cc.foe.move_action(2)
        if ev.duel.tmp_damage < 1:
            heal_pt = 2 if _pow(ev, C.FEAT_AEGIS_WING) == 9 else 1
            ev.cc.owner.healed_event(heal_pt)
        ev.feats_enable[C.FEAT_AEGIS_WING] = False


# ------------------ クラウ・ソラウ
@func()
def check_claiomh_solais_feat(ev):
    _check(ev, C.FEAT_CLAIOMH_SOLAIS)


@func()
def use_claiomh_solais_feat(ev):
    if ev.feats_enable.get(C.FEAT_CLAIOMH_SOLAIS):
        p = _pow(ev, C.FEAT_CLAIOMH_SOLAIS)
        p += (_pow(ev, C.FEAT_CLAIOMH_SOLAIS) // 8 + 4) * ev.cc.owner.get_type_table_count(SWD)
        # Revive 版 Ex渦騎劍閃(825)：對手「咒縛」狀態時，每張劍卡再 +1
        if (_db.USE_REVIVE and ev.feats[C.FEAT_CLAIOMH_SOLAIS] == 825
                and ev.foe.current_chara_card.status[C.STATE_BIND][1] > 0):
            p += ev.cc.owner.get_type_table_count(SWD)
        ev.cc.owner.tmp_power += p


@func()
def finish_claiomh_solais_feat(ev):
    if ev.feats_enable.get(C.FEAT_CLAIOMH_SOLAIS):
        ev.feats_enable[C.FEAT_CLAIOMH_SOLAIS] = False
        ev.use_feat_event(ev.feats[C.FEAT_CLAIOMH_SOLAIS])


# ------------------ 細胞変異
@func()
def check_mutation_feat(ev):
    _check(ev, C.FEAT_MUTATION, POINT_CHECK_MOVE)


@func()
def use_mutation_feat(ev):
    if ev.feats_enable.get(C.FEAT_MUTATION):
        p = _pow(ev, C.FEAT_MUTATION)
        if p > 2:
            p = 2
        ev.cc.owner.tmp_power += p


@func()
def finish_mutation_feat(ev):
    if ev.feats_enable.get(C.FEAT_MUTATION):
        p = _pow(ev, C.FEAT_MUTATION)
        if p > 2:
            p = 2
        ev.cc.owner.tmp_power += p
        ev.owner.mp_calc_resolve()
        ev.foe.mp_calc_resolve()


@func()
def finish_effect_mutation_feat(ev):
    if ev.feats_enable.get(C.FEAT_MUTATION):
        ev.use_feat_event(ev.feats[C.FEAT_MUTATION])
        rand_num = 1 + ev.rand(2)
        if _pow(ev, C.FEAT_MUTATION) > 2:
            rand_num = 2
        ev.feats_enable[C.FEAT_MUTATION] = False
        st = ev.cc.status[C.STATE_STATE_DOWN]
        if st[1] > 0:
            st[1] += rand_num
            if st[1] > 9:
                st[1] = 9
            _buff_self_cc(ev, C.STATE_STATE_DOWN)
        else:
            ev.set_state(st, 1, rand_num)
            _buff_self_cc(ev, C.STATE_STATE_DOWN)


# ------------------ 指嗾する仔
@func()
def check_rampancy_feat(ev):
    _check(ev, C.FEAT_RAMPANCY)


@func()
def use_rampancy_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RAMPANCY):
        ev.use_feat_event(ev.feats[C.FEAT_RAMPANCY])


@func()
def finish_rampancy_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAMPANCY):
        dmg = ev.owner.current_hit_point_max() - ev.duel.tmp_dice_heads_atk
        if dmg < 0:
            dmg = 0
        if ev.cc.status[C.STATE_UNDEAD][1] > 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe,
                                                     (dmg + _pow(ev, C.FEAT_RAMPANCY)) // 2))
        else:
            ev.duel.tmp_damage = dmg if ev.foe.tmp_power > 0 else ev.owner.hit_point() - 1
        ev.feats_enable[C.FEAT_RAMPANCY] = False


# ------------------ 魂魄の贄
@func()
def check_sacrifice_of_soul_feat(ev):
    _check(ev, C.FEAT_SACRIFICE_OF_SOUL)


@func()
def use_sacrifice_of_soul_feat(ev):
    if ev.feats_enable.get(C.FEAT_SACRIFICE_OF_SOUL):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SACRIFICE_OF_SOUL)


@func()
def use_sacrifice_of_soul_feat_heal(ev):
    if ev.feats_enable.get(C.FEAT_SACRIFICE_OF_SOUL):
        if ev.cc.status[C.STATE_UNDEAD][1] < 1:
            ev.cc.owner.healed_event(2)


@func()
def use_sacrifice_of_soul_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SACRIFICE_OF_SOUL):
        ev.use_feat_event(ev.feats[C.FEAT_SACRIFICE_OF_SOUL])
        ev.duel.tmp_damage = ev.attribute_damage(C.ATTRIBUTE_DIFF, ev.foe, ev.duel.tmp_dice_heads_atk * 2)
        down_point = ev.cc.status[C.STATE_STATE_DOWN][1]

        rand_num = ev.rand(100)
        if rand_num < down_point * 10:
            ev.cc.status[C.STATE_STATE_DOWN][1] = 0
            ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STATE_DOWN,
                              ev.cc.status[C.STATE_STATE_DOWN][0])
            fs = ev.foe.current_chara_card.status[C.STATE_STATE_DOWN]
            if fs[1] > 0:
                buffed = ev.set_state(fs, 1, fs[1] + down_point)
            else:
                buffed = ev.set_state(fs, 1, down_point)
            _buff_foe(ev, C.STATE_STATE_DOWN, buffed)

        ev.feats_enable[C.FEAT_SACRIFICE_OF_SOUL] = False


# ------------------ 銀の弾丸
@func()
def check_silver_bullet_feat(ev):
    _check(ev, C.FEAT_SILVER_BULLET)


@func()
def finish_silver_bullet_feat(ev):
    if ev.feats_enable.get(C.FEAT_SILVER_BULLET):
        ev.feats_enable[C.FEAT_SILVER_BULLET] = False
        ev.use_feat_event(ev.feats[C.FEAT_SILVER_BULLET])
        dmg = 3
        # Revive 版 Ex哀切的殘光(837)：已在「不死」狀態時，此效果不會使自己的 HP 歸 0
        if (_db.USE_REVIVE and ev.feats[C.FEAT_SILVER_BULLET] == 837
                and ev.cc.status[C.STATE_UNDEAD][1] > 0):
            dmg = max(0, min(3, ev.owner.hit_point() - 1))
        if dmg > 0:
            ev.owner.damaged_event(dmg, IS_NOT_HOSTILE_DAMAGE)
        ev.set_state(ev.cc.status[C.STATE_UNDEAD], 1, _pow(ev, C.FEAT_SILVER_BULLET))
        _buff_self_cc(ev, C.STATE_UNDEAD)


# ------------------ かぼちゃ落とし
@func()
def check_pumpkin_drop_feat(ev):
    _check(ev, C.FEAT_PUMPKIN_DROP)


@func()
def use_pumpkin_drop_feat(ev):
    if ev.feats_enable.get(C.FEAT_PUMPKIN_DROP):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_PUMPKIN_DROP)
        if ev.duel.turn in PRIME_TURNS:
            ev.cc.owner.tmp_power += ev.duel.turn


@func()
def finish_pumpkin_drop_feat(ev):
    if ev.feats_enable.get(C.FEAT_PUMPKIN_DROP):
        ev.use_feat_event(ev.feats[C.FEAT_PUMPKIN_DROP])


@func()
def use_pumpkin_drop_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PUMPKIN_DROP):
        duel = ev.duel
        actuated = duel.turn in PRIME_TURNS and duel.tmp_damage > 0
        if actuated:
            se_hp = duel.second_entrant().current_hit_point()
            base = se_hp if se_hp < duel.tmp_damage else duel.tmp_damage
            ev.pumpkin_drop_const_damage = (base + 1) // 2
        else:
            ev.pumpkin_drop_const_damage = 0


@func()
def use_pumpkin_drop_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_PUMPKIN_DROP):
        if ev.pumpkin_drop_const_damage > 0:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), ev.pumpkin_drop_const_damage,
                                      C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        ev.feats_enable[C.FEAT_PUMPKIN_DROP] = False


# ------------------ 彷徨う羽(ドリームステッキ)
@func()
def check_wandering_feather_feat(ev):
    _check(ev, C.FEAT_WANDERING_FEATHER)


@func()
def use_wandering_feather_feat(ev):
    if ev.feats_enable.get(C.FEAT_WANDERING_FEATHER):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_WANDERING_FEATHER)


@func()
def finish_wandering_feather_feat(ev):
    if ev.feats_enable.get(C.FEAT_WANDERING_FEATHER):
        if ev.duel.tmp_damage < 1:
            pw = _pow(ev, C.FEAT_WANDERING_FEATHER)
            down_point = 3 if pw < 5 else pw
            buffed = ev.set_state(ev.foe.current_chara_card.status[C.STATE_DEF_DOWN], down_point, 3)
            _buff_foe(ev, C.STATE_DEF_DOWN, buffed)
        ev.feats_enable[C.FEAT_WANDERING_FEATHER] = False


_DREAM_STICK_MESS = {2: "DREAM_STICK_X2", 3: "DREAM_STICK_X3", 4: "DREAM_STICK_X4", 6: "DREAM_STICK_X6"}


@func()
def cutin_wandering_feather_feat(ev):
    if ev.feats_enable.get(C.FEAT_WANDERING_FEATHER):
        ev.use_feat_event(ev.feats[C.FEAT_WANDERING_FEATHER])
        rand_num = ev.rand(100)
        multi_num = 1
        if rand_num < _pow(ev, C.FEAT_WANDERING_FEATHER) * 2:
            multi_num = 4
        elif rand_num < _pow(ev, C.FEAT_WANDERING_FEATHER) * 8:
            multi_num = 2
        ev.owner.tmp_power *= multi_num
        if multi_num in _DREAM_STICK_MESS:
            ev.owner.special_message_event(_DREAM_STICK_MESS[multi_num])


# ------------------ ひつじ数え歌
@func()
def check_sheep_song_feat(ev):
    _check(ev, C.FEAT_SHEEP_SONG)


@func()
def use_sheep_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHEEP_SONG):
        ev.cc.owner.tmp_power += 0 if _pow(ev, C.FEAT_SHEEP_SONG) < 5 else 3


_WANDERING_FEATHER_MESS = {0: "WANDERING_FEATHER_0", 2: "WANDERING_FEATHER_1D2",
                           3: "WANDERING_FEATHER_1D3", 4: "WANDERING_FEATHER_2D3"}


@func()
def finish_sheep_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHEEP_SONG):
        pw = _pow(ev, C.FEAT_SHEEP_SONG)
        ev.cc.owner.healed_event((pw + 1) // 3)
        ev.use_feat_event(ev.feats[C.FEAT_SHEEP_SONG])
        duel, foe, owner = ev.duel, ev.foe, ev.owner
        rand_num = ev.rand(100)
        div_num = 1
        if rand_num < pw * 2:
            div_num = 0
            duel.bp[duel.initi[0]] = 0
            foe.tmp_power = 0
            if pw > 4:
                if _db.USE_REVIVE:
                    owner.healed_event(3)       # Revive 版 Ex徬徨夢羽：改為回復 HP3（原版為完全回復）
                else:
                    owner.healed_event(owner.current_hit_point_max() - owner.hit_point())
        elif rand_num < pw * 8:
            div_num = 2 if pw < 5 else 3
            foe.tmp_power = foe.tmp_power // div_num
            duel.bp[duel.initi[0]] = foe.tmp_power
        else:
            div_num = 4
            foe.tmp_power = foe.tmp_power * 2 // 3
            duel.bp[duel.initi[0]] = foe.tmp_power
        if div_num in _WANDERING_FEATHER_MESS:
            owner.special_message_event(_WANDERING_FEATHER_MESS[div_num])
        ev.feats_enable[C.FEAT_SHEEP_SONG] = False


# ------------------ オヴェリャの夢
@func()
def check_dream_of_ovuerya_feat(ev):
    _check(ev, C.FEAT_DREAM_OF_OVUERYA, POINT_CHECK_MOVE)


@func()
def finish_dream_of_ovuerya_feat(ev):
    if ev.feats_enable.get(C.FEAT_DREAM_OF_OVUERYA):
        ev.use_feat_event(ev.feats[C.FEAT_DREAM_OF_OVUERYA])
        ev.feats_enable[C.FEAT_DREAM_OF_OVUERYA] = False
        draw_card_num = 4 if ev.owner.hit_point() >= _pow(ev, C.FEAT_DREAM_OF_OVUERYA) else 2
        if _db.USE_REVIVE and ev.feats[C.FEAT_DREAM_OF_OVUERYA] == 847:
            # Revive 版 Ex綿羊幻夢：抽「提出卡牌數」張（最多 4），HP 在 pow 以上時再多抽 2 張
            draw_card_num = min(len(ev.cc.owner.table), 4)
            if ev.owner.hit_point() >= _pow(ev, C.FEAT_DREAM_OF_OVUERYA):
                draw_card_num += 2
        cards = ev.duel.deck.draw_cards_event(draw_card_num)
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)
        ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)


# ------------------ メリーズシープ
@func()
def check_marys_sheep_feat(ev):
    _check(ev, C.FEAT_MARYS_SHEEP)


@func()
def use_marys_sheep_feat(ev):
    if ev.feats_enable.get(C.FEAT_MARYS_SHEEP):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_MARYS_SHEEP)


@func()
def finish_marys_sheep_feat(ev):
    if ev.feats_enable.get(C.FEAT_MARYS_SHEEP):
        ev.use_feat_event(ev.feats[C.FEAT_MARYS_SHEEP])


@func()
def use_marys_sheep_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MARYS_SHEEP):
        damage_point = 4 if ev.owner.hit_point() < 3 else 1
        if _pow(ev, C.FEAT_MARYS_SHEEP) > 4:
            damage_point += 1
        ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), damage_point, C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_ALL)
        ev.feats_enable[C.FEAT_MARYS_SHEEP] = False


# ------------------ 光り輝く邪眼
@func()
def check_evil_eye_feat(ev):
    _check(ev, C.FEAT_EVIL_EYE)


@func()
def use_evil_eye_feat(ev):
    if ev.feats_enable.get(C.FEAT_EVIL_EYE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_EVIL_EYE)


@func()
def finish_evil_eye_feat(ev):
    if ev.feats_enable.get(C.FEAT_EVIL_EYE):
        ev.use_feat_event(ev.feats[C.FEAT_EVIL_EYE])
        if _pow(ev, C.FEAT_EVIL_EYE) > 5:
            _add_foe_curse(ev, 1)


@func()
def use_evil_eye_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_EVIL_EYE):
        if ev.duel.tmp_damage > 0:
            add_pt = 2 if _pow(ev, C.FEAT_EVIL_EYE) == 9 else 1
            _add_foe_curse(ev, add_pt)
        ev.feats_enable[C.FEAT_EVIL_EYE] = False


# ------------------ 超越者の邪法
@func()
def check_black_arts_feat(ev):
    _check(ev, C.FEAT_BLACK_ARTS, POINT_CHECK_MOVE)


@func()
def finish_black_arts_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLACK_ARTS):
        ev.use_feat_event(ev.feats[C.FEAT_BLACK_ARTS])
        ev.feats_enable[C.FEAT_BLACK_ARTS] = False

        ev.set_state(ev.cc.status[C.STATE_DEF_UP], _pow(ev, C.FEAT_BLACK_ARTS), 3)
        _buff_self_cc(ev, C.STATE_DEF_UP)

        _add_foe_curse(ev, 1)

        alpha = 10 if _pow(ev, C.FEAT_BLACK_ARTS) == 7 else 5
        # Revive 版 Ex超越者的邪法(858) 的 pow 由 7 改為 6，改以 feat id 判斷 Ex
        # （不能用 pow >= 6：非 Ex 的 1716 pow 也是 6）
        if _db.USE_REVIVE and ev.feats[C.FEAT_BLACK_ARTS] == 858:
            alpha = 10
        rand_num = ev.rand(100)
        if ev.foe.direction == 3:
            if rand_num < 50 + alpha * ev.foe.current_chara_card.status[C.STATE_CURSE][1]:
                ev.foe.set_direction(DIRECTION_PEND)


# ------------------ 冒涜する呪詛
@func()
def check_blasphemy_curse_feat(ev):
    _check(ev, C.FEAT_BLASPHEMY_CURSE)


@func()
def use_blasphemy_curse_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLASPHEMY_CURSE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_BLASPHEMY_CURSE)


@func()
def finish_blasphemy_curse_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLASPHEMY_CURSE):
        ev.use_feat_event(ev.feats[C.FEAT_BLASPHEMY_CURSE])


@func()
def use_blasphemy_curse_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLASPHEMY_CURSE):
        pow_ = ev.foe.current_chara_card.status[C.STATE_CURSE][1]
        if pow_ > 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, pow_))
            ev.owner.healed_event(pow_)
            fs = ev.foe.current_chara_card.status[C.STATE_CURSE]
            if _db.USE_REVIVE and ev.feats[C.FEAT_BLASPHEMY_CURSE] == 861 and pow_ > 2:
                # Revive 版 Ex冒瀆的詛咒：「詛咒」只減少 2（原版為解除）
                fs[1] = pow_ - 2
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_CURSE, fs[0], fs[1])
            else:
                fs[1] = 0
                ev.off_buff_event(False, ev.foe.current_chara_card_no, C.STATE_CURSE, fs[0])
        ev.feats_enable[C.FEAT_BLASPHEMY_CURSE] = False


# ------------------ 終焉の果て
@func()
def check_end_of_end_feat(ev):
    _check(ev, C.FEAT_END_OF_END)


@func()
def use_end_of_end_feat(ev):
    if ev.feats_enable.get(C.FEAT_END_OF_END):
        mult = 5
        # Revive 版 Ex終焉之果(864)：說明為詛咒數量 ×6（原版程式不分等級一律 ×5）
        if _db.USE_REVIVE and ev.feats[C.FEAT_END_OF_END] == 864:
            mult = 6
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_END_OF_END) + \
            ev.foe.current_chara_card.status[C.STATE_CURSE][1] * mult


@func()
def finish_end_of_end_feat(ev):
    if ev.feats_enable.get(C.FEAT_END_OF_END):
        ev.use_feat_event(ev.feats[C.FEAT_END_OF_END])


@func()
def use_end_of_end_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_END_OF_END):
        ev.feats_enable[C.FEAT_END_OF_END] = False


# ------------------ 玉座の凱旋門
@func()
def check_thrones_gate_feat(ev):
    _check(ev, C.FEAT_THRONES_GATE)


@func()
def use_thrones_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_THRONES_GATE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_THRONES_GATE)


@func()
def finish_thrones_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_THRONES_GATE):
        ev.use_feat_event(ev.feats[C.FEAT_THRONES_GATE])


@func()
def use_thrones_gate_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THRONES_GATE):
        ev.feats_enable[C.FEAT_THRONES_GATE] = False
        if ev.duel.turn % ev.foe.current_chara_card.level == 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.foe))


# ------------------ 幽愁暗恨
@func()
def check_ghost_resentment_feat(ev):
    _check(ev, C.FEAT_GHOST_RESENTMENT)


@func()
def use_ghost_resentment_feat(ev):
    if ev.feats_enable.get(C.FEAT_GHOST_RESENTMENT):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_GHOST_RESENTMENT)


@func()
def finish_ghost_resentment_feat(ev):
    if ev.feats_enable.get(C.FEAT_GHOST_RESENTMENT):
        ev.use_feat_event(ev.feats[C.FEAT_GHOST_RESENTMENT])


@func()
def use_ghost_resentment_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GHOST_RESENTMENT):
        if ev.duel.tmp_damage > 0:
            pw = _pow(ev, C.FEAT_GHOST_RESENTMENT)
            fst = ev.foe.current_chara_card.status
            buffed = ev.set_state(fst[C.STATE_ATK_DOWN], 6, pw)
            _buff_foe(ev, C.STATE_ATK_DOWN, buffed)
            buffed = ev.set_state(fst[C.STATE_DEF_DOWN], 4, pw)
            _buff_foe(ev, C.STATE_DEF_DOWN, buffed)
            buffed = ev.set_state(fst[C.STATE_MOVE_DOWN], 1, pw)
            _buff_foe(ev, C.STATE_MOVE_DOWN, buffed)
        ev.feats_enable[C.FEAT_GHOST_RESENTMENT] = False


# ------------------ 受け流し
@func()
def check_sword_avoid_feat(ev):
    _check(ev, C.FEAT_SWORD_AVOID)


@func()
def use_sword_avoid_feat(ev):
    if ev.feats_enable.get(C.FEAT_SWORD_AVOID):
        pass


@func()
def finish_sword_avoid_feat(ev):
    if ev.feats_enable.get(C.FEAT_SWORD_AVOID):
        ev.feats_enable[C.FEAT_SWORD_AVOID] = False
        ev.use_feat_event(ev.feats[C.FEAT_SWORD_AVOID])
        # Ruby truthiness: 0 is truthy, only nil skips
        if ev.sword_avoid_foe_damage is not None and ev.sword_avoid_foe_damage is not False:
            ev.duel.first_entrant().damaged_event(
                ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.foe, ev.sword_avoid_foe_damage))
        ev.sword_avoid_foe_damage = 0


@func()
def use_sword_avoid_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SWORD_AVOID):
        if ev.duel.tmp_damage > 0:
            owner_damage = (ev.duel.tmp_damage + 1) // 2
            ev.sword_avoid_foe_damage = ev.duel.tmp_damage - owner_damage
            ev.duel.tmp_damage = owner_damage


# ------------------ Ex呪剣
@func()
def check_curse_sword_feat(ev):
    _check(ev, C.FEAT_CURSE_SWORD)


@func()
def use_curse_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CURSE_SWORD)


@func()
def finish_curse_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD):
        ev.use_feat_event(ev.feats[C.FEAT_CURSE_SWORD])
        ev.set_state(ev.cc.status[C.STATE_POISON], 1, 1)
        _buff_self_cc(ev, C.STATE_POISON)


@func()
def use_curse_sword_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD):
        if ev.duel.tmp_damage > 0:
            se = ev.duel.second_entrant()
            for i in range(len(se.hit_points)):
                if se.hit_points[i] > 0:
                    st = ev.foe.chara_cards[i].status[C.STATE_POISON]
                    buffed = ev.set_state(st, 1, 3)
                    if buffed:
                        ev.on_buff_event(False, i, C.STATE_POISON, st[0], st[1])
        ev.feats_enable[C.FEAT_CURSE_SWORD] = False
