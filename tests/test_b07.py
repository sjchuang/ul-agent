import json

from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C


def _dmg(r, n=0):
    """Ruby 紀錄の第 1 回合 n 番目の dice 紀錄の damage"""
    return [x for x in r if x.get("event") == "dice" and x["turn"] == 1][n]["damage"]


def _status_t1(r, side):
    te = next(x for x in r if x.get("event") == "turn_end" and x["turn"] == 1)
    return [k for k, _ in te["sides"][side]["status"]]

# 中距離開始。p1 は技なし怪物。


def test_moon_shine():
    # 141 Lv1: ムーンシャイン 240 (MS:E1+) 中距離で特1 → 相手手札の特殊カードを1枚破棄
    sc = scenario([141], [1031], hand0=[11, 1, 2, 3, 4], hand1=[41, 42, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "attack": [[11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=240)


def test_moon_shine_pow2():
    # 143 Lv3: ムーンシャイン 241 (pow2)
    sc = scenario([143], [1031], hand0=[11, 1, 2, 3, 4], hand1=[41, 42, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [3, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=241)


def test_rapture():
    # 142 Lv2: ラプチュア 243 (S:D3+,M1+) 近距離で防御成功 → 相手を麻痺
    sc = scenario([142], [1031], hand0=[6, 25, 21, 1, 2], hand1=[31, 33, 35, 36, 37],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[25, True], [21, False]]},
                          "p1": {"dir": 0, "attack": [[31, True]]}}],
                  dice=ALL_MISS)
    r = assert_match(sc, expect_feat=243)
    assert _dmg(r, 1) <= 0 and C.STATE_PARALYSIS in _status_t1(r, 1)


def test_rapture_fail():
    # 防御失敗 → 麻痺なし
    sc = scenario([142], [1031], hand0=[6, 25, 21, 1, 2], hand1=[31, 33, 35, 36, 37],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[25, True], [21, False]]},
                          "p1": {"dir": 0, "attack": [[31, True], [33, True], [35, True]]}}],
                  dice=[0] * 5 + [5] * 3 + [0] * 200)   # p1 防御5個 → p1 攻撃9個中3命中 → p0 防御全失敗
    r = assert_match(sc, expect_feat=243)
    assert _dmg(r, 1) > 0 and C.STATE_PARALYSIS not in _status_t1(r, 1)


def test_doomsday_mid():
    # 143 Lv3: ドゥームスデイ 246 (LMS:S1+,A1+,M0) 中距離 → 毒
    sc = scenario([143], [1031], hand0=[16, 17, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=246)


def test_doomsday_short():
    # 相手が前進して近距離 → 石化
    sc = scenario([143], [1031], hand0=[16, 17, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]},
                          "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=246)


def test_doomsday_long():
    # 相手が後退して遠距離 → バーサーク
    sc = scenario([143], [1031], hand0=[16, 17, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]},
                          "p1": {"dir": 1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=246)


def test_hell():
    # 145 Lv5: hellboundheart 249 (LMS:S3+,A3+) (3+3)/5 → 1 ダメージ
    sc = scenario([145], [1031], hand0=[5, 10, 20, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [20, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=249)


def test_awaking():
    # 153 Lv3: スーパーヒロイン 258 (LMS:S3+,A3+,E2+) 移動フェイズ
    sc = scenario([153], [1031], hand0=[5, 10, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[5, True], [10, True], [14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=258)


def test_moving_one():
    # 161 Lv1: 近距離移動 264 (LM:S3+) → 必ず近距離
    sc = scenario([161], [1031], hand0=[5, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[5, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=264)


def test_moving_one_level():
    # 163 Lv3 vs Lv1 怪物: 移動力 +1
    sc = scenario([163], [1031], hand0=[5, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[5, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=265)


def test_arrogant_one():
    # 162 Lv2: 下位防御 267 (LM:D3+,S1+) 中距離で防御、相手レベル未満なら 1 ダメージ
    sc = scenario([162], [1031], hand0=[25, 1, 2, 3, 4], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [1, True]]},
                          "p1": {"dir": 0, "attack": [[40, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=267)


def test_eating_one():
    # 163 Lv3: 食らうもの 270 (S:S4+,M1+) 近距離、ATK+移動×4、後退
    sc = scenario([163], [1031], hand0=[6, 26, 21, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=270)


def test_reviving_one():
    # 165 Lv5: 蘇るもの 273 (LMS:E3+) 移動フェイズ
    sc = scenario([165], [1031], hand0=[15, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=273)


def test_white_light():
    # 171 Lv1: ホワイトライト 276 (LMS:E2+) 相手HP最大 → 4枚ドロー
    sc = scenario([171], [1031], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  draws=[5, 6, 7, 8, 9, 10, 16, 17, 18, 19],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=276)


def test_white_light_damaged():
    sc = scenario([171], [1031], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  draws=[5, 6, 7, 8, 9, 10, 16, 17, 18, 19],
                  dice=ALL_MISS, damage1=[2])
    assert_match(sc, expect_feat=276)


def test_crystal_shield():
    # 172 Lv2: クリスタル・M 279 (MS:D2+,E2+) 防御後に使用カードを手札へ
    sc = scenario([172], [1031], hand0=[24, 14, 1, 2, 3], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]},
                          "p1": {"dir": 0, "attack": [[40, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=279)


def test_snow_balling():
    # 173 Lv3: スノーボーリング 282 (LM:A4+,E1+) 攻撃成功でパーティの誰かに2
    sc = scenario([173], [1031, 1001], hand0=[27, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=282)
    assert _dmg(r, 0) > 0


def test_snow_balling_miss():
    sc = scenario([173], [1031, 1001], hand0=[27, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_MISS)
    r = assert_match(sc, expect_feat=282)
    assert _dmg(r, 0) <= 0


def test_solvent_rain():
    # 175 Lv5: ソルベントレイン 285 (S:S1+,A1+,E1+,M1+)
    sc = scenario([175], [1031], hand0=[6, 16, 11, 21, 17], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]],
                                 "attack": [[16, True], [11, True], [21, False], [17, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=285)


def test_awaking_door():
    # 181 Lv1: 知覚の扉 306 (LMS:W*2) ランダムバフ + HP-1
    sc = scenario([181], [1031], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=306)


def test_awaking_door_seed2():
    sc = scenario([181], [1031], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True]]}}],
                  dice=ALL_MISS, seed=7)
    assert_match(sc, expect_feat=306)


def test_over_dose():
    # 182 Lv2: オーバードウズ 309 (LMS:E2+) ATK+min(HP*2, 10)
    sc = scenario([182], [1031], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_MISS, damage0=[4])
    assert_match(sc, expect_feat=309)


def test_razors_edge():
    # 183 Lv3: レイザーズエッジ 312 (S:S6+) 相手防御力半分
    sc = scenario([183], [1031], hand0=[6, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]},
                          "p1": {"dir": 0, "defend": [[34, False], [35, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=312)


def test_razors_edge_over_dose():
    # レイザーズエッジ + オーバードウズ同時 → HP+2
    sc = scenario([183], [1031], hand0=[6, 56, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True], [14, True]]}}],
                  dice=ALL_MISS, damage0=[3])
    assert_match(sc, expect_feat=312)


def test_ex_razors_edge():
    # 189 Lv4: EXレイザーズエッジ 314 (feat_no 326)
    sc = scenario([189], [1031], hand0=[6, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=314)


def test_hells_bell():
    # 185 Lv5: ヘルズベル 315 (LM:S5+,A5+) 自身以外の全員に2
    sc = scenario([185, 181], [1031, 1001], hand0=[28, 29, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[28, True], [29, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=315)


def test_drain_seed():
    # 1088 怪物: ドレインシード 323 (M:M1+)
    sc = scenario([1088], [1031], hand0=[6, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=323)


def test_atk_drain():
    # 1094 怪物: 攻撃吸収 333 (LMS:W*2) 相手 ATK-3
    sc = scenario([1094], [1031], hand0=[6, 7, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[6, True], [7, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=333)


def test_def_drain():
    # 1095 怪物: 防御吸収 336 (LMS:W*2, 防御) 攻撃は1枚で 334 を避ける
    sc = scenario([1095], [1031], hand0=[6, 1, 2, 3, 4], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "attack": [[6, True]], "defend": [[1, False], [2, False]]},
                          "p1": {"dir": 0, "attack": [[40, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=336)


def test_mov_drain():
    # 1096 怪物: 混沌の翼 338 (LMS:W*2, 移動)
    sc = scenario([1096], [1031], hand0=[6, 7, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=338)


def test_poison_skin():
    # 1100 怪物: 毒竜燐 345 (LM:D2+) 防御成功で毒
    sc = scenario([1100], [1031], hand0=[24, 1, 2, 3, 4], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [1, False]]},
                          "p1": {"dir": 0, "attack": [[36, True]]}}],
                  dice=ALL_MISS)
    r = assert_match(sc, expect_feat=345)
    assert C.STATE_POISON in _status_t1(r, 1)


def test_rakshasa_stance():
    # 2131: 羅刹の構え 1107 (LMS:E3+) 移動 → 剣以外無効, ダメージ2倍
    sc = scenario([2131], [1031], hand0=[15, 6, 3, 9, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[15, True], [6, False]], "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1107)


def test_obituary():
    # 2171: オビチュアリ 1113 (LM:A4+,E1+) 攻撃成功でイベントカード阻害
    sc = scenario([2171], [1031, 1001], hand0=[27, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_HIT, damage1=[0, 3])
    r = assert_match(sc, expect_feat=1113)
    assert _dmg(r, 0) > 0


def test_solvent_rain_r():
    # 2171: ソルベントレイン(R) 1116 (S:S3+,A2+,E1+,M1+)
    sc = scenario([2171], [1031], hand0=[6, 5, 9, 11, 21], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]],
                                 "attack": [[5, True], [9, True], [11, True], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1116)


def test_doomsday_ex():
    # 2141: ドゥームスデイ 1304 (pow15, LMS:S1+,A1+) 毒 + 中距離で麻痺 (5ターン)
    sc = scenario([2141], [1031], hand0=[16, 17, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1304)


def test_hell_pow4():
    # 150: hellboundheart 251 (pow4, LMS:S4+,A4+) 切り上げ (4+4)/4
    sc = scenario([150], [1031], hand0=[26, 27, 3, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [27, True], [3, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=251)


def test_solvent_rain_ex():
    # 180: ソルベントレイン 287 (pow7, SM:S3+,A3+,E1+,M1+) 自壊付与（rand(4) + shuffle）
    sc = scenario([180, 181], [1031, 1001], hand0=[5, 10, 11, 21, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [11, True], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=287)


def test_solvent_rain_ex_seed():
    sc = scenario([180, 181], [1031, 1001], hand0=[5, 10, 11, 21, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [11, True], [21, False]]}}],
                  dice=ALL_MISS, seed=5)
    assert_match(sc, expect_feat=287)


def test_eating_one_pow6_stone():
    # 169: 食らうもの 272 (pow6, S:S5+,M1+) 相手石化中なら +2
    sc = scenario([169], [1031], hand0=[6, 28, 21, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True], [21, False]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_STONE, 1, 1]])
    assert_match(sc, expect_feat=272)


def test_arrogant_one_pow9():
    # 168: 下位防御 269 (pow9, LM:D3+,S3+) 3 ダメージ
    sc = scenario([168], [1031], hand0=[25, 5, 1, 2, 3], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [5, True]]},
                          "p1": {"dir": 0, "attack": [[40, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=269)


# ---------------- 監査で追加した分岐 ----------------

def test_arrogant_one_no_counter():
    # 162 Lv2 vs 1003 Lv3: レベルが上回らない → 反撃ダメージなし
    sc = scenario([162], [1003], hand0=[25, 1, 2, 3, 4], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [1, True]]},
                          "p1": {"dir": 0, "attack": [[40, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=267)


def test_poison_skin_fail():
    # 防御失敗 → 毒なし
    sc = scenario([1100], [1031], hand0=[24, 1, 2, 3, 4], hand1=[36, 37, 39, 40, 31],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [1, False]]},
                          "p1": {"dir": 0, "attack": [[36, True], [37, True], [39, True], [40, True]]}}],
                  dice=[5] * 10 + [0] * 200)   # p1 攻撃10個命中、p0 防御全失敗
    r = assert_match(sc, expect_feat=345)
    assert _dmg(r, 0) > 0 and C.STATE_POISON not in _status_t1(r, 1)


def test_hells_bell_over_dose():
    # 185: ヘルズベル 315 + オーバードウズ 310 同時 → HP 回復
    sc = scenario([185, 181], [1031, 1001], hand0=[28, 29, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[28, True], [29, True], [14, True]]}}],
                  dice=ALL_MISS, damage0=[5, 0])
    r = assert_match(sc, expect_feat=315)
    assert any(x.get("event") == "use_feat" and x.get("feat_id") == 310 for x in r)


def test_reviving_one_pow5():
    # 170 Lv5: 蘇るもの 275 (pow5, LMS:E5+) ATK/DEF UP + 回復1
    sc = scenario([170], [1031], hand0=[15, 14, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[15, True], [14, True]]}}],
                  dice=ALL_MISS, damage0=[3])
    assert_match(sc, expect_feat=275)


def test_doomsday_ex_short():
    # 2141: 1304 近距離 → 毒 + 石化
    sc = scenario([2141], [1031], hand0=[16, 17, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]},
                          "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1304)


def test_doomsday_ex_long():
    sc = scenario([2141], [1031], hand0=[16, 17, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[16, True], [17, False]]},
                          "p1": {"dir": 1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1304)


def test_obituary_miss():
    # 攻撃失敗 → イベントカード阻害なし
    sc = scenario([2171], [1031, 1001], hand0=[27, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_MISS, damage1=[0, 3])
    r = assert_match(sc, expect_feat=1113)
    assert _dmg(r, 0) <= 0


def test_obituary_events():
    # イベントカードあり（freez_event_cards の効果を確認）
    sc = scenario([2171], [1031, 1001], hand0=[27, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}],
                  dice=ALL_HIT, damage1=[0, 3], events=True)
    r = assert_match(sc, expect_feat=1113)
    assert _dmg(r, 0) > 0


def test_over_dose_cap():
    # HP 満タン → 上限 pow(10)
    sc = scenario([182], [1031], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=309)


def test_rakshasa_stance_defend():
    # 羅刹の構え中に相手から攻撃を受ける（イニシアチブなし側では2倍にならない）、2ターン
    sc = scenario([2131], [1031], hand0=[15, 6, 3, 9, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[15, True], [6, False]], "attack": [[3, True], [9, True]],
                                 "defend": [[1, False]]},
                          "p1": {"dir": 0, "attack": [[31, True], [33, True], [35, True]], "defend": [[32, False]]}},
                         {"p0": {"dir": 0, "attack": [[2, True]]}}],
                  draws=[4, 5, 16, 17, 18, 19, 20, 46, 47, 48],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1107)


def test_rakshasa_stance_chara_change():
    # キャラチェンジを選択（同じキャラを指定）→ check_rakshasa_stance_state_change
    sc = scenario([2131, 1], [1031], hand0=[15, 6, 3, 9, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 3, "move": [[15, True]], "change": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1107)


def test_moon_shine_no_special():
    # 相手手札に特殊カードなし → 破棄なし・ダメージなし
    sc = scenario([141], [1031], hand0=[11, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=240)
