"""Batch 22: chara_card.rb 24315-25335（技 420-442：クイックドロー〜シグマ）。"""
from ..card import ARW, DEF, MOVE, SPC, SWD
from ..db import Feat
from ..entrant import (DIRECTION_CHARA_CHANGE, DIRECTION_PEND, DIRECTION_STAY, POINT_CHECK_BATTLE,
                       POINT_CHECK_MOVE)
from ..events import func
from ..generated import consts as C

# Entrant::TABLE_BATTLE (rule/entrant.rb)
TABLE_BATTLE = 2


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


# ------------------ クイックドロー
@func()
def check_quick_draw_feat(ev):
    _check(ev, C.FEAT_QUICK_DRAW)


@func()
def use_quick_draw_feat(ev):
    if ev.feats_enable.get(C.FEAT_QUICK_DRAW):
        ev.cc.owner.tmp_power += (Feat.pow(ev.feats[C.FEAT_QUICK_DRAW]) + ev.owner.distance * 2)


@func()
def finish_quick_draw_feat(ev):
    if ev.feats_enable.get(C.FEAT_QUICK_DRAW):
        ev.feats_enable[C.FEAT_QUICK_DRAW] = False
        ev.use_feat_event(ev.feats[C.FEAT_QUICK_DRAW])


# ------------------ ゲイズ
@func()
def check_gaze_feat(ev):
    _check(ev, C.FEAT_GAZE)


@func()
def use_gaze_feat(ev):
    if ev.feats_enable.get(C.FEAT_GAZE):
        ev.cc.owner.tmp_power += (Feat.pow(ev.feats[C.FEAT_GAZE]) * len(ev.foe.battle_table()))


@func()
def finish_gaze_feat(ev):
    if ev.feats_enable.get(C.FEAT_GAZE):
        ev.feats_enable[C.FEAT_GAZE] = False
        ev.use_feat_event(ev.feats[C.FEAT_GAZE])
        tmp_table = sorted(list(ev.foe.battle_table()), key=lambda c: (c.u_value, c.b_value))
        gaze_cnt = 2
        draw_table = []
        for _ in range(gaze_cnt):
            if len(tmp_table) == 0:
                break
            draw_table.append(tmp_table.pop(0))
        ev.foe.table = []  # foe.battle_table = []
        lock_id_list = [c.id for c in draw_table]
        ev.foe.grave_dealed_event(draw_table)
        for i in lock_id_list:
            ev.foe.card_lock_event(i)


# ------------------ 監視
@func()
def check_monitoring_feat(ev):
    _check(ev, C.FEAT_MONITORING)


@func()
def use_monitoring_feat(ev):
    if ev.feats_enable.get(C.FEAT_MONITORING):
        if ev.owner.distance == 1:
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_MONITORING])


@func()
def finish_monitoring_feat(ev):
    if ev.feats_enable.get(C.FEAT_MONITORING):
        ev.use_feat_event(ev.feats[C.FEAT_MONITORING])
        ev.feats_enable[C.FEAT_MONITORING] = False


@func()
def use_monitoring_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MONITORING):
        ev.foe.monitoring = True
        ev.set_state(ev.foe.current_chara_card.special_status[C.SPECIAL_STATE_MONITORING], 0, 1)


# ------------------ 時差ドロー
@func()
def check_time_lag_draw_feat(ev):
    _check(ev, C.FEAT_TIME_LAG_DRAW)


@func()
def use_time_lag_draw_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_LAG_DRAW):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_TIME_LAG_DRAW])


@func()
def finish_time_lag_draw_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_LAG_DRAW):
        ev.use_feat_event(ev.feats[C.FEAT_TIME_LAG_DRAW])
        ev.feats_enable[C.FEAT_TIME_LAG_DRAW] = False
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_TIME_LAG_DROW], 0, 1)


# ------------------ 時差バフ
@func()
def check_time_lag_buff_feat(ev):
    _check(ev, C.FEAT_TIME_LAG_BUFF)


@func()
def use_time_lag_buff_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_LAG_BUFF):
        pass


@func()
def finish_time_lag_buff_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_LAG_BUFF):
        ev.use_feat_event(ev.feats[C.FEAT_TIME_LAG_BUFF])
        ev.feats_enable[C.FEAT_TIME_LAG_BUFF] = False
        for i in range(len(ev.owner.hit_points)):
            if ev.owner.hit_points[i] > 0:
                ev.set_state(ev.owner.chara_cards[i].special_status[C.SPECIAL_STATE_TIME_LAG_BUFF],
                             Feat.pow(ev.feats[C.FEAT_TIME_LAG_BUFF]), 1)


# ------------------ 移転
@func()
def check_damage_transfer_feat(ev):
    _check(ev, C.FEAT_DAMAGE_TRANSFER)


@func()
def use_damage_transfer_feat(ev):
    if ev.feats_enable.get(C.FEAT_DAMAGE_TRANSFER):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DAMAGE_TRANSFER])


@func()
def finish_damage_transfer_feat(ev):
    if ev.feats_enable.get(C.FEAT_DAMAGE_TRANSFER):
        ev.feats_enable[C.FEAT_DAMAGE_TRANSFER] = False
        ev.use_feat_event(ev.feats[C.FEAT_DAMAGE_TRANSFER])
        se = ev.duel.second_entrant()
        hps = []
        for i in range(len(se.hit_points)):
            if se.hit_points[i] > 0:
                hps.append([i, se.hit_points[i], se.chara_cards[i].hp - se.hit_points[i]])
        if len(hps) > 1:
            if len(hps) == 2 and hps[0][1] == hps[1][1]:
                hps[:] = ev.duel.rng.shuffle(hps)
            # NOTE: Ruby sort! is not stable; ties among 3+ members may differ.
            hps.sort(key=lambda a: a[1])
            chp = hps.pop(0)
            dmg = 0
            for hp in hps:
                ev.cc.owner.party_healed_event(hp[0], hp[2])
                dmg += hp[2]
            se.party_damaged_event(chp[0], dmg)


# ------------------ シガレット
@func()
def check_cigarette_feat(ev):
    _check(ev, C.FEAT_CIGARETTE)


@func()
def use_cigarette_feat(ev):
    if ev.feats_enable.get(C.FEAT_CIGARETTE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_CIGARETTE])


@func()
def finish_cigarette_feat(ev):
    if ev.feats_enable.get(C.FEAT_CIGARETTE):
        ev.use_feat_event(ev.feats[C.FEAT_CIGARETTE])
        ev.feats_enable[C.FEAT_CIGARETTE] = False
        if ev.duel.tmp_damage < 1:
            return
        aca = []
        for c in ev.duel.rng.shuffle(ev.owner.cards):
            if c.u_value < 3 and c.b_value < 3:
                ev.duel.tmp_damage -= 1
                aca.append(c)
            if ev.duel.tmp_damage == 0 or len(aca) == 2:
                break
        for c in aca:
            ev.discard(ev.owner, c)


# ------------------ スリーカード
@func()
def check_three_card_feat(ev):
    _check(ev, C.FEAT_THREE_CARD)


@func()
def use_three_card_feat(ev):
    if ev.feats_enable.get(C.FEAT_THREE_CARD):
        add_pt = 0
        if ev.owner.get_type_point_table_count(ARW, 2, True) > 2:
            add_pt = 14
        if ev.owner.get_type_point_table_count(ARW, 1, True) > 2:
            add_pt += 7
        ev.cc.owner.tmp_power += add_pt


def _three_buff(ev, state_no, pw, turn):
    ev.set_state(ev.owner.current_chara_card.status[state_no], pw, turn)
    ev.on_buff_event(True, ev.owner.current_chara_card_no, state_no,
                     ev.cc.status[state_no][0], ev.cc.status[state_no][1])


@func()
def finish_three_card_feat(ev):
    if ev.feats_enable.get(C.FEAT_THREE_CARD):
        ev.feats_enable[C.FEAT_THREE_CARD] = False
        ev.use_feat_event(ev.feats[C.FEAT_THREE_CARD])
        o = ev.owner
        if o.get_type_point_table_count(SWD, 2, True) > 2:
            _three_buff(ev, C.STATE_ATK_UP, 7, 4)
        elif o.get_type_point_table_count(SWD, 1, True) > 2:
            _three_buff(ev, C.STATE_ATK_UP, 5, 3)
        if o.get_type_point_table_count(DEF, 2, True) > 2:
            _three_buff(ev, C.STATE_DEF_UP, 7, 4)
        elif o.get_type_point_table_count(DEF, 1, True) > 2:
            _three_buff(ev, C.STATE_DEF_UP, 5, 3)
        if o.get_type_point_table_count(MOVE, 2, True) > 2:
            _three_buff(ev, C.STATE_MOVE_UP, 2, 4)
        elif o.get_type_point_table_count(MOVE, 1, True) > 2:
            _three_buff(ev, C.STATE_MOVE_UP, 1, 3)
        d = 0
        if o.get_type_point_table_count(SPC, 2, True) > 2:
            d += 7
        if o.get_type_point_table_count(SPC, 1, True) > 2:
            d += 3
        if d > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ------------------ カードサーチ
@func()
def check_card_search_feat(ev):
    _check(ev, C.FEAT_CARD_SEARCH, POINT_CHECK_MOVE)


@func()
def finish_card_search_feat(ev):
    if ev.feats_enable.get(C.FEAT_CARD_SEARCH):
        ev.use_feat_event(ev.feats[C.FEAT_CARD_SEARCH])
        ev.feats_enable[C.FEAT_CARD_SEARCH] = False
        cards = ev.duel.deck.draw_low_cards_event(Feat.pow(ev.feats[C.FEAT_CARD_SEARCH]), 2)
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)


# ------------------ オールインワン
@func()
def check_all_in_one_feat(ev):
    _check(ev, C.FEAT_ALL_IN_ONE)


@func()
def use_all_in_one_feat_power(ev):
    if ev.feats_enable.get(C.FEAT_ALL_IN_ONE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_ALL_IN_ONE])


@func()
def use_all_in_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_ALL_IN_ONE):
        for a in list(ev.owner.battle_table()):
            ev.owner.event_card_rotate_action(a.id, TABLE_BATTLE, 0, ev.rand(2) == 1)


@func()
def finish_all_in_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_ALL_IN_ONE):
        ev.use_feat_event(ev.feats[C.FEAT_ALL_IN_ONE])
        ev.duel.tmp_damage *= 2
        ev.feats_enable[C.FEAT_ALL_IN_ONE] = False


# ------------------ 焼鳥
@func()
def check_fire_bird_feat(ev):
    _check(ev, C.FEAT_FIRE_BIRD)


@func()
def use_fire_bird_feat(ev):
    pass


@func()
def use_after_fire_bird_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_BIRD):
        ev.use_feat_event(ev.feats[C.FEAT_FIRE_BIRD])
        dmg = 0
        aca = ev.duel.rng.shuffle(ev.foe.cards)
        for a in range(len(aca)):
            if aca[a] is not None:
                dmg += ev.discard(ev.foe, aca[a])
        pw = Feat.pow(ev.feats[C.FEAT_FIRE_BIRD])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, dmg * pw))
        if ev.owner.hit_point() > 0:
            ev.owner.healed_event(dmg * pw)
    ev.feats_enable[C.FEAT_FIRE_BIRD] = False


@func()
def finish_fire_bird_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_BIRD):
        pass


# ------------------ 苔蔦
@func()
def check_brambles_feat(ev):
    _check(ev, C.FEAT_BRAMBLES, POINT_CHECK_MOVE)


@func()
def use_brambles_feat(ev):
    if ev.feats_enable.get(C.FEAT_BRAMBLES):
        ev.use_feat_event(ev.feats[C.FEAT_BRAMBLES])


@func()
def use_brambles_feat_move_before(ev):
    if ev.feats_enable.get(C.FEAT_BRAMBLES):
        ev.brambles_tmp_dist = ev.owner.distance


@func()
def use_brambles_feat_move_after(ev):
    if ev.feats_enable.get(C.FEAT_BRAMBLES):
        dmg = abs(ev.owner.distance - ev.brambles_tmp_dist) * 2
        if dmg > 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))


@func()
def finish_brambles_feat(ev):
    if ev.feats_enable.get(C.FEAT_BRAMBLES):
        ev.feats_enable[C.FEAT_BRAMBLES] = False


# ------------------ フランケンタックル
@func()
def check_franken_tackle_feat(ev):
    _check(ev, C.FEAT_FRANKEN_TACKLE)


@func()
def use_franken_tackle_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_TACKLE) and \
            len(ev.owner.battle_table()) >= len(ev.foe.battle_table()):
        ev.foe.tmp_power = ev.foe.tmp_power // 2


@func()
def use_franken_tackle_feat_dice_attr(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_TACKLE):
        ev.foe.point_check_silence(POINT_CHECK_BATTLE)
        ev.foe.point_rewrite_event()


@func()
def finish_franken_tackle_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_TACKLE):
        ev.use_feat_event(ev.feats[C.FEAT_FRANKEN_TACKLE])
        ev.feats_enable[C.FEAT_FRANKEN_TACKLE] = False


# ------------------ フランケン充電
@func()
def check_franken_charging_feat(ev):
    _check(ev, C.FEAT_FRANKEN_CHARGING)


@func()
def use_franken_charging_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_CHARGING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FRANKEN_CHARGING]) * len(ev.cc.owner.battle_table())


@func()
def finish_franken_charging_feat(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_CHARGING):
        ev.use_feat_event(ev.feats[C.FEAT_FRANKEN_CHARGING])


@func()
def use_franken_charging_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FRANKEN_CHARGING):
        if len(ev.cc.owner.battle_table()) > 3:
            d = ev.duel
            rec_damage = d.tmp_damage
            rec_dice_heads_atk = d.tmp_dice_heads_atk
            rec_dice_heads_def = d.tmp_dice_heads_def
            ev.cc.owner.dice_roll_event(d.battle_result())
            d.tmp_damage += rec_damage
            d.tmp_dice_heads_atk += rec_dice_heads_atk
            d.tmp_dice_heads_def += rec_dice_heads_def
        ev.feats_enable[C.FEAT_FRANKEN_CHARGING] = False


# ------------------ 挑みかかるものR
@func()
def check_moving_one_r_feat(ev):
    _check(ev, C.FEAT_MOVING_ONE_R, POINT_CHECK_MOVE)


@func()
def use_moving_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE_R):
        ev.moving_one_r_feat_tmp_hp = ev.owner.hit_point()
        ev.moving_one_r_feat_tmp_mv = ev.cc.owner.table_point_check(MOVE)
        if ev.foe.hit_point() > ev.owner.hit_point():
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_MOVING_ONE_R])


@func()
def use_moving_one_r_feat_attack(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE_R):
        ev.cc.owner.tmp_power += 10


@func()
def use_moving_one_r_feat_defense(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE_R):
        ev.cc.owner.tmp_power -= 5


@func()
def finish_moving_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE_R):
        ev.use_feat_event(ev.feats[C.FEAT_MOVING_ONE_R])
        if ev.moving_one_r_feat_tmp_mv > 0:
            ev.feats_enable[C.FEAT_MOVING_ONE_R] = False
        else:
            ev.on_transform_sequence(True)
        ev.cc.owner.move_action(-3)
        ev.cc.foe.move_action(-3)


@func()
def finish_turn_moving_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE_R):
        ev.feats_enable[C.FEAT_MOVING_ONE_R] = False
        hp = ev.owner.hit_point()
        if ev.moving_one_r_feat_tmp_hp > hp and hp > 0:
            ev.owner.healed_event((ev.moving_one_r_feat_tmp_hp - ev.owner.hit_point() + 1) // 2)
        ev.off_transform_sequence(True)


# ------------------ 驕りたかぶるもの
@func()
def check_arrogant_one_r_feat(ev):
    _check(ev, C.FEAT_ARROGANT_ONE_R)


@func()
def use_arrogant_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROGANT_ONE_R):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_ARROGANT_ONE_R])


@func()
def finish_arrogant_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROGANT_ONE_R):
        ev.use_feat_event(ev.feats[C.FEAT_ARROGANT_ONE_R])
        ev.feats_enable[C.FEAT_ARROGANT_ONE_R] = False
        fcc = ev.foe.current_chara_card
        buffed = ev.set_state(fcc.status[C.STATE_STONE], 1, 3)
        if buffed is not None and buffed is not False:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_STONE,
                             ev.foe.current_chara_card.status[C.STATE_STONE][0],
                             ev.foe.current_chara_card.status[C.STATE_STONE][1])
        const_damage = 2
        if ev.foe.hit_point() > ev.owner.hit_point():
            ev.duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, const_damage))


# ------------------ 貪り食うもの
@func()
def check_eating_one_r_feat(ev):
    _check(ev, C.FEAT_EATING_ONE_R)


@func()
def use_eating_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_EATING_ONE_R):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(MOVE) * Feat.pow(ev.feats[C.FEAT_EATING_ONE_R])


@func()
def finish_eating_one_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_EATING_ONE_R):
        ev.feats_enable[C.FEAT_EATING_ONE_R] = False
        ev.use_feat_event(ev.feats[C.FEAT_EATING_ONE_R])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ ハーフデッド
@func()
def check_harf_dead_feat(ev):
    _check(ev, C.FEAT_HARF_DEAD)


@func()
def use_harf_dead_feat(ev):
    if ev.feats_enable.get(C.FEAT_HARF_DEAD):
        ev.use_feat_event(ev.feats[C.FEAT_HARF_DEAD])
        if ev.foe.direction == DIRECTION_STAY or ev.foe.direction == DIRECTION_CHARA_CHANGE:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 4))
            if ev.foe.get_direction() == 0:
                ev.foe.set_direction(DIRECTION_PEND)


@func()
def finish_harf_dead_feat(ev):
    if ev.feats_enable.get(C.FEAT_HARF_DEAD):
        ev.feats_enable[C.FEAT_HARF_DEAD] = False
        o = ev.cc.owner
        if o.current_hit_point_max() // 2 > o.hit_point():
            heal_num = o.current_hit_point_max() // 2 - o.hit_point()
            o.healed_event(heal_num)


# ------------------ 指向性エネルギー兵器
@func()
def check_directional_beam_feat(ev):
    _check(ev, C.FEAT_DIRECTIONAL_BEAM)


@func()
def use_directional_beam_feat(ev):
    if ev.feats_enable.get(C.FEAT_DIRECTIONAL_BEAM):
        pass


@func()
def finish_directional_beam_feat(ev):
    if ev.feats_enable.get(C.FEAT_DIRECTIONAL_BEAM):
        ev.use_feat_event(ev.feats[C.FEAT_DIRECTIONAL_BEAM])


@func()
def use_directional_beam_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DIRECTIONAL_BEAM):
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage += ev.duel.tmp_damage * ev.rand(Feat.pow(ev.feats[C.FEAT_DIRECTIONAL_BEAM]))
        ev.feats_enable[C.FEAT_DIRECTIONAL_BEAM] = False


# ------------------ ヒートシーカー R
@func()
def check_heat_seeker_r_feat(ev):
    _check(ev, C.FEAT_HEAT_SEEKER_R)


@func()
def use_heat_seeker_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HEAT_SEEKER_R):
        ev.use_feat_event(ev.feats[C.FEAT_HEAT_SEEKER_R])
        if ev.cc.status[C.STATE_DEF_DOWN][1] > 0:
            ev.cc.status[C.STATE_DEF_DOWN][1] = 0
            ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_DEF_DOWN, ev.cc.status[C.STATE_DEF_DOWN][0])
        buff_turn = 4
        ev.set_state(ev.cc.status[C.STATE_ATK_UP], Feat.pow(ev.feats[C.FEAT_HEAT_SEEKER_R]), buff_turn)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP,
                         ev.cc.status[C.STATE_ATK_UP][0], ev.cc.status[C.STATE_ATK_UP][1])


@func()
def finish_heat_seeker_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HEAT_SEEKER_R):
        ev.owner.point_rewrite_event()
        ev.feats_enable[C.FEAT_HEAT_SEEKER_R] = False


# ------------------ マシンセル
@func()
def check_machine_cell_feat(ev):
    _check(ev, C.FEAT_MACHINE_CELL, POINT_CHECK_MOVE)


@func()
def finish_machine_cell_feat(ev):
    if ev.feats_enable.get(C.FEAT_MACHINE_CELL):
        ev.use_feat_event(ev.feats[C.FEAT_MACHINE_CELL])
        ev.feats_enable[C.FEAT_MACHINE_CELL] = False
        ev.owner.healed_event(Feat.pow(ev.feats[C.FEAT_MACHINE_CELL]))
        ev.set_state(ev.cc.status[C.STATE_MOVE_UP], 2, 2)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_MOVE_UP,
                         ev.cc.status[C.STATE_MOVE_UP][0], ev.cc.status[C.STATE_MOVE_UP][1])
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_MACHINE_CELL], 0, 1)


# ------------------ デルタ
@func()
def check_delta_feat(ev):
    _check(ev, C.FEAT_DELTA)


@func()
def use_delta_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELTA):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DELTA])


@func()
def finish_delta_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELTA):
        ev.use_feat_event(ev.feats[C.FEAT_DELTA])
        ev.feats_enable[C.FEAT_DELTA] = False
        d = ev.foe.current_chara_card.status[C.STATE_BIND][1]
        if d > 0:
            d += 1
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ------------------ シグマ
@func()
def check_sigma_feat(ev):
    _check(ev, C.FEAT_SIGMA)


@func()
def use_sigma_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIGMA):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SIGMA])


@func()
def ex_sigma0_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIGMA):
        spp = ev.cc.owner.get_battle_table_point(SPC)
        if spp > 0 and ev.foe.current_chara_card.status[C.STATE_BIND][1] > 0:
            ev.cc.owner.move_action(spp)
            ev.cc.foe.move_action(spp)


@func()
def ex_sigma_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIGMA):
        ev.cc.owner.move_action(-2)
        ev.cc.foe.move_action(-2)


@func()
def finish_sigma_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIGMA):
        ev.feats_enable[C.FEAT_SIGMA] = False
        ev.use_feat_event(ev.feats[C.FEAT_SIGMA])
        ev.cc.owner.move_action(2)
        ev.cc.foe.move_action(2)
