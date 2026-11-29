from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# 全テストは厳密な assert_match (Ruby/Python ログ完全一致) で比較する。

# 偶數等級、無技能無被動的對手：1002 (lv2, 4/3/2)。NOFEAT_FOES 全是奇數等級 (1003 lv3, 其餘 lv1)
EVEN_FOE = 1002
DRAWS = [11, 12, 13, 16, 17, 18, 19, 20, 46, 47, 48, 49, 50]

# p1 前進到近距離、以劍 6+5+3 攻擊 (1052 ATK8 -> 22)
P1_CLOSE_ATK = {"dir": -1, "move": [[36, False]], "attack": [[56, True], [43, False], [35, True]]}
H1_CLOSE = [36, 56, 43, 35, 31]
# p1 中距離、以槍 4+5+3 攻擊 (1052 ATK8 -> 20)
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}
H1_MID = [36, 55, 44, 40, 31]


# 140 パーフェクトデッド：死の歯車 1112 (HP6, S:D3+)；HP 降到 1，受到致死傷害時反射
def test_perfect_dead():
    sc = scenario([1112], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT, damage0=[5])
    assert_match(sc, expect_feat=497)


# 141 破壊の歯車：絶望の歯車 1113 (S:W*3, pow2)；ダメージ2倍、自身HP半減
def test_destruct_gear():
    sc = scenario([1113], [1031], hand0=[6, 26, 28, 5, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [28, True], [5, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=500)


# 142 パワーシフト：ア・バオ・ア・クゥー 1116 (LMS:D3+)；受けるダメージを味方の誰かへ
def test_power_shift_party():
    sc = scenario([1116, 1001, 1022], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=506)


def test_power_shift_solo():
    # 味方がいない -> 自分に定数ダメージ
    sc = scenario([1116], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=506)


# 143 キルショット：渦の観測者 1117 (LM:A3+, pow3)
def test_kill_shot():
    sc = scenario([1117], [1031], hand0=[10, 9, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=508)


# 144 ディフレクト：帝の従者 1119 (LM:D3+, pow5)；最大ダメージ 5
def test_defrect():
    sc = scenario([1119], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=512)


# 145 炎の供物：守護者アスタロト 20007 (LMS:W*1 移動)；銃カードを捨ててドロー
def test_flame_offering():
    sc = scenario([20007], [1031], hand0=[21, 9, 10, 1, 27], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[21, False]]}}],
                  draws=DRAWS, dice=ALL_HIT)
    assert_match(sc, expect_feat=531)


# 146 黄金の手：アスタロト 20007 (S:S9+, ATK+6, 与ダメ分回復)。HP を減らしておく
def test_drain_hand():
    sc = scenario([20007], [1031], hand0=[6, 26, 28, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [28, True]]}}],
                  dice=ALL_HIT, damage0=[10])
    assert_match(sc, expect_feat=533)


# 147 焔の監獄：氷魔ブレンダン 20008 (LMS:M2+)；相手手札 5 枚以下なので破棄なし
def test_fire_prizon():
    sc = scenario([20008], [1031], hand0=[30, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[30, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=534)


# 148 時間停止：ブレンダン 20008 (M:M1+)；相手を STOP
def test_time_stop():
    sc = scenario([20008], [1031], hand0=[21, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[21, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=536)


# 149 即死防御：ブレンダン 20008 (S:D3+, pow1)；HP1 で致死ダメージを 0 に
def test_dead_guard():
    sc = scenario([20008], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT, damage0=[24])
    assert_match(sc, expect_feat=537)


# 150 奇数即死：アリス 20009 (LMS:W*1 防御)；相手 Lv1 -> 即死
def test_dead_blue():
    sc = scenario([20009], [1052], hand0=[1, 2, 3, 4, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[1, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=538)


def test_dead_blue_even():
    # 相手 Lv2 -> 何もしない
    sc = scenario([20009], [EVEN_FOE], hand0=[1, 2, 3, 4, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[1, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=538)


# 151 善悪の彼岸：アリス 20009 (LM:D3+, DEF+7)；防御成功で相手パーティの誰かに 2
# (W*1 の奇数即死も同時発動するので、偶数等級の相手を使う)
def test_evil_guard():
    sc = scenario([20009], [EVEN_FOE, 1001], hand0=[25, 24, 1, 2, 3], hand1=[36, 9, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=539)


# 152 道連れ：アリス 20009 (MS:W*3)；HP0 以下になるとき相手 HP を 1 に
def test_abyss_eyes():
    sc = scenario([20009], [EVEN_FOE], hand0=[1, 2, 3, 4, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[1, False], [2, False], [3, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, damage0=[13])
    assert_match(sc, expect_feat=540)


# 153 偶数即死：ベアトリス 20010 (LMS:W*1 攻撃)；近距離で 1 枚 (LM 技は不発)
def test_dead_red():
    sc = scenario([20010], [EVEN_FOE], hand0=[6, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=541)


def test_dead_red_odd():
    sc = scenario([20010], [1031], hand0=[6, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=541)


# 154 幽冥の夜：炎の聖女 20020 (S:S5+, ATK+7)；攻撃成功で最大手札+1
# (LMS:W*1 / W*2 の攻撃技 256 / 177 も同時発動)
def test_night_ghost():
    sc = scenario([20020], [1031], hand0=[6, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]}}, {}],
                  draws=DRAWS, dice=ALL_HIT)
    assert_match(sc, expect_feat=543)


# 155 人形の軍勢：炎の聖女 20011 (LM:W*3)；相手を麻痺・自壊・石化
def test_avatar_war():
    sc = scenario([20011], [1031], hand0=[9, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [10, True], [1, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=544)


# 156 混沌の渦：炎の聖女 20011 (S:W*2 防御)；手札を全て捨て、枚数分ダメージ
def test_confuse_pool():
    sc = scenario([20011], [1052], hand0=[21, 22, 1, 2, 3], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [22, True]]}, "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=545)


# 157 プロミネンス：炎の聖女 20011 (546 MS:W*1 移動, pow2)；HP 吸収 + ドロー
# (魂の器 1133 は同時に 175 守護霊 (DEF_UP 多ターン) が発動するので使わない)
def test_prominence():
    sc = scenario([20011], [1031], hand0=[21, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[21, False]]}}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[10])
    assert_match(sc, expect_feat=546)


# 158 バトルアックス：フロレンス 262 (S:S5+, ATK+6)
def test_battle_axe():
    sc = scenario([262], [1031], hand0=[6, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=551)


def test_battle_axe_paralysis():
    # 麻痺中はダメージ2倍 (麻痺は移動不可なので相手が近づく)
    sc = scenario([262], [1031], hand0=[28, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[28, True]]}, "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_PARALYSIS, 1, 1]])
    assert_match(sc, expect_feat=551)


# 159 MOAB：フロレンス 263 (LM:A8+, pow2)；相手全体と自身に 2
def test_moab():
    sc = scenario([263], [1031, 1001], hand0=[27, 10, 9, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [10, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=554)


# 160 オーバーヒート：フロレンス 265 (LMS:E2+,M2+, pow6)；自身 麻痺9 / DEF+6 9
def test_over_heat():
    # 9 ターンの状態は Ruby harness の status 参照スナップショットと合わないので、
    # 1 ターン目に相手 (1001 HP3) を倒して対局を終わらせる
    sc = scenario([265], [1001], hand0=[30, 14, 9, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[30, True], [14, True]], "attack": [[9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=557)


# 161 蒼き薔薇：マルセウス 301 (LM:D5+,S6+, DEF+相手HP)；防御成功で相手 HP 半減
def test_blue_rose():
    sc = scenario([301], [1031], hand0=[57, 56, 1, 2, 3], hand1=[36, 39, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[57, True], [56, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=560)


# ---------------------------------------------------------------------------
# 分支補測（audit）：攻擊成功 / 防禦失敗 / 非致死 等另一側分支
# 擲骰順序：每次戰鬥先擲攻方 bp 顆、再擲守方 bp 顆（>3 為成功）
# ---------------------------------------------------------------------------
def _dice(*runs):
    out = []
    for n, hit in runs:
        out += [5 if hit else 0] * n
    return out + [0] * 200


# 140：非致死（全部失敗 -> 傷害 0）-> 不反射
def test_perfect_dead_survive():
    sc = scenario([1112], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_CLOSE_ATK}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=497)


# 141：傷害 0 時不加倍，但自身 HP 仍減半
def test_destruct_gear_miss():
    sc = scenario([1113], [1031], hand0=[6, 26, 28, 5, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [28, True], [5, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=500)


# 142：傷害 <= 0 -> 不轉嫁
def test_power_shift_no_damage():
    sc = scenario([1116, 1001, 1022], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=506)


# 143：對手 1049 (HP10, DEF2) 出盾3 -> ATK = 對手 DEF(5)；攻方 5 顆全中、守方全失敗 -> 傷害 5 x3 = 15 (致死；不乘則存活)
def test_kill_shot_damage():
    sc = scenario([1117], [1049], hand0=[10, 9, 1, 2, 3], hand1=[35, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]},
                          "p1": {"dir": 0, "defend": [[35, False]]}}],
                  dice=_dice((12, False), (5, True)))
    assert_match(sc, expect_feat=508)


# 144：傷害 3 (< pow 5) -> 不變
def test_defrect_small():
    sc = scenario([1119], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                  dice=_dice((3, True)))
    assert_match(sc, expect_feat=512)


# 145：手上沒有槍牌 -> 不棄牌不抽牌
def test_flame_offering_no_gun():
    sc = scenario([20007], [1031], hand0=[21, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[21, False]]}}],
                  draws=DRAWS, dice=ALL_HIT)
    assert_match(sc, expect_feat=531)


# 146：攻擊失敗 -> 不回復
def test_drain_hand_miss():
    sc = scenario([20007], [1031], hand0=[6, 26, 28, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [28, True]]}}],
                  dice=ALL_MISS, damage0=[10])
    assert_match(sc, expect_feat=533)


# 147 棄牌分支：對手 20011 第 1 回合用プロミネンス (546) 抽 2 張 -> 手牌 6 張；
# 第 2 回合 20008 發動焔の監獄，隨機棄到 5 張並抽 1 張。
# （移動階段技：受核心 move 紀錄順序問題影響，只有順序不同）
def test_fire_prizon_discard():
    sc = scenario([20008], [20011], hand0=[30, 1, 2, 3, 4], hand1=[51, 31, 32, 33, 34],
                  turns=[{"p1": {"dir": 0, "move": [[51, True]]}},
                         {"p0": {"dir": 1, "move": [[30, True]]}}],
                  draws=DRAWS, dice=ALL_MISS)
    assert_match(sc, expect_feat=534)


# 149：非致死傷害 -> 照常受傷
def test_dead_guard_not_lethal():
    sc = scenario([20008], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=537)


# 151：防禦失敗（傷害 > 0）/ 傷害剛好 0 -> 都不反擊
def test_evil_guard_fail():
    sc = scenario([20009], [EVEN_FOE, 1001], hand0=[25, 24, 1, 2, 3], hand1=[36, 9, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[9, True]]}}],
                  dice=_dice((5, True)))
    assert_match(sc, expect_feat=539)


def test_evil_guard_zero():
    sc = scenario([20009], [EVEN_FOE, 1001], hand0=[25, 24, 1, 2, 3], hand1=[36, 9, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[9, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=539)


# 152：非致死 -> 不發動道連れ
def test_abyss_eyes_survive():
    sc = scenario([20009], [EVEN_FOE], hand0=[1, 2, 3, 4, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[1, False], [2, False], [3, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=540)


# 154：攻擊失敗 -> 手牌上限不變
def test_night_ghost_miss():
    sc = scenario([20020], [1031], hand0=[6, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]}}, {}],
                  draws=DRAWS, dice=ALL_MISS)
    assert_match(sc, expect_feat=543)


# 157：自身滿血（回復無效果）
def test_prominence_full_hp():
    sc = scenario([20011], [1031], hand0=[21, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[21, False]]}}],
                  draws=DRAWS, dice=ALL_MISS)
    assert_match(sc, expect_feat=546)


# 160 pow 8 變體 (559)：フロレンス 270，麻痺 3 回合 / DEF+8 9 回合
# Ruby harness 的 status 是參照快照（多回合時回合數會被之後的遞減覆蓋），所以和 test_over_heat 一樣
# 在第 1 回合擊倒對手 (1001 HP3) 結束對局。多回合版（遮掉 status 回合數後）另外人工比對過一致。
def test_over_heat_pow8():
    sc = scenario([270], [1001], hand0=[30, 14, 9, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[30, True], [14, True]], "attack": [[9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=559)


# 161：防禦失敗（傷害 > 0）-> 對手 HP 不減半
def test_blue_rose_fail():
    sc = scenario([301], [1031], hand0=[57, 56, 1, 2, 3], hand1=[36, 39, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[57, True], [56, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]]}}],
                  dice=_dice((5, True)))
    assert_match(sc, expect_feat=560)
