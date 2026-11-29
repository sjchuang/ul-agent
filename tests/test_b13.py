from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# Batch 13: feat 207-229 (chara_card.rb 14029-15044)
GATE = 20016  # boss: 氷の門 720 / 炎の門 721 / 崩れる門 722 / 叫ぶ門 723
P1_IDLE = [31, 32, 33, 34, 35]


def _p1_attacks(card, move=36):
    return {"dir": 0, "move": [[move, False]], "attack": [[card, True]]}


# ---------------- 207 ひみつのお薬 (406 Lv1: 718 LM:S1+,D1+,E1+ 防御)
def test_secret_medicine():
    sc = scenario([406, 411], [1031], hand0=[1, 21, 11, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[1, True], [21, True], [11, True]]},
                          "p1": _p1_attacks(40)}],
                  dice=ALL_HIT, damage0=[0, 4])
    assert_match(sc, expect_feat=718)


# ---------------- 208 氷の門 (turn 1 odd, foe Lv1 odd)
def test_ice_gate():
    sc = scenario([GATE], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=720)


# ---------------- 209 炎の門 (turn 2 even; foe Lv2 even)
def test_fire_gate():
    sc = scenario([GATE], [412], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0}}, {"p0": {"dir": 0, "attack": [[1, True]]}}],
                  draws=[16, 17, 18, 19, 20, 46, 47, 48, 49, 50],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=721)


# ---------------- 210 崩れる門 (move LMS:W*1)
def test_break_gate():
    sc = scenario([GATE], [1031], hand0=[6, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=722)


# ---------------- 211 叫ぶ門 (defence M:D3+, no damage -> party damage)
def test_shout_of_gate():
    sc = scenario([GATE], [1031, 1001], hand0=[5, 21, 22, 23, 1], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[5, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=723)


# ---------------- 212 フュリアスアンガー (411 Lv1: 724 MS:S2+,A2+ 攻撃)
def test_ferreous_anger_no_stick():
    sc = scenario([411], [1031], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=724)


def test_ferreous_anger_stick_atk():
    sc = scenario([411], [1031], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_STICK, 1, 1]], status1=[[C.STATE_POISON, 1, 1]])
    assert_match(sc, expect_feat=724)


def test_ferreous_anger_stick_def_pow10():
    # 418 Lv3: 726 (pow 10). 729 move LMS:S1+,A1+ -> no move cards; 731 defence
    sc = scenario([418], [1031], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_STICK, 2, 1], [C.STATE_POISON, 1, 1]])
    assert_match(sc, expect_feat=726)


# ---------------- 213 ネームオブチャリティ (412 Lv2: 727 move LMS:S2+,A2+)
def test_name_of_charity():
    sc = scenario([412], [1031], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[3, True], [9, True]], "attack": [[1, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=727)


def test_name_of_charity_stick():
    sc = scenario([412], [1031], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[3, True], [9, True]], "attack": [[1, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_STICK, 1, 1]])
    assert_match(sc, expect_feat=727)


# ---------------- 214 グッドウィル (413 Lv3: 730 defence MS:D2+,M1+)
def test_good_will():
    sc = scenario([413], [1031], hand0=[24, 21, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [21, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_HIT, damage0=[4], status0=[[C.STATE_STICK, 2, 1]])
    assert_match(sc, expect_feat=730)


# ---------------- 215 グレードベンジェンス (415 Lv5: 733 L:S6+,A6+)
def test_great_vengeance():
    sc = scenario([415], [1031, 1001], hand0=[25, 56, 29, 9, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[25, False]], "attack": [[56, True], [29, True], [9, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_STICK, 1, 1]])
    assert_match(sc, expect_feat=733)


# ---------------- 216 無辜の魂 (421 Lv1: 736 move LMS:W*1,M0)
def test_innocent_soul():
    sc = scenario([421], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[1, True]]}}],
                  draws=[16, 17, 18, 19, 20],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=736)


# ---------------- 217 無謬の行い (422 Lv2: 739 move LM:E1+)
def test_infallible_deed():
    sc = scenario([422], [1031, 1001], hand0=[11, 6, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [6, False]]}}],
                  dice=ALL_MISS, damage1=[0, 1])
    assert_match(sc, expect_feat=739)


# ---------------- 218 無為の運命 (423 Lv3: 742 LM:A3+,S3+)
def test_idle_fate():
    sc = scenario([423], [1001, 1031], hand0=[5, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=742)


# ---------------- 219 無念の裁き (425 Lv5: 745 defence MS:D3+,E3+)
def test_regrettable_judgment():
    sc = scenario([425], [1049], hand0=[25, 15, 1, 2, 3], hand1=[36, 29, 55, 37, 38],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [15, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True]]}}],
                  dice=[6] * 14 + [1] * 20, damage0=[3])
    assert_match(sc, expect_feat=745)


# ---------------- 220 罪業の蠢き (431 Lv1: 748 defence LM:E1+,M1+)
def test_sin_wriggle():
    sc = scenario([431], [1031], hand0=[11, 21, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[11, True], [21, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_HIT, events=True)
    assert_match(sc, expect_feat=748)


# ---------------- 221 懶惰の呻き (432 Lv2: 751 LM:A3+,E1+)
def test_idle_groan():
    sc = scenario([432], [1031], hand0=[10, 11, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=751)


def test_idle_groan_even():
    sc = scenario([432], [1031], hand0=[10, 11, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [11, True]]}}],
                  draws=[16], dice=ALL_HIT)
    assert_match(sc, expect_feat=751)


# ---------------- 222 汚濁の囁き (433 Lv3: 754 move LMS:S0,A0,D0,E2+)
def test_contamination_sorrow_steal():
    # p0 は手札 5 -> 特3 を出して 4 枚、相手 5 枚 -> 1 枚奪う
    sc = scenario([433], [1031], hand0=[15, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=754)


# ---------------- 223 蹉跌の犇めき (435 Lv5: 757 LMS:S1+,A1+,E1+ 攻撃)
def test_failure_groan():
    sc = scenario([435], [1031], hand0=[1, 6, 11, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [6, True], [11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=757)


# ---------------- 224 大聖堂 (441 Lv1: 760 defence MS:E2+)
def test_cathedral():
    sc = scenario([441], [1031], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": _p1_attacks(40)}],
                  dice=[6] * 6 + [1] * 6 + [1] * 6 + [6] * 6 + [1] * 20)
    assert_match(sc, expect_feat=760)


# ---------------- 225 冬の夢 (442 Lv2: 763 MS:S3+,A3+)
def test_winter_dream():
    sc = scenario([442], [1031], hand0=[5, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT, events=True)
    assert_match(sc, expect_feat=763)


# ---------------- 226 夜はやさし (443 Lv3: 766 move MS:M2+,D1+)
def test_tender_night():
    sc = scenario([443], [1031], hand0=[15, 21, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[15, False], [21, True]]}}],
                  dice=ALL_MISS, damage0=[3], events=True)
    assert_match(sc, expect_feat=766)


# ---------------- 227 しあわせの理由 (445 Lv5: 769 move LMS:E3+)
def test_fortunate_reason():
    sc = scenario([445], [1031], hand0=[15, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}, {"p0": {"dir": 0}}],
                  draws=[16, 17, 18, 19, 20],
                  dice=ALL_MISS, events=True)
    assert_match(sc, expect_feat=769)


# ---------------- 228 RudNum (451 Lv1: 772 S:S3+,M1+)
def test_rud_num():
    sc = scenario([451], [1031], hand0=[6, 5, 21, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=772)


# ---------------- 229 von541 (452 Lv2: 775 defence LMS:D1+,E1+)
def test_von_num():
    sc = scenario([452], [1049], hand0=[21, 11, 1, 2, 3], hand1=[36, 29, 55, 27, 37],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True], [27, True]]}}],
                  dice=[6] * 18 + [1] * 20)
    assert_match(sc, expect_feat=775)


def test_break_gate_turn5():
    # turn 5 (5 の倍数) -> 自身に pow ダメージ
    idle = {"p0": {"dir": 0}}
    sc = scenario([GATE], [1031], hand0=[6, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[idle, idle, idle, idle, {"p0": {"dir": 0, "move": [[6, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=722)


def test_contamination_sorrow_give():
    # p0 4 枚 / p1 2 枚 -> 相手に 1 枚渡す
    sc = scenario([433], [1031], hand0=[15, 1, 2, 3, 4], hand1=[36, 37, 38, 31, 32],
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]},
                          "p1": {"dir": 0, "move": [[36, False], [37, False], [38, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=754)


# ======================================================================
# Audit additions: untested branches / pow variants
# ======================================================================

# 208 氷の門: foe Lv2 (even) on turn 1 -> ATK+ only, no constant damage
def test_ice_gate_no_damage():
    sc = scenario([GATE], [412], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=720)


# 211 叫ぶ門: damage taken -> no party damage
def test_shout_of_gate_damaged():
    sc = scenario([GATE], [1049, 1001], hand0=[5, 21, 22, 23, 1], hand1=[36, 29, 55, 37, 38],
                  turns=[{"p0": {"dir": 0, "defend": [[5, False]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True]]}}],
                  dice=[6] * 14 + [1] * 40)
    assert_match(sc, expect_feat=723)


# 213 ネームオブチャリティ: foe is a player card -> no seal
def test_name_of_charity_player_foe():
    sc = scenario([412], [1], hand0=[3, 9, 1, 2, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[3, True], [9, True]], "attack": [[1, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=727)


# 214 グッドウィル: 棍術 ATK mode (no heal, mode flips) / no 棍術
def test_good_will_stick_atk():
    sc = scenario([413], [1031], hand0=[24, 21, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [21, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_HIT, damage0=[4], status0=[[C.STATE_STICK, 1, 1]])
    assert_match(sc, expect_feat=730)


def test_good_will_no_stick():
    sc = scenario([413], [1031], hand0=[24, 21, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [21, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=730)


# 215 グレードベンジェンス: DEF mode (no extra damage) / no 棍術 / ATK mode with 0 damage
def _gv(**kw):
    return scenario([415], [1076, 1073], hand0=[25, 56, 29, 9, 1], hand1=P1_IDLE,
                    turns=[{"p0": {"dir": 1, "move": [[25, False]],
                                   "attack": [[56, True], [29, True], [9, True]]}}], **kw)


def test_great_vengeance_stick_def():
    assert_match(_gv(dice=[6] * 12 + [1] * 60, status0=[[C.STATE_STICK, 2, 1]]), expect_feat=733)


def test_great_vengeance_no_stick():
    assert_match(_gv(dice=[6] * 12 + [1] * 60), expect_feat=733)


def test_great_vengeance_stick_atk_partial():
    # ATK mode, 7 damage to the 9-HP foe -> 7 constant damage to a random foe party member
    assert_match(_gv(dice=[6] * 7 + [1] * 60, status0=[[C.STATE_STICK, 1, 1]]), expect_feat=733)


def test_great_vengeance_stick_atk_miss():
    assert_match(_gv(dice=ALL_MISS, status0=[[C.STATE_STICK, 1, 1]]), expect_feat=733)


# 216 無辜の魂: pow 4 (737) -> HP-3; pow 5 (738, W*2) -> HP-3
def test_innocent_soul_pow4():
    sc = scenario([423], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[1, True]]}}],
                  draws=[16, 17, 18, 19, 20, 46],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=737)


def test_innocent_soul_pow5():
    sc = scenario([428], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True]]}}],
                  draws=[16, 17, 18, 19, 20, 46, 47],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=738)


# 217 無謬の行い: move point not above the foe's -> no forced change
def test_infallible_deed_not_exceed():
    sc = scenario([422], [1031, 1001], hand0=[11, 6, 1, 2, 3], hand1=[36, 37, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]},
                          "p1": {"dir": 0, "move": [[36, False], [37, False]]}}],
                  dice=ALL_MISS, damage1=[0, 1])
    assert_match(sc, expect_feat=739)


# HP ties: Ruby's sort{} picks the same element as a stable sort for parties of <= 3
def test_infallible_deed_tie():
    sc = scenario([422], [1031, 1001, 1022], hand0=[11, 6, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [6, False]]}}],
                  dice=ALL_MISS, damage1=[0, 0, 2])
    assert_match(sc, expect_feat=739)


def test_infallible_deed_tie_all():
    sc = scenario([422], [1031, 1001, 1022], hand0=[11, 6, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [6, False]]}}],
                  dice=ALL_MISS, damage1=[4, 0, 2])
    assert_match(sc, expect_feat=739)


# 218 無為の運命: foe survives -> cards_max unchanged; kill -> foe draws up to 4 afterwards
def test_idle_fate_no_kill():
    sc = scenario([423], [1076, 1031], hand0=[5, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0, "move": [[31, True], [32, True]]}},
                         {"p0": {"dir": 0}}],
                  draws=[16, 17, 46, 47, 48, 49],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=742)


def test_idle_fate_kill_cards_max():
    sc = scenario([423], [1001, 1031], hand0=[5, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0, "move": [[31, True], [32, True]]}},
                         {"p0": {"dir": 0}}],
                  draws=[16, 17, 46, 47, 48, 49],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=742)


# 219 無念の裁き: owner survives -> nothing
def test_regrettable_judgment_survive():
    sc = scenario([425], [1049], hand0=[25, 15, 1, 2, 3], hand1=[36, 29, 55, 37, 38],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [15, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True]]}}],
                  dice=[6] * 3 + [1] * 40)
    assert_match(sc, expect_feat=745)


# 220 罪業の蠢き: no damage -> event deck untouched
def test_sin_wriggle_no_damage():
    sc = scenario([431], [1031], hand0=[11, 21, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[11, True], [21, False]]}, "p1": _p1_attacks(40)}],
                  dice=ALL_MISS, events=True)
    assert_match(sc, expect_feat=748)


# 221 懶惰の呻き pow 10 (438: 753 LM:A4+,E1+) -> -7
def test_idle_groan_pow10():
    sc = scenario([438], [1031], hand0=[27, 11, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=753)


# 223 蹉跌の犇めき: drain the deck (47 -> 8) so that pow(13) - deck size > 0
def test_failure_groan_damage():
    def burn(p0c, p1c):
        return {"p0": {"dir": 0, "move": [[c, False] for c in p0c]},
                "p1": {"dir": 0, "move": [[c, False] for c in p1c]}}
    # p0 always includes a 移 card (no W*n,M0 / no E2+ -> 無辜/汚濁 stay off)
    sc = scenario([435], [1073], hand0=[7, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[burn([7, 2, 3, 4, 5], [31, 32, 33, 34, 35]),
                         burn([8, 16, 17, 18, 19], [36, 37, 38, 39, 40]),
                         burn([9, 20, 21, 22, 23], [46, 47, 48, 49, 50]),
                         burn([10, 24, 25, 26, 28], [51, 52, 53, 54]),
                         {"p0": {"dir": 0, "attack": [[1, True], [6, True], [11, True]]}}],
                  draws=[8, 16, 17, 18, 19, 36, 37, 38, 39, 40,
                         9, 20, 21, 22, 23, 46, 47, 48, 49, 50,
                         10, 24, 25, 26, 28, 51, 52, 53, 54, 55,
                         1, 6, 11, 12, 13, 56, 57, 41, 42],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=757)


# 224 大聖堂: second roll is worse -> first result restored; pow 3 variant (448: 762)
def test_cathedral_keep_first():
    sc = scenario([441], [1031], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": _p1_attacks(40)}],
                  dice=[1] * 6 + [6] * 6 + [6] * 6 + [1] * 6 + [1] * 20)
    assert_match(sc, expect_feat=760)


def test_cathedral_pow3():
    sc = scenario([448], [1031], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": _p1_attacks(40)}],
                  dice=[6] * 6 + [1] * 12 + [6] * 3 + [1] * 3 + [1] * 40)
    assert_match(sc, expect_feat=762)


# 225 冬の夢 pow 10 (448: 765) -> 3 turns
def test_winter_dream_pow10():
    sc = scenario([448], [1031], hand0=[5, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_MISS, events=True)
    assert_match(sc, expect_feat=765)


# 226 夜はやさし pow 2 (450: 768 MS:M1+,D2+) -> 3 turns
def test_tender_night_pow2():
    sc = scenario([450], [1031], hand0=[21, 24, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[21, False], [24, True]]}}],
                  dice=ALL_MISS, damage0=[3], events=True)
    assert_match(sc, expect_feat=768)


# 229 von541: exactly 10 -> reflect; below -> normal damage; pow 6 (458: 777) -> line 8
def test_von_num_boundary():
    sc = scenario([452], [1049], hand0=[21, 11, 1, 2, 3], hand1=[36, 29, 55, 27, 37],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True], [27, True]]}}],
                  dice=[6] * 10 + [1] * 40)
    assert_match(sc, expect_feat=775)


def test_von_num_below():
    sc = scenario([452], [1049], hand0=[21, 11, 1, 2, 3], hand1=[36, 29, 55, 27, 37],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True], [27, True]]}}],
                  dice=[6] * 9 + [1] * 40, damage1=[0])
    assert_match(sc, expect_feat=775)


def test_von_num_pow6():
    sc = scenario([458], [1049], hand0=[21, 11, 1, 2, 3], hand1=[36, 29, 55, 27, 37],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[29, True], [55, True], [27, True]]}}],
                  dice=[6] * 8 + [1] * 40)
    assert_match(sc, expect_feat=777)
