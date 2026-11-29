"""Batch 3 測試（chara_card.rb 3565-4499）。"""
from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *

FOE_HAND = [31, 32, 33, 34, 35]
# p1 前進一格（36 = 槍1/移1 反面）→ 近距離
P1_FWD = {"dir": -1, "move": [[36, False]]}


# ---------------- feats ----------------
def test_smash():
    # グリュンワルド Lv1（21，強打 S:S1*2）。p0 前進到近距離，劍1+劍1
    sc = scenario([21], [1031], hand0=[6, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=25)


def test_aiming():
    sc = scenario([1], [1031], hand0=[9, 6, 7, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [7, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1)


def test_strike():
    # エヴァリスト Lv2（2，雷撃 S:E2+）。近距離，特1+特1+劍3；命中後對手隨機棄牌
    sc = scenario([2], [1031], hand0=[6, 11, 13, 5, 1], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[11, True], [13, True], [5, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=4)


def test_combo_and_smash():
    # アベル Lv3（33，連続技 S:S1,S2,S3 + 強打 S:S3+）。p1 前進到近距離
    sc = scenario([33], [1031], hand0=[1, 3, 5, 21, 22], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"attack": [[1, True], [3, True], [5, True]]}, "p1": P1_FWD}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=43)
    assert_match(sc, expect_feat=38)


def test_precision_fire_long():
    # エヴァリスト(復活) 2001（精密射撃 LM:A5+）。後退到遠距離，槍5+槍4 → 追加 5-2 傷害
    sc = scenario([2001], [1031], hand0=[6, 29, 27, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[29, True], [27, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=784)


def test_precision_fire_mid():
    sc = scenario([2001], [1031], hand0=[29, 27, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"attack": [[29, True], [27, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=784)


def test_bloody_howl():
    # グリュンワルド(復活) 2021（ブラッディハウル MS:S5+,E3+）。中距離，劍5+特×3
    sc = scenario([2021], [1031], hand0=[28, 11, 13, 14, 1], hand1=FOE_HAND,
                  turns=[{"p0": {"attack": [[28, True], [11, True], [13, True], [14, True]]}}],
                  dice=ALL_HIT, damage0=[5])
    assert_match(sc, expect_feat=799)


def test_sword_dance_combo3():
    # アベル(復活) 2031（ソードダンス S:S3+）。劍1,2,3 → 追加 1+2 傷害
    sc = scenario([2031], [1031], hand0=[1, 3, 5, 21, 22], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"attack": [[1, True], [3, True], [5, True]]}, "p1": P1_FWD}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=805)


def test_sword_dance_x2():
    # 劍1,3,5 → ATK×2
    sc = scenario([2031], [1031], hand0=[1, 5, 28, 21, 22], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"attack": [[1, True], [5, True], [28, True]]}, "p1": P1_FWD}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=805)


# ---------------- states（用無技能怪物）----------------
T1 = {"p0": {"attack": [[9, True]], "defend": [[22, True]]}, "p1": {"attack": [[39, True]], "defend": [[21, True]]}}
T2 = {"p0": {"attack": [[10, True]], "defend": [[2, True]]}, "p1": {"attack": [[40, True]], "defend": [[31, True]]}}
T3 = {"p0": {"attack": [[27, True]]}, "p1": {"defend": [[32, True]]}}
H0 = [9, 10, 22, 27, 1]
H1 = [21, 39, 40, 31, 32]
DRAWS = [2, 3, 4, 5, 33, 34, 35, 6, 7, 8]


def _st(status0=None, status1=None, special0=None, special1=None, p0=1076, p1=1049, turns=(T1, T2, T3),
        dice=ALL_HIT):
    return scenario([p0], [p1], hand0=H0, hand1=H1, turns=list(turns), draws=DRAWS, dice=dice,
                    status0=status0, status1=status1, special0=special0, special1=special1)


def test_state_stigmata():
    assert_match(_st(status0=[[C.STATE_STIGMATA, 1, 3]], status1=[[C.STATE_STIGMATA, 1, 2]]),
                 expect_status=(0, C.STATE_STIGMATA))


def test_state_down():
    assert_match(_st(status0=[[C.STATE_STATE_DOWN, 1, 2]], status1=[[C.STATE_STATE_DOWN, 1, 3]]),
                 expect_status=(1, C.STATE_STATE_DOWN))


def test_state_down_floor_zero():
    # 能力低下 turn 9 → tmp_power 夾到 0
    assert_match(_st(status0=[[C.STATE_STATE_DOWN, 1, 9]], turns=(T1,)), expect_status=(0, C.STATE_STATE_DOWN))


def test_state_stick_attack():
    assert_match(_st(status0=[[C.STATE_STICK, 1, 3]]))


def test_state_stick_defence():
    assert_match(_st(status0=[[C.STATE_STICK, 2, 3]]), expect_status=(0, C.STATE_STICK))


def test_state_curse():
    # 1052（ATK8）槍4+槍2+槍3 對 1001，詛呪 turn 6 → 傷害上限 4
    t = [{"p0": {"attack": [[27, True], [10, True], [9, True]]}}]
    assert_match(_st(status0=[[C.STATE_CURSE, 1, 6]], p0=1052, p1=1001, turns=t))


def test_state_bless2():
    assert_match(_st(status0=[[C.STATE_BLESS, 1, 2]]), expect_status=(0, C.STATE_BLESS))


def test_state_bless3():
    assert_match(_st(status0=[[C.STATE_BLESS, 1, 3]], status1=[[C.STATE_BLESS, 1, 1]]),
                 expect_status=(0, C.STATE_BLESS))


KILL_T2 = [{}, {"p0": {"attack": [[27, True], [10, True], [9, True]]}}]   # 第 2 回合 1052 擊殺 1001
KILL_T1 = [{"p0": {"attack": [[27, True], [10, True], [9, True]]}}]       # 第 1 回合擊殺


def test_state_dark():
    # turn 3 → 第 1 回合結束遞減為 2，第 2 回合戰鬥中結束對局
    assert_match(_st(status0=[[C.STATE_DARK, 1, 3]], p0=1052, p1=1001, turns=KILL_T2),
                 expect_status=(0, C.STATE_DARK))


def test_state_dark_expire():
    assert_match(_st(status0=[[C.STATE_DARK, 1, 1]], turns=(T1,)))


def test_state_doll():
    # finish_doll_state 掛在 determine_move_phase 之後：turn 3 → 2，第 1 回合擊殺
    assert_match(_st(status0=[[C.STATE_DOLL, 1, 3]], p0=1052, p1=1001, turns=KILL_T1))


def test_state_doll_expire():
    assert_match(_st(status0=[[C.STATE_DOLL, 1, 1]], turns=(T1,)))


# ---------------- special states ----------------
def test_special_cat():
    # turn 4 → 不會歸零（歸零時呼叫的 off_transform_sequence 屬 batch 23）
    assert_match(_st(special0=[[C.SPECIAL_STATE_CAT, 1, 4]]))


def test_special_dealing_restriction():
    assert_match(_st(special0=[[C.SPECIAL_STATE_DEALING_RESTRICTION, 2, 2]], turns=(T1,)))


MOVE_H0 = [6, 7, 9, 22, 1]
MOVE_DRAWS = [2, 3, 4, 5, 33, 34, 35, 8, 10, 11]


def test_special_constraint():
    # 行動制限：前進禁止（1）。不出移動牌
    t = [{"p0": {"dir": -1}}, {"p0": {"dir": 0}}]
    sc = scenario([1076], [1049], hand0=MOVE_H0, hand1=H1, turns=t, draws=MOVE_DRAWS,
                  dice=ALL_HIT, special0=[[C.SPECIAL_STATE_CONSTRAINT, 1, 2]])
    assert_match(sc)


def test_special_magnetic():
    t = [{"p0": {"dir": -1, "move": [[6, False]]}}, {"p0": {"dir": -1, "move": [[7, False]]}}]
    sc = scenario([1076], [1049], hand0=MOVE_H0, hand1=H1, turns=t, draws=MOVE_DRAWS,
                  dice=ALL_HIT, special0=[[C.SPECIAL_STATE_MAGNETIC_FIELD, 1, 1]])
    assert_match(sc)


def test_special_stuffed_toys():
    assert_match(_st(special0=[[C.SPECIAL_STATE_STUFFED_TOYS, 1, 2]]))


def test_special_monitoring():
    assert_match(_st(special0=[[C.SPECIAL_STATE_MONITORING, 1, 2]]))


def test_special_time_lag_draw():
    assert_match(_st(special0=[[C.SPECIAL_STATE_TIME_LAG_DROW, 1, 2]]))


def test_special_time_lag_buff():
    assert_match(_st(special0=[[C.SPECIAL_STATE_TIME_LAG_BUFF, 2, 2]], turns=(T1,)))


def test_special_machine_cell():
    assert_match(_st(special0=[[C.SPECIAL_STATE_MACHINE_CELL, 1, 3]]))


def test_special_ax_guard():
    assert_match(_st(special1=[[C.SPECIAL_STATE_AX_GUARD, 1, 3]]))


def test_special_time_lag_draw_initiative():
    # p0 出移動牌取得先攻 → set_initiative 後抽 4 張
    t = [{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True]]}}]
    sc = scenario([1076], [1049], hand0=MOVE_H0, hand1=H1, turns=t, draws=MOVE_DRAWS,
                  dice=ALL_HIT, special0=[[C.SPECIAL_STATE_TIME_LAG_DROW, 1, 2]])
    assert_match(sc)


def test_strike_miss():
    # 雷撃發動但全部未命中 → tmp_damage 0，不洗牌也不棄牌
    sc = scenario([2], [1031], hand0=[6, 11, 13, 5, 1], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[11, True], [13, True], [5, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=4)


def test_bloody_howl_miss():
    # ブラッディハウル發動但未命中：仍以 tmp_power/10 的固定傷害吸血
    sc = scenario([2021], [1031], hand0=[28, 11, 13, 14, 1], hand1=FOE_HAND,
                  turns=[{"p0": {"attack": [[28, True], [11, True], [13, True], [14, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=799)


# ---------------- 嚴格多回合（harness snapshot 修正後補測）----------------
def test_state_dark_multi_turn():
    # 3 回合逐回合遞減到期
    assert_match(_st(status0=[[C.STATE_DARK, 1, 3]], status1=[[C.STATE_DARK, 1, 2]]),
                 expect_status=(0, C.STATE_DARK))


def test_state_doll_multi_turn():
    assert_match(_st(status0=[[C.STATE_DOLL, 1, 3]], status1=[[C.STATE_DOLL, 1, 2]]),
                 expect_status=(0, C.STATE_DOLL))


def test_special_constraint_with_move_cards():
    # 行動制限（前進禁止）下仍出移動牌並選擇前進／後退
    t = [{"p0": {"dir": -1, "move": [[6, False]]}}, {"p0": {"dir": 1, "move": [[7, False]]}}, {"p0": {"dir": -1}}]
    sc = scenario([1076], [1049], hand0=MOVE_H0, hand1=H1, turns=t, draws=MOVE_DRAWS,
                  dice=ALL_HIT, special0=[[C.SPECIAL_STATE_CONSTRAINT, 1, 2]])
    assert_match(sc)


def test_special_constraint_backward():
    # 後退禁止（2）＋停留禁止（4）
    for pw in (2, 4, 7):
        t = [{"p0": {"dir": 1, "move": [[6, False]]}}, {"p0": {"dir": 0, "move": [[7, False]]}}]
        sc = scenario([1076], [1049], hand0=MOVE_H0, hand1=H1, turns=t, draws=MOVE_DRAWS,
                      dice=ALL_HIT, special0=[[C.SPECIAL_STATE_CONSTRAINT, pw, 2]])
        assert_match(sc)


def test_special_states_multi_turn_expire():
    # 各特殊狀態 turn 2 → 3 回合內到期（CAT 到期呼叫 batch 23 的 off_transform_sequence，另測）
    for st in (C.SPECIAL_STATE_TIME_LAG_BUFF, C.SPECIAL_STATE_MAGNETIC_FIELD,
               C.SPECIAL_STATE_MACHINE_CELL, C.SPECIAL_STATE_AX_GUARD):
        assert_match(_st(special0=[[st, 1, 2]], special1=[[st, 2, 1]]))


def test_special_dealing_restriction_multi_turn():
    # 配牌制限會改變補牌，後續回合不指定出牌
    assert_match(_st(special0=[[C.SPECIAL_STATE_DEALING_RESTRICTION, 1, 2]],
                     special1=[[C.SPECIAL_STATE_DEALING_RESTRICTION, 2, 1]], turns=(T1, {}, {})))


def test_special_cat_expire():
    assert_match(_st(special0=[[C.SPECIAL_STATE_CAT, 1, 1]]))
