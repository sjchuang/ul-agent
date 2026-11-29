from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

H1_PLAIN = [31, 32, 33, 34, 35]
# p1 中距離で槍攻撃（槍1 or 槍4）
P1_MID_WEAK = {"dir": 0, "attack": [[36, True]]}
P1_MID_ATK = {"dir": 0, "attack": [[55, True]]}
PARTY3 = [1031, 1001, 1003]


# ---------------------------------------------------------------- 334 水鏡
# イデリハ 572 (MS:W*1 防御, pow3)。6 と 36 はどちらも 槍1/移1 → 一致 1 枚、防御成功でカウンター
def test_mikagami_match():
    sc = scenario([572], [1052], hand0=[6, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[6, True]]}, "p1": P1_MID_WEAK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1130)


# 裏向き(移1/槍1) でも一致、2 枚提出（差分計算の分岐）＋ 相手も 2 枚
def test_mikagami_match_two():
    sc = scenario([572], [1052], hand0=[6, 7, 2, 3, 4], hand1=[36, 37, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[6, False], [7, True]]},
                          "p1": {"dir": 0, "attack": [[36, True], [37, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1130)


# 一致なし・防御失敗
def test_mikagami_nomatch():
    sc = scenario([572], [1052], hand0=[1, 6, 2, 3, 4], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[1, False]]}, "p1": P1_MID_ATK}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1130)


# ---------------------------------------------------------------- 335 落花流水
# イデリハ 573 (LM:M1+,A3+ pow4)
def test_mutual_love():
    sc = scenario([573], [1031], hand0=[10, 21, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [21, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1133)


# ハイディングミスト(333, 特1) 中：控えにダメージ
def test_mutual_love_hiding_party():
    for seed in (1, 2):
        sc = scenario([573], PARTY3, hand0=[11, 10, 21, 2, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[10, True], [21, False]]}}],
                      dice=ALL_HIT, seed=seed)
        r = assert_match(sc, expect_feat=1133)
        assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1128 for x in r)


# ハイディングミスト中・相手が 1 人（控えなし → 本体に固定ダメージ）
def test_mutual_love_hiding_single():
    sc = scenario([573], [1031], hand0=[11, 10, 21, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]], "attack": [[10, True], [21, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1133)


# ---------------------------------------------------------------- 336 鏡花水月
# イデリハ 575 (S:M2+,S4+ pow7)。前進して近距離、剣4 + 移2
def test_mere_shadow():
    sc = scenario([575], [1031], hand0=[6, 26, 30, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[26, True], [30, True]]},
                          "p1": {"dir": 0, "defend": [[31, False], [32, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1137)


# ハイディングミスト中：相手の防御カードを 1 枚破棄
def test_mere_shadow_hiding():
    for seed in (1, 2):
        sc = scenario([575], [1031], hand0=[6, 11, 26, 30, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": -1, "move": [[6, False], [11, True]],
                                     "attack": [[26, True], [30, True]]},
                              "p1": {"dir": 0, "defend": [[31, False], [35, False]]}}],
                      dice=ALL_HIT, seed=seed)
        r = assert_match(sc, expect_feat=1137)
        assert any(x.get("event") == "use_feat" and x.get("feat_id") == 1128 for x in r)


# pow15 (580)：3 枚破棄
def test_mere_shadow_hiding_pow15():
    sc = scenario([580], [1031], hand0=[6, 11, 26, 30, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False], [11, True]],
                                 "attack": [[26, True], [30, True]]},
                          "p1": {"dir": 0, "defend": [[31, False], [35, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1138)


# ---------------------------------------------------------------- 337 亀占い
# かめ100年 30039 (LMS:M1 pow2)
def test_scapulimancy():
    for seed in (1, 2, 3):
        sc = scenario([30039], [1031], hand0=[6, 1, 2, 3, 4], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "move": [[6, False]]}}, {}],
                      draws=[41, 42, 43, 44, 45, 46, 47, 48], dice=ALL_HIT, seed=seed, events=True)
        assert_match(sc, expect_feat=1139)


# ---------------------------------------------------------------- 338 土盾
# かめ100年 30039 (S:D3*2 pow3)。前進して近距離、盾3×2
def test_soil_guard():
    sc = scenario([30039], [1052], hand0=[6, 5, 25, 1, 2], hand1=[56, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[5, False], [25, True]]},
                          "p1": {"dir": 0, "attack": [[56, True]]}}, {}],
                  draws=[41, 42, 43, 44], dice=ALL_HIT)
    assert_match(sc, expect_feat=1145, expect_status=(0, C.STATE_PARALYSIS))


# ---------------------------------------------------------------- 339 甲羅スピン
# かめ100年 30039 (LMS:E3*2 pow3)、身隠し状態でのみ使用可能
def test_carapace_spin():
    sc = scenario([30039], PARTY3, hand0=[15, 30, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [30, False]]}}], dice=ALL_HIT,
                  damage0=[70])
    assert_match(sc, expect_feat=1148)


# ---------------------------------------------------------------- 340 リタリエイション
# シラーリー 583 (MS:A2+,S3+ pow4)。1 ターン目に被弾、2 ターン目に使用
def test_vendetta():
    sc = scenario([583], [1052], hand0=[19, 5, 1, 2, 3], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p1": P1_MID_ATK},
                         {"p0": {"dir": 0, "attack": [[19, False], [5, True]]}}],
                  draws=[41], dice=ALL_HIT)
    assert_match(sc, expect_feat=1152)


def test_vendetta_no_damage():
    sc = scenario([583], [1031], hand0=[19, 5, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[19, False], [5, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1152)


# ---------------------------------------------------------------- 341 マリスデザイア
# シラーリー 583 (MS:D2+,E2+ pow4)。相手 ATK 8+4=12 → ATK+1
def test_avengers():
    sc = scenario([583], [1052], hand0=[24, 14, 1, 2, 3], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_MID_ATK}, {}],
                  draws=[41, 42, 43], dice=ALL_HIT)
    assert_match(sc, expect_feat=1154, expect_status=(0, C.STATE_ATK_UP))


# パーティ 3 人 + 操想（div 5）+ 既に ATK UP 中
def test_avengers_party_control():
    sc = scenario([583, 1, 11], [1052], hand0=[24, 14, 1, 2, 3], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_MID_ATK}, {}],
                  draws=[41, 42, 43], dice=ALL_HIT,
                  status0=[[C.STATE_CONTROL, 1, 3], [C.STATE_ATK_UP, 2, 2]])
    assert_match(sc, expect_feat=1154)


# 相手の攻撃力が 10 未満 → バフなし
def test_avengers_weak_foe():
    sc = scenario([583], [1031], hand0=[24, 14, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_MID_WEAK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1154)


# ---------------------------------------------------------------- 342 ホロウメモリー
# シラーリー 585 (MS:M1*3 pow1)。相手の攻撃を 1 回回避
def test_sharpen_edge():
    sc = scenario([585], [1052], hand0=[6, 7, 8, 2, 3], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False]]}, "p1": P1_MID_ATK},
                         {}],
                  draws=[41, 42, 43, 44], dice=ALL_HIT)
    assert_match(sc, expect_feat=1158, expect_status=(0, C.STATE_ATK_UP))


# 既に ATK UP 中（加算）、pow2 (590)
def test_sharpen_edge_stack():
    sc = scenario([590], [1052], hand0=[6, 7, 8, 2, 3], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False]]}, "p1": P1_MID_ATK},
                         {}],
                  draws=[41, 42, 43, 44], dice=ALL_HIT, status0=[[C.STATE_ATK_UP, 2, 2]])
    assert_match(sc, expect_feat=1159)


# ---------------------------------------------------------------- 343 ブラックマゲイア(hacknine)
# シラーリー 590 (L:S5+,E1+ pow9)。後退して遠距離、相手 HP10 → 9
def _hacknine(cid, **kw):
    return scenario([cid], [1049], hand0=[6, 28, 11, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[28, True], [11, True]]}}],
                    dice=ALL_MISS, **kw)


def test_hacknine():
    assert_match(_hacknine(590), expect_feat=1162)


def test_hacknine_control():
    # 操想時：pow9 (<13) → 0 まで減らす
    assert_match(_hacknine(590, status0=[[C.STATE_CONTROL, 1, 3]]), expect_feat=1162)


def test_hacknine_control_pow13():
    # 585 pow13：操想時 1 まで減らす
    assert_match(_hacknine(585, status0=[[C.STATE_CONTROL, 1, 3]]), expect_feat=1161)


def test_hacknine_no_effect():
    # 585 pow13、相手 HP10 ≦ 13 → ダメージなし
    assert_match(_hacknine(585), expect_feat=1161)


# ---------------------------------------------------------------- 344 ブラックマゲイア
# 魔女スー 20032 (LM:A4+ pow3)
def test_black_mageia_foe():
    for seed in (1, 2):
        sc = scenario([20032], PARTY3, hand0=[27, 1, 2, 3, 4], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[27, True]]}}], dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1163)


# 自パーティに控えがいる → 味方を優先して攻撃
def test_black_mageia_own_party():
    for seed in (1, 2):
        sc = scenario([20032, 1, 11], [1031], hand0=[27, 1, 2, 3, 4], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[27, True]]}}], dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1163)


# ---------------------------------------------------------------- 345 コープスドレイン
# 魔女スー 20032 (S:E2+)。前進して近距離。死者なし → 吸収 0
def test_corps_drain_none():
    sc = scenario([20032], [1031], hand0=[6, 14, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=1166)


# 相手の控えが死亡済み → 1 吸収
def test_corps_drain_dead():
    sc = scenario([20032], [1031, 1001], hand0=[6, 14, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True]]}}],
                  dice=ALL_MISS, damage0=[5], damage1=[0, 3])
    assert_match(sc, expect_feat=1166)


# ---------------------------------------------------------------- 346 インヴァート
# 魔女スー 20032 (SM:E3+ 防御)、HP が 1/2 未満
def test_invert():
    sc = scenario([20032], [1052], hand0=[15, 1, 2, 3, 4], hand1=[55, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[15, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, damage0=[14])
    assert_match(sc, expect_feat=1172)


# ---------------------------------------------------------------- 347 追跡する夜鷹
# クロヴィス 591 (MS:M1+,E1+ pow0)
def test_night_hawk():
    sc = scenario([591], [1031], hand0=[6, 11, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}}, {}],
                  draws=[41, 42], dice=ALL_HIT)
    assert_match(sc, expect_feat=1181)


# 既に正鵠 → イニシアチブ取得時、未標的の控えに強制交代（控え 1 人：force）
def test_night_hawk_change_force():
    sc = scenario([593], [1031, 1001], hand0=[6, 11, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}}, {}],
                  draws=[41, 42], dice=ALL_HIT, status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1182)


# 控え 2 人：ランダム選出
def test_night_hawk_change_random():
    for seed in (1, 2, 3):
        sc = scenario([593], PARTY3, hand0=[6, 11, 1, 2, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}}, {}],
                      draws=[41, 42], dice=ALL_HIT, seed=seed, status1=[[C.STATE_TARGET, 1, 3]])
        assert_match(sc, expect_feat=1182)


# 既に正鵠だが相手は 1 人
def test_night_hawk_targeted_single():
    sc = scenario([600], [1031], hand0=[6, 11, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}}, {}],
                  draws=[41, 42], dice=ALL_HIT, status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1183)


# イニシアチブを取れない場合（相手の移動力が上）
def test_night_hawk_no_initiative():
    sc = scenario([591], [1031, 1001], hand0=[6, 11, 1, 2, 3], hand1=[45, 36, 37, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]},
                          "p1": {"dir": 0, "move": [[45, False], [36, False], [37, False]]}}, {}],
                  draws=[41, 42, 43, 44, 46], dice=ALL_HIT, status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1181)


# ---------------------------------------------------------------- 348 幽幻の剛弾
# クロヴィス 592 (LM:A4+ pow7)
def test_phantom_barrett_no_target():
    sc = scenario([592], PARTY3, hand0=[27, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1184)


def test_phantom_barrett_target():
    sc = scenario([592], PARTY3, hand0=[27, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True]]}}], dice=ALL_HIT,
                  status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1184)


# 夜鷹で 1 人目を正鵠 → 強制交代 → 2 人目も正鵠 → 剛弾で等分ダメージ
def test_phantom_barrett_split():
    sc = scenario([593], [1049, 1076], hand0=[6, 11, 7, 12, 27], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}},
                         {"p0": {"dir": 0, "move": [[7, False], [12, True]], "attack": [[27, True]]}}],
                  draws=[1, 2], dice=ALL_HIT, status1=[[C.STATE_TARGET, 1, 5]])
    assert_match(sc, expect_feat=1184)


# ---------------------------------------------------------------- 349 惑わしの一幕
# クロヴィス 593 (MS:D4+,W*1 pow1)。槍を一緒に出して相手の槍を伏せる
def test_one_act():
    for seed in (1, 2):
        sc = scenario([593], [1052], hand0=[25, 24, 9, 2, 3], hand1=[55, 40, 39, 33, 34],
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [9, True]]},
                              "p1": {"dir": 0, "attack": [[55, True], [40, True], [39, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1187)


# pow2 (600)、2 枚伏せ
def test_one_act_pow2():
    sc = scenario([600], [1052], hand0=[25, 24, 9, 2, 3], hand1=[55, 40, 39, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [9, True]]},
                          "p1": {"dir": 0, "attack": [[55, True], [40, True], [39, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1189)


# 相手がカードを出していない（battle_table 空）
def test_one_act_foe_no_cards():
    sc = scenario([593], [1052], hand0=[25, 24, 9, 2, 3], hand1=[55, 40, 39, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1187)


# タイプ不一致（剣 vs 槍）
def test_one_act_type_mismatch():
    sc = scenario([593], [1052], hand0=[25, 24, 1, 2, 3], hand1=[55, 40, 39, 33, 34],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [24, True], [1, True]]},
                          "p1": {"dir": 0, "attack": [[55, True], [40, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1187)


# ---------------------------------------------------------------- 350 終極の烈弾
# クロヴィス 595 (L:A5+,M1+ pow3)。後退して遠距離
def test_final_barrett():
    sc = scenario([595], [1031], hand0=[6, 29, 21, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[29, True], [21, False]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1191)


# 控えは正鵠でない → +1 なし
def test_final_barrett_party():
    sc = scenario([595], PARTY3, hand0=[6, 29, 21, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[29, True], [21, False]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_TARGET, 1, 3]])
    assert_match(sc, expect_feat=1191)


# 正鵠なし
def test_final_barrett_no_target():
    sc = scenario([595], [1031], hand0=[6, 29, 21, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[29, True], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1191)


# ---------------------------------------------------------------- 351 グリムデッド
# アリステリア 601 (MS:S1+,E3+ pow1)。後退 → 距離+1、ダメージ 1+1
def test_grimmdead_backward():
    sc = scenario([601], [1031], hand0=[1, 15, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[1, True], [15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1193)


# 停留 → 距離変化なし
def test_grimmdead_stay():
    sc = scenario([601], [1031], hand0=[1, 15, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1193)


# 前進して近距離、次ターン 2 段階後退（距離 +2）
def test_grimmdead_two_steps():
    sc = scenario([610], [1031], hand0=[6, 1, 11, 15, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]]}},
                         {"p0": {"dir": 1, "move": [[1, True], [11, True], [15, False]]}}],
                  draws=[41], dice=ALL_HIT)
    assert_match(sc, expect_feat=1195)


# ---------------------------------------------------------------- 352 ヴンダーカンマー
# アリステリア 602 (LS:A3+,S3+ pow4)。前進して近距離、攻撃成功 → 次ターン相手の手札制限
def _wunder(cid, dice, **kw):
    return scenario([cid], [1049], hand0=[6, 5, 20, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [20, False]]},
                            "p1": {"dir": 0, "attack": [[31, True], [32, True]]}}, {}, {}],
                    draws=[41, 42, 43, 44, 45, 46, 47, 48, 49, 50], dice=dice, **kw)


def test_wunderkammer_hit():
    assert_match(_wunder(602, ALL_HIT), expect_feat=1196)


def test_wunderkammer_miss():
    assert_match(_wunder(602, ALL_MISS), expect_feat=1196)


def test_wunderkammer_control():
    assert_match(_wunder(602, ALL_HIT, status0=[[C.STATE_CONTROL, 1, 3]]), expect_feat=1196)


# ---------------------------------------------------------------- 353 コンストレイント
# アリステリア 603 (LS:D2+,E2+ pow6)。近距離で防御成功 → 次ターン相手の行動を 1 つ禁止
def _constraint(cid, p1, seed=1, defend=((24, True), (14, True)), p1_turn2=None):
    t2 = {"p1": p1_turn2} if p1_turn2 else {}
    return scenario([cid], p1, hand0=[6, 24, 14, 15, 25], hand1=[31, 36, 37, 33, 34],
                    turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [list(d) for d in defend]},
                            "p1": {"dir": 0, "attack": [[31, True]]}}, t2],
                    draws=[41, 42, 43, 44], dice=ALL_MISS, seed=seed)


def test_constraint():
    for seed in (1, 2, 3):
        assert_match(_constraint(603, [1031], seed), expect_feat=1199)


def test_constraint_party_foe_moves():
    for seed in (1, 2, 3, 4):
        sc = _constraint(603, [1031, 1001], seed, p1_turn2={"dir": 1, "move": [[36, False]]})
        assert_match(sc, expect_feat=1199)


# pow7 (605)：2 つ禁止
def test_constraint_two():
    for seed in (1, 2, 3):
        sc = _constraint(605, [1031, 1001], seed, p1_turn2={"dir": -1})
        assert_match(sc, expect_feat=1200)


# pow12 (610, D3+,E3+)：3 つ禁止
def test_constraint_three():
    for seed in (1, 2):
        sc = _constraint(610, [1031, 1001], seed, defend=((25, True), (15, True)),
                         p1_turn2={"dir": 1})
        assert_match(sc, expect_feat=1201)


# 禁止された方向 + 移動カード（direction_set? は常に true：核心修正後は厳密一致）
def test_constraint_two_foe_moves():
    for seed in (1, 2, 3):
        sc = _constraint(605, [1031, 1001], seed, p1_turn2={"dir": -1, "move": [[36, False]]})
        assert_match(sc, expect_feat=1200)


def test_constraint_three_foe_moves():
    for seed in (1, 2):
        sc = _constraint(610, [1031, 1001], seed, defend=((25, True), (15, True)),
                         p1_turn2={"dir": 1, "move": [[36, False], [37, False]]})
        assert_match(sc, expect_feat=1201)


# 防御失敗 → 禁止なし
def test_constraint_fail():
    sc = scenario([603], [1052], hand0=[6, 24, 14, 2, 3], hand1=[56, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[24, True], [14, True]]},
                          "p1": {"dir": 0, "attack": [[56, True], [31, True], [32, True]]}}, {}],
                  draws=[41, 42, 43, 44, 45, 46], dice=[5] * 30 + [0] * 170)
    assert_match(sc, expect_feat=1199)


# ---------------------------------------------------------------- 354 リノベートアトランダム
# アリステリア 605 (L:S4+,M1+ pow5)。後退して遠距離 → 近距離へ移動、バッドステータスを相手に移す
def _renovate(cid, st, seed=1, p0=None, atk=26):
    return scenario(p0 or [cid], [1049], hand0=[6, atk, 21, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[atk, True], [21, False]]}}, {}],
                    draws=[41, 42, 43], dice=ALL_HIT, seed=seed, status0=st)


def test_renovate_atrandom_poison():
    assert_match(_renovate(605, [[C.STATE_POISON, 1, 3]]), expect_feat=1203, expect_status=(1, C.STATE_POISON))


def test_renovate_atrandom_none():
    assert_match(_renovate(605, None), expect_feat=1203)


# 複数のバッドステータス：優先順位 + シャッフルで 1 つだけ
def test_renovate_atrandom_multi():
    for seed in (1, 2, 3):
        st = [[C.STATE_POISON, 1, 3], [C.STATE_ATK_DOWN, 2, 3], [C.STATE_DEF_DOWN, 2, 3], [C.STATE_BERSERK, 1, 2]]
        assert_match(_renovate(605, st, seed, p0=[605, 1, 11]), expect_feat=1203)


# 操想時：全て移す
def test_renovate_atrandom_control():
    for seed in (1, 2):
        st = [[C.STATE_CONTROL, 1, 3], [C.STATE_POISON, 1, 3], [C.STATE_ATK_DOWN, 2, 3], [C.STATE_DARK, 1, 2]]
        assert_match(_renovate(605, st, seed, p0=[605, 1, 11]), expect_feat=1203)


# pow12 (610, S5+)
def test_renovate_atrandom_pow12():
    assert_match(_renovate(610, [[C.STATE_ATK_DOWN, 2, 3]], atk=28), expect_feat=1204)


# 338 土盾：麻痺の残りターンを各 turn_end で厳密比較（3 ターン）
def test_soil_guard_three_turns():
    sc = scenario([30039], [1052], hand0=[6, 5, 25, 1, 2], hand1=[56, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "defend": [[5, False], [25, True]]},
                          "p1": {"dir": 0, "attack": [[56, True]]}}, {}, {}],
                  draws=[41, 42, 43, 44, 45, 46, 47, 48], dice=ALL_HIT)
    assert_match(sc, expect_feat=1145, expect_status=(0, C.STATE_PARALYSIS))
