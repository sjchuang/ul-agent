"""Batch 4 測試（chara_card.rb 4500-5576：茨の森〜影撃ち2）。

feat 20-26（HI_*，原版標註「未使用」）沒有任何角色卡持有，無法在 Ruby 端觸發。
"""
from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *


FOE = 1031  # 鋼鐵之男（無技能）
FOE_HAND = [31, 32, 33, 34, 35]

# p1 前進到近距離並以劍1攻擊（p1 移動力較高 → 先攻）
P1_SHORT_ATK = {"dir": -1, "move": [[36, False]], "attack": [[31, True]]}
# p1 停在中距離以槍攻擊
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[39, True], [40, True]]}
P1_HAND = [36, 39, 40, 31, 32]


# ---------------- 防禦技 ----------------
def test_thorn():
    # 3（茨の森 S:D2+,E2+）。近距離防禦：盾2 + 特2，防禦骰多於攻擊骰 → 反擊傷害
    sc = scenario([3], [FOE], hand0=[4, 14, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[4, False], [14, True]]}, "p1": P1_SHORT_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=7)


def test_thorn_reborn():
    # 2001（茨の森 MS:D3+,E3+ pow 9），中距離
    sc = scenario([2001], [FOE], hand0=[5, 15, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[5, False], [15, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=787)


def test_mirage():
    # 51（砂漠の蜃気楼 L:）。p1 後退到遠距離攻擊
    sc = scenario([51], [FOE], hand0=[21, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[21, True]]},
                          "p1": {"dir": 1, "move": [[36, False]], "attack": [[39, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=61)


def test_frenzy_eyes():
    # 52（狂気の眼窩 S:E1+）。近距離防禦 特1 → 對手手牌破壞 3 張
    sc = scenario([52], [FOE], hand0=[11, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[11, True]]}, "p1": P1_SHORT_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=64)


def test_blessing_blood():
    # 23（血の恵み LMS:E2+,D3+）。先受傷 4，防禦成功時回復
    sc = scenario([23], [FOE], hand0=[14, 5, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[14, True], [5, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=31)


def test_counter_preparation():
    # 43（反撃の狼煙 LMS:E1+）。防禦失敗 → 抽傷害數張
    sc = scenario([43], [FOE], hand0=[11, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[11, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=55)


def test_counter_preparation_pow1():
    # 44（反撃の狼煙 pow 1）
    sc = scenario([44], [FOE], hand0=[11, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[11, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=56)


def test_karmic_ring():
    # 62（因果の輪 LMS:E2+ pow 0 → 隨機翻轉對手戰鬥牌）
    sc = scenario([62], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[14, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=76)


def test_karmic_time():
    # 63（因果の刻 LMS:E4+；因果の輪 E2+ 也會同時發動）
    sc = scenario([63], [FOE], hand0=[15, 11, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[15, True], [11, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=79)


# ---------------- 移動技 ----------------
def test_karmic_string():
    # 61（因果の糸 LMS:E1+）。移動時出 特1 → 奪對手 1 張手牌
    sc = scenario([61], [FOE], hand0=[11, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=73)


def test_power_stock():
    # 22（必殺の構え LMS:E2+,M0）。移動出 特2 → ATK_UP
    sc = scenario([22], [FOE], hand0=[14, 9, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "attack": [[9, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=28)


def test_mortal_style():
    # 2021（必殺の構え(復活) LMS:E2+）
    sc = scenario([2021], [FOE], hand0=[14, 9, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "attack": [[9, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=793)


def test_mortal_style_stack():
    # 已帶 ATK_UP 8 / DEF_UP 9 與 ATK_DOWN / DEF_DOWN → 走 rand 加成與抵銷分支
    sc = scenario([2021], [FOE], hand0=[14, 9, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "attack": [[9, True]]}}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 8, 2], [C.STATE_DEF_UP, 9, 2],
                           [C.STATE_ATK_DOWN, 5, 2], [C.STATE_DEF_DOWN, 1, 2]])
    assert_match(sc, expect_feat=793)


# ---------------- 攻擊技 ----------------
def test_charge():
    # 32（突撃 M:M1+）。中距離 槍2 + 移1 → 攻擊後雙方前進 1
    sc = scenario([32], [FOE], hand0=[9, 7, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [7, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=40)


def test_charged_thrust():
    # 2031（チャージドスラスト LMS:A2+,M1+）
    sc = scenario([2031], [FOE], hand0=[9, 7, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [7, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=802)


def test_abyss():
    # 53（深淵 LMS:E3+ pow 0）。特3 → 特殊÷2 固定傷害
    sc = scenario([53], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=67)


def test_abyss_heal():
    # 59（深淵 pow 1 → 同時回復），先受傷
    sc = scenario([59], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}], dice=ALL_HIT, damage0=[3])
    assert_match(sc, expect_feat=69)


def test_rapid_sword():
    # 12（神速の剣 LM:S2+,A1+ pow 2）。中距離 劍2 + 槍1
    sc = scenario([12], [FOE], hand0=[3, 6, 1, 2, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [6, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=16)


def test_rapid_sword_pow1():
    # 18（神速の剣 LM:S3+,A3+ pow 1 → 加上劍數值）
    sc = scenario([18], [FOE], hand0=[5, 10, 1, 2, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=18)


def test_rapid_sword_r2():
    # 2011（神速の剣(復活) LM:A4+,S4+）
    sc = scenario([2011], [FOE], hand0=[27, 26, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [26, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=873)


def test_anger():
    # 13（怒りの一撃 S:E3+）。受傷 4 後前進到近距離，特3
    sc = scenario([13], [FOE], hand0=[6, 15, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[15, True]]}}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=19)


def test_shadow_shot():
    # 41（影撃ち LMS:E1+）。命中 → 對手麻痺。
    sc = scenario([41], [FOE], hand0=[11, 9, 10, 27, 1], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [9, True], [10, True], [27, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=49)


def test_red_fang():
    # 42（赫い牙 S:S3+,E3+；影撃ち E1+ 同時發動）。近距離 劍3 + 特3 → 毒
    sc = scenario([42], [FOE], hand0=[6, 5, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [15, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=52)


def test_purple_lightning():
    # 2001（紫電 MS:S4+,E3+）。近距離 劍4 + 特3 → 對手棄牌、自己抽牌
    sc = scenario([2001], [FOE], hand0=[6, 26, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [15, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=790)


# ---------------- 補充分支（audit） ----------------
P1_BIG_HAND = [56, 35, 33, 31, 36]
# p1 前進到近距離，以 劍6+劍3+劍2+劍1 攻擊（防禦失敗用）
P1_SHORT_BIG = {"dir": -1, "move": [[36, False]], "attack": [[56, True], [35, True], [33, True], [31, True]]}
# p1 停在中距離，以 槍4(55) 等攻擊
P1_MID_BIG_HAND = [55, 40, 39, 36, 37]
P1_MID_BIG = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [40, True], [39, True], [37, True]]}


def test_karmic_ring_flip():
    # 68（因果の輪 feat 78 LMS:E4+ pow 1 → 對手每張戰鬥牌必定翻面，不耗亂數）
    sc = scenario([68], [FOE], hand0=[15, 11, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[15, True], [11, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=78)


def test_karmic_time_pow1():
    # 69（因果の刻 feat 81 LMS:E8+ pow 1 → 連自己的戰鬥牌也收回）。特3+特2+特3(30反)+特2(29反)=10
    sc = scenario([69], [FOE], hand0=[15, 14, 30, 29, 1], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[15, True], [14, True], [30, False], [29, False]]},
                          "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=81)


def test_frenzy_eyes_pow8():
    # 58（狂気の眼窩 feat 66 S:D1+,E1+ pow 8 → 破壞張數多於對手手牌）
    sc = scenario([58], [FOE], hand0=[11, 21, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[11, True], [21, True]]}, "p1": P1_SHORT_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=66)


def test_thorn_all_miss():
    # 防禦骰 = 攻擊骰 = 0 → tmp_damage <= 0 但差值 0，不反擊
    sc = scenario([3], [FOE], hand0=[4, 14, 1, 2, 3], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[4, False], [14, True]]}, "p1": P1_SHORT_ATK}], dice=ALL_MISS)
    assert_match(sc, expect_feat=7)


def test_thorn_def_fail():
    # 攻擊骰全中、防禦骰全失敗 → 受傷，不反擊
    sc = scenario([3], [FOE], hand0=[4, 14, 1, 2, 3], hand1=P1_BIG_HAND,
                  turns=[{"p0": {"defend": [[4, False], [14, True]]}, "p1": P1_SHORT_BIG}],
                  dice=[5] * 16 + [0] * 100)
    assert_match(sc, expect_feat=7)


def test_blessing_blood_def_fail():
    # 23 防禦失敗（攻擊骰全中、防禦骰全失敗）→ 不回復
    sc = scenario([23], [FOE], hand0=[14, 5, 1, 2, 3], hand1=P1_MID_BIG_HAND,
                  turns=[{"p0": {"defend": [[14, True], [5, False]]}, "p1": P1_MID_BIG}],
                  dice=[5] * 13 + [0] * 100, damage0=[4])
    assert_match(sc, expect_feat=31)


def test_counter_preparation_def_success():
    # 43 防禦成功（全失敗骰）→ 不抽牌
    sc = scenario([43], [FOE], hand0=[11, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[11, True]]}, "p1": P1_MID_ATK}], dice=ALL_MISS)
    assert_match(sc, expect_feat=55)


def test_counter_preparation_pow3():
    # 49（反撃の狼煙 feat 57 LMS:E2+ pow 3）
    sc = scenario([49], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[14, True]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=57)


def test_shadow_shot_miss():
    # 41 攻擊落空 → 不麻痺
    sc = scenario([41], [FOE], hand0=[11, 9, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [9, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=49)


def test_red_fang_miss():
    # 42 攻擊落空 → 不中毒
    sc = scenario([42], [FOE], hand0=[6, 5, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=52)


def test_purple_lightning_miss():
    # 2001 攻擊落空 → 不棄牌不抽牌
    sc = scenario([2001], [FOE], hand0=[6, 26, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=790)


def test_purple_lightning_vs_player():
    # 對手是玩家卡（kind 0）：傷害多於對手手牌 → 抽牌數以對手手牌數為上限
    sc = scenario([2001], [1], hand0=[6, 26, 15, 5, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]],
                                 "attack": [[26, True], [15, True], [5, True], [4, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=790)


def test_anger_capped():
    # 13 受傷 7 → (最大HP-現在HP)*2 = 14 > pow 12，取上限
    sc = scenario([13], [FOE], hand0=[6, 15, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[15, True]]}}],
                  dice=ALL_HIT, damage0=[7])
    assert_match(sc, expect_feat=19)


def test_anger_full_hp():
    # 13 滿血 → 加成 0
    sc = scenario([13], [FOE], hand0=[6, 15, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[15, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=19)


def test_mirage_with_initiative():
    # 51 後退到遠距離且自己先攻 → 自己的攻擊階段不發動（initiative 為 true）；
    # 後半輪到對手攻擊時 initiative 變 false，蜃気楼才發動（DEF+2）
    sc = scenario([51], [FOE], hand0=[21, 22, 9, 3, 4], hand1=P1_HAND,
                  turns=[{"p0": {"dir": 1, "move": [[21, False], [22, False]], "attack": [[9, True]]},
                          "p1": {"dir": 0, "attack": [[39, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=61)


def test_charge_lv8():
    # 38（突撃 feat 42 LMS:S1+,M1+ pow 6）。近距離 劍1 + 移1 → 已在近距離仍呼叫 move_action(-1)
    sc = scenario([38], [FOE], hand0=[6, 1, 7, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [7, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=42)


def test_charged_thrust_long():
    # 2031 後退到遠距離，槍2 + 移2(15 反) → 前進 2 格
    sc = scenario([2031], [FOE], hand0=[6, 9, 15, 1, 2], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[9, True], [15, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=802)


def test_karmic_string_pow2():
    # 67（因果の糸 feat 75 LMS:E3+ pow 2 → 奪 2 張，兩次亂數）
    sc = scenario([67], [FOE], hand0=[15, 1, 2, 3, 4], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=75)


def test_power_stock_pow9():
    # 28（必殺の構え feat 30 LMS:E3+ pow 9）
    sc = scenario([28], [FOE], hand0=[15, 9, 1, 2, 3], hand1=FOE_HAND,
                  turns=[{"p0": {"dir": 0, "move": [[15, True]], "attack": [[9, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=30)


def test_blessing_blood_pow10():
    # 29（血の恵み feat 33 LMS:E2+,D5+ pow 10）
    sc = scenario([29], [FOE], hand0=[14, 5, 4, 1, 2], hand1=P1_HAND,
                  turns=[{"p0": {"defend": [[14, True], [5, False], [4, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, damage0=[5])
    assert_match(sc, expect_feat=33)


def test_shadow_shot_multi_turn():
    # 影撃ち命中但不擊倒 → 麻痺逐回合遞減（harness snapshot 修正後補測）
    sc = scenario([41], [1049], hand0=[11, 9, 10, 1, 2], hand1=FOE_HAND, draws=[5, 6, 7, 8, 3, 4, 36, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [9, True], [10, True]]}}, {}, {}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=49, expect_status=(1, C.STATE_PARALYSIS))
