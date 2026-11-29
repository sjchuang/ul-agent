from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C


# Batch 12: feats 186-206. Foes are NOFEAT monsters (1031: 7/3/5, 1001: 3/2/2, 1003: 6/5/3).
FOE = 1031
P1_ATK = {"dir": 0, "move": [[36, False]], "attack": [[39, True], [40, True]]}  # p1 槍2+槍3


def _feat(r, fid):
    return any(x.get("event") == "use_feat" and x.get("feat_id") == fid for x in r)


# 186 アトムハート — C.C. Lv3 (353): 184 (move LMS:E1+) / 185 (attack LM:S2+,A2+) not triggered
def test_atom_heart():
    sc = scenario([353], [FOE], hand0=[25, 14, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [14, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=652)


# 187 エレクトロサージェリー — C.C. Lv5 (355): short distance, 特6
def test_electric_surgery():
    sc = scenario([355], [FOE], hand0=[6, 11, 14, 15, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[11, True], [14, True], [15, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=655)


# 188 アシッドイーター — コッブ Lv1 (361): move M:E2+
def test_acid_eater():
    sc = scenario([361], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=658)


# 189 デッドロック — コッブ Lv2 (362): defense D3+,M1+ -> foe STOP
def test_dead_lock():
    sc = scenario([362], [FOE], hand0=[25, 21, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [21, False]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=661)


# 190 ベガーズバンケット — コッブ Lv3 (363): move MS:S4+,A4+ -> 4 random 1-damage hits
def test_beggars_banquet():
    sc = scenario([363], [FOE, 1001], hand0=[26, 27, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[26, True], [27, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=664)


# 190 ザ・ギャザラー (pow 50) — コッブ Lv4 r9 (369): 5 hits + recover max card
def test_beggars_banquet_ex():
    sc = scenario([369], [FOE, 1001], hand0=[26, 27, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[26, True], [27, True]]}}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=666)


# 191 スワンソング — コッブ Lv5 (365): short, S3+A3+E1
def test_swan_song():
    sc = scenario([365], [FOE], hand0=[6, 5, 10, 11, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=667)


# 192 懶惰の墓標 — イヴリン Lv1 (371): middle -> steal arrow cards
def test_idle_grave():
    sc = scenario([371], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 37, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=672)


# 192 (pow 3) — イヴリン Lv2 r7 (377): STATE_DOWN only if 2 cards stolen
def test_idle_grave_ex():
    sc = scenario([377], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 37, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=674)


def test_idle_grave_ex_fail():
    # only one arrow card in foe hand -> no STATE_DOWN
    sc = scenario([377], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=674)


# 193 慟哭の歌 — イヴリン Lv2 (372): defense LM:D3+,E1+ -> foe ATK halved, STATE_DOWN +2
def test_sorrow_song():
    sc = scenario([372], [FOE], hand0=[25, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=675)


def test_sorrow_song_stack():
    sc = scenario([372], [FOE], hand0=[25, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT, status0=[[C.STATE_STATE_DOWN, 1, 8]])
    assert_match(sc, expect_feat=675)


# 193 (pow 0) — イヴリン Lv3 r8 (378): STATE_DOWN only when defense fully succeeds
def test_sorrow_song_ex_success():
    sc = scenario([378], [FOE], hand0=[25, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=677)


def test_sorrow_song_ex_fail():
    sc = scenario([378], [FOE], hand0=[25, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=677)


# 194 紅蓮の車輪 — イヴリン Lv3 (373): middle S2+A2+E1
def test_red_wheel():
    sc = scenario([373], [FOE, 1001], hand0=[3, 9, 11, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True], [11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=678)


# 195 赤い石榴 — イヴリン Lv5 r10 (380): LMS variant 683; random effect depends on seed
def _pomegranate(seed):
    sc = scenario([380], [FOE, 1001], hand0=[1, 6, 21, 11, 22], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [6, True], [21, True], [11, True], [22, False]]}}],
                  dice=ALL_HIT, seed=seed, damage0=[2, 0, 0])
    return assert_match(sc, expect_feat=683)


def test_red_pomegranate_s1():  # random_damage_all 3
    _pomegranate(1)


def test_red_pomegranate_s2():  # random_hp 5
    _pomegranate(2)


def test_red_pomegranate_s3():  # random_hp 1
    _pomegranate(3)


def test_red_pomegranate_s4():  # random_heal_all 5
    _pomegranate(4)


def test_red_pomegranate_s7():  # random_hand 0
    _pomegranate(7)


def test_red_pomegranate_s10():  # random_hand 8
    _pomegranate(10)


def test_red_pomegranate_s19():  # random_move
    _pomegranate(19)


def test_red_pomegranate_s21():  # random_hand 15
    _pomegranate(21)


# 196 クロックワークス — ブラウ Lv1 (381): move LM:E3+ -> turn +2, 2 event cards
def test_clock_works():
    sc = scenario([381], [FOE], hand0=[15, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=684)


# 196 (pow 1) — ブラウ Lv2 r7 (387): turns = 特 total (max 2)
def test_clock_works_spc():
    sc = scenario([387], [FOE], hand0=[11, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=686)


# 197 タイムハント — ブラウ Lv2 (382): defense MS:D2+,E1+ -> foe ATK - turn
def test_time_hunt():
    sc = scenario([382], [FOE], hand0=[24, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=687)


# 197 (pow 5) — ブラウ Lv3 r8 (388): DEF+5 too
def test_time_hunt_ex():
    sc = scenario([388], [FOE], hand0=[24, 11, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [11, True]]}, "p1": P1_ATK}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=689)


# 198 タイムボム — ブラウ Lv3 (383): turn 1 (non-prime) attack
def test_time_bomb_turn1():
    sc = scenario([383], [FOE], hand0=[5, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=690)


# turn 2 (prime) -> extra 3 damage
def test_time_bomb_turn2():
    sc = scenario([383], [1076], hand0=[5, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  draws=[4, 16, 17, 18, 19, 46, 47], dice=ALL_MISS)
    assert_match(sc, expect_feat=690)


# 198 (pow 11) — ブラウ Lv4 r9 (389)
def test_time_bomb_ex_turn1():
    sc = scenario([389], [FOE], hand0=[5, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=692)


def test_time_bomb_ex_turn2():
    sc = scenario([389], [1076], hand0=[5, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{}, {"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}],
                  draws=[4, 16, 17, 18, 19, 46, 47], dice=ALL_MISS)
    assert_match(sc, expect_feat=692)


# 199 インジイブニング — ブラウ Lv5 (385) + C.C. r8 (358) in party; W*3 move
def test_in_the_evening():
    sc = scenario([385, 358], [FOE], hand0=[1, 2, 31, 3, 4], hand1=[32, 33, 34, 35, 21],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True], [31, True]]}}],
                  dice=ALL_HIT, damage0=[3, 4, 0])
    assert_match(sc, expect_feat=693)


# 200 終局のワルツ — カレンベルク Lv1 (391): long distance A3+S3 -> foe DEAD_COUNT
def test_final_waltz():
    sc = scenario([391], [FOE], hand0=[6, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=696)


def test_final_waltz_death():
    sc = scenario([391], [FOE], hand0=[6, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT, status1=[[C.STATE_DEAD_COUNT, 1, 3]])
    assert_match(sc, expect_feat=696)


def test_final_waltz_shorten():
    sc = scenario([391], [FOE], hand0=[6, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 1, "move": [[6, False]], "attack": [[5, True], [10, True]]}}],
                  dice=ALL_HIT, status1=[[C.STATE_DEAD_COUNT, 1, 6]])
    assert_match(sc, expect_feat=696)


# 201 自棄のソナタ — カレンベルク Lv2 (392): move M1+,E1+; foe stays -> SEAL
def test_desperate_sonata():
    sc = scenario([392], [FOE], hand0=[6, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False], [11, True]]}, "p1": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=699)


def test_desperate_sonata_foe_moves():
    sc = scenario([392], [FOE], hand0=[6, 11, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]},
                          "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=699)


# 202 剣闘士のマーチ — カレンベルク Lv3 (393): defense D2+,E2+ -> heal all
def test_gladiator_march():
    sc = scenario([393, 391], [FOE, 1001], hand0=[24, 14, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [14, True]]}, "p1": P1_ATK}],
                  dice=ALL_MISS, damage0=[2, 3, 0], damage1=[2, 1, 0])
    assert_match(sc, expect_feat=702)


# 203 恩讐のレクイエム — カレンベルク Lv5 (395): attack LM:E3+ (turn 18 branch not reachable here)
def test_requiem_of_revenge():
    sc = scenario([395], [FOE], hand0=[15, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=705)


# 204 おいしいミルク — ネネム Lv1 (401): W*2 move -> transform, reserves take 1
def test_delicious_milk():
    sc = scenario([401, 402], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True]], "attack": [[3, True], [4, True]]}}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=708)


# 204 (pow 13) — ネネム Lv2 r7 (407): ex +4
def test_delicious_milk_ex():
    sc = scenario([407], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [2, True]], "attack": [[3, True], [4, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=710)


# 205 やさしいお注射 — ネネム Lv2 (402): defense MS:D2+,S1+ (acts on duel.second_entrant's party)
def test_easy_injection():
    sc = scenario([402, 401], [FOE, 1001, 1003], hand0=[24, 1, 2, 3, 4], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [1, True]]}, "p1": P1_ATK}],
                  dice=ALL_MISS, damage0=[1, 3, 0], damage1=[0, 1, 2])
    assert_match(sc, expect_feat=711)


def test_easy_injection_tie():
    sc = scenario([402, 401], [FOE, 1001, 1003], hand0=[24, 1, 2, 3, 4], hand1=[36, 39, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [1, True]]}, "p1": P1_ATK}],
                  dice=ALL_MISS, damage1=[0, 0, 3])
    assert_match(sc, expect_feat=711)


# 206 たのしい採血 — ネネム Lv3 (403): attack E2+ -> reserve loses 特 total
def test_blood_collecting():
    sc = scenario([403, 401, 402], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT, damage0=[0, 1, 1])
    assert_match(sc, expect_feat=714)


def test_blood_collecting_solo():
    sc = scenario([403], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=ALL_HIT, damage0=[6])
    assert_match(sc, expect_feat=714)


# ---------------------------------------------------------------------------
# audit additions
# ---------------------------------------------------------------------------
def test_red_pomegranate_s46():  # random_hp 99
    _pomegranate(46)


def test_red_pomegranate_s13():  # random_damage_all 1
    _pomegranate(13)


def test_red_pomegranate_s8():  # random_damage_all 5
    _pomegranate(8)


def test_red_pomegranate_s12():  # random_heal_all 1
    _pomegranate(12)


def test_red_pomegranate_s5():  # random_heal_all 3
    _pomegranate(5)


# 195 vs boss (20052: PASSIVE_INSTANT_KILL_GUARD) — random_hp + BOSS message branch
def _pomegranate_boss(seed):
    sc = scenario([380], [20052], hand0=[1, 6, 21, 11, 22], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [6, True], [21, True], [11, True], [22, False]]}}],
                  dice=ALL_HIT, seed=seed, damage0=[2, 0, 0])
    return assert_match(sc, expect_feat=683)


def test_red_pomegranate_boss_s1():  # random_hp 99
    _pomegranate_boss(1)


def test_red_pomegranate_boss_s5():  # random_hp 1
    _pomegranate_boss(5)


def test_red_pomegranate_boss_s16():  # random_hp 5
    _pomegranate_boss(16)


# 186 アトムハート cancelling a real foe feat: エヴァリスト Lv1 (1) 精密射撃 (feat 1)
def test_atom_heart_cancel():
    sc = scenario([353], [1], hand0=[25, 14, 1, 2, 3], hand1=[36, 39, 37, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [14, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True], [37, True]]}}],
                  dice=ALL_HIT)
    # foe bp stays 7 (AP4 + 槍3): 精密射撃's bonus is cancelled and its use_feat never fires
    assert_match(sc, expect_feat=652)


# 191 スワンソング with HP below pow (no effect)
def test_swan_song_low_hp():
    sc = scenario([365], [FOE], hand0=[6, 5, 10, 11, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=667)


# 192 at short distance (MS variant 673, イヴリン Lv3 373) -> steal sword cards
def test_idle_grave_short():
    sc = scenario([373], [FOE], hand0=[14, 6, 1, 2, 3], hand1=[31, 33, 36, 37, 39],
                  turns=[{"p0": {"dir": -1, "move": [[14, True], [6, False]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=673)


# 193 / 197 vs 13の眼 (ブレイズ Lv? 115, feat 172): foe ATK not modified
P1_EYES = {"dir": 0, "move": [[36, False]], "attack": [[35, True], [40, True]]}


def test_sorrow_song_thirteen_eyes():
    sc = scenario([372], [115], hand0=[25, 11, 1, 2, 3], hand1=[36, 35, 40, 31, 32],
                  turns=[{"p0": {"defend": [[25, True], [11, True]]}, "p1": P1_EYES}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=675)
    assert _feat(r, 172), "13の眼 沒有發動"


def test_time_hunt_thirteen_eyes():
    sc = scenario([382], [115], hand0=[24, 11, 1, 2, 3], hand1=[36, 35, 40, 31, 32],
                  turns=[{"p0": {"defend": [[24, True], [11, True]]}, "p1": P1_EYES}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=687)
    assert _feat(r, 172), "13の眼 沒有發動"


# 201 (pow 2) — カレンベルク r8 (398): SEAL 5 turns
def test_desperate_sonata_ex():
    sc = scenario([398], [FOE], hand0=[6, 11, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False], [11, True]]}, "p1": {"dir": 0}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=701)


# 202 at turn 7 -> heal 2
def test_gladiator_march_turn7():
    sc = scenario([393, 391], [FOE, 1001], hand0=[24, 14, 1, 2, 3], hand1=[36, 39, 40, 31, 32],
                  turns=[{}] * 6 + [{"p0": {"defend": [[24, True], [14, True]]}, "p1": P1_ATK}],
                  dice=ALL_MISS, damage0=[3, 3, 0], damage1=[2, 1, 0])
    assert_match(sc, expect_feat=702)


# 203 at turn 18 (BATTLE_TIMEOUT_TURN) -> party damage
def test_requiem_of_revenge_turn18():
    sc = scenario([395], [FOE, 1001], hand0=[15, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{}] * 17 + [{"p0": {"dir": 0, "attack": [[15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=705)


# 204 with chara-change direction and no living reserve -> direction forced to STAY
def test_delicious_milk_change_solo():
    sc = scenario([401], [FOE], hand0=[1, 2, 3, 4, 5], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 3, "move": [[1, True], [2, True]], "attack": [[3, True], [4, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=708)


# 190 ザ・ギャザラー: kept card when several table cards tie on get_value_max
# (Ruby sort_by{...}.pop; verifies the Python stable sort picks the same card)
def _gatherer_tie(cards):
    hand = list(cards) + [1, 2, 3][: 5 - len(cards)]
    sc = scenario([369], [FOE, 1001], hand0=hand, hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[c, True] for c in cards]}}, {}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=666)


def test_beggars_banquet_ex_tie3():
    _gatherer_tie([26, 27, 55])


def test_beggars_banquet_ex_tie4():
    _gatherer_tie([26, 27, 55, 42])


def test_beggars_banquet_ex_tie5():
    _gatherer_tie([26, 27, 41, 42, 55])


def test_beggars_banquet_ex_tie5_reordered():
    _gatherer_tie([55, 42, 26, 41, 27])
