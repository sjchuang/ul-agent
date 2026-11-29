from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# p1 (1052 ATK8) 中距離で槍 4+5+3 攻撃
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}
H1_MID = [36, 55, 44, 40, 31]
# p1 前進して近距離、剣 6+5+3
P1_CLOSE_ATK = {"dir": -1, "move": [[37, False]], "attack": [[56, True], [43, False], [35, True]]}
H1_CLOSE = [37, 56, 43, 35, 32]
H1_PLAIN = [31, 32, 33, 34, 35]


# 260 怒りの一撃(復活)：アイザック 2011 (MS:E3+)
def test_anger_r():
    sc = scenario([2011], [1031], hand0=[15, 5, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [5, True]]}}],
                  dice=ALL_HIT, damage0=[5])
    assert_match(sc, expect_feat=876)


# 261 ヴォリッションディフレクト：アイザック 2011 (LMS:A3,D3) 防御
def test_volition_deflect():
    for seed in (1, 2, 3):
        sc = scenario([2011], [1052], hand0=[10, 25, 1, 2, 3], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[10, True], [25, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=879)


# 262 影撃ち(復活)：レオン 2041 (LMS:E2+)
def test_shadow_shot_r():
    sc = scenario([2041], [1031], hand0=[14, 9, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=882)


# 263 嚇灼の尾：レオン 2041 (LM:A3+,E2+) 防御、相手の攻撃カードを1枚反転
def test_burning_tail():
    sc = scenario([2041], [1052], hand0=[10, 14, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[10, True], [14, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=885)


def test_burning_tail_sword_mode():
    # 剣を含めて提出 -> 威力優先モード
    sc = scenario([2041], [1052], hand0=[10, 14, 5, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[10, True], [14, True], [5, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=885)


# 264 震歩：赤死獣 30013 (MS:M2+) 相手の移動をキャンセル
def test_quake_walk():
    sc = scenario([30013], [1031], hand0=[30, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[30, True]]}, "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=891)



# 265 ドレナージ：赤死獣 30013 (LMS:W*3) 状態異常を相手に移す、相手パーティ全員に1ダメージ
def test_drainage():
    sc = scenario([30013], [1031], hand0=[21, 22, 23, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[21, True], [22, True], [23, True]]}}],
                  dice=[5] * 11 + [0] * 200, status0=[[C.STATE_POISON, 1, 3], [C.STATE_PARALYSIS, 1, 2]],
                  damage1=[5])
    assert_match(sc, expect_feat=894)


def test_drainage_no_status():
    sc = scenario([30013], [1031], hand0=[21, 22, 23, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[21, True], [22, True], [23, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=894)


# 266 やさしい微笑み：妖精 30017 (LMS:W*1)。相手が female のときのみ発動（skip_check_feat）
def test_smile():
    sc = scenario([30017], [111], hand0=[1, 2, 3, 4, 5], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True]]}}],
                  dice=ALL_HIT, damage1=[3])
    assert_match(sc, expect_feat=895)


# 267 血統汚染：吸血女王レミア 30018 (S:S5+)
def _blut(status1=None):
    return scenario([30018], [1031], hand0=[28, 6, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                    turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]},
                            "p1": {"dir": -1, "move": [[36, False]]}}],
                    dice=ALL_HIT, status1=status1)


def test_blutkontamina_set():
    assert_match(_blut(), expect_feat=900)


def test_blutkontamina_kill():
    assert_match(_blut([[C.STATE_DEAD_COUNT, 1, 2]]), expect_feat=900)


def test_blutkontamina_reduce():
    assert_match(_blut([[C.STATE_DEAD_COUNT, 1, 5]]), expect_feat=900)


# 268 つめたい視線：妖精 30017 (LMS:W*2)。相手が male のときのみ発動、即死
def test_cold_eyes():
    sc = scenario([30017], [1], hand0=[1, 2, 3, 4, 5], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=898)


# 269 奸侫の鉄槌：ユーリカ 501 (S:S2+,E1+) 相手の状態異常を1ターン減少
def _feat1(status1, damage1=None):
    return scenario([501], [1031], hand0=[3, 11, 6, 1, 2], hand1=[36, 31, 32, 33, 34],
                    turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[3, True], [11, True]]},
                            "p1": {"dir": -1, "move": [[36, False]]}}],
                    dice=ALL_HIT, status1=status1, damage1=damage1)


def test_feat1():
    assert_match(_feat1([[C.STATE_ATK_UP, 2, 1], [C.STATE_DEF_UP, 2, 3]], damage1=[4]), expect_feat=903)


def test_feat1_dead_count():
    # 自壊の残り1ターン -> 0 になって即死
    assert_match(_feat1([[C.STATE_POISON, 1, 3], [C.STATE_DEAD_COUNT, 1, 2]]), expect_feat=903)


# 272 オーバードライブ：ユーリカ 505 (LMS:E1+ 移動) + 269 (MS:S2+,E1+) 同時
def test_feat4_with_feat1():
    sc = scenario([505], [1031], hand0=[11, 3, 13, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[3, True], [13, True]]}}],
                  dice=ALL_HIT, status1=[[C.STATE_POISON, 1, 3]])
    assert_match(sc, expect_feat=913)


def test_feat4_bless_max():
    # 「臨界」3 のとき自身を封印、攻撃力2倍、ターン終了時に状態解除
    sc = scenario([505], [1031], hand0=[11, 3, 13, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[3, True], [13, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_BLESS, 1, 3]])
    assert_match(sc, expect_feat=913)


def test_feat4_bless_up():
    sc = scenario([510], [1031], hand0=[11, 3, 13, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[3, True], [13, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_BLESS, 1, 1]])
    assert_match(sc, expect_feat=914)


# 270 不善なる信仰：ユーリカ 505 (MS:D3+) 防御
def test_feat2():
    for seed in (1, 2):
        sc = scenario([505], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=916)


def test_feat2_overdrive():
    # 510 (deck_cost 29, pow2)：オーバードライブ中の防御
    sc = scenario([510], [1052], hand0=[25, 11, 24, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]], "defend": [[25, True], [24, True]]},
                          "p1": P1_MID_ATK}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=908)


# 271 曲悪の安寧：ユーリカ 505 (L:D3+,E1+) 遠距離防御
def test_feat3():
    sc = scenario([505], [1052], hand0=[25, 12, 6, 3, 4], hand1=[38, 55, 42, 40, 31],
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "defend": [[25, True], [12, True]]},
                          "p1": {"dir": 0, "move": [[38, False]], "attack": [[55, True], [40, True]]}}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=917)


# 273 見えざる白群の鼬：クレーニヒ 2051 (S:D1+,E1+) 近距離防御、手札破壊
def test_weasel():
    sc = scenario([2051], [1052], hand0=[21, 11, 1, 2, 3], hand1=[37, 56, 43, 35, 51],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [11, True]]},
                          "p1": {"dir": -1, "move": [[37, False]], "attack": [[56, True], [43, False], [35, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  draws=[4, 5, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17, 18, 19, 20],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=926)


# 274 暗黒の渦(復活)：クレーニヒ 2051 (LMS:A3+,S2+,M1+)
def test_dark_profound():
    sc = scenario([2051], [1031], hand0=[10, 3, 6, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [3, True], [6, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=932)


# 275 因果の扉：ジェッド 2061 (LMS:E2+) 防御
def test_karmic_dor():
    sc = scenario([2061], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=938)


def test_karmic_dor_eight():
    sc = scenario([2061], [1052], hand0=[14, 15, 45, 3, 4], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True], [15, True], [45, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=938)


# 276 アラーネウム：リンナエウス 511 (LMS:E1+,[SAD]3+,M0) 移動フェイズでトラップ
def test_batafly_mov():
    sc = scenario([511], [1031], hand0=[11, 5, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [5, True]]}, "p1": {"dir": -1, "move": [[36, False]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  draws=[4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=944)


# 277 アルウス：リンナエウス 513 (LMS:M1+,[SAD]3+)
def test_batafly_atk():
    sc = scenario([513], [1031], hand0=[6, 5, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[6, False], [5, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  draws=[4, 7, 8, 9, 10, 12, 13, 14, 15, 16],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=950)


# 278 パピリオサルタンス：リンナエウス 513 (LMS:M1+,[SAD]3+) 防御
def test_batafly_def():
    sc = scenario([513], [1052], hand0=[21, 25, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[21, False], [25, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=947)


# ---- 追加分岐 ----
# 263 嚇灼の尾：相手（エヴァリスト 1）の精密射撃を成立させたカードを反転して技を OFF にする
def test_burning_tail_vs_feat():
    sc = scenario([2041], [1], hand0=[10, 14, 1, 2, 3], hand1=[39, 36, 37, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[10, True], [14, True]]},
                          "p1": {"dir": 0, "attack": [[39, True], [36, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=885)


# 271 曲悪の安寧 + オーバードライブ：パーティ全員 2 回復、「臨界」-1
def test_feat3_overdrive():
    sc = scenario([505], [1052], hand0=[25, 12, 6, 11, 4], hand1=[38, 55, 42, 40, 31],
                  turns=[{"p0": {"dir": 1, "move": [[6, False], [11, True]], "defend": [[25, True], [12, True]]},
                          "p1": {"dir": 0, "move": [[38, False]], "attack": [[55, True], [40, True]]}}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=917)


# 274 暗黒の渦(復活)：遠距離でイニシアチブあり -> 更に ATK+8
def test_dark_profound_long():
    sc = scenario([2051], [1031], hand0=[10, 3, 6, 21, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[10, True], [3, True], [21, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=932)


# ---- 稽核追加 ----
# 262 影撃ち(復活)：攻撃失敗 -> 麻痺なし
def test_shadow_shot_r_miss():
    sc = scenario([2041], [1031], hand0=[14, 9, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=882)


# 267 血統汚染：攻撃失敗 -> 自壊なし
def test_blutkontamina_miss():
    sc = scenario([30018], [1031], hand0=[28, 6, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]},
                          "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=900)


# 264 震歩：相手の後退をキャンセル
def test_quake_walk_backward():
    sc = scenario([30013], [1031], hand0=[30, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[30, True]]}, "p1": {"dir": 1, "move": [[36, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=891)


# 275 因果の扉：rand(2) の並びを seed で変える
def test_karmic_dor_seeds():
    for seed in (2, 3, 4):
        sc = scenario([2061], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=938)


# 269+272 高レベル（510: 905/914）オーバードライブ中の攻撃成功 -> 「臨界」+rand(3)
def test_feat1_overdrive_hi():
    for seed in (1, 2):
        sc = scenario([510], [1031], hand0=[11, 3, 13, 5, 2], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[3, True], [13, True], [5, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=905)


# ---- 嚴格化追加（harness snapshot 已 dup status，可逐回合比對狀態值）----
# 265 ドレナージ：對手存活，轉移過去的毒/麻痺在之後回合遞減
def test_drainage_multi_turn():
    sc = scenario([30013], [1076], hand0=[21, 22, 23, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[21, True], [22, True], [23, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=ALL_MISS, status0=[[C.STATE_POISON, 1, 3], [C.STATE_PARALYSIS, 1, 2]])
    assert_match(sc, expect_feat=894, expect_status=(1, C.STATE_POISON))


# 267 血統汚染：自壊を付与した後、対手存活のまま 2 ターン経過
def test_blutkontamina_multi_turn():
    sc = scenario([30018], [1076], hand0=[28, 6, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]},
                          "p1": {"dir": -1, "move": [[36, False]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=[0] * 9 + [5] * 4 + [0] * 200)   # 先に p1 の攻撃（9 個）が外れ、p0 が 4 ヒット
    assert_match(sc, expect_feat=900, expect_status=(1, C.STATE_DEAD_COUNT))
