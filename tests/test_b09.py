from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# 牌：1-5 劍 / 6-10 槍(背:移1) / 11-15 特(14=特2, 15=特3/移2) / 21-25 盾(24=盾2, 25=盾3)
#     26 劍4/特1  27 槍4/特1  28 劍5/特2  29 槍5/特2  30 移2/特3
H1_SWD = [31, 32, 33, 34, 35]
H1_ARW = [36, 37, 38, 39, 40]
P1_SWD = {"attack": [[31, True], [32, True], [33, True]]}
P1_ARW = {"attack": [[40, True], [39, True], [38, True]]}
FWD = {"dir": -1, "move": [[6, False]]}      # 中 -> 近
BACK = {"dir": 1, "move": [[6, False]]}      # 中 -> 遠


def _status(log, turn, side, state):
    for x in log:
        if x.get("event") == "turn_end" and x.get("turn") == turn:
            for k, v in x["sides"][side]["status"]:
                if k == state:
                    return v
    return None


def _p0(base, **kw):
    d = dict(base)
    d.update(kw)
    return d


# ---- 117 焼滅 (236 Lv1: 415 S:E3+, pow 2) 防御
def test_fire_disappear():
    sc = scenario([236], [1031], hand0=[6, 15, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, defend=[[15, True]]), "p1": P1_SWD}], dice=ALL_MISS)
    assert_match(sc, expect_feat=415)


# ---- 118 ダークホール (241: 417 L:E2+, DEF=30) 防御
def test_dark_hole():
    sc = scenario([241], [1031], hand0=[6, 14, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": _p0(BACK, defend=[[14, True]]), "p1": P1_ARW}], dice=ALL_HIT)
    assert_match(sc, expect_feat=417)


# ---- 119 タンホイザーゲート (242: 420 S:D2+,E2+, pow 2) 防御
def test_tannhauser_gate():
    sc = scenario([242], [1031], hand0=[6, 14, 24, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, defend=[[24, True], [14, True]]), "p1": P1_SWD}], dice=ALL_HIT)
    assert_match(sc, expect_feat=420)


def test_tannhauser_gate_ex():
    # 248: 422 MS:D2+,E2+ pow 4 (55%)、中距離
    sc = scenario([248], [1031], hand0=[14, 24, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT, seed=3)
    assert_match(sc, expect_feat=422)


# ---- 120 シュバルトブリッツ (243: 423 LM:A4+,E1+, pow 6) 攻撃
def test_schwar_blitz():
    sc = scenario([243], [1031], hand0=[27, 11, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[27, True], [11, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=423)


# ---- 121 ハイランダー (246: 427 S:S5+,A5+, pow 4) 攻撃、相手パーティ
def test_hi_rounder():
    sc = scenario([246], [1031, 1001], hand0=[6, 28, 29, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [29, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=427)


# ---- 122 ブラッドレッティング (251: 429 LMS:D3+) 防御、味方回復
def test_blood_retting():
    sc = scenario([251, 241], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT, damage0=[0, 4])
    assert_match(sc, expect_feat=429)


# ---- 123 アキュパンクチャー (252: 432 LM:S3+ 移動)
def test_acupuncture():
    sc = scenario([252], [1031], hand0=[5, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[5, True]]}, "p1": {"dir": 0}}], dice=ALL_MISS)
    pl = assert_match(sc, expect_feat=432)
    assert _status(pl, 1, 1, C.STATE_MOVE_DOWN)[1] == 2


def test_acupuncture_ex():
    # 258: 434 pow 2 -> 相手待機時に 2 ダメージ
    sc = scenario([258], [1031], hand0=[5, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[5, True]]}, "p1": {"dir": 0}}], dice=ALL_MISS)
    pl = assert_match(sc, expect_feat=434)
    assert _status(pl, 1, 1, C.STATE_MOVE_DOWN)[1] == 2


# ---- 124 ディセクション (253: 435 LMS:E2+ 防御, pow 1)
def test_dissection():
    sc = scenario([253], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT, damage0=[7])
    assert_match(sc, expect_feat=435)


def test_dissection_ex_guard():
    # 259: 437 LMS:E3+ pow 2 -> 防御成功で味方 HP+2
    sc = scenario([259, 241], [1031], hand0=[15, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[15, True]]}, "p1": {"attack": [[36, True]]}}],
                  dice=ALL_MISS, damage0=[0, 4])
    assert_match(sc, expect_feat=437)


# ---- 125 ユーサネイジア (256: 439 S:S2+,A2+,E2+, pow 5)
def test_euthanasia():
    sc = scenario([256], [1031], hand0=[6, 4, 9, 14, 1], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[4, True], [9, True], [14, True]])}], dice=ALL_HIT)
    pl = assert_match(sc, expect_feat=439)
    assert _status(pl, 1, 1, C.STATE_ATK_DOWN) == [3, 4, 0]


# ---- 126 憤怒の爪 (271: 441 LMS:E2+ 移動)
def test_anger_nail():
    sc = scenario([271], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=441)


def test_anger_nail_stack():
    sc = scenario([271], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}], dice=ALL_MISS,
                  status0=[[C.STATE_STIGMATA, 1, 8]])
    pl = assert_match(sc, expect_feat=441)
    assert _status(pl, 1, 0, C.STATE_STIGMATA)[1] == 9


# ---- 127 静謐な背中 (272: 444 MS:S3+,A3+)
def test_calm_back():
    sc = scenario([272], [1031], hand0=[6, 5, 10, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[5, True], [10, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_STIGMATA, 1, 3]])
    assert_match(sc, expect_feat=444)


# ---- 128 慈悲の青眼 (273: 447 LM:S7+, pow 2)
def test_blue_eyes():
    sc = scenario([273], [1031], hand0=[28, 4, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[28, True], [4, True]]}}], dice=ALL_HIT,
                  damage0=[4])
    assert_match(sc, expect_feat=447)


def test_blue_eyes_ex():
    # 279: 449 LM:S5+ pow 3、剣 8 未満なら -1
    sc = scenario([279], [1031], hand0=[28, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[28, True]]}}], dice=ALL_HIT,
                  damage0=[4], status0=[[C.STATE_STIGMATA, 1, 2]])
    assert_match(sc, expect_feat=449)


# ---- 129 戦慄の狼牙 (276: 451 S:S6+, pow 1)
def test_wolf_fang():
    sc = scenario([276], [1031], hand0=[6, 28, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [1, True]])}], dice=ALL_MISS,
                  damage0=[5], status0=[[C.STATE_STIGMATA, 1, 3]])
    assert_match(sc, expect_feat=451)


# ---- 130 葉隠れ (281: 457 MS:D2+,E2+, pow 1)
def test_hagakure():
    sc = scenario([281], [1052], hand0=[24, 14, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=457)


def test_hagakure_floor():
    # 287: 459 pow 0 -> 切り捨て
    sc = scenario([287], [1052], hand0=[24, 14, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True], [14, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=459)


# ---- 131 烈風 (282: 460 LM:E2+ 移動)
def test_reppu():
    sc = scenario([282], [1031, 1001], hand0=[14, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}, {"p0": {"dir": 0}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=460)


# ---- 132 燕飛 (283: 463 LM:A3+,M1+, pow 3)
def test_enpi():
    sc = scenario([283], [1031], hand0=[10, 7, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [7, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=463)


# ---- 133 三日月 (286: 467 S:S5+, pow 5)
def test_mikazuki():
    sc = scenario([286], [1031], hand0=[6, 28, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True]])}], dice=ALL_MISS,
                  status1=[[C.STATE_POISON, 1, 1], [C.STATE_ATK_UP, 2, 1]])
    assert_match(sc, expect_feat=467)


def test_mikazuki_ex():
    # 290: 468 S:S6+ pow 10 -> 指定状態のみ吸収、相手の全状態を解除
    sc = scenario([290], [1031], hand0=[6, 28, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [1, True]])}], dice=ALL_MISS,
                  status1=[[C.STATE_POISON, 1, 1], [C.STATE_ATK_UP, 2, 1]])
    assert_match(sc, expect_feat=468)


# ---- 134 カサブランカの風 (291: 469 LMS:E1+ 移動)
def test_casablanca():
    sc = scenario([291], [1031], hand0=[11, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]}}], dice=ALL_MISS)
    pl = assert_match(sc, expect_feat=469)
    assert _status(pl, 1, 0, C.STATE_MOVE_UP) == [1, 2, 0]


def test_casablanca_ex_stack():
    # 297: 471 pow 2 (rand)、既に MOV_UP
    sc = scenario([297], [1031], hand0=[11, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]}}], dice=ALL_MISS,
                  status0=[[C.STATE_MOVE_UP, 1, 1]])
    assert_match(sc, expect_feat=471)


# ---- 135 ローデシアの海 (292: 472 LM:D3+,E2+)
def test_rhodesia():
    for seed in (1, 2):
        sc = scenario([292], [1052], hand0=[25, 14, 1, 2, 3], hand1=H1_ARW,
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [14, True]]}, "p1": P1_ARW}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=472)


# ---- 136 マドリプールの雑踏 (293: 475 LM:A3, pow 2)
def test_madripool():
    sc = scenario([293], [1031, 1001], hand0=[10, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=475)


def test_madripool_99():
    sc = scenario([299], [1031, 1001], hand0=[10, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}], dice=ALL_MISS,
                  status0=[[C.STATE_MOVE_UP, 3, 1]])
    assert_match(sc, expect_feat=477)


# ---- 137 エイジャの曙光 (296: 479 S:E4+, pow 3)
def test_asia():
    sc = scenario([296], [1031, 1001], hand0=[6, 15, 11, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0}}, {"p0": {"dir": 0}},
                         {"p0": _p0(FWD, attack=[[15, True], [11, True]])}], dice=ALL_MISS)
    assert_match(sc, expect_feat=479)


# ---- 138 デモニック (1122 monster: 518 LM:A5+, pow 4)
def test_demonic():
    sc = scenario([1122], [1031], hand0=[29, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[29, True]]}}], dice=ALL_HIT,
                  status1=[[C.STATE_POISON, 1, 3]])
    assert_match(sc, expect_feat=518)


# ---- 139 残像剣 (1111 monster: 496 L:A4+, pow 1)
def test_shadow_sword():
    sc = scenario([1111], [1031], hand0=[6, 27, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(BACK, attack=[[27, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=496)


def test_shadow_sword_draw():
    # 30134: 1564 S:E1+ pow 3 -> 互いに 3 枚ドロー
    sc = scenario([30134], [1031], hand0=[6, 11, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[11, True]])}], dice=ALL_MISS,
                  draws=[41, 42, 43, 44, 45, 46, 47, 48])
    assert_match(sc, expect_feat=1564)


# ===========================================================================
# 稽核補充：各技能的其他分支
# ===========================================================================
P1_INIT = {"dir": 0, "move": [[36, False], [37, False]]}     # 對手出 移2 取得先攻


# ---- 117 pow 3 (240: 416 MS:E3+)、中距離
def test_fire_disappear_ex():
    sc = scenario([240], [1031], hand0=[15, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[15, True]]}, "p1": P1_ARW}], dice=ALL_MISS)
    assert_match(sc, expect_feat=416)


# ---- 120 charactor_id 68 分支 (673: 1367 S:S5+,E1+) -> MOVE_DOWN pow2 turn3
def test_schwar_blitz_chara68():
    sc = scenario([673], [1031], hand0=[6, 28, 11, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [11, True]])}, {"p0": {"dir": 0}},
                         {"p0": {"dir": 0}}, {"p0": {"dir": 0}}], dice=ALL_MISS)
    pl = assert_match(sc, expect_feat=1367)
    # 3 回合：回合結束時 2 -> 1 -> 消失（消失時機與 Ruby 逐筆比對一致）
    assert _status(pl, 1, 1, C.STATE_MOVE_DOWN) == [2, 2, 0]
    assert _status(pl, 2, 1, C.STATE_MOVE_DOWN) == [2, 1, 0]
    assert _status(pl, 3, 1, C.STATE_MOVE_DOWN) is None


# ---- 121 使用者後攻：duel.second_entrant 為自己（照抄原版）
def test_hi_rounder_second():
    sc = scenario([246], [1031, 1001], hand0=[6, 28, 29, 1, 2], hand1=H1_ARW,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [29, True]]), "p1": P1_INIT}], dice=ALL_HIT)
    assert_match(sc, expect_feat=427)


# ---- 122 無傷害（不回復）
def test_blood_retting_nodamage():
    sc = scenario([251, 241], [1052], hand0=[25, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True]]}, "p1": P1_ARW}],
                  dice=ALL_MISS, damage0=[0, 4])
    assert_match(sc, expect_feat=429)


# ---- 123 pow2、對手移動（不受傷害）
def test_acupuncture_ex_foe_moves():
    sc = scenario([258], [1031], hand0=[5, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "move": [[5, True]]}, "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=434)


# ---- 124 受傷但未致死（cards_max 不變）
def test_dissection_nonlethal():
    sc = scenario([253], [1052], hand0=[14, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True]]}, "p1": {"attack": [[36, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=435)


# ---- 124 pow2 受傷（不回復）
def test_dissection_ex_damaged():
    sc = scenario([259, 241], [1052], hand0=[15, 1, 2, 3, 4], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[15, True]]}, "p1": P1_ARW}],
                  dice=ALL_HIT, damage0=[0, 4])
    assert_match(sc, expect_feat=437)


# ---- 124 pow4 (2251: 1602 LMS:E4+) 防禦成功 -> 我方 +4
def test_dissection_pow4():
    sc = scenario([2251, 241], [1031], hand0=[15, 11, 1, 2, 3], hand1=H1_ARW,
                  turns=[{"p0": {"dir": 0, "defend": [[15, True], [11, True]]}, "p1": {"attack": [[36, True]]}}],
                  dice=ALL_MISS, damage0=[0, 6])
    assert_match(sc, expect_feat=1602)


# ---- 125 pow3 (260: 440) -> ATK/DEF DOWN 7、3 回合
def test_euthanasia_pow3():
    sc = scenario([260], [1031], hand0=[6, 4, 9, 14, 1], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[4, True], [9, True], [14, True]])}], dice=ALL_HIT)
    pl = assert_match(sc, expect_feat=440)
    assert _status(pl, 1, 1, C.STATE_ATK_DOWN) == [7, 2, 0]


# ---- 126 pow2 (277: 443)
def test_anger_nail_pow2():
    sc = scenario([277], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=443)


# ---- 127 無聖痕（無加成）
def test_calm_back_no_stigma():
    sc = scenario([272], [1031], hand0=[6, 5, 10, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[5, True], [10, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=444)


# ---- 127 pow2 (278: 446 MS:S4+,A3+)
def test_calm_back_pow2():
    sc = scenario([278], [1031], hand0=[26, 10, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [10, True]]}}], dice=ALL_HIT,
                  status0=[[C.STATE_STIGMATA, 1, 3]])
    assert_match(sc, expect_feat=446)


# ---- 128 pow3、劍 8 以上（不減）、聖痕上限 9
def test_blue_eyes_ex_sword8():
    sc = scenario([279], [1031], hand0=[28, 5, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[28, True], [5, True]]}}], dice=ALL_HIT,
                  damage0=[4], status0=[[C.STATE_STIGMATA, 1, 8]])
    assert_match(sc, expect_feat=449)


# ---- 129 pow2 (280: 452 S:S7+)
def test_wolf_fang_pow2():
    sc = scenario([280], [1031], hand0=[6, 28, 4, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [4, True]])}], dice=ALL_MISS,
                  damage0=[5], status0=[[C.STATE_STIGMATA, 1, 3]])
    assert_match(sc, expect_feat=452)


def test_wolf_fang_pow2_no_stigma():
    sc = scenario([280], [1031], hand0=[6, 28, 4, 1, 2], hand1=H1_SWD,
                  turns=[{"p0": _p0(FWD, attack=[[28, True], [4, True]])}], dice=ALL_MISS,
                  damage0=[5])
    assert_match(sc, expect_feat=452)


# ---- 131 對手只有一人：rand(0)、chara_change_index = nil
def test_reppu_single_foe():
    sc = scenario([282], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}, {"p0": {"dir": 0}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=460)


# ---- 132 對手已受傷（不重擲）
def test_enpi_foe_damaged():
    sc = scenario([283], [1031], hand0=[10, 7, 1, 2, 3], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [7, False]]}}], dice=ALL_HIT,
                  damage1=[1])
    assert_match(sc, expect_feat=463)


# ---- 132 pow7 (289: 465 LM:A4+,M1+)：對手 HP 差 3 以內仍重擲 / 差 4 不重擲
def test_enpi_pow7():
    for dmg in (3, 4):
        sc = scenario([289], [1049], hand0=[27, 7, 1, 2, 3], hand1=H1_SWD,
                      turns=[{"p0": {"dir": 0, "attack": [[27, True], [7, False]]}}],
                      dice=[5, 0] * 100, damage1=[dmg])
        assert_match(sc, expect_feat=465)


# ---- 135 pow9 (298: 474) 43%
def test_rhodesia_pow9():
    for seed in (1, 2, 3):
        sc = scenario([298], [1052], hand0=[25, 14, 1, 2, 3], hand1=H1_ARW,
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [14, True]]}, "p1": P1_ARW}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=474)


# ---- 136 對手只有一人
def test_madripool_single():
    sc = scenario([293], [1031], hand0=[10, 1, 2, 3, 4], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=475)


# ---- 137 pow5 (300: 480 S:E6+)：5 的倍數回合才能發動
def test_asia_pow5():
    sc = scenario([300], [1031, 1001], hand0=[6, 15, 14, 11, 1], hand1=H1_SWD,
                  turns=[{"p0": {"dir": 0}}] * 4 +
                        [{"p0": _p0(FWD, attack=[[15, True], [14, True], [11, True]])}], dice=ALL_MISS)
    assert_match(sc, expect_feat=480)
