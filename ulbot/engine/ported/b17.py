"""Batch 17: chara_card.rb 18539-19796（feat 303-323, 333：D・コントロール(復活)〜霧隠れ）。"""
from ..card import BLNK, MOVE, SPC
from ..db import Charactor, Feat
from ..entrant import (DIRECTION_BACKWARD, DIRECTION_CHARA_CHANGE, DIRECTION_FORWARD, FIELD_STATUS,
                       POINT_CHECK_BATTLE, POINT_CHECK_MOVE)
from ..events import func
from ..generated import consts as C

# chara_card.rb 557-558
IS_NOT_HOSTILE_DAMAGE = True
# constants/common_constants.rb
PHASE_ATTACK = "攻撃"
PHASE_DEFENSE = "防御"
TRANSFORM_TYPE_CAT = getattr(C, "TRANSFORM_TYPE_CAT", 1)
TARGET_TYPE_SINGLE = getattr(C, "TARGET_TYPE_SINGLE", 0)


def _t(x):
    """Ruby truthiness."""
    return x is not None and x is not False


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _hp_sort(hps):
    # hp降順、index昇順
    return sorted(hps, key=lambda a: (-a[1], a[0]))


# ------------------ D・コントロール(復活)
@func()
def check_death_control2_feat(ev):
    _check(ev, C.FEAT_DEATH_CONTROL2)


@func()
def use_death_control2_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEATH_CONTROL2):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_DEATH_CONTROL2)


@func()
def finish_death_control2_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEATH_CONTROL2):
        pass


@func()
def use_death_control2_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEATH_CONTROL2):
        ev.use_feat_event(ev.feats[C.FEAT_DEATH_CONTROL2])
        duel, foe, owner = ev.duel, ev.foe, ev.owner
        if duel.tmp_damage > 0:
            S = C.STATE_DEAD_COUNT
            foe_dead_count_num = foe.current_chara_card.status[S][1]
            own_dead_count_num = owner.current_chara_card.status[S][1]
            if foe_dead_count_num == 0:
                foe_dead_count_num = 4 if _pow(ev, C.FEAT_DEATH_CONTROL2) >= 15 else 5
                buffed = ev.set_state(foe.current_chara_card.status[S], 1, foe_dead_count_num)
                if buffed:
                    ev.on_buff_event(False, foe.current_chara_card_no, S, foe.current_chara_card.status[S][0],
                                     foe.current_chara_card.status[S][1])
            else:
                if not ((not _t(ev.cc.status_update)) and foe_dead_count_num == 1):
                    foe.current_chara_card.status[S][1] -= 1
                ev.update_buff_event(False, S, foe.current_chara_card.status[S][0])
                if 0 < own_dead_count_num < 9:
                    ev.cc.status[S][1] += 1
                    ev.update_buff_event(True, S, ev.cc.status[S][0], owner.current_chara_card_no, 1)
                if foe_dead_count_num == 1:
                    if _t(ev.cc.status_update):
                        ev.off_buff_event(False, foe.current_chara_card_no, S, ev.cc.status[S][0])
                        foe.current_chara_card.status[S][1] = 0
                    else:
                        ev.on_buff_event(False, foe.current_chara_card_no, S, foe.current_chara_card.status[S][0], 0)
                    foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
        ev.feats_enable[C.FEAT_DEATH_CONTROL2] = False


# ------------------ 俺様の剣技に見惚れろ
@func()
def check_kengi_feat(ev):
    _check(ev, C.FEAT_KENGI)


@func()
def use_kengi_feat(ev):
    if ev.feats_enable.get(C.FEAT_KENGI):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_KENGI)
        ev.kengi_feat_count = ev.owner.get_type_point_table_count(BLNK, 1, True)


@func()
def use_kengi_feat_roll_chancel(ev):
    if ev.feats_enable.get(C.FEAT_KENGI):
        ev.duel.roll_cancel = True


@func()
def use_kengi_feat_battle_result(ev):
    if ev.feats_enable.get(C.FEAT_KENGI):
        ev.use_feat_event(ev.feats[C.FEAT_KENGI])
        duel = ev.duel
        result = duel.battle_result()
        fumble_cnt = 0
        for _ in range(ev.kengi_feat_count or 0):
            idx = next((i for i, e in enumerate(result[1]) if e > 3), None)
            if idx is None:
                break
            result[1][idx] = -1
            fumble_cnt += 1
        if duel.tmp_dice_heads_def > 0:
            duel.tmp_dice_heads_def -= fumble_cnt
        if ev.feats_enable.get(C.FEAT_HONTOU):
            result[0] = [6] * len(result[0])
            duel.tmp_dice_heads_atk = len(result[0])
        # Ruby: `result[1].shuffle! if fumble_cnt` (0 も真)
        result[1][:] = duel.rng.shuffle(result[1])
        ev.owner.dice_roll_event(result)
        dmg = duel.tmp_dice_heads_atk - duel.tmp_dice_heads_def
        duel.tmp_damage = dmg if dmg > 0 else 0


@func()
def finish_kengi_feat(ev):
    if ev.feats_enable.get(C.FEAT_KENGI):
        ev.feats_enable[C.FEAT_KENGI] = False


# ------------------ 何処を見てやがる
@func()
def check_dokowo_feat(ev):
    _check(ev, C.FEAT_DOKOWO, POINT_CHECK_MOVE)


@func()
def finish_dokowo_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOKOWO):
        ev.use_feat_event(ev.feats[C.FEAT_DOKOWO])
        ev.feats_enable[C.FEAT_DOKOWO] = False
        foe = ev.foe
        if foe.direction == DIRECTION_FORWARD:
            foe.set_direction(DIRECTION_BACKWARD)
        elif foe.direction == DIRECTION_BACKWARD:
            foe.set_direction(DIRECTION_FORWARD)


# ------------------ お前の技は見切った
@func()
def check_mikitta_feat(ev):
    _check(ev, C.FEAT_MIKITTA)


@func()
def finish_mikitta_feat(ev):
    if ev.feats_enable.get(C.FEAT_MIKITTA):
        ev.use_feat_event(ev.feats[C.FEAT_MIKITTA])
        ev.duel.tmp_damage = 0
        ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)
        ev.feats_enable[C.FEAT_MIKITTA] = False


# ------------------ これが俺様の本当の力だ
@func()
def check_hontou_feat(ev):
    _check(ev, C.FEAT_HONTOU)


@func()
def use_hontou_feat(ev):
    if ev.feats_enable.get(C.FEAT_HONTOU):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_HONTOU)


@func()
def use_hontou_feat_roll_chancel(ev):
    if ev.feats_enable.get(C.FEAT_HONTOU) and not ev.feats_enable.get(C.FEAT_KENGI):
        ev.duel.roll_cancel = True


@func()
def use_hontou_feat_battle_result(ev):
    if ev.feats_enable.get(C.FEAT_HONTOU):
        ev.use_feat_event(ev.feats[C.FEAT_HONTOU])
        if not ev.feats_enable.get(C.FEAT_KENGI):
            duel = ev.duel
            result = duel.battle_result()
            result[0] = [6] * len(result[0])
            duel.tmp_dice_heads_atk = len(result[0])
            ev.owner.dice_roll_event(result)
            dmg = duel.tmp_dice_heads_atk - duel.tmp_dice_heads_def
            duel.tmp_damage = dmg if dmg > 0 else 0


@func()
def finish_hontou_feat(ev):
    if ev.feats_enable.get(C.FEAT_HONTOU):
        ev.feats_enable[C.FEAT_HONTOU] = False


# ------------------ 招かれしものども
@func()
def check_invited_feat(ev):
    _check(ev, C.FEAT_INVITED, POINT_CHECK_MOVE)


@func()
def finish_invited_feat(ev):
    if ev.feats_enable.get(C.FEAT_INVITED):
        ev.use_feat_event(ev.feats[C.FEAT_INVITED])
        ev.feats_enable[C.FEAT_INVITED] = False
        cards = ev.duel.deck.draw_low_cards_event(_pow(ev, C.FEAT_INVITED))
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)


# ------------------ 透き通る手
@func()
def check_through_hand_feat(ev):
    _check(ev, C.FEAT_THROUGH_HAND, POINT_CHECK_MOVE)


@func()
def use_through_hand_feat(ev):
    if ev.feats_enable.get(C.FEAT_THROUGH_HAND):
        ev.use_feat_event(ev.feats[C.FEAT_THROUGH_HAND])
        ev.feats_enable[C.FEAT_THROUGH_HAND] = False
        foe = ev.foe
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, _pow(ev, C.FEAT_THROUGH_HAND)))
        if ev.owner.hit_point() > 0:
            ev.owner.healed_event(1)


# ------------------ 深遠なる息
@func()
def check_prof_breath_feat(ev):
    _check(ev, C.FEAT_PROF_BREATH, POINT_CHECK_MOVE)


@func()
def finish_prof_breath_feat(ev):
    if ev.feats_enable.get(C.FEAT_PROF_BREATH):
        ev.use_feat_event(ev.feats[C.FEAT_PROF_BREATH])
        ev.feats_enable[C.FEAT_PROF_BREATH] = False
        ret = ev.duel.get_event_deck(ev.owner).replace_event_cards(C.FOCUS_EVENT_CARD_MOVE20, 1, True)
        if ret > 0:
            cards = ev.duel.get_event_deck(ev.owner).draw_cards_event(1)
            for c in cards:
                ev.cc.owner.dealed_event(c)
            ev.cc.owner.special_event_card_dealed_event(cards)


# ------------------ 7つの願い
@func()
def check_seven_wish_feat(ev):
    _check(ev, C.FEAT_SEVEN_WISH)


@func()
def use_seven_wish_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEVEN_WISH):
        ev.seven_wish_feat_pow = ev.cc.owner.get_battle_table_point(SPC) + 1


@func()
def use_seven_wish_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SEVEN_WISH):
        foe = ev.foe
        if ev.owner.hit_point() <= _pow(ev, C.FEAT_SEVEN_WISH) and \
                foe.current_chara_card.kind != C.CC_KIND_BOSS_MONSTAR and \
                foe.current_chara_card.kind != C.CC_KIND_PROFOUND_BOSS:
            ev.set_state(foe.current_chara_card.special_status[C.SPECIAL_STATE_CAT], 1, ev.seven_wish_feat_pow)
            ev.on_transform_sequence(False, TRANSFORM_TYPE_CAT)
        ev.use_feat_event(ev.feats[C.FEAT_SEVEN_WISH])
        ev.feats_enable[C.FEAT_SEVEN_WISH] = False


# ------------------ 13の眼(復活)
@func()
def check_thirteen_eyes_r_feat(ev):
    _check(ev, C.FEAT_THIRTEEN_EYES_R)


@func()
def use_thirteen_eyes_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES_R):
        ev.owner.tmp_power = 13
        ev.foe.tmp_power = 0


@func()
def finish_thirteen_eyes_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES_R):
        ev.use_feat_event(ev.feats[C.FEAT_THIRTEEN_EYES_R])
        ev.owner.tmp_power = 13
        ev.foe.tmp_power = 0
        ev.owner.point_rewrite_event()
        ev.foe.point_rewrite_event()


@func()
def use_thirteen_eyes_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THIRTEEN_EYES_R):
        ev.feats_enable[C.FEAT_THIRTEEN_EYES_R] = False
        duel = ev.duel
        if duel.tmp_damage <= _pow(ev, C.FEAT_THIRTEEN_EYES_R):
            rec_damage = duel.tmp_damage
            ev.cc.owner.dice_roll_event(duel.battle_result())
            ev.owner.special_message_event("EX_THIRTEEN_EYES", str(duel.tmp_damage))
            duel.tmp_damage += rec_damage


# ------------------ 茨の構え(復活)
@func()
def check_thorn_care_r_feat(ev):
    _check(ev, C.FEAT_THORN_CARE_R)


@func()
def use_thorn_care_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE_R):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(MOVE) * _pow(ev, C.FEAT_THORN_CARE_R)


@func()
def finish_thorn_care_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE_R):
        ev.use_feat_event(ev.feats[C.FEAT_THORN_CARE_R])


@func()
def use_thorn_care_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THORN_CARE_R):
        if ev.duel.tmp_damage <= 0:
            buff_pow = 4
            st = ev.cc.status
            no = ev.owner.current_chara_card_no
            ev.set_state(st[C.STATE_ATK_UP], buff_pow, 3)
            ev.on_buff_event(True, no, C.STATE_ATK_UP, st[C.STATE_ATK_UP][0], st[C.STATE_ATK_UP][1])
            ev.set_state(st[C.STATE_DEF_UP], buff_pow, 3)
            ev.on_buff_event(True, no, C.STATE_DEF_UP, st[C.STATE_DEF_UP][0], st[C.STATE_DEF_UP][1])
        ev.feats_enable[C.FEAT_THORN_CARE_R] = False


# ------------------ 解放剣(復活)
@func()
def check_liberating_sword_r_feat(ev):
    _check(ev, C.FEAT_LIBERATING_SWORD_R)


@func()
def use_liberating_sword_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD_R):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_LIBERATING_SWORD_R)


@func()
def finish_liberating_sword_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD_R):
        ev.use_feat_event(ev.feats[C.FEAT_LIBERATING_SWORD_R])


@func()
def use_liberating_sword_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LIBERATING_SWORD_R):
        dmg = 0
        for i in ev.foe.current_chara_card.status:
            if i[1] > 0:
                dmg += 1
        for i in ev.cc.status:
            if i[1] > 0:
                dmg += 1
        dmg = int(dmg * 1.5)
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
        ev.feats_enable[C.FEAT_LIBERATING_SWORD_R] = False


# ------------------ 呪剣(復活)
@func()
def check_curse_sword_r_feat(ev):
    _check(ev, C.FEAT_CURSE_SWORD_R)


@func()
def use_curse_sword_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD_R):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CURSE_SWORD_R)


@func()
def finish_curse_sword_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD_R):
        ev.use_feat_event(ev.feats[C.FEAT_CURSE_SWORD_R])
        st = ev.cc.status
        no = ev.owner.current_chara_card_no
        if st[C.STATE_POISON][1] > 0:
            ev.set_state(st[C.STATE_POISON2], 1, st[C.STATE_POISON][1])
            ev.on_buff_event(True, no, C.STATE_POISON2, st[C.STATE_POISON2][0], st[C.STATE_POISON2][1])
        else:
            ev.set_state(st[C.STATE_POISON], 1, 2)
            ev.on_buff_event(True, no, C.STATE_POISON, st[C.STATE_POISON][0], st[C.STATE_POISON][1])


@func()
def use_curse_sword_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CURSE_SWORD_R):
        if ev.duel.tmp_damage > 0:
            se = ev.duel.second_entrant()
            foe = ev.foe
            for i in range(len(se.hit_points)):
                if se.hit_points[i] > 0:
                    poison = C.STATE_POISON2 if ev.cc.status[C.STATE_POISON2][1] > 0 else C.STATE_POISON
                    buffed = ev.set_state(foe.chara_cards[i].status[poison], 1, 3)
                    if buffed:
                        ev.on_buff_event(False, i, poison, foe.chara_cards[i].status[poison][0],
                                         foe.chara_cards[i].status[poison][1])
        ev.feats_enable[C.FEAT_CURSE_SWORD_R] = False


# ------------------ 火の輪くぐり
@func()
def check_flame_ring_feat(ev):
    _check(ev, C.FEAT_FLAME_RING)


@func()
def use_flame_ring_feat(ev):
    if ev.feats_enable.get(C.FEAT_FLAME_RING):
        st = ev.foe.current_chara_card.status
        if st[C.STATE_ATK_DOWN][1] > 0:
            ev.cc.owner.tmp_power += st[C.STATE_ATK_DOWN][0]
        if st[C.STATE_DEF_DOWN][1] > 0:
            ev.cc.owner.tmp_power += st[C.STATE_DEF_DOWN][0]
        if st[C.STATE_STATE_DOWN][1] > 0:
            ev.cc.owner.tmp_power += st[C.STATE_STATE_DOWN][1] * 2


@func()
def finish_flame_ring_feat(ev):
    if ev.feats_enable.get(C.FEAT_FLAME_RING):
        ev.use_feat_event(ev.feats[C.FEAT_FLAME_RING])
        pw = _pow(ev, C.FEAT_FLAME_RING)
        for target in (ev.foe, ev.owner):
            if len(target.cards) > pw:
                aca = list(ev.duel.rng.shuffle(target.cards))
                for a in range(len(target.cards) - pw):
                    if a < len(aca) and _t(aca[a]):
                        ev.discard(target, aca[a])
    ev.feats_enable[C.FEAT_FLAME_RING] = False


# ------------------ ピアノ
@func()
def check_piano_feat(ev):
    _check(ev, C.FEAT_PIANO)


@func()
def use_piano_feat(ev):
    if ev.feats_enable.get(C.FEAT_PIANO):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_PIANO)


@func()
def finish_piano_feat(ev):
    if ev.feats_enable.get(C.FEAT_PIANO):
        ev.feats_enable[C.FEAT_PIANO] = False
        ev.use_feat_event(ev.feats[C.FEAT_PIANO])


@func()
def use_piano_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PIANO):
        foe = ev.foe
        cnt = foe.table_count()
        if cnt > 0:
            st = foe.current_chara_card.status
            buffed = ev.set_state(st[C.STATE_ATK_DOWN], cnt, 2)
            if buffed:
                ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_ATK_DOWN, st[C.STATE_ATK_DOWN][0],
                                 st[C.STATE_ATK_DOWN][1])


# ------------------ 玉乗り
@func()
def check_ona_ball_feat(ev):
    _check(ev, C.FEAT_ONA_BALL, POINT_CHECK_MOVE)


@func()
def finish_next_ona_ball_feat(ev):
    if ev.feats_enable.get(C.FEAT_ONA_BALL):
        ev.use_feat_event(ev.feats[C.FEAT_ONA_BALL])
        movability = []
        d = ev.owner.distance
        if d == 1:
            movability = [1, 2]
        elif d == 2:
            movability = [-1, 1]
        elif d == 3:
            movability = [-1, -2]
        move_point = movability[ev.rand(len(movability))]
        ev.cc.owner.move_action(move_point)
        ev.cc.foe.move_action(move_point)
        mp_abs = -move_point if move_point < 0 else move_point
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, mp_abs))
    ev.feats_enable[C.FEAT_ONA_BALL] = False


# ------------------ 暴れる
@func()
def check_violent_feat(ev):
    _check(ev, C.FEAT_VIOLENT)


@func()
def finish_violent_feat(ev):
    if ev.feats_enable.get(C.FEAT_VIOLENT) and ev.owner.initiative_q():
        ev.use_feat_event(ev.feats[C.FEAT_VIOLENT])
        owner, foe = ev.owner, ev.foe
        atk_times = 3 if owner.hit_point() <= owner.current_chara_card.hp // 2 else 1
        for _ in range(atk_times):
            se = ev.duel.second_entrant()
            hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
            if len(hps) > 0:
                target_index = hps[ev.rand(len(hps))]
                ev.attribute_party_damage(foe, target_index, foe.hit_points[target_index] // 2, C.ATTRIBUTE_HALF)


@func()
def finish_violent_feat_change(ev):
    if ev.feats_enable.get(C.FEAT_VIOLENT):
        ev.feats_enable[C.FEAT_VIOLENT] = False


# ------------------ バランスライフ
@func()
def check_balance_life_feat(ev):
    _check(ev, C.FEAT_BALANCE_LIFE)


@func()
def use_balance_life_feat(ev):
    if ev.feats_enable.get(C.FEAT_BALANCE_LIFE):
        hps = [i for i, v in enumerate(ev.owner.hit_points) if v > 0]
        multi_pt = 3
        ev.cc.owner.tmp_power += len(hps) * multi_pt


@func()
def finish_balance_life_feat(ev):
    if ev.feats_enable.get(C.FEAT_BALANCE_LIFE):
        ev.use_feat_event(ev.feats[C.FEAT_BALANCE_LIFE])


@func()
def use_balance_life_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BALANCE_LIFE):
        ev.feats_enable[C.FEAT_BALANCE_LIFE] = False
        owner, duel = ev.owner, ev.duel
        hps = [[i, v] for i, v in enumerate(owner.hit_points) if owner.current_chara_card_no != i and v > 0]
        if len(hps) < 1:
            return
        if len(hps) > 1:
            hps = _hp_sort(hps)
        if duel.tmp_damage > 0:
            n = len(hps) + 1
            d = duel.tmp_damage // n
            mod = 0
            pw = _pow(ev, C.FEAT_BALANCE_LIFE)
            if pw < 2:
                mod = duel.tmp_damage % n
            duel.tmp_damage = d
            for i in range(len(hps)):
                if mod > 0:
                    hps[i].append(d + 1)
                    mod -= 1
                else:
                    hps[i].append(d)
            for h in hps:
                if pw > 2:
                    if h[1] <= h[2]:
                        h[2] = h[1] - 1
                ev.attribute_party_damage(owner, h[0], h[2])


# ------------------ ライフタイムサウンド
@func()
def check_lifetime_sound_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LIFETIME_SOUND)
    if ev.owner.get_battle_table_point(SPC) > 0:
        ev.check_feat(C.FEAT_LIFETIME_SOUND)
    else:
        ev.off_feat_event(C.FEAT_LIFETIME_SOUND)
        ev.feats_enable[C.FEAT_LIFETIME_SOUND] = False
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_lifetime_sound_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIFETIME_SOUND):
        owner = ev.owner
        hps = [i for i, v in enumerate(owner.hit_points) if owner.current_chara_card_no != i and v > 0]
        ev.lifetime_sound_sp_count = owner.get_battle_table_point(SPC)
        from .. import db as _db
        if _db.USE_REVIVE and _pow(ev, C.FEAT_LIFETIME_SOUND) == 2:
            # Revive Ex萬物之杖：ATK+特殊×5，不需要有存活的待機隊友
            ev.cc.owner.tmp_power += ev.lifetime_sound_sp_count * 5
        elif len(hps) > 0:
            ev.cc.owner.tmp_power += ev.lifetime_sound_sp_count * 4


@func()
def finish_lifetime_sound_feat(ev):
    if ev.feats_enable.get(C.FEAT_LIFETIME_SOUND):
        ev.use_feat_event(ev.feats[C.FEAT_LIFETIME_SOUND])
        owner = ev.owner
        save_hp = 1 if _pow(ev, C.FEAT_LIFETIME_SOUND) > 0 else 0
        hps = [[i, v] for i, v in enumerate(owner.hit_points) if owner.current_chara_card_no != i and v > 0]
        absorb = 0
        if len(hps) > 0:
            hps = _hp_sort(hps)
            sp = ev.lifetime_sound_sp_count
            absorb = hps[0][1] - save_hp if hps[0][1] - save_hp < sp else sp
            if absorb > 0:
                # Ruby: hps.sort{ |a,b| b[1] <=> a[1] }[0][0]（パーティ3人まで→控え2人以下は qsort でも安定）
                target = sorted(hps, key=lambda a: -a[1])[0][0]
                ev.attribute_party_damage(owner, target, absorb, C.ATTRIBUTE_CONSTANT, TARGET_TYPE_SINGLE, 1,
                                          IS_NOT_HOSTILE_DAMAGE)
        if absorb > 0:
            owner.healed_event(absorb)
        from .. import db as _db
        if _db.USE_REVIVE and _pow(ev, C.FEAT_LIFETIME_SOUND) == 2 and len(hps) == 0:
            # Revive Ex萬物之杖：沒有存活的待機隊友時，自身受到 特殊÷2(進位) 的傷害，不會讓 HP 歸 0
            dmg = min((ev.lifetime_sound_sp_count + 1) // 2, owner.hit_point() - 1)
            if dmg > 0:
                owner.damaged_event(dmg, IS_NOT_HOSTILE_DAMAGE)


@func()
def finish_lifetime_sound_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LIFETIME_SOUND):
        ev.feats_enable[C.FEAT_LIFETIME_SOUND] = False


# ------------------ コマホワイト
@func()
def check_coma_white_feat(ev):
    _check(ev, C.FEAT_COMA_WHITE)


@func()
def use_coma_white_feat(ev):
    if ev.feats_enable.get(C.FEAT_COMA_WHITE):
        owner = ev.owner
        d = 0
        for i in range(len(owner.hit_points)):
            if owner.hit_points[i] > 0:
                d += owner.hit_points_max[i] - owner.hit_points[i]
        ev.cc.owner.tmp_power += d


@func()
def finish_coma_white_feat(ev):
    if ev.feats_enable.get(C.FEAT_COMA_WHITE):
        ev.feats_enable[C.FEAT_COMA_WHITE] = False
        ev.use_feat_event(ev.feats[C.FEAT_COMA_WHITE])


# ------------------ ゴーズトゥダーク
@func()
def check_goes_to_dark_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_GOES_TO_DARK)
    if not _t(ev.goes_to_dark_used):
        ev.check_feat(C.FEAT_GOES_TO_DARK)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_goes_to_dark_feat(ev):
    owner = ev.owner
    if ev.feats_enable.get(C.FEAT_GOES_TO_DARK) and len(ev.get_hps(owner)) > 0:
        ev.goes_to_dark_used = True
        ev.use_feat_event(ev.feats[C.FEAT_GOES_TO_DARK])
        owner.cards_max = owner.cards_max - 1
        hps = [i for i, v in enumerate(owner.hit_points) if owner.current_chara_card_no != i and v < 1]
        for i in hps:
            owner.revive_event(i, 1)
            st = owner.chara_cards[i].status
            ev.set_state(st[C.STATE_CONTROL], 1, 2)
            ev.on_buff_event(True, i, C.STATE_CONTROL, st[C.STATE_CONTROL][0], st[C.STATE_CONTROL][1])
            if "revisers" not in Charactor.attribute(owner.chara_cards[i].charactor_id):
                buffed = ev.set_state(st[C.STATE_SEAL], 1, 3)
                if buffed:
                    ev.on_buff_event(True, i, C.STATE_SEAL, st[C.STATE_SEAL][0], st[C.STATE_SEAL][1])
    ev.feats_enable[C.FEAT_GOES_TO_DARK] = False


# ------------------ 霧隠れ
@func()
def check_kirigakure_feat(ev):
    _check(ev, C.FEAT_KIRIGAKURE, POINT_CHECK_MOVE)


@func()
def check_kirigakure_feat_foe(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        foe = ev.foe
        phase = PHASE_ATTACK if _t(foe.initiative) else PHASE_DEFENSE
        if len(foe.current_chara_card.get_enable_feats(phase)) == 0:
            rng = ev.get_battle_table_range(False)
            foe.current_chara_card.in_the_fog_event(True, rng)


@func()
def use_kirigakure_feat_calc(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        owner = ev.owner
        owner.seconds = owner.tmp_power > 0
        owner.tmp_power = owner.get_type_point_cards_both_faces(MOVE)
        if _pow(ev, C.FEAT_KIRIGAKURE) == 2:
            owner.tmp_power += 1


@func()
def use_kirigakure_feat(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        ev.use_feat_event(ev.feats[C.FEAT_KIRIGAKURE])
        ev.on_feat_event(C.FEAT_KIRIGAKURE)
        ev.kirigakure_cc_selected = False
        ev.owner.hiding_was_finished = False
        if ev.owner.direction != DIRECTION_CHARA_CHANGE:
            ev.owner.set_field_status_event(FIELD_STATUS["FOG"], 1, 1)
        else:
            ev.kirigakure_cc_selected = True


@func()
def use_kirigakure_feat_det_change(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        if _t(ev.kirigakure_cc_selected):
            ev.on_feat_event(C.FEAT_KIRIGAKURE)
            ev.owner.set_field_status_event(FIELD_STATUS["FOG"], 1, 1)
        ev.on_lost_in_the_fog_event(True)
        ev.hiding = True
        # Ruby: CharaCard#check_feat_range_free= は method_missing で CharaCardEvent に転送される
        ev.foe.current_chara_card.event.check_feat_range_free = True
        ev.foe.bp_calc_range_free = True


@func()
def use_kirigakure_feat_phase_init(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE) and _t(ev.hiding):
        fcc = ev.foe.current_chara_card
        fcc.in_the_fog_event(True, [])
        fcc.event.check_feat_range_free = True
        ev.foe.bp_calc_range_free = True


@func("check_feat_range_free=")
def check_feat_range_free_set(ev, f):
    ev.check_feat_range_free = f


@func()
def check_feat_range_free_q(ev):
    return ev.check_feat_range_free


@func()
def use_kirigakure_feat_defense_done(ev):
    if ev.cc is not None and _t(ev.cc.using) and _t(ev.foe.current_chara_card.event.check_feat_range_free):
        foe = ev.foe
        foe.current_chara_card.event.check_feat_range_free = False
        foe.bp_calc_range_free = False
        phase = PHASE_DEFENSE if _t(ev.owner.initiative) else PHASE_ATTACK
        foe.current_chara_card.recheck_battle_point(foe, phase)


@func()
def recheck_battle_point(ev, target, phase):
    feats = ev.get_feats_list_as_for(target, phase)
    for f in feats:
        target.reset_feat_on_cards(f)
        target.current_chara_card.check_feat(f)
    tr = ev.target_range
    target.bp_calc_unenabled = (not _t(tr) or len(tr) == 0) or ev.foe.distance not in tr
    target.point_check(POINT_CHECK_BATTLE)


@func()
def finish_kirigakure_feat_owner_damaged(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        if _t(ev.hiding) and ev.owner.determined_damage > 0:
            ev.finish_kirigakure_effect()


@func()
def finish_kirigakure_feat_do_damage(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE):
        if _t(ev.hiding) and _t(ev.owner.initiative) and ev.foe.determined_damage > 0:
            ev.finish_kirigakure_effect()


@func()
def finish_kirigakure_feat_finish_turn(ev):
    if ev.feats_enable.get(C.FEAT_KIRIGAKURE) or _t(ev.hiding):
        ev.finish_kirigakure_effect()


@func()
def finish_kirigakure_effect(ev):
    ev.feats_enable[C.FEAT_KIRIGAKURE] = False
    ev.off_feat_event(C.FEAT_KIRIGAKURE)
    ev.off_lost_in_the_fog_event(True)
    ev.hiding = False
    ev.foe.current_chara_card.event.check_feat_range_free = False
    ev.foe.bp_calc_range_free = False


@func()
def hiding_q(ev):
    return ev.hiding
