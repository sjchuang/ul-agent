from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# Batch 11 feats (chara_card.rb 11767-12898). Opening distance = mid (2).
# マルセウス 302 (161 LM:D5+S6+, 162 白鴉 LMS:M1+,E1+), 306 (+163 深紅の月 MS:S3+A3+E2+, 164 黒い太陽 LM:E5+),
#   309 (327 EX深紅の月 MS:S3+A3+E1+), 310 (164 pow4 LM:E4+)
# ルート 311 (165 ジラソーレ W*1), 312 (+166 ビオレッタ W*4), 313 (+167 ディジタリス S3+A3+), 315 (+168 ロスマリーノ M:E3+),
#   318 (166 pow3 W*3)
# リュカ 321 (169 八葉 E2+), 322 (+170 鉄石 MS:D3+E2+), 323 (+171 絶塵剣 S:S7+), 325 (+172 夢幻 MS:S5+A5+), 327 (169 pow4)
# リリス 1130 (173 絶望の叫び MS:M2+), メイヴ 1132 (174 暗黒神の歌 MS:D5+), 魂の器 1133 (175 守護霊の魂 LMS:M1+)
# ステイシア 331 (176 殺戮器官 W*4), 332 (+177 愚者の手 MS:S5+), 333 (+178 時の種子 MS:D3+E2+), 335 (+179 運命の鉄門 L:S9+)
# ヴォランド 341 (180 ギャザラー E4+), 342 (+181 ジャッジ D2+E2+), 343 (+182 ドリーム S2+A2+E3+), 345 (+183 ワンアボヴ E9+)
# C.C. 351 (184 アンチセプティック LM:E1+ pow0), 352 (+185 シルバーマシン LM:S2+A2+), 357 (184 pow3 LMS:E2+)
H1 = [31, 32, 33, 34, 35]


def test_white_crow():
    sc = scenario([302], [1031], hand0=[6, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_POISON, 1, 3]], status1=[[C.STATE_ATK_DOWN, 2, 3]],
                  damage0=[5])
    assert_match(sc, expect_feat=563)


def test_red_moon():
    sc = scenario([306], [1076], hand0=[5, 10, 14, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [14, True]]},
                          "p1": {"defend": [[34, False]]}}],
                  dice=ALL_HIT, damage0=[6])
    assert_match(sc, expect_feat=567)


def test_ex_red_moon():
    sc = scenario([309], [1076], hand0=[5, 10, 11, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_HIT, damage0=[8])
    assert_match(sc, expect_feat=568)


def test_black_sun():
    sc = scenario([306], [1076], hand0=[15, 14, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=570)


def test_black_sun_lethal_guard():
    # special >= own HP -> self damage HP-1
    sc = scenario([306], [1076], hand0=[15, 14, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [14, True]]}}],
                  dice=ALL_MISS, damage0=[6])
    assert_match(sc, expect_feat=570)


def test_black_sun_pow4():
    sc = scenario([310], [1076], hand0=[15, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=571)


def test_girasole_party():
    sc = scenario([311], [1031, 1001, 1003], hand0=[10, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=572)


def test_girasole_single():
    sc = scenario([311], [1031], hand0=[10, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=572)


def test_violetta():
    sc = scenario([312], [1076], hand0=[6, 7, 8, 21, 1], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False], [21, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=575)


def test_violetta_pow3_dead_count():
    sc = scenario([318], [1076], hand0=[6, 7, 8, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_DEAD_COUNT, 1, 5]])
    assert_match(sc, expect_feat=577)


def test_digitale():
    sc = scenario([313], [1076], hand0=[5, 10, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT, status1=[[C.STATE_POISON, 1, 2], [C.STATE_ATK_DOWN, 2, 1]])
    assert_match(sc, expect_feat=578)


def test_rosmarino():
    sc = scenario([315], [1076], hand0=[14, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [11, True]]}}],
                  dice=ALL_MISS, damage0=[6])
    assert_match(sc, expect_feat=581)


def test_rosmarino_owner_higher():
    sc = scenario([315], [1076], hand0=[14, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [11, True]]}}],
                  dice=ALL_MISS, damage1=[6])
    assert_match(sc, expect_feat=581)


def test_hachiyou():
    sc = scenario([321, 326, 327], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=584)


def test_hachiyou_pow4():
    sc = scenario([327, 326, 325], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=586)


def test_stone_care():
    sc = scenario([322, 321, 1001], [1052], hand0=[5, 14, 1, 2, 3], hand1=[55, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "defend": [[5, False], [14, True]]},
                          "p1": {"dir": 0, "attack": [[55, True]]}}],
                  dice=ALL_MISS, damage0=[0, 3, 1])
    assert_match(sc, expect_feat=587)


def test_dust_sword():
    sc = scenario([323, 321], [1076], hand0=[6, 5, 28, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [28, True]]}}],
                  dice=ALL_HIT, damage0=[0, 4])
    assert_match(sc, expect_feat=590)


def test_illusion():
    sc = scenario([325, 321], [1076], hand0=[28, 29, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[28, True], [29, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=593)


def test_despair_shout():
    sc = scenario([1130], [1076], hand0=[30, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[30, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=602)


def test_despair_shout_stack():
    sc = scenario([1130], [1076], hand0=[30, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[30, True]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_ATK_DOWN, 2, 2], [C.STATE_DEF_DOWN, 1, 1]])
    assert_match(sc, expect_feat=602)


def test_darkness_song():
    sc = scenario([1132], [1052], hand0=[57, 1, 2, 3, 4], hand1=[55, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "defend": [[57, True]]},
                          "p1": {"dir": 0, "attack": [[55, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=610)


def test_guard_spirit():
    sc = scenario([1133], [1076], hand0=[6, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=614)


def test_guard_spirit_stack():
    sc = scenario([1133], [1076], hand0=[6, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_DEF_UP, 2, 2]])
    assert_match(sc, expect_feat=614)


def test_slaughter_organ():
    sc = scenario([331], [1076], hand0=[6, 7, 8, 21, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False], [21, False]],
                                 "attack": [[3, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=620)


def test_fools_hand():
    sc = scenario([332], [1076, 1001], hand0=[28, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[28, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=623)


def test_fools_hand_slaughter():
    sc = scenario([332], [1076, 1001], hand0=[6, 7, 8, 21, 28], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False], [21, False]],
                                 "attack": [[28, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=623)


def test_time_seed():
    sc = scenario([333], [1052], hand0=[5, 14, 1, 2, 3], hand1=[55, 56, 33, 34, 35],
                  draws=[36, 37, 38, 39],
                  turns=[{"p0": {"dir": 0}, "p1": {"dir": 0, "attack": [[55, True]]}},
                         {"p0": {"dir": 0, "defend": [[5, False], [14, True]]},
                          "p1": {"dir": 0, "attack": [[56, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=626)


def test_irongate_own():
    sc = scenario([335, 321], [1076], hand0=[6, 56, 5, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[56, True], [5, True]]}}],
                  dice=ALL_HIT, damage0=[0, 3])
    assert_match(sc, expect_feat=629)


def test_irongate_foe():
    sc = scenario([335, 321], [1076, 1001], hand0=[6, 56, 5, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[56, True], [5, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=629)


def test_gatherer():
    sc = scenario([341], [1076], hand0=[15, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[15, True], [11, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS, damage0=[2])
    assert_match(sc, expect_feat=632)


def test_judge():
    sc = scenario([342], [1052], hand0=[4, 14, 1, 2, 3], hand1=[55, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "defend": [[4, False], [14, True]]},
                          "p1": {"dir": 0, "attack": [[55, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=635)


def test_dream():
    sc = scenario([343], [1076], hand0=[3, 9, 15, 1, 2], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True], [15, True]]},
                          "p1": {"defend": [[34, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=638)


def test_one_above_all():
    sc = scenario([345], [1076], hand0=[15, 30, 45, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[15, True], [30, False], [45, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=641)


def test_antiseptic():
    sc = scenario([351, 1001], [1076], hand0=[11, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]}}],
                  dice=ALL_MISS, damage0=[2, 1], status0=[[C.STATE_POISON, 1, 1]])
    assert_match(sc, expect_feat=646)


def test_antiseptic_pow3():
    sc = scenario([357], [1076], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS, damage0=[2])
    assert_match(sc, expect_feat=648)


def test_silver_machine():
    sc = scenario([352], [1076, 1001, 1003], hand0=[3, 9, 1, 2, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=649)


# ---------------------------------------------------------------------------
# Extra branch coverage (audit pass)
# ---------------------------------------------------------------------------
def test_hachiyou_none():
    # party max-HP total 5 (< 20), pow 2 -> feat fires but no state is set
    sc = scenario([321], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=584)


def test_hachiyou_pow3_def():
    # 9 + 11 + 11 = 31 (>= 27) -> ATK_UP + DEF_UP
    sc = scenario([325, 329, 330], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=585)


def test_hachiyou_pow4_high():
    # 11 + 11 + 12 = 34 (>= 34, pow 4 criteria [1,20,27,34,40]) -> ATK/DEF/REGENE + boosted ATK/DEF
    sc = scenario([330, 329, 320], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=586)


def test_digitale_pow9():
    # feat 580 (pow 9): ATK+7, +3 turns; BLESS capped at BLESS_MAX
    sc = scenario([319], [1076], hand0=[5, 10, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_MISS, status1=[[C.STATE_POISON, 1, 2], [C.STATE_BLESS, 1, C.BLESS_MAX - 1]])
    assert_match(sc, expect_feat=580)


def test_time_seed_slaughter():
    # turn 4: h = 2, halved to 1 while 殺戮状態 (621 W*3) is active
    sc = scenario([333], [1052], hand0=[6, 7, 8, 5, 14], hand1=[55, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0}}, {"p0": {"dir": 0}}, {"p0": {"dir": 0}},
                         {"p0": {"dir": 0, "move": [[6, False], [7, False], [8, False]],
                                 "defend": [[5, False], [14, True]]},
                          "p1": {"dir": 0, "attack": [[55, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=626)


def test_irongate_slaughter():
    # 殺戮状態 + 運命の鉄門: foe's weakest (1001, HP3) dies, owner heals pow(3)
    sc = scenario([335, 321], [1076, 1001], hand0=[6, 7, 8, 56, 5], hand1=H1,
                  turns=[{"p0": {"dir": 1, "move": [[6, False], [7, False], [8, False]],
                                 "attack": [[56, True], [5, True]]}}],
                  dice=ALL_MISS, damage0=[4, 0])
    assert_match(sc, expect_feat=629)


def test_black_sun_pow4_low_hp():
    # HP 7 <= guard_hp 8 -> no self damage
    sc = scenario([310], [1076], hand0=[15, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [11, True]]}}],
                  dice=ALL_MISS, damage0=[8])
    assert_match(sc, expect_feat=571)


def test_judge_low_atk():
    # foe attack power < 10 -> no counter damage
    sc = scenario([342], [1031], hand0=[4, 14, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "defend": [[4, False], [14, True]]},
                          "p1": {"dir": 0, "attack": [[31, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=635)


def test_antiseptic_pow3_locked():
    # turn 2: SPECIAL_STATE_ANTISEPTIC still active -> check_feat is skipped
    sc = scenario([357], [1076], hand0=[14, 15, 1, 2, 3], hand1=H1, draws=[36, 37, 38],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}},
                         {"p0": {"dir": 0, "move": [[15, True]]}}],
                  dice=ALL_MISS, damage0=[4], status0=[[C.STATE_POISON, 1, 1]])
    assert_match(sc, expect_feat=648)


def test_gatherer_kill():
    # foe current chara at HP1 dies from the drain during the move phase
    sc = scenario([341], [1076, 1001], hand0=[15, 11, 1, 2, 3], hand1=H1,
                  turns=[{"p0": {"dir": 0, "move": [[15, True], [11, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS, damage0=[2], damage1=[8, 0])
    assert_match(sc, expect_feat=632)


def test_silver_machine_low_hp():
    # foe current chara at HP1: damage is clamped to HP-1 (= 0)
    sc = scenario([352], [1076, 1001, 1003], hand0=[3, 9, 1, 2, 4], hand1=H1,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True]]}}],
                  dice=ALL_MISS, damage1=[8, 0, 0])
    assert_match(sc, expect_feat=649)
