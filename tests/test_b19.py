from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C
from ulbot.engine.oracle import run_python

# Batch 19: feat 355-375 (chara_card.rb 20927-22192)


H1_PLAIN = [31, 32, 33, 34, 35]
# p1 中距離で槍4 攻撃（移動カードなし）
P1_ARW = {"dir": 0, "attack": [[55, True]]}
H1_ARW = [55, 31, 32, 33, 34]
# p1 近距離で剣6 攻撃
P1_SWD = {"dir": 0, "attack": [[56, True]]}
H1_SWD = [56, 31, 32, 33, 34]


# 355 催眠術：20035 (L:D1+) 防御。受けるダメージを相手パーティの誰かに与える
def test_backbeard():
    for seed in (1, 2):
        sc = scenario([20035], [1052, 1031], hand0=[6, 21, 1, 2, 3], hand1=H1_ARW,
                      turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[21, True]]}, "p1": P1_ARW}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1206)


def test_backbeard_no_damage():
    sc = scenario([20035], [1052, 1031], hand0=[6, 21, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[21, True]]}, "p1": P1_ARW}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1206)


# 356 影縫い：611 (LM:E3+) 攻撃、1ターン目に発動で麻痺
def test_shadow_stitch():
    sc = scenario([611], [1031], hand0=[15, 9, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [9, True]]}},
                         {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1207, expect_status=(1, C.STATE_PARALYSIS))


def test_shadow_stitch_turn2_and_pow13():
    # 620 (pow13 → 3ターン)。1ターン目は発動せず、2ターン目に発動（麻痺なし）、4ターン目に発動（麻痺3ターン）
    sc = scenario([620], [1049], hand0=[14, 44, 1, 2, 3], hand1=H1_PLAIN,
                  draws=[45, 4, 5, 16, 17, 18],
                  turns=[{"p0": {"dir": 0}},
                         {"p0": {"dir": 0, "attack": [[14, True]]}},
                         {"p0": {"dir": 0}},
                         {"p0": {"dir": 0, "attack": [[44, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1209, expect_status=(1, C.STATE_PARALYSIS))


# 357 ミキストリ：612 (LMS:A2+,E2+) 移動。攻撃失敗時に保険ダメージ
def test_mextli_miss():
    sc = scenario([612], [1031], hand0=[9, 14, 10, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[9, True], [14, True]], "attack": [[10, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1210)


def test_mextli_hit():
    sc = scenario([620], [1031], hand0=[9, 11, 10, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[9, True], [11, True]], "attack": [[10, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1212)


# 358 リベットアンドサージ：613 (LMS:A2+,S2+) 攻撃
def test_rivet_and_surge_initiative():
    sc = scenario([613], [1031], hand0=[6, 9, 3, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1213)


def test_rivet_and_surge_second():
    # 後攻：カットインなし（use_feat は出ない）、ATK 加算のみ
    sc = scenario([613], [1031], hand0=[9, 3, 1, 2, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [3, True]]}, "p1": {"dir": 0, "move": [[36, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc)


# 359 ファントマ：615 (S:S4+,D1+) 攻撃。
# Ruby 側は Entrant#has_weapon_status が `blank?`（ActiveSupport、harness では未ロード）を呼ぶため
# finish_phantomas_feat に入った時点で NoMethodError で落ちる → Ruby との比較は不可能。
# Python 側だけ実行し、例外なく発動して手札破棄まで進むことを確認する（Ruby 照合なし）。
def test_phantomas_python_only():
    for seed in (1, 2, 3):
        sc = scenario([615], [1049], hand0=[6, 26, 1, 2, 3], hand1=[35, 40, 57, 50, 44],
                      turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [1, False]]}},
                             {"p0": {"dir": 0}}],
                      dice=ALL_MISS, seed=seed)
        log = run_python(sc)
        assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1217 for x in log)
        te = [x for x in log if x.get("event") == "turn_end"][0]
        assert len(te["sides"][1]["hand"]) == 4, te


# 360 危険ドラッグ：621 (LM:E3+) 移動。自身にリジェネ＋恐怖
def test_danger_drug():
    sc = scenario([621], [1031], hand0=[15, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                  dice=ALL_HIT, damage0=[3])
    assert_match(sc, expect_feat=1219, expect_status=(0, C.STATE_REGENE))


# 361 HP3サンダー：622 (MS:W3,W*2) 攻撃
def test_three_thunder_both():
    # 自分 HP 8-2=6、相手 1003 HP6 → 両方にダメージ
    sc = scenario([622], [1003], hand0=[5, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [1, True], [2, True]]}}],
                  dice=ALL_MISS, damage0=[2])
    assert_match(sc, expect_feat=1222)


def test_three_thunder_control_party():
    # 「操想」時 +2。相手パーティ 1003(6) / 1031(7) / 1049(10-1=9)
    sc = scenario([622], [1003, 1031, 1049], hand0=[5, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [1, True], [2, True]]}}],
                  dice=ALL_MISS, damage1=[0, 0, 1], status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1222)


# 362 素数ヒール：623 (LS:E1+,D2+) 防御
def test_prime_heal():
    # 自分 9-2=7（素数）、相手 1052 5-2=3（素数）
    sc = scenario([623], [1052], hand0=[6, 11, 4, 1, 2], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[11, True], [4, False]]}, "p1": P1_ARW}],
                  dice=ALL_MISS, damage0=[2], damage1=[2])
    assert_match(sc, expect_feat=1225)


def test_prime_heal_dark():
    # 相手が「断絶」→ 回復ではなくダメージ
    sc = scenario([623], [1052], hand0=[6, 14, 4, 1, 2], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[14, True], [4, False]]}, "p1": P1_ARW}],
                  dice=ALL_MISS, damage0=[2], damage1=[2], status1=[[C.STATE_DARK, 1, 3]])
    assert_match(sc, expect_feat=1225)


# 363 HP4コメット：625 (LM:W4,W*3) 攻撃
def test_four_comet():
    # 自分 10-2=8、相手 1073 HP8
    sc = scenario([625], [1073], hand0=[26, 1, 2, 6, 7], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [1, True], [2, True], [6, True]]}}],
                  dice=ALL_MISS, damage0=[2])
    assert_match(sc, expect_feat=1229)


def test_four_comet_control():
    sc = scenario([625], [1073, 1031], hand0=[26, 1, 2, 6, 7], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [1, True], [2, True], [6, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1229)


# 364 クラブジャグ：20036 (MS:D2+,S2+) 防御。後手防御のとき盾カードを持ち越す
def test_club_jugg_second_phase():
    for seed in (1, 2):
        sc = scenario([20036], [1052], hand0=[6, 24, 3, 21, 22], hand1=H1_ARW,
                      turns=[{"p0": {"dir": 0, "move": [[6, False]],
                                     "defend": [[24, True], [3, True], [21, True], [22, True]]}, "p1": P1_ARW},
                             {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1231)


def test_club_jugg_first_phase():
    # 先に防御（相手がイニシアチブ）→ 持ち越しなし
    sc = scenario([20036], [1052], hand0=[24, 3, 21, 22, 1], hand1=[36, 55, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [3, True], [21, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1231)


# 365 ナイフジャグ：20036 (MS:D2+,S2+) 攻撃。後手攻撃のとき剣カードを持ち越す
def test_knife_jugg_second_phase():
    for seed in (1, 2):
        sc = scenario([20036], [1052], hand0=[24, 3, 1, 2, 16], hand1=[36, 31, 32, 33, 34],
                      turns=[{"p0": {"dir": 0, "attack": [[24, True], [3, True], [1, True], [2, True], [16, True]]},
                              "p1": {"dir": 0, "move": [[36, False]]}},
                             {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1234)


def test_knife_jugg_first_phase():
    sc = scenario([20036], [1052], hand0=[6, 24, 3, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[24, True], [3, True], [1, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1234)


# 366 火吹き：20039 (S:S4+,E1+) 攻撃。相手の剣カードを破棄
def test_blowing_fire():
    for seed in (1, 2):
        sc = scenario([20039], [1049], hand0=[6, 26, 11, 1, 2], hand1=[31, 33, 36, 51, 46],
                      turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [11, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1237)


def test_blowing_fire_pow10():
    # 20044 (pow10)：2枚破棄＋枚数分ダメージ
    for seed in (1, 2):
        sc = scenario([20044], [1049], hand0=[6, 26, 11, 1, 2], hand1=[31, 33, 36, 51, 46],
                      turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [11, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1251)


def test_blowing_fire_no_sword():
    sc = scenario([20044], [1049], hand0=[6, 26, 11, 1, 2], hand1=[36, 37, 51, 52, 53],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1251)


# 367 バランスボール：20042 (LMS:W*1) 移動
def test_balance_ball_match():
    # 自分前進・相手後退 → フィールド上同方向 → ダメージ
    sc = scenario([20042], [1049], hand0=[21, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[21, True]]}, "p1": {"dir": 1}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1252)


def test_balance_ball_back_match():
    sc = scenario([20042], [1049], hand0=[21, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[21, True]]}, "p1": {"dir": -1}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1252)


def test_balance_ball_stay_match():
    sc = scenario([20042], [1049], hand0=[21, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[21, True]]}, "p1": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1252)


def test_balance_ball_mismatch():
    sc = scenario([20042], [1049], hand0=[21, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[21, True]]}, "p1": {"dir": -1}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1252)


# 368 劣化ミルク：631 (LMS:W*3) 移動。相手の ATK/DEF 依存の補正
def test_bad_milk():
    sc = scenario([631], [1052], hand0=[21, 22, 23, 9, 1], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "move": [[21, True], [22, True], [23, True]],
                                 "attack": [[9, True]], "defend": [[1, False]]}, "p1": P1_ARW},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1255)


def test_bad_milk_low_foe():
    # 相手 1001 (ATK2/DEF2) → 補正はマイナス → 0 でクランプ
    sc = scenario([640], [1001], hand0=[21, 22, 9, 1, 2], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "move": [[21, True], [22, True]],
                                 "attack": [[9, True]], "defend": [[1, False]]}, "p1": P1_ARW},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1257)


# 369 ミラHP：632 (MS:A2+,D2+) 防御
def test_mira_hp_heal():
    # 自分 9-4=5、相手 1049 HP10 → 一時的に回復、防御後に元の HP を上回っていれば戻る
    sc = scenario([632], [1049], hand0=[9, 4, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [4, False]]}, "p1": P1_ARW}],
                  dice=ALL_MISS, damage0=[4])
    assert_match(sc, expect_feat=1258)


def test_mira_hp_heal_hit():
    sc = scenario([632], [1049], hand0=[9, 4, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [4, False]]}, "p1": P1_ARW}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=1258)


def test_mira_hp_damage():
    # 相手 1052 HP5 < 自分 9 → 自傷
    sc = scenario([632], [1052], hand0=[9, 4, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [4, False]]}, "p1": P1_ARW}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1258)


# 370 スキルドレイン：633 (pow4, LM:A2+,S2+,E1+) 攻撃成功時、相手の技を1つ使用禁止（コフィンに差し替え）
def test_skill_drain_pow4():
    for seed in (1, 2):
        sc = scenario([633], [5], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                      draws=[2, 4, 5, 7, 36, 37, 38, 39, 40, 41],
                      turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                             {"p0": {"dir": 0}, "p1": {"dir": 0, "attack": [[31, True], [32, True], [33, True]]}},
                             {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1261)


# 370 スキルドレイン：635 (pow5) 技を奪い、相手にコフィンを渡す。
# 相手 1（精密射撃のみ）→ 2ターン目：自分が奪った精密射撃を使用、相手は渡されたコフィン(1264)で自傷。
# 上書き終了後（4ターン目〜）：自分のコフィン・相手の精密射撃が元に戻る
SMALL_HIT = [5] * 3 + [0] * 200


def test_skill_drain_pow5_use_stolen():
    sc = scenario([635], [1], hand0=[6, 9, 3, 11, 1], hand1=[31, 32, 40, 36, 37],
                  draws=[39, 2, 4, 5, 33, 34, 7, 8, 10, 12, 13, 14],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                         {"p0": {"dir": 0, "attack": [[39, True]]},
                          "p1": {"dir": 0, "attack": [[31, True], [32, True]]}},
                         {"p0": {"dir": 0}},
                         {"p0": {"dir": 0, "attack": [[2, True], [4, True]]}, "p1": {"dir": 0, "attack": [[40, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=SMALL_HIT)
    r = assert_match(sc, expect_feat=1262)
    # グレゴールが奪った技を使うと use_feat は COFFIN_ID(1264) として通知される（chara_card.rb 25783-25789）
    assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1264 and x["side"] == 0 and x["turn"] == 2 for x in r)
    # 精密射撃(pow5) の ATK 加算：6 + 槍2 + 5 = 13
    assert any(x.get("event") == "battle_point" and x["turn"] == 2 and x["bp"][0] == 13 for x in r)
    assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1 and x["side"] == 1 and x["turn"] == 4 for x in r)
    assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1264 and x["turn"] == 4 for x in r)


def test_skill_drain_pow5():
    for seed in (1, 2):
        sc = scenario([635], [5], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                      draws=[2, 4, 5, 7, 36, 37, 38, 39, 40, 41],
                      turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                             {"p0": {"dir": 0}, "p1": {"dir": 0, "attack": [[31, True], [32, True]]}},
                             {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1262)


# 借りている最中にもう一度スキルドレイン（返却 → 再上書き）。相手 620（技4つ、全て本バッチ）
def test_skill_drain_twice():
    for seed in (1, 2, 3):
        sc = scenario([635], [620], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                      draws=[7, 39, 4, 13, 2, 5, 8, 10, 12, 14, 16, 17],
                      turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                             {"p0": {"dir": 0, "move": [[7, False]], "attack": [[39, True], [4, True], [13, True]]}},
                             {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1262)


def test_skill_drain_pow4_twice():
    for seed in (1, 2):
        sc = scenario([633], [620], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                      draws=[7, 39, 4, 13, 2, 5, 8, 10, 12, 14, 16, 17],
                      turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                             {"p0": {"dir": 0, "move": [[7, False]], "attack": [[39, True], [4, True], [13, True]]}},
                             {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1261)


def test_skill_drain_miss():
    sc = scenario([635], [5], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1262)


# 370 スキルドレイン vs グレゴール：自分の4番目の技が COFFIN_ATK(1265) になる → 次ターン使用（ATK+10、自傷2）
def test_skill_drain_vs_gregor_then_coffin_atk():
    sc = scenario([635], [640], hand0=[6, 9, 3, 11, 1], hand1=H1_PLAIN,
                  draws=[2, 4, 5, 7, 36, 37, 38, 39, 40, 41],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [3, True], [11, True]]}},
                         {"p0": {"dir": 0, "attack": [[2, True], [7, True]]}},
                         {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1265)


# 371 コフィン：635 (pow0, LMS:W*2) 自身に1ダメージ
def test_coffin_pow0():
    sc = scenario([635], [1031], hand0=[1, 2, 6, 7, 8], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1264)


# 371 コフィン：640 (pow2, LMS:W*3) 自身にランダム状態異常
def test_coffin_pow2():
    for seed in (1, 2, 3):
        sc = scenario([640], [1031], hand0=[1, 2, 6, 7, 8], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True], [6, True]]}}, {"p0": {"dir": 0}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1266)


# 372 玄青眼：641 (LM:E2+) 防御。距離を1縮め、防御失敗で1離す
def test_dark_eyes_fail():
    sc = scenario([641], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_ARW}, {"p0": {"dir": 0}}],
                  dice=[5] * 12 + [0] * 188)
    assert_match(sc, expect_feat=1268)


def test_dark_eyes_success():
    sc = scenario([641], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_ARW}, {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1268)


def test_dark_eyes_pow15_long():
    # 650 (pow15)：遠距離から2縮める
    sc = scenario([650], [1052], hand0=[6, 14, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[14, True]]}, "p1": P1_ARW}, {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1270)


# 373 烏爪一転：643 (M:W*2) 攻撃
def test_crows_claw_lv0():
    sc = scenario([643], [1031], hand0=[1, 3, 6, 7, 8], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [3, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1274)


def test_crows_claw_lv1():
    sc = scenario([643], [1031], hand0=[1, 2, 6, 7, 8], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1274)


def test_crows_claw_lv2_dark_eyes():
    # 無1×2 + 無2×2 → ATK=25、玄青眼（宵闇への引導）が有効化される
    sc = scenario([643], [1052], hand0=[1, 2, 3, 4, 8], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True], [3, True], [4, True]]}, "p1": P1_ARW},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1274)


# 374 土竜縛符：642 (S:M2+,D1+) 防御。防御成功時に反撃＋MOV-1
def test_mole_success():
    sc = scenario([642], [1052], hand0=[6, 15, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[15, False], [1, False]]}, "p1": P1_SWD},
                         {"p0": {"dir": 0}}, {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1271, expect_status=(1, C.STATE_MOVE_DOWN))


def test_mole_fail():
    sc = scenario([642], [1052], hand0=[6, 15, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[15, False], [1, False]]}, "p1": P1_SWD}],
                  dice=[5] * 14 + [0] * 186)
    assert_match(sc, expect_feat=1271)


# 375 五彩晩霞：645 (S:S4+,A4+) 攻撃。与えたダメージを控えにも与える
def test_sunset():
    for seed in (1, 2):
        sc = scenario([645], [1049, 1031, 1052], hand0=[6, 26, 27, 1, 2], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [27, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1278)


def test_sunset_no_reserve():
    sc = scenario([645], [1049], hand0=[6, 26, 27, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [27, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1278)


def test_sunset_miss():
    sc = scenario([645], [1049, 1031], hand0=[6, 26, 27, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [27, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1278)


# 368 劣化ミルク：一人でキャラチェンジを選んだとき移動方向を STAY に矯正
def test_bad_milk_solo_chara_change():
    sc = scenario([631], [1052], hand0=[21, 22, 23, 9, 1], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 3, "move": [[21, True], [22, True], [23, True]],
                                 "attack": [[9, True]]}, "p1": P1_ARW},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1255)


# 373 烏爪一転 Lv3（無1×2 + 無2×2 + 無3×2 → 五彩晩霞も有効化）は6枚提出が必要で、testkit の初期手札は
# 5枚までのためテスト不可（Lv2 → 玄青眼の有効化までは test_crows_claw_lv2_dark_eyes で確認）。
