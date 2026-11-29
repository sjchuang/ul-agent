"""Batch 8 測試（chara_card.rb 8765-9766，feat_no 94-116）。
"""
from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *

FOE = 1031
FOE_HAND = [31, 32, 33, 34, 35]
# p1 後退到遠距離並以 槍4 攻擊（p1 取得先攻）
P1_BACK_SHOOT = {"dir": 1, "move": [[45, False]], "attack": [[55, True]]}
P1_HAND_SHOOT = [45, 55, 31, 32, 33]


def _draws(h0, h1, n=10):
    used = set(h0) | set(h1)
    return [i for i in range(1, 58) if i not in used][:n]


# 94 咆哮（1101 S:W*1）
def test_roar():
    sc = scenario([1101], [FOE], hand0=[6, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=348)


# 95 火炎のブレス（1102 L:A4+），對手兩人隊伍
def test_fire_breath():
    sc = scenario([1102], [FOE, 1001], hand0=[6, 27, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[27, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=350)


# 96 ワールウインド（20003 LMS:W*2）
def test_whirl_wind():
    sc = scenario([20003], [FOE], hand0=[1, 2, 3, 4, 5], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=352)


# 97 アクティブアーマ（191 S:D1+ 防禦）
def test_active_armor():
    h1 = [45, 31, 32, 33, 34]
    sc = scenario([191], [FOE], hand0=[21, 1, 2, 3, 4], hand1=h1,
                  turns=[{"p1": {"dir": -1, "move": [[45, False]], "attack": [[31, True], [32, True]]},
                          "p0": {"defend": [[21, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=355)


# アクティブアーマ 封印／解除（開場封印 1 回合，到期後解除變身）
def test_active_armor_seal_unseal():
    h0, h1 = [1, 2, 3, 4, 5], FOE_HAND
    sc = scenario([191], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  status0=[[C.STATE_SEAL, 1, 1]],
                  turns=[{"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}], dice=ALL_HIT)
    assert_match(sc)


# 98 マシンガン（192 LM:A3+），多個 seed 測亂數倍率
def test_scolor_attack():
    for seed in (1, 2, 3):
        sc = scenario([192], [FOE], hand0=[9, 10, 1, 2, 3], hand1=FOE_HAND,
                      turns=[{"p0": {"dir": 0, "attack": [[9, True], [10, True]]}}], dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=358)


# 99 ヒートシーカー（193 LMS:E2+，ATK=0）
def test_heat_seeker():
    sc = scenario([193], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=361)


# 99 ヒートシーカー pow9（199，麻痺解除）
def test_heat_seeker_9():
    sc = scenario([199], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND, status0=[[C.STATE_PARALYSIS, 1, 3]],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [1, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=363)


# 100 パージ（195 LMS:E2+,M2+ 移動），觸發 アクティブアーマ 封印變身
def test_purge():
    sc = scenario([195], [FOE], hand0=[30, 28, 1, 2, 3], hand1=FOE_HAND, damage0=[4],
                  turns=[{"p0": {"dir": 0, "move": [[30, True], [28, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=364)


# 100 パージ pow9（200）：近距離時對手受傷
def test_purge_9():
    sc = scenario([200], [FOE], hand0=[30, 28, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[30, True], [28, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=366)


# 101 ハイハンド（201 LMS:E2+ 防禦）
def test_high_hand():
    sc = scenario([201], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_HAND_SHOOT,
                  turns=[{"p1": P1_BACK_SHOOT, "p0": {"defend": [[14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=367)


# 102 ジャックポット（202 M:S1+,A1+,D1+ 防禦）
def test_jack_pot():
    h0, h1 = [1, 16, 21, 2, 3], [36, 39, 31, 32, 33]
    sc = scenario([202], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1, 20),
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]]},
                          "p0": {"defend": [[1, True], [16, False], [21, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=370)


# 102 ジャックポット pow3（208 M:S1+,A1+）
def test_jack_pot_3():
    h0, h1 = [1, 16, 2, 3, 4], [36, 39, 31, 32, 33]
    sc = scenario([208], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1, 20),
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]]},
                          "p0": {"defend": [[1, True], [16, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=372)


# 103 ローボール（203 LMS:S1+,A1+,M1+,E1+,D1+）
def test_low_ball():
    sc = scenario([203], [FOE], hand0=[1, 6, 7, 11, 21], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [6, True], [7, False], [11, True], [21, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=373)


# 104 ギャンブル（205 S:W*3）
def test_gamble():
    sc = scenario([205], [FOE], hand0=[6, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True], [3, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=376)


# 104 ギャンブル：ダメージ 1 → 即死
def test_gamble_death():
    sc = scenario([205], [FOE], hand0=[6, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True], [3, True]]},
                          "p1": {"defend": [[35, False], [34, False], [33, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=376)


# 105 バードケージ（211 LMS:S1+,A1+ 移動）
def test_bird_cage():
    sc = scenario([211], [FOE], hand0=[1, 6, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [6, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=379)


# 106 ハンギング（212 LM:A2+,M2+），對手開場呪縛
def test_hanging():
    sc = scenario([212], [FOE], hand0=[9, 30, 1, 2, 3], hand1=FOE_HAND, status1=[[C.STATE_BIND, 1, 3]],
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [30, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=382)


# 106 ハンギング pow6（218 LM:A3+,M2+）
def test_hanging_6():
    sc = scenario([218], [FOE], hand0=[10, 30, 1, 2, 3], hand1=FOE_HAND, status1=[[C.STATE_BIND, 1, 3]],
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [30, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=384)


# 107 ブラストオフ（213 S:S3+,A3+）
def test_blast_off():
    sc = scenario([213], [FOE], hand0=[6, 5, 10, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=385)


# 107 ブラストオフ pow8（219 MS:S3+,A3+，中距離）
def test_blast_off_8():
    sc = scenario([219], [FOE], hand0=[5, 10, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=387)


# 108 パペットマスター（215 L:S1+,A1+,D1+ 防禦）
def test_puppet_master():
    sc = scenario([215], [FOE], hand0=[1, 16, 21, 2, 3], hand1=P1_HAND_SHOOT,
                  turns=[{"p1": P1_BACK_SHOOT, "p0": {"defend": [[1, True], [16, False], [21, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=388)


# 109 C.T.L（221 LM:A4+,E1+），對手手牌有特殊卡
def test_ctl():
    sc = scenario([221], [FOE], hand0=[27, 11, 1, 2, 3], hand1=[41, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=391)


# 110 B.P.A（222 MS:E3+），對手出防禦牌
def test_bpa():
    sc = scenario([222], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}, "p1": {"defend": [[31, False], [32, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=394)


# 110 B.P.A pow5（228 LMS:E3+）
def test_bpa_5():
    sc = scenario([228], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}, "p1": {"defend": [[31, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=396)


# 111 L.A.R（223 LM:D3+ 防禦），受到傷害
def test_lar():
    h1 = [36, 55, 44, 31, 32]
    sc = scenario([223], [FOE], hand0=[25, 1, 2, 3, 4], hand1=h1, damage0=[5],
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False]]},
                          "p0": {"defend": [[25, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=397)


# 111 L.A.R pow2（229），混沌狀態
def test_lar_2():
    h1 = [36, 55, 56, 31, 32]
    sc = scenario([229], [FOE], hand0=[25, 1, 2, 3, 4], hand1=h1, damage0=[5], status0=[[C.STATE_CHAOS, 1, 3]],
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True]]},
                          "p0": {"defend": [[25, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=399)


# 112 S.S.S（225 LMS:E1,E2,E3 移動）
def test_sss():
    sc = scenario([225], [FOE], hand0=[11, 14, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [14, True], [15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=400)


# 113 カウンターラッシュ（20052 LMS:W*1）
def test_counter_rush():
    sc = scenario([20052], [FOE], hand0=[1, 2, 3, 4, 5], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True]]}, "p1": {"defend": [[31, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1373)


# 114 劫火（231 LMS:E2+）
def test_disaster_flame():
    sc = scenario([231], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=405)


# 115 煉獄（232 S:S5+,E2+），對手兩人隊伍
def test_hell_fire():
    sc = scenario([232], [1049, 1001], hand0=[6, 28, 14, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True], [14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=408)


# 115 煉獄 pow15（238 S:S6+,E2+）
def test_hell_fire_15():
    sc = scenario([238], [1049, 1001], hand0=[6, 56, 14, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True], [14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=410)


# 115 煉獄 pow14（2231，狀態解除＋ATK UP）
def test_hell_fire_14():
    sc = scenario([2231], [1049, 1001], hand0=[6, 28, 14, 1, 2], hand1=FOE_HAND, status0=[[C.STATE_POISON, 1, 3]],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True], [14, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1566)


# 116 眩彩（233 LMS:D3+,E1+ 防禦），對手手牌出完
def test_blindness():
    h1 = [45, 55, 56, 57, 31]
    sc = scenario([233], [FOE], hand0=[25, 11, 1, 2, 3], hand1=h1,
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True], [56, False], [57, True],
                                                                            [31, True]]},
                          "p0": {"defend": [[25, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=411)


# 116 眩彩 pow6（239，手牌 2 張以下）
def test_blindness_6():
    h1 = [45, 55, 56, 57, 31]
    sc = scenario([239], [FOE], hand0=[25, 11, 1, 2, 3], hand1=h1,
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True], [56, False]]},
                          "p0": {"defend": [[25, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=413)


# ---------------------------------------------------------------- 分支補測（audit）
# 104 ギャンブル pow0（210 S:W*4）：ダメージ 2 → 即死
def test_gamble_0():
    sc = scenario([210], [FOE], hand0=[6, 1, 2, 3, 4], hand1=[57, 35, 33, 31, 32],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]],
                                 "attack": [[1, True], [2, True], [3, True], [4, True]]},
                          "p1": {"defend": [[57, True], [35, False], [33, False]]}}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=378)
    assert any(x.get("event") == "dice" and x.get("damage") == 2 for x in r) or \
        any(x.get("event") == "game_end" for x in r), "預期傷害 2 → 即死"


# 104 ギャンブル：ダメージが 1 でない → 通常傷害（test_gamble 為大傷害；這裡擲骰全失敗＝0）
def test_gamble_miss():
    sc = scenario([205], [FOE], hand0=[6, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True], [3, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=376)


# 111 L.A.R：未受傷（只有 HP+1）
def test_lar_no_damage():
    h1 = [36, 37, 31, 32, 33]
    sc = scenario([223], [FOE], hand0=[25, 1, 2, 3, 4], hand1=h1, damage0=[5],
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[37, True]]},
                          "p0": {"defend": [[25, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=397)


# 115 煉獄：擲骰全失敗（傷害 0，不發生追加傷害）
def test_hell_fire_miss():
    sc = scenario([232], [1049, 1001], hand0=[6, 28, 14, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True], [14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=408)


# 115 煉獄：連續兩回合都命中（@hell_fire_feat_const_damage 歸零後再次發動；擲骰 1/4 成功避免一擊結束）
def test_hell_fire_two_turns():
    h0, h1 = [6, 28, 14, 26, 20], FOE_HAND
    sc = scenario([232], [1049, 1076], hand0=h0, hand1=h1, draws=[15, 1, 2, 3, 4, 5, 7, 8, 9, 10],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True], [14, True]]}},
                         {"p0": {"dir": 0, "attack": [[26, True], [20, True], [15, True]]}}],
                  dice=[5, 0, 0, 0] * 100)
    r = assert_match(sc, expect_feat=408)
    assert sum(1 for x in r if x.get("event") == "use_feat" and x.get("feat_id") == 408) == 2, "預期發動兩次"


# 109 C.T.L：對手手牌沒有特殊卡
def test_ctl_no_special():
    sc = scenario([221], [FOE], hand0=[27, 11, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=391)


# 110 B.P.A：對手沒有出牌（追加傷害 0）
def test_bpa_no_cards():
    sc = scenario([222], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=394)


# 110 B.P.A pow5：對手沒有出牌（不 +1）
def test_bpa_5_no_cards():
    sc = scenario([228], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=396)


# 106 ハンギング：對手沒有呪縛（0 傷害）
def test_hanging_no_bind():
    sc = scenario([212], [FOE], hand0=[9, 30, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [30, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=382)


# 106 ハンギング pow6：對手沒有呪縛（不 +1）
def test_hanging_6_no_bind():
    sc = scenario([218], [FOE], hand0=[10, 30, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [30, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=384)


# 105 → 106 連動：バードケージ後下一回合ハンギング（212）
def test_bird_cage_then_hanging():
    h0, h1 = [1, 6, 9, 30, 2], FOE_HAND
    sc = scenario([212], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [6, True]]}},
                         {"p0": {"dir": 0, "attack": [[9, True], [30, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=382)


# 116 眩彩：對手手牌還有剩（不減半，只重寫點數）
def test_blindness_hand_remaining():
    h1 = [45, 55, 56, 57, 31]
    sc = scenario([233], [FOE], hand0=[25, 11, 1, 2, 3], hand1=h1,
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True]]},
                          "p0": {"defend": [[25, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=411)


# 116 眩彩 pow6：對手手牌 3 張（超過上限，不減半）
def test_blindness_6_hand_3():
    h1 = [45, 55, 56, 57, 31]
    sc = scenario([239], [FOE], hand0=[25, 11, 1, 2, 3], hand1=h1,
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True]]},
                          "p0": {"defend": [[25, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=413)


# 100 パージ pow9：非近距離（不造成傷害）
def test_purge_9_far():
    sc = scenario([200], [FOE], hand0=[30, 28, 1, 2, 3], hand1=FOE_HAND, damage0=[3],
                  turns=[{"p0": {"dir": 0, "move": [[30, True], [28, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=366)


# 100 パージ後多回合：封印／MOV UP 遞減，封印中技能不發動
def test_purge_multi_turn():
    h0, h1 = [30, 28, 14, 1, 2], FOE_HAND
    sc = scenario([195], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1), damage0=[4],
                  turns=[{"p0": {"dir": 0, "move": [[30, True], [28, False]]}},
                         {"p0": {"dir": 0, "attack": [[14, True]]}}, {"p0": {"dir": 0}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=364)


# 99 ヒートシーカー pow9：沒有麻痺
def test_heat_seeker_9_no_paralysis():
    sc = scenario([199], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [1, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=363)


# 99 ヒートシーカー：ATK UP 持續到下一回合
def test_heat_seeker_next_turn():
    h0, h1 = [14, 9, 1, 2, 3], FOE_HAND
    sc = scenario([193], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}},
                         {"p0": {"dir": 0, "attack": [[9, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=361)


# 97 アクティブアーマ後下一回合麻痺
def test_active_armor_next_turn():
    h0, h1 = [21, 1, 2, 3, 4], [45, 31, 32, 33, 34]
    sc = scenario([191], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": {"dir": -1, "move": [[45, False]], "attack": [[31, True], [32, True]]},
                          "p0": {"defend": [[21, True]]}},
                         {"p0": {"dir": 0, "attack": [[1, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=355)


# 102 ジャックポット pow2（206 M:S1+,A1+,D1+）
def test_jack_pot_2():
    h0, h1 = [1, 16, 21, 2, 3], [36, 39, 31, 32, 33]
    sc = scenario([206], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1, 20),
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]]},
                          "p0": {"defend": [[1, True], [16, False], [21, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=371)


# 114 劫火 pow2（237）
def test_disaster_flame_2():
    for seed in (1, 2):
        sc = scenario([237], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND,
                      turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}], dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=407)


# 114 劫火 pow2：對手手牌只剩 1 張（aca[a] 為 nil 的分支）
def test_disaster_flame_2_short_hand():
    sc = scenario([237], [FOE], hand0=[14, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]},
                          "p1": {"dir": 0, "move": [[31, False], [32, False], [33, False], [34, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=407)


# 108 パペットマスター：多個 seed（亂數偷牌順序）
def test_puppet_master_seeds():
    for seed in (2, 3):
        sc = scenario([215], [FOE], hand0=[1, 16, 21, 2, 3], hand1=P1_HAND_SHOOT,
                      turns=[{"p1": P1_BACK_SHOOT, "p0": {"defend": [[1, True], [16, False], [21, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=388)


# 95 火炎のブレス：對手隊伍 3 人
def test_fire_breath_party3():
    sc = scenario([1102], [FOE, 1001, 1003], hand0=[6, 27, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[27, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=350)


# 113 カウンターラッシュ：對手沒有出防禦牌
def test_counter_rush_no_def():
    sc = scenario([20052], [FOE], hand0=[1, 2, 3, 4, 5], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1373)


# 116 眩彩 vs 十三の眼（對手 115 MS:S3,A3）：不減半
def test_blindness_vs_thirteen_eyes():
    h1 = [36, 35, 40, 31, 32]
    sc = scenario([233], [115], hand0=[25, 11, 1, 2, 3], hand1=h1,
                  turns=[{"p1": {"dir": 0, "move": [[36, False]], "attack": [[35, True], [40, True], [31, True],
                                                                            [32, True]]},
                          "p0": {"defend": [[25, True], [11, True]]}}], dice=ALL_HIT)
    r = assert_match(sc, expect_feat=411)
    assert any(x.get("event") == "use_feat" and x.get("feat_id") == 172 for x in r), "十三の眼沒有發動"
