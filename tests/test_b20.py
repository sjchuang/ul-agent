from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# p1 (1052 ATK8/DEF5) 中距離で槍 4+5+3 攻撃
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}
H1_MID = [36, 55, 44, 40, 31]
# p1 中距離で槍4 のみ
P1_MID_ATK4 = {"dir": 0, "move": [[36, False]], "attack": [[55, True]]}
# p1 近距離 剣 6+5+3（p0 が前進して近距離になった後）
P1_CLOSE_ATK = {"dir": 0, "attack": [[56, True], [43, False], [35, True]]}
H1_CLOSE = [37, 56, 43, 35, 32]
H1_PLAIN = [31, 32, 33, 34, 35]

# 376 蔓縛り：W.M.クイーン 30040 (1282 LS:A3+,E1+) 近距離で槍3+特1（相手はこの攻撃で倒れる）
def test_vine():
    sc = scenario([30040], [1001], hand0=[21, 10, 11, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[10, True], [11, True]]}}],
                  dice=ALL_HIT, damage1=[2])
    assert_match(sc, expect_feat=1282)


# 376：命中しなくても MOV-1 が付く。直後の相手の攻撃で自分が倒れて終了
def test_vine_miss():
    sc = scenario([30040], [1052], hand0=[21, 10, 11, 1, 2], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[10, True], [11, True]]},
                          "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT, damage0=[1799])
    assert_match(sc, expect_feat=1282)


# 377 吸収：30040 (1285 LS:D2+) 同ターンに蔓縛りを使った後の防御
def test_grape_vine():
    sc = scenario([30040], [1052], hand0=[21, 10, 11, 24, 2], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[10, True], [11, True]],
                                 "defend": [[24, True]]},
                          "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT, damage0=[1796])
    assert_match(sc, expect_feat=1285)


# 377 吸収：蔓縛り未使用 → off_feat
def test_grape_vine_off():
    sc = scenario([30040], [1052], hand0=[21, 10, 11, 24, 2], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[2, True]],
                                 "defend": [[24, True]]},
                          "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT)
    assert_match(sc)


# 378 サンダーストラック：ロッソ 2181 (1295 LMS:E2+)
def test_thunder_struck():
    sc = scenario([2181], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1295)


def test_thunder_struck_low_hp():
    # HP 3 -> ATK+6 (< MAX 14)
    sc = scenario([2181], [1001], hand0=[14, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT, damage0=[8])
    assert_match(sc, expect_feat=1295)


# 379 ウィーヴワールド：マルグリッド 2141 (1307 LMS:S4+,A2+)
def test_weave_world():
    sc = scenario([2141], [1049], hand0=[26, 9, 1, 2, 3], hand1=[56, 43, 35, 31, 36],
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [9, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1307)


# 381 Dリストリクション：エプシロン 652 (1313 MS:D2+,M1+) 防御、墓地から槍を引く
def test_restriction():
    sc = scenario([652], [1052], hand0=[24, 21, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [21, False]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1313)


def test_restriction_close():
    # 近距離：墓地から剣を引く
    sc = scenario([652], [1052], hand0=[22, 24, 21, 2, 3], hand1=H1_CLOSE,
                  turns=[{"p0": {"dir": -1, "move": [[22, False]], "defend": [[24, True], [21, False]]},
                          "p1": P1_CLOSE_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1313)


# 382 DABS：エプシロン 653 (1316 MS:S2+,A2+,E1+) 墓地から盾を引く
def test_dabs():
    sc = scenario([653], [1031], hand0=[3, 9, 11, 21, 2], hand1=[51, 52, 53, 54, 57],
                  turns=[{"p0": {"dir": 0, "move": [[21, True]], "attack": [[3, True], [9, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[51, True]], "defend": [[57, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1316)


# 383 VIBRATION：エプシロン 655 (1320 L:A1*2) 遠距離、2ターン目は墓地に 4 以上のカードあり
def test_vibration():
    sc = scenario([655], [1031], hand0=[21, 6, 7, 1, 2], hand1=[57, 31, 32, 33, 34],
                  draws=[8, 36, 37, 35],
                  turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[6, True], [7, True]]},
                          "p1": {"dir": 0, "defend": [[57, True]]}},
                         {"p0": {"dir": 0, "attack": [[8, True], [36, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1320)


# 384 Trick or Treat：スウィード・ジャック 20047 (1323 MS:E2+)
def test_tot_discard():
    # 相手の手札に槍が 3 枚 -> 2 枚破棄
    for seed in (1, 2):
        sc = scenario([20047], [1049], hand0=[14, 1, 2, 3, 4], hand1=[36, 37, 38, 31, 32],
                      turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1323)


def test_tot_fail():
    # 相手の手札に槍が 1 枚 -> ダメージ＋恐怖
    sc = scenario([20047], [1049], hand0=[14, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT, damage1=[5])
    assert_match(sc, expect_feat=1323)


def test_tot_miss():
    sc = scenario([20047], [1049], hand0=[14, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_MISS, damage1=[7])
    assert_match(sc, expect_feat=1323)


# 385 ダックアップル：パンプキング・G 20049 (1334 LM:W*2 移動) 剣合計が 4 になるまでドロー
def test_duck_apple():
    sc = scenario([20049], [1031], hand0=[6, 7, 21, 22, 1], hand1=H1_PLAIN,
                  draws=[8, 9, 3, 23, 10, 4, 5],
                  turns=[{"p0": {"dir": 0, "move": [[6, True], [7, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1334)


def test_duck_apple_max():
    # 剣が出ない -> MAX 6 枚で打ち切り
    sc = scenario([20049], [1031], hand0=[6, 7, 21, 22, 23], hand1=H1_PLAIN,
                  draws=[8, 9, 10, 24, 25, 36, 37, 38, 39, 40],
                  turns=[{"p0": {"dir": 0, "move": [[6, True], [7, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1334)


# 386 ランページ：ポレット 662 (1340 LM:A4+,D2+)
def test_rampage():
    for seed in (1, 2, 3):
        sc = scenario([662], [1049], hand0=[27, 24, 1, 2, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[27, True], [24, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1340)


def test_rampage_control():
    sc = scenario([662], [1049], hand0=[27, 24, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [24, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1340)


# 387 スクラッチファイア：ポレット 662 (1337 S:S5-,A1+,M1+) 近距離
def test_scratch_fire():
    for seed in (1, 2):
        sc = scenario([662], [1049], hand0=[22, 3, 6, 21, 1], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": -1, "move": [[22, False]],
                                     "attack": [[3, True], [6, True], [21, False]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1337)


# 387：剣なし -> 不発
def test_scratch_fire_no_sword():
    sc = scenario([662], [1049], hand0=[22, 9, 6, 21, 1], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[22, False]],
                                 "attack": [[9, True], [6, True], [21, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc)


# 388 ブルールーイン：ポレット 663 (1343 M:A4-) 対戦パーティにランダムダメージ＋断絶
def test_blue_ruin():
    # p0 先攻で 1076 を撃ち（倒しきれない）、直後の 1076 の攻撃で p0 が倒れて終了
    for seed in (1, 2, 3):
        sc = scenario([663], [1076, 1031, 1003], hand0=[21, 9, 2, 3, 4], hand1=[55, 44, 40, 31, 32],
                      turns=[{"p0": {"dir": 0, "move": [[21, False]], "attack": [[9, True]]},
                              "p1": {"dir": 0, "attack": [[55, True], [44, False], [40, True]]}}],
                      dice=ALL_HIT, seed=seed, damage0=[8])
        assert_match(sc, expect_feat=1343)


def test_blue_ruin_single():
    sc = scenario([670], [1049], hand0=[10, 9, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1345)


# 389 サードステップ：ポレット 665 (1347 LM:D2+) 防御
def test_third_step():
    for seed in (1, 2):
        sc = scenario([665], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1347)


def test_third_step_control():
    sc = scenario([665], [1052], hand0=[25, 24, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, status0=[[C.STATE_CONTROL, 1, 3]])
    assert_match(sc, expect_feat=1347)


# 390 メタルシールド：イビルホーン-S 30122 (1351 LMS:D1+) 防御
def test_metal_shield():
    sc = scenario([30122], [1052], hand0=[21, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[21, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1351)


# 391 滞留する光波：ユハニ 671 (1361 MS:E2+) 防御
def test_magnetic_field():
    sc = scenario([671], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1361)


# 392 拒絶の余光：ユハニ 672 (1364 LMS:D2+,A2+,S2+) 防御、ダメージ 2〜4 を反射
def test_afterglow_reflect():
    sc = scenario([672], [1052], hand0=[24, 9, 3, 1, 2], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [9, True], [3, True]]}, "p1": P1_MID_ATK4}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1364)


def test_afterglow_over():
    # ダメージが範囲外 -> 反射しない
    sc = scenario([672], [1052], hand0=[24, 9, 3, 1, 2], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [9, True], [3, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1364)


# 393 夕暉の番人：ユハニ 675 (1371 LM:S3+,E5-) 防御
def test_keeper():
    sc = scenario([675], [1052], hand0=[5, 11, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[5, True], [11, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1371)


# 394 ヒーリングショック：ノエラ 685 (1384 MS:A2+,D1+,E2+) 防御、仲間を回復して自身は死亡
def test_healing_schock():
    sc = scenario([685, 652, 671], [1052], hand0=[9, 21, 14, 1, 2], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [21, True], [14, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_MISS, damage0=[0, 4, 2])
    assert_match(sc, expect_feat=1384)


def test_healing_schock_solo():
    sc = scenario([685], [1052], hand0=[9, 21, 14, 1, 2], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [21, True], [14, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1384)


# 395 クレイモア：ラウル 691 (1386 LS:E2+,A1+,S1+ 移動)。1 ターン目に近距離へ、2 ターン目に設置
def test_claymore_set():
    sc = scenario([691], [1049], hand0=[21, 14, 6, 1, 2], hand1=H1_PLAIN,
                  draws=[22],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1386)


# 395：相手が中距離に下がって罠が発動
def test_claymore_explode():
    sc = scenario([691], [1049], hand0=[21, 14, 6, 1, 2], hand1=[51, 31, 32, 33, 34],
                  draws=[22],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1386)


# 396 トラップチェイス：ラウル 692 (1389 S:S4+) 近距離、与ダメージ分の手札破棄
def test_trap_chase():
    for seed in (1, 2):
        sc = scenario([692], [1049], hand0=[21, 26, 1, 2, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[26, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1389)


def test_trap_chase_miss():
    sc = scenario([692], [1049], hand0=[21, 26, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[26, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1389)


# 396 連動：クレイモア発動時にトラップチェイスが連鎖（2 ダメージ＋DEF ダウン＋自分の手札 1 枚消費）
def test_trap_chase_chain():
    # 2 ターン目：罠発動 -> 連鎖で剣の最小値(2)を消費。その後 劍5 で攻撃して相手を倒し終了
    sc = scenario([692], [1049], hand0=[21, 14, 6, 1, 2], hand1=[51, 31, 32, 33, 34],
                  draws=[28],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]], "attack": [[28, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=1389)
    assert any(x.get("event") == "game_end" and x["turn"] == 2 for x in r)


# ---- 状態が次ターン以降に残る情境（harness の snapshot 修正後は各 turn_end の値を厳密比較できる） ----
# 376：MOV-1(5 ターン) が毎ターン減っていく
def test_vine_status_turns():
    sc = scenario([30040], [1076], hand0=[21, 10, 11, 1, 2], hand1=H1_PLAIN,
                  draws=[41, 42, 43, 45, 46, 47, 48, 49],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[10, True], [11, True]]}},
                         {"p1": {"dir": 1, "move": [[31, False]]}}, {}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1282, expect_status=(1, C.STATE_MOVE_DOWN))


# 377：蔓縛り + 吸収、対局は続行（次ターンに @feat_vine_distance がリセットされ吸収は不発）
def test_grape_vine_next_turn():
    sc = scenario([30040], [1052], hand0=[21, 10, 11, 24, 25], hand1=H1_CLOSE,
                  draws=[41, 42, 45, 46, 47, 48, 49, 50, 31, 33],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]], "attack": [[10, True], [11, True]],
                                 "defend": [[24, True]]},
                          "p1": P1_CLOSE_ATK},
                         {"p0": {"dir": 0, "defend": [[25, True]]},
                          "p1": {"dir": 0, "attack": [[32, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1285, expect_status=(1, C.STATE_MOVE_DOWN))


# 384：恐怖(3 ターン) が残る
def test_tot_fail_status_turns():
    sc = scenario([20047], [1049], hand0=[14, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  draws=[41, 42, 43],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}, {}, {}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1323, expect_status=(1, C.STATE_STONE))


# 388：断絶が残る（控えにも付与）
def test_blue_ruin_status_turns():
    # seed 1/4：現役に命中して断絶が付く。seed 2：控えのみに命中（現役に状態なし）
    for seed in (1, 4, 2):
        sc = scenario([663], [1076, 1031, 1049], hand0=[21, 9, 2, 3, 4], hand1=H1_PLAIN,
                      draws=[41, 42, 43, 45],
                      turns=[{"p0": {"dir": 0, "move": [[21, False]], "attack": [[9, True]]}}, {}, {}],
                      dice=ALL_MISS, seed=seed)
        assert_match(sc, expect_feat=1343, expect_status=(1, C.STATE_DARK) if seed != 2 else None)


# 391：滞留する光波（相手に特殊状態、次ターンの移動に影響）
def test_magnetic_field_next_turn():
    sc = scenario([671], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_MID,
                  draws=[41, 42, 43, 45, 46, 47, 48],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_MID_ATK},
                         {"p1": {"dir": -1, "move": [[31, False]]}}, {}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1361)


# 393：夕暉の番人、対局続行
def test_keeper_next_turn():
    sc = scenario([675], [1052], hand0=[5, 11, 1, 2, 3], hand1=H1_MID,
                  draws=[41, 42, 43, 45, 46, 47],
                  turns=[{"p0": {"dir": 0, "defend": [[5, True], [11, True]]}, "p1": P1_MID_ATK4}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1371)


# 394：ヒーリングショックで自身が死亡 → 控えに交代して続行（cards_max+1）
def test_healing_schock_continue():
    sc = scenario([685, 652, 671], [1052], hand0=[9, 21, 14, 1, 2], hand1=H1_MID,
                  draws=[41, 42, 43, 45, 46, 47, 48, 49, 50, 51, 52, 53],
                  turns=[{"p0": {"dir": 0, "defend": [[9, True], [21, True], [14, True]]}, "p1": P1_MID_ATK},
                         {}, {}],
                  dice=ALL_MISS, damage0=[0, 4, 2])
    assert_match(sc, expect_feat=1384)


# 396 連動：DEF ダウン(2 ターン) が残る
def test_trap_chase_chain_status_turns():
    sc = scenario([692], [1076], hand0=[21, 14, 6, 1, 2], hand1=[51, 31, 32, 33, 34],
                  draws=[28, 41, 42, 43, 45, 46, 47, 48],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}, {}, {}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1389, expect_status=(1, C.STATE_DEF_DOWN))
