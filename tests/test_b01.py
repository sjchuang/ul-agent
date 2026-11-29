"""Batch 1 測試：chara_card.rb 1743-2695 的被動技能。

武器專屬（資料庫中沒有角色卡持有、testkit 無法裝備武器）而無法測試的被動：
30 甲羅割り、35 呪印符、42 豊穣符、46 トレイドの仇敵、49 龍滅、50/53 呉越同舟、52 爽涼符、65 余焔符。
"""
from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *

FOE = 1031  # 7/3/5，沒有技能/被動
DRAWS = [41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 16, 17, 18, 19, 20, 26, 27]


def _hp(r, side, n=0):
    return [x for x in r if x.get("event") == "turn_end"][n]["sides"][side]["hp"]


def _last_status(r, side, st):
    """Ruby 紀錄最後一筆 snapshot 中某方狀態 st 的 [power, turn, resistance]。"""
    lr = [x for x in r if "sides" in x][-1]
    return dict((k, v) for k, v in lr["sides"][side]["status"]).get(st)


SEAL99 = [[C.STATE_SEAL, 1, 99]]  # 長期封印：用來觀察抵抗值（也順便封住技能）


# 26 2つの身体：防禦方受到傷害時，反射一半傷害給對手（隨機角色）
def test_double_boddy():
    sc = scenario([2111], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[6, 9, 10, 21, 22],
                  turns=[{"p1": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}],
                  draws=DRAWS, dice=[5] * 8 + [0] * 9 + ALL_MISS)
    r = assert_match(sc)
    assert _hp(r, 1)[0] < 7, "反射傷害沒有發生"


# 27 機知：移動力 +1（HP<3 再 +1），HP<=4 時抽移動事件卡
def test_wit_move():
    sc = scenario([2121], [FOE], hand0=[6, 1, 2, 21, 22], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]]}}], draws=DRAWS, dice=ALL_HIT)
    assert_match(sc)


def test_wit_low_hp_draw():
    sc = scenario([2121], [FOE], hand0=[6, 1, 2, 21, 22], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]]}}, {}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[11])
    r = assert_match(sc)
    te = [x for x in r if x.get("event") == "turn_end"]
    assert len(te[0]["sides"][0]["hand"]) > 4, "HP<=4 沒有抽到移動事件卡"


# 28 修羅：防禦方 HP<5 時回復 3，並在傷害後讓對手攻防移動下降
def test_curse_care():
    sc = scenario([2131], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[6, 9, 10, 21, 22],
                  turns=[{"p1": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}, {}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[10])
    r = assert_match(sc)
    assert any(x.get("event") == "turn_end" and x["sides"][1]["status"] for x in r), "沒有對手 debuff"


# 34 レジストウォール（中距離抵抗 100）＋ 修羅 debuff 被抵抗
def test_resist_wall_blocks_curse_care():
    sc = scenario([2131], [20032], hand0=[1, 2, 3, 4, 5], hand1=[6, 7, 9, 21, 22],
                  turns=[{"p1": {"dir": 0, "move": [[6, False]], "attack": [[7, True], [9, True]]}}, {}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[10], status1=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 1, C.STATE_SEAL)[2] == 100, "中距離時抵抗應為 100"


# 34 レジストウォール：移動到近距離時解除抵抗
def test_resist_wall_short():
    sc = scenario([2131], [20032], hand0=[6, 21, 22, 23, 24], hand1=[7, 8, 1, 2, 3],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]]},
                          "p1": {"dir": -1, "move": [[7, False], [8, False]], "attack": [[1, True], [2, True]]}},
                         {}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[10], status1=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 1, C.STATE_SEAL)[2] == 0, "近距離時抵抗應被清除"


# 29 白晄：對手滿血時多抽 pow 張
def test_white_light():
    sc = scenario([2171], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT)
    r = assert_match(sc)
    te = [x for x in r if x.get("event") == "turn_end"]
    assert len(te[0]["sides"][0]["hand"]) > 5, "白晄沒有抽牌"


# 31 身隠し（HP<=1/3 防禦 +15）、32 神威（狀態抵抗）、對手為 charactor 10
def test_carapace_kamuy():
    sc = scenario([30036], [91], hand0=[21, 22, 23, 1, 2], hand1=[6, 9, 10, 31, 32],
                  turns=[{"p0": {"defend": [[21, True]]},
                          "p1": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}, {}],
                  draws=DRAWS, dice=ALL_HIT, damage0=[7000])
    r = assert_match(sc)
    bp = [x for x in r if x.get("event") == "battle_point"][0]["bp"]
    assert bp[0] >= 15, "身隠し的防禦 +15 沒有出現"


# 32 神威：封印抵抗 92
def test_resist_kamuy():
    sc = scenario([30036], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, status0=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 0, C.STATE_SEAL)[2] == 92


# 39 収穫（HP<=1/2 抽 pow 張，非槍牌被對手搶走）、32 耐病抵抗
def test_harvest():
    sc = scenario([30040], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, damage0=[900])
    r = assert_match(sc)
    te = [x for x in r if x.get("event") == "turn_end"]
    assert len(te[0]["sides"][0]["hand"]) > 5 and len(te[0]["sides"][1]["hand"]) > 5, "収穫沒有抽牌/被搶牌"


# 33 カルドゥウス（牌組中有ノイクローム）：只設定 passives_enable，本批沒有可觀察效果
def test_revisers():
    sc = scenario([581, 561], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT)
    assert_match(sc)


# 36 従者の忠誠：隨機打到最後一位隊友的傷害改由當前角色承受
# seed 6：同一局面若隊長換成沒有此被動的 1046，反射傷害會打到 index 2（[7, 7, 2]）；
# 有従者の忠誠時改打到 index 0。
def test_loyalty():
    sc = scenario([1137, 1031, 1003], [2111], hand0=[6, 9, 10, 21, 22], hand1=[1, 2, 3, 4, 5],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}],
                  draws=DRAWS, dice=[5] * 8 + [0] * 9 + ALL_MISS, seed=6)
    r = assert_match(sc)
    assert _hp(r, 0) == [6, 7, 6], "従者の忠誠沒有把傷害轉到當前角色"


# 40 T.D.：隨機自身 ATK/DEF/MOVE 上升
def test_td():
    for seed in (1, 2, 3):
        sc = scenario([2181], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                      turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, seed=seed)
        r = assert_match(sc)
        assert any(x.get("event") == "turn_end" and x["sides"][0]["status"] for x in r)


# 41 ムーンシャイン：攻擊方丟棄對手 pow 張特殊牌並造成固定傷害
def test_moon_shine():
    sc = scenario([2141], [FOE], hand0=[6, 9, 10, 21, 22], hand1=[11, 12, 13, 31, 32],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}],
                  draws=DRAWS, dice=ALL_MISS)
    r = assert_match(sc)
    assert _hp(r, 1)[0] < 7, "沒有固定傷害"


# 43 踏みつけられた魂：封印抵抗 70
def test_resist_pumpkin():
    sc = scenario([20049], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, status0=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 0, C.STATE_SEAL)[2] == 70


# 44 A.W.C.S.（非指定距離受到傷害 x2）、45 装甲板（封印抵抗 90）
AWCS_DRAWS = [41, 42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 16, 17, 18, 19, 20]


def test_awcs():
    # 1052（ATK 8）移到近距離以 劍4+劍5+劍6 攻擊：23 對 DEF 8。
    # seed 1：防禦距離仍為初始 [2,3]，近距離傷害加倍（30）；seed 3：開場切換成 [1]，傷害不加倍（15）。
    for seed, expect in ((1, 30), (3, 15)):
        sc = scenario([30122], [1052], hand0=[21, 22, 23, 24, 25], hand1=[7, 8, 26, 28, 56],
                      turns=[{"p1": {"dir": -1, "move": [[7, False], [8, False]],
                                     "attack": [[26, True], [28, True], [56, True]]}}, {}],
                      draws=AWCS_DRAWS, dice=ALL_HIT, status0=SEAL99, seed=seed)
        r = assert_match(sc)
        d = [x for x in r if x.get("event") == "dice" and x["damage"] > 0]
        assert d and d[0]["damage"] == expect, f"seed {seed}: A.W.C.S. 傷害應為 {expect}"
        assert _last_status(r, 0, C.STATE_SEAL)[2] == 90


def test_awcs_mid():
    # 中距離（在 [2,3] 內）以 槍4+槍5+槍4 攻擊：傷害不加倍
    sc = scenario([30122], [1052], hand0=[21, 22, 23, 24, 25], hand1=[6, 27, 29, 55, 1],
                  turns=[{"p1": {"dir": 0, "move": [[6, False]], "attack": [[27, True], [29, True], [55, True]]}}, {}],
                  draws=AWCS_DRAWS, dice=ALL_HIT)
    r = assert_match(sc)
    d = [x for x in r if x.get("event") == "dice" and x["damage"] > 0]
    assert d and d[0]["damage"] == 13, "中距離傷害不應加倍（21-8=13）"


# 48 交錯する影：回合開始時 HP 低於對手則回復至相同
def test_projection():
    sc = scenario([20061], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, damage0=[5])
    r = assert_match(sc)
    assert _hp(r, 0)[0] >= 7  # 5 + 2（交錯する影）+ 1（休息回復）


# 51 藍玉の龍鱗：封印抵抗 90
def test_aquamarine():
    sc = scenario([30129], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, status0=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 0, C.STATE_SEAL)[2] == 90


# 54 光冠：封印抵抗 90
def test_byakhee():
    sc = scenario([30133], [FOE], hand0=[21, 22, 23, 24, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {}], draws=DRAWS, dice=ALL_HIT, status0=SEAL99)
    r = assert_match(sc)
    assert _last_status(r, 0, C.STATE_SEAL)[2] == 90


# 55 劫火：攻擊方隨機丟棄對手 pow 張手牌
def test_disaster_flame():
    sc = scenario([2231], [FOE], hand0=[6, 9, 10, 21, 22], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]]}}],
                  draws=DRAWS, dice=ALL_MISS)
    r = assert_match(sc)
    te = [x for x in r if x.get("event") == "turn_end"]
    assert len(te[0]["sides"][1]["hand"]) < 5, "劫火沒有丟棄對手手牌"
