from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# Batch 21: feat 397-419 (chara_card.rb 23224-24314)
P1_IDLE = [31, 32, 33, 34, 35]
P1_GUN = [36, 40, 37, 38, 39]
SMALL_HIT = [5] * 3 + [0] * 200       # attacker: first 3 dice hit, rest miss
REFILL = [16, 17, 18, 19, 20, 46, 47, 48, 49, 50]
TOYS = C.SPECIAL_STATE_STUFFED_TOYS


def _p1_attacks(cards, move=36, dir=0):
    return {"dir": dir, "move": [[move, False]], "attack": [[c, True] for c in cards]}


# ---------------- 397 パニックグレネード (693 ラウル: 1392 L:A3+,M1+ attack)
def test_panic_hit():
    sc = scenario([693], [1031], hand0=[6, 10, 7, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[10, True], [7, False]]}}, {}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1392, expect_status=(1, C.STATE_POISON))


def test_panic_miss():
    sc = scenario([693], [1031], hand0=[6, 10, 7, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[10, True], [7, False]]}}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1392)


# 397 連動：クレイモア（395）が相手後退で発動 → 銃が多いので d=1 → use_panic_feat_chain
def test_panic_chain_tie():
    # 残り手札 [7, 8]（どちらも槍1）：sort_by の同値
    sc = scenario([693], [1049], hand0=[21, 14, 6, 1, 7], hand1=[51, 31, 32, 33, 34],
                  draws=[8, 22, 23],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1392, expect_status=(1, C.STATE_ATK_DOWN))


def test_panic_chain_distinct():
    # 残り手札 [10, 9]：数値の低い銃 (9) を破棄
    sc = scenario([693], [1049], hand0=[21, 14, 6, 1, 10], hand1=[51, 31, 32, 33, 34],
                  draws=[9, 22, 23],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1392, expect_status=(1, C.STATE_ATK_DOWN))


# ---------------- 398 バレットカウンター (695: 1396 LS:D4+ defence)
def test_bullet_counter_poison():
    sc = scenario([695], [1031], hand0=[6, 25, 24, 1, 2], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[25, True], [24, True]]},
                          "p1": _p1_attacks([40])}],
                  draws=REFILL, dice=ALL_MISS, status1=[[C.STATE_POISON, 1, 3]])
    assert_match(sc, expect_feat=1396)


def test_bullet_counter_no_poison():
    sc = scenario([695], [1031], hand0=[6, 25, 24, 1, 2], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[25, True], [24, True]]},
                          "p1": _p1_attacks([40])}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1396)


# ---------------- 399 大菽嵐 (30125 カカオの精霊: 1409 MS:W*2 attack)
def test_bean_storm():
    sc = scenario([30125], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, False], [2, False]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1409)


def test_bean_storm_bind():
    sc = scenario([30125], [1031], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, False], [2, False]]}}],
                  draws=REFILL, dice=SMALL_HIT, status1=[[C.STATE_BIND, 1, 3]])
    assert_match(sc, expect_feat=1409)


# ---------------- 400 ジョーカー (701 ジェミー: 1410 LMS:E1+ move)
JOKER_T1 = {"p0": {"dir": 0, "move": [[11, True], [21, False], [22, False], [23, False], [24, False]]}}


def test_joker():
    for seed in (1, 5):
        sc = scenario([701], [1031], hand0=[11, 21, 22, 23, 24], hand1=P1_GUN,
                      turns=[JOKER_T1, {}, {}], draws=REFILL, dice=ALL_MISS, seed=seed)
        assert_match(sc, expect_feat=1410)


# ---------------- 401 ファミリア (703: 1413 LM:D3+ defence)；1 回合目にウイルスを仕込み、2 回合目に手札にある
def test_familiar_with_joker():
    sc = scenario([703], [1031], hand0=[11, 21, 22, 23, 24], hand1=P1_GUN,
                  turns=[JOKER_T1,
                         {"p0": {"dir": 0, "defend": [[25, True]]}, "p1": _p1_attacks([40])}],
                  draws=[25] + REFILL, dice=ALL_HIT)
    r = assert_match(sc, expect_feat=1413)
    # DEF 7 + 盾3 + pow4 + ウイルス1枚×6 = 20
    assert any(x.get("event") == "battle_point" and x.get("turn") == 2 and x["bp"][0] == 20 for x in r)


def test_familiar_no_joker():
    sc = scenario([703], [1031], hand0=[25, 21, 22, 23, 24], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": _p1_attacks([40])}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1413)


# ---------------- 402 クラウンクラウン (703: 1416 LM:A3+ attack)
def test_crown_crown_with_joker():
    sc = scenario([703], [1049], hand0=[11, 21, 22, 23, 24], hand1=P1_IDLE,
                  turns=[JOKER_T1,
                         {"p0": {"dir": 0, "attack": [[10, True]]}}],
                  draws=[10] + REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1416)


def test_crown_crown_no_joker():
    sc = scenario([703], [1049], hand0=[10, 21, 22, 23, 24], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1416)


# ---------------- 403 リドルボックス (705: 1420 LM:S3+ attack)
def test_riddle_box_with_joker():
    sc = scenario([705], [1049], hand0=[11, 21, 22, 23, 24], hand1=P1_IDLE,
                  turns=[JOKER_T1,
                         {"p0": {"dir": 0, "attack": [[5, True]]}}, {}],
                  draws=[5] + REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1420)


def test_riddle_box_no_joker():
    sc = scenario([705], [1049], hand0=[5, 21, 22, 23, 24], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1420)


# ---------------- 404 翻る剣舞 (711 セルファース: 1422 LM:D1= move)
def test_flutter_sword_dance():
    sc = scenario([711], [1031], hand0=[21, 1, 2, 3, 4], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 1, "move": [[21, True]]},
                          "p1": {"dir": -1, "move": [[36, False], [37, False]]}}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1422)


def test_flutter_sword_dance_paralysis():
    sc = scenario([711], [1031], hand0=[21, 1, 2, 3, 4], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 1, "move": [[21, True]]},
                          "p1": {"dir": -1, "move": [[36, False], [37, False]]}}],
                  draws=REFILL, dice=ALL_MISS, status0=[[C.STATE_PARALYSIS, 1, 3]])
    assert_match(sc, expect_feat=1422)


# ---------------- 405 勇猛の儀 (713: 1425 S:S4+ attack)
def test_ritual_of_bravery():
    sc = scenario([713], [1031], hand0=[6, 5, 3, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [3, True]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1425)


# ---------------- 406 狩猟豹の剣 (713: 1428 S:S4+,E2+ attack；405 も同時に発動)
def test_hunting_cheetah_reroll():
    sc = scenario([713], [1076], hand0=[6, 26, 14, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [14, True]]}}],
                  draws=REFILL, dice=[5, 5, 0, 0] * 50)
    assert_match(sc, expect_feat=1428)


def test_hunting_cheetah_no_reroll():
    sc = scenario([713], [1076], hand0=[6, 26, 14, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [14, True]]},
                          "p1": {"dir": 0, "defend": [[31, False], [32, False]]}}],
                  draws=REFILL, dice=[5, 5, 0, 0] * 50)
    assert_match(sc, expect_feat=1428)


# ---------------- 407 探りの一手 (715: 1432 MS:A3+,D1+ defence)
def test_probe_distinct():
    sc = scenario([715], [1031], hand0=[10, 21, 11, 6, 5], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[10, True], [21, True]]}, "p1": _p1_attacks([40])}, {}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1432)


def test_probe_ties():
    sc = scenario([715], [1031], hand0=[10, 21, 1, 2, 3], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[10, True], [21, True]]}, "p1": _p1_attacks([40])}, {}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1432)


# ---------------- 408 仕立 (721 ベロニカ: 1470 LM:A5+ attack)
def test_tailoring_hit():
    sc = scenario([721], [1076], hand0=[10, 9, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}, {}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1470, expect_status=(1, C.STATE_POISON))


def test_tailoring_miss_max():
    sc = scenario([721], [1031], hand0=[10, 9, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}],
                  draws=REFILL, dice=ALL_MISS, special0=[[TOYS, 1, 3]])
    assert_match(sc, expect_feat=1470)


# ---------------- 409 裁断 (723: 1473 LMS:S6+ attack)
def test_cut_bind():
    sc = scenario([723], [1031], hand0=[56, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[56, True]]}}, {}],
                  draws=REFILL, dice=SMALL_HIT, special0=[[TOYS, 1, 2]])
    assert_match(sc, expect_feat=1473, expect_status=(1, C.STATE_BIND))


def test_cut_control_one_toy():
    sc = scenario([723], [1031], hand0=[56, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[56, True]]}}],
                  draws=REFILL, dice=SMALL_HIT, special0=[[TOYS, 1, 1]], status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1473)


# ---------------- 410 縫製 (723: 1476 MS:D3+,E2+ defence)
def test_sewing():
    sc = scenario([723], [1031], hand0=[5, 14, 1, 2, 3], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[5, False], [14, True]]}, "p1": _p1_attacks([40])}],
                  draws=REFILL, dice=ALL_HIT, special0=[[TOYS, 1, 1]])
    assert_match(sc, expect_feat=1476)


def test_sewing_three_toys():
    sc = scenario([723], [1031], hand0=[5, 14, 1, 2, 3], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[5, False], [14, True]]}, "p1": _p1_attacks([40])}, {}],
                  draws=REFILL, dice=ALL_HIT, special0=[[TOYS, 1, 3]], damage0=[4])
    assert_match(sc, expect_feat=1476, expect_status=(1, C.STATE_DOLL))


# ---------------- 411 破棄 (725: 1480 L:E4+ attack)
def test_cancellation_three_toys():
    sc = scenario([725], [1076], hand0=[6, 15, 11, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[15, True], [11, True]]}}, {}],
                  draws=REFILL, dice=ALL_MISS, special0=[[TOYS, 1, 3]])
    assert_match(sc, expect_feat=1480, expect_status=(1, C.STATE_MOVE_DOWN))


def test_cancellation_control_two_toys():
    sc = scenario([725], [1076], hand0=[6, 15, 11, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[15, True], [11, True]]}}, {}],
                  draws=REFILL, dice=ALL_MISS, special0=[[TOYS, 1, 2]], status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1480, expect_status=(1, C.STATE_ATK_DOWN))


def test_cancellation_no_toys():
    sc = scenario([725], [1076], hand0=[6, 15, 11, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[15, True], [11, True]]}}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1480)


# ---------------- 412 整法 (731 リカルド: 1482 MS:D4+ defence)；2 回合目に書き換えた剣で攻撃
def test_seiho():
    sc = scenario([731], [1031], hand0=[5, 4, 1, 2, 3], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[5, False], [4, False]]}, "p1": _p1_attacks([40])},
                         {"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True], [3, True]]}}],
                  draws=[6, 7] + REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1482)


# ---------------- 413 独鈷 (733: 1485 MS:S4+ attack)；2 回合目は 5→6 になった剣で如意 (1488 S:S6)
def test_dokko_then_nyoi():
    sc = scenario([733], [1076], hand0=[26, 28, 41, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[26, True]]}},
                         {"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]}}, {}],
                  draws=[6] + REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1485)


# ---------------- 414 如意 (733: 1488 S:S6 attack；413 も同時に発動)
def test_nyoi_hit():
    sc = scenario([733], [1076], hand0=[6, 56, 28, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]}},
                         {"p0": {"dir": 0, "attack": [[28, True]]}, "p1": {"dir": 0, "attack": [[35, True], [34, True]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=1488)


def test_nyoi_miss():
    sc = scenario([733], [1076], hand0=[6, 56, 28, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]}},
                         {"p0": {"dir": 0, "attack": [[28, True]]}, "p1": {"dir": 0, "attack": [[35, True], [34, True]]}}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1488)


# ---------------- 415 金剛 (735: 1492 LS:S9 attack)
# S9 は「数値 9 の剣カード」が必要：1 回合目に近距離で剣6 → 独鈷(手札の剣5→6)＋如意(6→9)，その後 28(剣9) で攻撃
def test_kongo_short():
    sc = scenario([735], [1076], hand0=[6, 56, 28, 7, 8], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]}},
                         {"p0": {"dir": 0, "attack": [[28, True]]}}, {}, {}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1492)


def test_kongo_long():
    sc = scenario([735], [1076], hand0=[6, 56, 28, 7, 8], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True]]}},
                         {"p0": {"dir": 1, "move": [[7, False]]}},
                         {"p0": {"dir": 1, "move": [[8, False]], "attack": [[28, True]]}}, {}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=1492)


# ---------------- 416 鯉震 (30129 龍鯉: 1496 LMS:M1+ move)
def test_carp_quake():
    for seed in (1, 4):
        sc = scenario([30129], [1031], hand0=[6, 1, 2, 3, 4], hand1=P1_IDLE,
                      turns=[{"p0": {"dir": 0, "move": [[6, False]]}}, {}],
                      draws=REFILL + [26, 27, 28, 29, 30], dice=ALL_MISS, seed=seed)
        assert_match(sc, expect_feat=1496)


# ---------------- 417 鯉光 (30129: 1499 LMS:W*3 attack)
def test_carp_lightning_up():
    for seed in (1, 4):
        sc = scenario([30129], [1049], hand0=[1, 2, 3, 4, 5], hand1=[36, 37, 38, 39, 40],
                      turns=[{"p0": {"dir": 0, "attack": [[1, False], [2, False], [3, False]]}},
                             {"p1": {"dir": 0, "attack": [[38, True], [39, True], [40, True]]}}],
                      draws=REFILL, dice=SMALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1499)


def test_carp_lightning_down():
    sc = scenario([30129], [1049], hand0=[1, 2, 3, 4, 5], hand1=[36, 37, 38, 39, 40],
                  turns=[{"p0": {"dir": 0, "attack": [[1, False], [2, False], [3, False]]}},
                         {"p1": {"dir": 0, "attack": [[38, True], [39, True], [40, True]]}}],
                  draws=REFILL, dice=[0] * 8 + [5] * 6 + [0] * 200)
    assert_match(sc, expect_feat=1499)


# ---------------- 418 フィールドロック (741 マリネラ: 1506 LMS:S3+ move)
def test_field_lock():
    sc = scenario([741], [1031], hand0=[5, 1, 2, 3, 4], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "move": [[5, True]]}, "p1": _p1_attacks([40])}, {}],
                  draws=REFILL, dice=ALL_HIT)
    assert_match(sc, expect_feat=1506)


# ---------------- 419 捕縛 (742: 1509 LM:D4+,M1+ defence)
def test_arrest_lock():
    # 防御 2 成功 > 攻撃 0 成功 → 相手の手札 [51, 52, 53] から 2 枚ロック（shuffle）；
    # 同回合後半、相手はロックされたカードを防御に出せない
    for seed in (1, 3):
        sc = scenario([742], [1031], hand0=[25, 24, 6, 1, 2], hand1=[36, 40, 51, 52, 53],
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [6, False]]},
                              "p1": {"dir": 0, "move": [[36, False]], "attack": [[40, True]],
                                     "defend": [[51, True], [52, True], [53, True]]}},
                             {}],
                      draws=REFILL, dice=[0] * 6 + [5] * 2 + [0] * 200, seed=seed)
        assert_match(sc, expect_feat=1509)


def test_arrest_fail():
    sc = scenario([742], [1031], hand0=[25, 24, 6, 1, 2], hand1=P1_GUN,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [6, False]]},
                          "p1": _p1_attacks([40])}],
                  draws=REFILL, dice=[5] * 6 + [0] * 200)
    assert_match(sc, expect_feat=1509)
