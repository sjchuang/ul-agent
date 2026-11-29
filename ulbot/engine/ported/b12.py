"""Batch 12: chara_card.rb 12899-14028.

Feats 186-206: アトムハート / エレクトロサージェリー / アシッドイーター / デッドロック /
ベガーズバンケット / スワンソング / 懶惰の墓標 / 慟哭の歌 / 紅蓮の車輪 / 赤い石榴 (+ random_* helpers) /
クロックワークス / タイムハント / タイムボム / インジイブニング / 終局のワルツ / 自棄のソナタ /
剣闘士のマーチ / 恩讐のレクイエム / おいしいミルク / やさしいお注射 / たのしい採血.
"""
from __future__ import annotations

from .. import db as _db
from ..card import ARW, SPC, SWD
from ..db import Feat
from ..entrant import DIRECTION_CHARA_CHANGE, DIRECTION_STAY, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# chara_card.rb 557-564
IS_NOT_HOSTILE_DAMAGE = True
PHASE_ATTACK = "攻撃"
# chara_card.rb 549
THIRTEEN_EYES = [C.FEAT_THIRTEEN_EYES, C.FEAT_EX_THIRTEEN_EYES, C.FEAT_THIRTEEN_EYES_R]

PRIMES = [2, 3, 5, 7, 11, 13, 17]

# ---- Revive 版專用（全部只在 _db.USE_REVIVE 時生效）----
REVIVE_FALLING_STAR = (1401, 1402, 1403)      # 落花星：已「自壞」時只縮短 1 回合
REVIVE_EX_IN_THE_EVENING = 695                # Ex夜幕時分：另解除隊伍內 1 個輕度負面狀態
REVIVE_EX_REQUIEM = 707                       # Ex恩仇的鎮魂曲：另給對手「猛毒」(1回合)
# 輕度負面狀態與選取優先順序，同 chara_card.rb 20836 BAD_STATUS_REVOVARE（惡意贈禮）
REVIVE_LIGHT_BAD_STATUS = [
    [C.STATE_MOVE_DOWN, C.STATE_BIND],
    [C.STATE_PARALYSIS, C.STATE_ATK_DOWN, C.STATE_DEF_DOWN, C.STATE_POISON, C.STATE_SEAL, C.STATE_DARK],
    [C.STATE_BERSERK, C.STATE_STONE],
]


def _thirteen_eyes_on(ev):
    return len(set(ev.foe.current_chara_card.get_enable_feats(PHASE_ATTACK).keys()) & set(THIRTEEN_EYES)) > 0


def _state_down_add(ev, add, turn_if_new):
    st = ev.cc.status[C.STATE_STATE_DOWN]
    if st[1] > 0:
        st[1] += add
        if st[1] > 9:
            st[1] = 9
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STATE_DOWN, st[0], st[1])
    else:
        ev.set_state(st, 1, turn_if_new)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STATE_DOWN, st[0], st[1])


# ===========================================================================
# アトムハート
# ===========================================================================
@func()
def check_atom_heart_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ATOM_HEART)
    ev.check_feat(C.FEAT_ATOM_HEART)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_atom_heart_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATOM_HEART):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_ATOM_HEART])


@func()
def use_next_atom_heart_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATOM_HEART):
        ev.use_feat_event(ev.feats[C.FEAT_ATOM_HEART])
        ev.off_transform_sequence(False)


@func()
def finish_atom_heart_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATOM_HEART):
        foe = ev.foe
        owner = ev.owner
        foe_pow_before = foe.tmp_power
        owner_pow_before = owner.tmp_power
        foe.current_chara_card.reset_override_feats()
        foe.current_chara_card.reset_special_status()
        ev.off_field_effect(False)
        foe.current_chara_card.remove_singlton_method_rakshasa_stance_feat()
        foe.sealed_event()
        foe.point_check(POINT_CHECK_BATTLE)
        owner.point_check(POINT_CHECK_BATTLE)
        if foe_pow_before != foe.tmp_power:
            foe.point_rewrite_event()
        if owner_pow_before != owner.tmp_power:
            owner.point_rewrite_event()


@func()
def disable_atom_heart_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATOM_HEART):
        ev.feats_enable[C.FEAT_ATOM_HEART] = False


# ===========================================================================
# エレクトロサージェリー
# ===========================================================================
@func()
def check_electric_surgery_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ELECTRIC_SURGERY)
    ev.check_feat(C.FEAT_ELECTRIC_SURGERY)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_electric_surgery_feat(ev):
    if ev.feats_enable.get(C.FEAT_ELECTRIC_SURGERY):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_ELECTRIC_SURGERY])


@func()
def finish_electric_surgery_feat(ev):
    if ev.feats_enable.get(C.FEAT_ELECTRIC_SURGERY):
        ev.use_feat_event(ev.feats[C.FEAT_ELECTRIC_SURGERY])


@func()
def use_electric_surgery_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ELECTRIC_SURGERY):
        ost = ev.owner.current_chara_card.status
        ev.set_state(ost[C.STATE_PARALYSIS], 1, 3)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_PARALYSIS,
                         ost[C.STATE_PARALYSIS][0], ost[C.STATE_PARALYSIS][1])
        fst = ev.foe.current_chara_card.status
        buffed = ev.set_state(fst[C.STATE_PARALYSIS], 1, 3)
        if buffed:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_PARALYSIS,
                             fst[C.STATE_PARALYSIS][0], fst[C.STATE_PARALYSIS][1])
        ev.feats_enable[C.FEAT_ELECTRIC_SURGERY] = False


# ===========================================================================
# アシッドイーター
# ===========================================================================
@func()
def check_acid_eater_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ACID_EATER)
    ev.check_feat(C.FEAT_ACID_EATER)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_used_acid_eater_feat(ev):
    if ev.feats_enable.get(C.FEAT_ACID_EATER):
        ev.acid_eater_used = True


@func()
def finish_acid_eater_feat(ev):
    if ev.acid_eater_used:
        ev.foe.sealed_event()


@func()
def finish_next_acid_eater_feat(ev):
    if ev.acid_eater_used:
        ev.use_feat_event(ev.feats[C.FEAT_ACID_EATER])
        ev.cc.owner.move_action(-1)
        ev.cc.foe.move_action(-1)
    ev.feats_enable[C.FEAT_ACID_EATER] = False
    ev.acid_eater_used = False


# ===========================================================================
# デッドロック
# ===========================================================================
@func()
def check_dead_lock_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DEAD_LOCK)
    ev.check_feat(C.FEAT_DEAD_LOCK)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_dead_lock_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_LOCK):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DEAD_LOCK])


@func()
def finish_dead_lock_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_LOCK):
        ev.use_feat_event(ev.feats[C.FEAT_DEAD_LOCK])


@func()
def use_dead_lock_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEAD_LOCK):
        if not ev.instant_kill_guard_q(ev.foe):
            fst = ev.foe.current_chara_card.status
            buffed = ev.set_state(fst[C.STATE_STOP], 1, 1)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_STOP,
                                 fst[C.STATE_STOP][0], fst[C.STATE_STOP][1])
        ev.feats_enable[C.FEAT_DEAD_LOCK] = False


# ===========================================================================
# ベガーズバンケット
# ===========================================================================
@func()
def check_beggars_banquet_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BEGGARS_BANQUET)
    ev.check_feat(C.FEAT_BEGGARS_BANQUET)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_beggars_banquet_feat(ev):
    if ev.feats_enable.get(C.FEAT_BEGGARS_BANQUET):
        p = Feat.pow(ev.feats[C.FEAT_BEGGARS_BANQUET])
        if p != 50:
            ev.feats_enable[C.FEAT_BEGGARS_BANQUET] = False
        ev.use_feat_event(ev.feats[C.FEAT_BEGGARS_BANQUET])
        foe = ev.foe
        hps = [i for i in range(len(foe.hit_points)) if foe.hit_points[i] > 0]
        d = 5 if p == 50 else p
        if len(hps) > 0:
            ev.attribute_party_damage(foe, hps, 1, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM, d)


@func()
def ex_beggars_banquet_tmp_feat(ev):
    if ev.feats_enable.get(C.FEAT_BEGGARS_BANQUET) and Feat.pow(ev.feats[C.FEAT_BEGGARS_BANQUET]) == 50:
        # Ties on get_value_max: Ruby sort_by + pop keeps the last tied card for up to 5 table cards
        # (verified against the oracle in test_beggars_banquet_ex_tie*), same as a stable sort.
        srt = sorted(list(ev.owner.battle_table()), key=lambda c: c.get_value_max())
        ev.beggars_keep_card = srt.pop() if srt else None
        ev.owner.table = []  # owner.battle_table = []


@func()
def finish_ex_beggars_banquet_feat(ev):
    if ev.feats_enable.get(C.FEAT_BEGGARS_BANQUET) and Feat.pow(ev.feats[C.FEAT_BEGGARS_BANQUET]) == 50:
        if ev.beggars_keep_card is not None and ev.beggars_keep_card is not False:
            ev.cc.owner.grave_dealed_event([ev.beggars_keep_card])
        ev.beggars_keep_card = None
        ev.feats_enable[C.FEAT_BEGGARS_BANQUET] = False


# ===========================================================================
# スワンソング
# ===========================================================================
@func()
def check_swan_song_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SWAN_SONG)
    ev.check_feat(C.FEAT_SWAN_SONG)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_swan_song_feat(ev):
    pass


@func()
def finish_swan_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SWAN_SONG):
        ev.use_feat_event(ev.feats[C.FEAT_SWAN_SONG])
        if ev.owner.hit_point() >= Feat.pow(ev.feats[C.FEAT_SWAN_SONG]):
            ev.owner.damaged_event(ev.owner.hit_point() - 1, IS_NOT_HOSTILE_DAMAGE)
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DYING, ev.foe, 1))
        ev.feats_enable[C.FEAT_SWAN_SONG] = False


# ===========================================================================
# 懶惰の墓標
# ===========================================================================
@func()
def check_idle_grave_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_IDLE_GRAVE)
    ev.check_feat(C.FEAT_IDLE_GRAVE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_idle_grave_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_GRAVE):
        ev.use_feat_event(ev.feats[C.FEAT_IDLE_GRAVE])
        tmp_cards = ev.duel.rng.shuffle(ev.foe.cards)
        cards_num_before = len(ev.owner.cards)
        deal_count = 0
        steal_count = 2
        if len(ev.foe.cards) > 0:
            for c in tmp_cards:
                if steal_count > deal_count:
                    if ev.cc.owner.distance == 1 and (c.u_type == SWD or c.b_type == SWD):
                        ev.steal_deal(c)
                        deal_count += 1
                    elif ev.cc.owner.distance > 1 and (c.u_type == ARW or c.b_type == ARW):
                        ev.steal_deal(c)
                        deal_count += 1
                else:
                    break
        ev.feats_enable[C.FEAT_IDLE_GRAVE] = False
        if Feat.pow(ev.feats[C.FEAT_IDLE_GRAVE]) > 2 and (
                deal_count < 2 or (cards_num_before + 2) != len(ev.owner.cards)):
            return None
        _state_down_add(ev, 1, 1)


# ===========================================================================
# 慟哭の歌
# ===========================================================================
@func()
def check_sorrow_song_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SORROW_SONG)
    ev.check_feat(C.FEAT_SORROW_SONG)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_sorrow_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SORROW_SONG):
        if not _thirteen_eyes_on(ev):
            ev.foe.tmp_power = int(ev.foe.tmp_power // 2)
            ev.foe.point_rewrite_event()


@func()
def finish_sorrow_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SORROW_SONG):
        ev.use_feat_event(ev.feats[C.FEAT_SORROW_SONG])
        p = Feat.pow(ev.feats[C.FEAT_SORROW_SONG])
        if p == 0:
            return None
        ev.feats_enable[C.FEAT_SORROW_SONG] = False
        _state_down_add(ev, p, p)


@func()
def finish_ex_sorrow_song_feat(ev):
    if ev.feats_enable.get(C.FEAT_SORROW_SONG):
        ev.feats_enable[C.FEAT_SORROW_SONG] = False
        if Feat.pow(ev.feats[C.FEAT_SORROW_SONG]) == 0 and ev.duel.tmp_damage <= 0:
            _state_down_add(ev, 1, 1)


# ===========================================================================
# 紅蓮の車輪
# ===========================================================================
@func()
def check_red_wheel_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RED_WHEEL)
    ev.check_feat(C.FEAT_RED_WHEEL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_red_wheel_feat(ev):
    if ev.feats_enable.get(C.FEAT_RED_WHEEL):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_RED_WHEEL])


@func()
def finish_red_wheel_feat(ev):
    if ev.feats_enable.get(C.FEAT_RED_WHEEL):
        ev.use_feat_event(ev.feats[C.FEAT_RED_WHEEL])


@func()
def use_red_wheel_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RED_WHEEL):
        se = ev.duel.second_entrant()
        hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
        ev.attribute_party_damage(ev.foe, hps, int(ev.owner.tmp_power // 10), C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_HP_MIN)
        if _db.USE_REVIVE:
            add = 1 + ev.rand(2)                # Revive 版：自己的「能力降低」+1~2
            _state_down_add(ev, add, add)
        else:
            _state_down_add(ev, 1, 1)
        ev.feats_enable[C.FEAT_RED_WHEEL] = False


# ===========================================================================
# 赤い石榴
# ===========================================================================
@func()
def check_red_pomegranate_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RED_POMEGRANATE)
    ev.check_feat(C.FEAT_RED_POMEGRANATE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


RED_PEMEGRANTE_MESS_SET = [
    "RED_POMEGRANATE_RANDOM_HP_1",
    "RED_POMEGRANATE_RANDOM_HP_5",
    "RED_POMEGRANATE_RANDOM_HP_MAX",
    "RED_POMEGRANATE_RANDOME_HAND_0",
    "RED_POMEGRANATE_RANDOME_HAND_8",
    "RED_POMEGRANATE_RANDOME_HAND_15",
    None,
    "RED_POMEGRANATE_RANDOME_DAMEGE_ALL_1",
    "RED_POMEGRANATE_RANDOME_DAMEGE_ALL_3",
    "RED_POMEGRANATE_RANDOME_DAMEGE_ALL_5",
    "RED_POMEGRANATE_RANDOME_HEAL_ALL_1",
    "RED_POMEGRANATE_RANDOME_HEAL_ALL_3",
    "RED_POMEGRANATE_RANDOME_HEAL_ALL_5",
    "RED_POMEGRANATE_RANDOM_BOSS_HP_1",
    "RED_POMEGRANATE_RANDOM_BOSS_HP_5",
    "RED_POMEGRANATE_RANDOM_BOSS_HP_MAX",
]

RED_PEMEGRANTE_RAND_MOVE_MESS_SET = [
    "RED_POMEGRANATE_RANDOME_MOVE_M2",
    "RED_POMEGRANATE_RANDOME_MOVE_M1",
    "RED_POMEGRANATE_RANDOME_MOVE_0",
    "RED_POMEGRANATE_RANDOME_MOVE_2",
    "RED_POMEGRANATE_RANDOME_MOVE_1",
]


@func()
def finish_red_pomegranate_feat(ev):
    if ev.feats_enable.get(C.FEAT_RED_POMEGRANATE):
        ev.feats_enable[C.FEAT_RED_POMEGRANATE] = False
        ev.use_feat_event(ev.feats[C.FEAT_RED_POMEGRANATE])
        ev.owner.cured_event()
        effects = [("random_hp", 1), ("random_hp", 5), ("random_hp", 99),
                   ("random_hand", 0), ("random_hand", 8), ("random_hand", 15),
                   ("random_move", 0),
                   ("random_damage_all", 1), ("random_damage_all", 3), ("random_damage_all", 5),
                   ("random_heal_all", 1), ("random_heal_all", 3), ("random_heal_all", 5)]
        no = ev.rand(len(effects))
        getattr(ev, effects[no][0])(effects[no][1])
        if no < 3 and ev.instant_kill_guard_q(ev.foe):
            no += len(effects)
        if RED_PEMEGRANTE_MESS_SET[no] is not None:
            ev.owner.special_message_event(RED_PEMEGRANTE_MESS_SET[no])


@func()
def random_hp(ev, v=0):
    owner, foe = ev.owner, ev.foe
    if owner.hit_point() > v:
        owner.damaged_event(owner.hit_point() - v, IS_NOT_HOSTILE_DAMAGE)
    elif owner.hit_point() < v:
        owner.healed_event(v - owner.hit_point())
    if v == 99:
        foe.healed_event(ev.attribute_damage(C.ATTRIBUTE_ZAKURO, foe, v))
    elif foe.hit_point() > v:
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_ZAKURO, foe, v))
    elif foe.hit_point() > v:  # (sic) unreachable in Ruby too
        foe.healed_event(foe.hit_point() - v)
    elif foe.hit_point() < v:
        foe.healed_event(v - foe.hit_point())


@func()
def random_hand(ev, v=0):
    for ent in (ev.owner, ev.foe):
        if len(ent.cards) < v:
            cards = ev.duel.deck.draw_cards_event(v - len(ent.cards))
            for c in cards:
                ent.dealed_event(c)
            ent.special_dealed_event(cards)
        elif len(ent.cards) > v:
            aca = ev.duel.rng.shuffle(ent.cards)
            for a in range(len(ent.cards) - v):
                if a < len(aca) and aca[a] is not None:
                    ev.discard(ent, aca[a])


@func()
def random_move(ev, v=0):
    mp = ev.rand(4) - 2
    ev.cc.owner.move_action(mp)
    ev.cc.foe.move_action(mp)
    ev.owner.special_message_event(RED_PEMEGRANTE_RAND_MOVE_MESS_SET[mp + 2])


@func()
def random_damage_all(ev, v=0):
    hps = [i for i, h in enumerate(ev.owner.hit_points) if h > 0]
    if len(hps) > 0:
        ev.attribute_party_damage(ev.owner, hps, v, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL, 1,
                                  IS_NOT_HOSTILE_DAMAGE)
    hps = [i for i, h in enumerate(ev.foe.hit_points) if h > 0]
    if len(hps) > 0:
        ev.attribute_party_damage(ev.foe, hps, v, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


@func()
def random_heal_all(ev, v=0):
    for i in range(len(ev.owner.hit_points)):
        if ev.owner.hit_points[i] > 0:
            ev.owner.party_healed_event(i, v)
    for i in range(len(ev.foe.hit_points)):
        if ev.foe.hit_points[i] > 0:
            ev.foe.party_healed_event(i, v)


# ===========================================================================
# クロックワークス
# ===========================================================================
@func()
def check_clock_works_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CLOCK_WORKS)
    ev.check_feat(C.FEAT_CLOCK_WORKS)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_clock_works_feat(ev):
    if ev.feats_enable.get(C.FEAT_CLOCK_WORKS):
        ev.use_feat_event(ev.feats[C.FEAT_CLOCK_WORKS])
        ev.feats_enable[C.FEAT_CLOCK_WORKS] = False
        p = Feat.pow(ev.feats[C.FEAT_CLOCK_WORKS])
        num = ev.owner.get_battle_table_point(SPC) if p == 1 else p
        if num > 2:
            num = 2
        cards = ev.duel.get_event_deck(ev.owner).draw_cards_event(num)
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_event_card_dealed_event(cards)
        ev.duel.set_turn(ev.duel.turn + num)


# ===========================================================================
# タイムハント
# ===========================================================================
@func()
def check_time_hunt_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_TIME_HUNT)
    ev.check_feat(C.FEAT_TIME_HUNT)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_ex_time_hunt_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_HUNT) and Feat.pow(ev.feats[C.FEAT_TIME_HUNT]) == 5:
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_TIME_HUNT])


@func()
def use_time_hunt_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_HUNT):
        if not _thirteen_eyes_on(ev):
            ev.foe.tmp_power -= ev.duel.turn
            if ev.foe.tmp_power < 0:
                ev.foe.tmp_power = 0
            ev.foe.point_rewrite_event()


@func()
def finish_time_hunt_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_HUNT):
        ev.feats_enable[C.FEAT_TIME_HUNT] = False
        ev.use_feat_event(ev.feats[C.FEAT_TIME_HUNT])


# ===========================================================================
# タイムボム
# ===========================================================================
@func()
def check_time_bomb_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_TIME_BOMB)
    ev.check_feat(C.FEAT_TIME_BOMB)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_time_bomb_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_BOMB):
        if Feat.pow(ev.feats[C.FEAT_TIME_BOMB]) == 11 and ev.duel.turn not in PRIMES:
            ev.cc.owner.tmp_power += 7
        else:
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_TIME_BOMB])


@func()
def finish_time_bomb_feat(ev):
    if ev.feats_enable.get(C.FEAT_TIME_BOMB):
        ev.feats_enable[C.FEAT_TIME_BOMB] = False
        ev.use_feat_event(ev.feats[C.FEAT_TIME_BOMB])
        if ev.duel.turn in PRIMES:
            d = 4 if Feat.pow(ev.feats[C.FEAT_TIME_BOMB]) > 7 else 3
            if _db.USE_REVIVE:
                d -= 1                          # Revive 版：普通 2 點、Ex 3 點
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ===========================================================================
# インジイブニング
# ===========================================================================
@func()
def check_in_the_evening_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_IN_THE_EVENING)
    ev.check_feat(C.FEAT_IN_THE_EVENING)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_in_the_evening_feat(ev):
    if ev.feats_enable.get(C.FEAT_IN_THE_EVENING):
        ev.use_feat_event(ev.feats[C.FEAT_IN_THE_EVENING])
        ev.feats_enable[C.FEAT_IN_THE_EVENING] = False
        o = ev.cc.owner
        for i in range(len(o.chara_cards)):
            if o.hit_points[i] > 0 and o.chara_cards[i].rarity > 5:
                o.party_healed_event(i, int((o.chara_cards[i].rarity - 4) // 2))
        if _db.USE_REVIVE and ev.feats[C.FEAT_IN_THE_EVENING] == REVIVE_EX_IN_THE_EVENING:
            _revive_cure_one_light_status(ev)


def _revive_cure_one_light_status(ev):
    """Revive 版 Ex夜幕時分：解除隊伍內的 1 個輕度負面狀態。

    選取方式比照惡意贈禮（chara_card.rb 20857-）：狀態依優先層級各自洗牌，成員以出場角色優先。
    """
    rng = ev.duel.rng
    status_list = []
    for tier in REVIVE_LIGHT_BAD_STATUS:
        status_list.extend(rng.shuffle(list(tier)))
    o = ev.owner
    others = [i for i in range(len(o.hit_points)) if o.current_chara_card_no != i]
    order = [o.current_chara_card_no] + list(rng.shuffle(others))
    for s in status_list:
        for i in order:
            st = o.chara_cards[i].status[s]
            if st[1] > 0:
                st[1] = 0
                ev.off_buff_event(True, i, s, st[0])
                return


# ===========================================================================
# 終局のワルツ
# ===========================================================================
@func()
def check_final_waltz_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FINAL_WALTZ)
    ev.check_feat(C.FEAT_FINAL_WALTZ)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_final_waltz_feat(ev):
    if ev.feats_enable.get(C.FEAT_FINAL_WALTZ):
        ev.cc.owner.tmp_power += 5


@func()
def finish_final_waltz_feat(ev):
    if ev.feats_enable.get(C.FEAT_FINAL_WALTZ):
        ev.use_feat_event(ev.feats[C.FEAT_FINAL_WALTZ])


@func()
def use_final_waltz_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FINAL_WALTZ):
        foe = ev.foe
        fst = foe.current_chara_card.status
        if (_db.USE_REVIVE and ev.feats[C.FEAT_FINAL_WALTZ] in REVIVE_FALLING_STAR
                and fst[C.STATE_DEAD_COUNT][1] > 0):
            # Revive 版落花星：對手已「自壞」時只縮短 1 回合
            if fst[C.STATE_DEAD_COUNT][1] <= 1:
                ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                  fst[C.STATE_DEAD_COUNT][0])
                fst[C.STATE_DEAD_COUNT][1] = 0
                foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
            else:
                ev.update_buff_event(False, C.STATE_DEAD_COUNT, fst[C.STATE_DEAD_COUNT][0])
                fst[C.STATE_DEAD_COUNT][1] -= 1
        elif fst[C.STATE_DEAD_COUNT][1] > 0:
            if fst[C.STATE_DEAD_COUNT][1] <= 3:
                if ev.cc.status_update:
                    ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                      ev.cc.status[C.STATE_DEAD_COUNT][0])
                    fst[C.STATE_DEAD_COUNT][1] = 0
                    foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
                else:
                    for _ in range(fst[C.STATE_DEAD_COUNT][1]):
                        ev.update_buff_event(False, C.STATE_DEAD_COUNT, fst[C.STATE_DEAD_COUNT][0])
                    ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                     fst[C.STATE_DEAD_COUNT][0], 0)
                    foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
            else:
                for _ in range(3):
                    ev.update_buff_event(False, C.STATE_DEAD_COUNT, fst[C.STATE_DEAD_COUNT][0])
                fst[C.STATE_DEAD_COUNT][1] -= 3
                if not ev.cc.status_update:
                    buffed = ev.set_state(fst[C.STATE_DEAD_COUNT], 1, 3)
                    if buffed:
                        ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                         fst[C.STATE_DEAD_COUNT][0], fst[C.STATE_DEAD_COUNT][1])
        else:
            buffed = ev.set_state(fst[C.STATE_DEAD_COUNT], 1, Feat.pow(ev.feats[C.FEAT_FINAL_WALTZ]))
            if buffed:
                ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT,
                                 fst[C.STATE_DEAD_COUNT][0], fst[C.STATE_DEAD_COUNT][1])
        ev.feats_enable[C.FEAT_FINAL_WALTZ] = False


# ===========================================================================
# 自棄のソナタ
# ===========================================================================
@func()
def check_desperate_sonata_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DESPERATE_SONATA)
    ev.check_feat(C.FEAT_DESPERATE_SONATA)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_desperate_sonata_feat(ev):
    if ev.feats_enable.get(C.FEAT_DESPERATE_SONATA):
        ev.cc.owner.tmp_power += 1


@func()
def finish_desperate_sonata_feat(ev):
    if ev.feats_enable.get(C.FEAT_DESPERATE_SONATA):
        if ev.foe.get_direction() == DIRECTION_STAY:
            turn = 5 if Feat.pow(ev.feats[C.FEAT_DESPERATE_SONATA]) == 2 else 3
            fst = ev.foe.current_chara_card.status
            buffed = ev.set_state(fst[C.STATE_SEAL], 1, turn)
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_SEAL,
                                 fst[C.STATE_SEAL][0], fst[C.STATE_SEAL][1])
        ev.use_feat_event(ev.feats[C.FEAT_DESPERATE_SONATA])


@func()
def finish_turn_desperate_sonata_feat(ev):
    if ev.feats_enable.get(C.FEAT_DESPERATE_SONATA):
        ev.feats_enable[C.FEAT_DESPERATE_SONATA] = False


# ===========================================================================
# 剣闘士のマーチ
# ===========================================================================
@func()
def check_gladiator_march_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_GLADIATOR_MARCH)
    ev.check_feat(C.FEAT_GLADIATOR_MARCH)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_gladiator_march_feat(ev):
    if ev.feats_enable.get(C.FEAT_GLADIATOR_MARCH):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_GLADIATOR_MARCH])


@func()
def finish_gladiator_march_feat(ev):
    if ev.feats_enable.get(C.FEAT_GLADIATOR_MARCH):
        ev.feats_enable[C.FEAT_GLADIATOR_MARCH] = False
        ev.use_feat_event(ev.feats[C.FEAT_GLADIATOR_MARCH])
        heal = int((ev.duel.turn - 1) // 6) + 1
        o = ev.cc.owner
        for i in range(len(o.hit_points)):
            if o.hit_points[i] > 0:
                o.party_healed_event(i, heal)
        f = ev.foe
        for i in range(len(f.hit_points)):
            if f.hit_points[i] > 0:
                f.party_healed_event(i, 1)


# ===========================================================================
# 恩讐のレクイエム
# ===========================================================================
@func()
def check_requiem_of_revenge_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_REQUIEM_OF_REVENGE)
    ev.check_feat(C.FEAT_REQUIEM_OF_REVENGE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_requiem_of_revenge_feat(ev):
    if ev.feats_enable.get(C.FEAT_REQUIEM_OF_REVENGE):
        ev.cc.owner.tmp_power += 5


@func()
def finish_requiem_of_revenge_feat(ev):
    if ev.feats_enable.get(C.FEAT_REQUIEM_OF_REVENGE):
        ev.feats_enable[C.FEAT_REQUIEM_OF_REVENGE] = False
        ev.use_feat_event(ev.feats[C.FEAT_REQUIEM_OF_REVENGE])
        if _db.USE_REVIVE and ev.feats[C.FEAT_REQUIEM_OF_REVENGE] == REVIVE_EX_REQUIEM:
            # Revive 版 Ex：給予對戰對手「猛毒」(1回合)
            fst = ev.foe.current_chara_card.status
            if ev.set_state(fst[C.STATE_POISON2], 1, 1):
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_POISON2,
                                 fst[C.STATE_POISON2][0], fst[C.STATE_POISON2][1])
        if ev.duel.turn == C.BATTLE_TIMEOUT_TURN:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), Feat.pow(ev.feats[C.FEAT_REQUIEM_OF_REVENGE]),
                                      C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ===========================================================================
# おいしいミルク
# ===========================================================================
@func()
def check_delicious_milk_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DELICIOUS_MILK)
    ev.check_feat(C.FEAT_DELICIOUS_MILK)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_delicious_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DELICIOUS_MILK])


@func()
def use_ex_delicious_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK) and Feat.pow(ev.feats[C.FEAT_DELICIOUS_MILK]) > 10:
        ev.cc.owner.tmp_power += 4


@func()
def finish_change_delicious_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
        o = ev.owner
        if len([h for h in o.hit_points if h > 0]) <= 1 and o.direction == DIRECTION_CHARA_CHANGE:
            o.set_direction(DIRECTION_STAY)


@func()
def finish_delicious_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
        ev.use_feat_event(ev.feats[C.FEAT_DELICIOUS_MILK])
        ev.on_transform_sequence(True)
        ev.attribute_party_damage(ev.owner, ev.get_hps(ev.owner, True), 1, C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_ALL, 1, IS_NOT_HOSTILE_DAMAGE)


@func()
def finish_turn_delicious_milk_feat(ev):
    if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
        ev.feats_enable[C.FEAT_DELICIOUS_MILK] = False
        ev.off_transform_sequence(True)


# ===========================================================================
# やさしいお注射
# ===========================================================================
@func()
def check_easy_injection_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_EASY_INJECTION)
    ev.check_feat(C.FEAT_EASY_INJECTION)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_easy_injection_feat(ev):
    if ev.feats_enable.get(C.FEAT_EASY_INJECTION):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_EASY_INJECTION])


@func()
def finish_easy_injection_feat(ev):
    if ev.feats_enable.get(C.FEAT_EASY_INJECTION):
        ev.feats_enable[C.FEAT_EASY_INJECTION] = False
        ev.use_feat_event(ev.feats[C.FEAT_EASY_INJECTION])
        se = ev.duel.second_entrant()
        hps = [[i, se.hit_points[i]] for i in range(len(se.hit_points))
               if i != se.current_chara_card_no and se.hit_points[i] > 0]
        if len(hps) > 0:
            if len(hps) == 2 and hps[0][1] == hps[1][1]:
                hps[:] = ev.duel.rng.shuffle(hps)
            chp = sorted(hps, key=lambda a: a[1])[0]
            if chp[1] < ev.owner.hit_point():
                se.party_healed_event(chp[0], ev.owner.hit_point() - chp[1])
            elif chp[1] > ev.owner.hit_point():
                se.party_damaged_event(chp[0], chp[1] - ev.owner.hit_point())


# ===========================================================================
# たのしい採血
# ===========================================================================
@func()
def check_blood_collecting_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BLOOD_COLLECTING)
    ev.check_feat(C.FEAT_BLOOD_COLLECTING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_blood_collecting_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLOOD_COLLECTING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BLOOD_COLLECTING]) * \
            ev.cc.owner.get_battle_table_point(SPC)


@func()
def finish_blood_collecting_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLOOD_COLLECTING):
        ev.feats_enable[C.FEAT_BLOOD_COLLECTING] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLOOD_COLLECTING])
        o = ev.owner
        hps = [[i, o.hit_points[i]] for i in range(len(o.hit_points))
               if i != o.current_chara_card_no and o.hit_points[i] > 0]
        if len(hps) > 0:
            if len(hps) == 2 and hps[0][1] == hps[1][1]:
                hps[:] = ev.duel.rng.shuffle(hps)
            ev.attribute_party_damage(o, sorted(hps, key=lambda a: a[1])[0][0],
                                      int(o.get_battle_table_point(SPC)),
                                      C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_SINGLE, 1, IS_NOT_HOSTILE_DAMAGE)
        else:
            o.damaged_event(int(o.get_battle_table_point(SPC)), IS_NOT_HOSTILE_DAMAGE)
        if o.hit_point() <= 0:
            ev.foe.sealed_event()
