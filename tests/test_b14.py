from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# Batch 14: feat 230-258 (chara_card.rb 15045-16174)
P1_IDLE = [31, 32, 33, 34, 35]
SMALL_HIT = [5] * 3 + [0] * 200       # attacker: first 3 dice hit, rest miss
REFILL = [16, 17, 18, 19, 20, 46, 47, 48, 49, 50]


def _p1_attacks(cards, move=36, dir=0):
    return {"dir": dir, "move": [[move, False]], "attack": [[c, True] for c in cards]}


# ---------------- 230 ChrNum (453 Lv3: 778 LM:A2+,E2+ attack)
def test_chr_num():
    sc = scenario([453], [1031], hand0=[9, 14, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [14, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=778)


def test_chr_num_seed2():
    sc = scenario([453], [1031], hand0=[9, 14, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [14, True]]}}],
                  dice=SMALL_HIT, seed=7)
    assert_match(sc, expect_feat=778)


# ---------------- 231 WilNum (455 Lv5: 781 L:A3+,S3+ attack)
def test_wil_num():
    sc = scenario([455], [1031], hand0=[21, 5, 10, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[5, True], [10, True]]}}],
                  dice=SMALL_HIT, status0=[[C.STATE_ATK_UP, 3, 3]], status1=[[C.STATE_DEF_DOWN, 2, 3]])
    assert_match(sc, expect_feat=781)


# ---------------- 238 受け流し (2031 アベル: 808 S:D2+,E2+ defence)
def test_sword_avoid():
    sc = scenario([2031], [1031], hand0=[4, 14, 1, 2, 3], hand1=[36, 35, 34, 33, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[4, False], [14, True]]},
                          "p1": _p1_attacks([35, 34], dir=-1)}],
                  dice=[5] * 8 + [0] * 200)
    assert_match(sc, expect_feat=808)


# ---------------- 239 クトネシリカ (461 Lv1: 814 S:S3+ attack)
def test_kutunesirka():
    sc = scenario([461], [1031], hand0=[6, 5, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=814)


# ---------------- 240 ヘルメスの靴 (462 Lv2: 817 LM:M1+,A1+,D1+ defence)
def test_feet_of_hermes():
    sc = scenario([462], [1031], hand0=[21, 6, 22, 1, 2], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[21, False], [6, True], [22, True]]},
                          "p1": _p1_attacks([40])}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=817)


# ---------------- 241 イージスの翼 (463 Lv3: 820 MS:S1+,M1+,D1+ defence)
def test_aegis_wing():
    sc = scenario([463], [1031], hand0=[1, 21, 22, 2, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[1, True], [21, False], [22, True]]},
                          "p1": _p1_attacks([40])}],
                  dice=ALL_HIT, damage0=[2])
    assert_match(sc, expect_feat=820)


# ---------------- 242 クラウ・ソラウ (465 Lv5: 824 L:E1+,A4+,S1+ attack)
def test_claiomh_solais():
    sc = scenario([465], [1031], hand0=[21, 11, 27, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[11, True], [27, True], [1, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=824)


# ---------------- 243 細胞変異 (471 Lv1: 826 move LMS:S1+,D1+)
def test_mutation():
    sc = scenario([471], [1031], hand0=[1, 22, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [22, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=826)


def test_mutation_stack():
    sc = scenario([471], [1031], hand0=[1, 22, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[1, True], [22, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_STATE_DOWN, 1, 8]])
    assert_match(sc, expect_feat=826)


# ---------------- 244 指嗾する仔 (472 Lv2: 829 LS:W1*2 defence)
def test_rampancy():
    sc = scenario([472], [1031], hand0=[1, 2, 3, 4, 5], hand1=[36, 35, 34, 33, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[1, True], [2, True]]},
                          "p1": _p1_attacks([35, 34], dir=-1)}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=829)


def test_rampancy_undead():
    sc = scenario([472], [1031], hand0=[1, 2, 3, 4, 5], hand1=[36, 35, 34, 33, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[1, True], [2, True]]},
                          "p1": _p1_attacks([35, 34], dir=-1)}],
                  dice=ALL_HIT, status0=[[C.STATE_UNDEAD, 1, 3]])
    assert_match(sc, expect_feat=829)


# ---------------- 245 魂魄の贄 (473 Lv3: 832 SM:A3+,S3+,E2+ attack)
def test_sacrifice_of_soul():
    sc = scenario([473], [1049], hand0=[5, 10, 14, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [14, True]]}}],
                  dice=SMALL_HIT, damage0=[3], status0=[[C.STATE_STATE_DOWN, 1, 9]])
    assert_match(sc, expect_feat=832)


def test_sacrifice_of_soul_undead():
    sc = scenario([473], [1049], hand0=[5, 10, 14, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [14, True]]}}],
                  dice=SMALL_HIT, damage0=[3], status0=[[C.STATE_UNDEAD, 1, 3]],
                  status1=[[C.STATE_STATE_DOWN, 1, 2]])
    assert_match(sc, expect_feat=832)


# ---------------- 246 銀の弾丸 (475 Lv5: 836 LMS:W1,W2,W3 defence)
def test_silver_bullet():
    sc = scenario([475], [1031], hand0=[21, 24, 25, 1, 3], hand1=[36, 40, 37, 38, 39],
                  turns=[{"p0": {"dir": 0, "defend": [[21, True], [24, True], [25, True]]},
                          "p1": _p1_attacks([40])}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=836)


# ---------------- 247 かぼちゃ落とし (30001 カボチャ王: 838 LMS:W*3 attack)
def test_pumpkin_drop_turn1():
    sc = scenario([30001], [1031, 1001], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [2, True], [3, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=838)


def test_pumpkin_drop_prime_turn():
    sc = scenario([30001], [1049, 1001], hand0=[1, 2, 3, 4, 5], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0}},
                         {"p0": {"dir": 0, "attack": [[1, True], [2, True], [3, True]]}}],
                  draws=REFILL, dice=SMALL_HIT)
    assert_match(sc, expect_feat=838)


# ---------------- 248 彷徨う羽 (481 Lv1: 839 L:A3+ attack)
def test_wandering_feather_miss():
    sc = scenario([481], [1031], hand0=[21, 10, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[10, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=839)


def test_wandering_feather_hit():
    for seed in (1, 2, 3):
        sc = scenario([481], [1031], hand0=[21, 10, 1, 2, 3], hand1=P1_IDLE,
                      turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[10, True]]}}],
                      dice=SMALL_HIT, seed=seed)
        assert_match(sc, expect_feat=839)


# ---------------- 249 ひつじ数え歌 (482 Lv2: 842 LM:D3+,A1+ defence)
def test_sheep_song():
    for seed in (1, 2, 3, 4):
        sc = scenario([482], [1031], hand0=[25, 6, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [6, True]]},
                              "p1": _p1_attacks([40])}],
                      dice=ALL_HIT, damage0=[2], seed=seed)
        assert_match(sc, expect_feat=842)


def test_sheep_song_pow5():
    # 487 Lv5? use any card with 844 (LMS:D4+,A2+, pow 5)
    cid = [c for c in charas_with_feat(249) if 844 in __import__("ulbot.engine.db", fromlist=["db"]).feat_inventories()[c]][0]
    for seed in (1, 2, 3, 4):
        sc = scenario([cid], [1031], hand0=[57, 9, 1, 2, 3], hand1=[36, 40, 37, 38, 39],
                      turns=[{"p0": {"dir": 0, "defend": [[57, True], [9, True]]},
                              "p1": _p1_attacks([40])}],
                      dice=ALL_HIT, damage0=[4], seed=seed)
        assert_match(sc, expect_feat=844)


# ---------------- 250 オヴェリャの夢 (485 Lv5: 846 move MS:W*2)
def test_dream_of_ovuerya():
    sc = scenario([485], [1031], hand0=[21, 22, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[21, False], [22, False]]}}],
                  draws=REFILL, dice=ALL_MISS)
    assert_match(sc, expect_feat=846)


def test_dream_of_ovuerya_low_hp():
    sc = scenario([485], [1031], hand0=[21, 22, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[21, False], [22, False]]}}],
                  draws=REFILL, dice=ALL_MISS, damage0=[5])
    assert_match(sc, expect_feat=846)


# ---------------- 251 メリーズシープ (485 Lv5: 849 S:E2+,S4+ attack)
def test_marys_sheep():
    sc = scenario([485], [1031, 1001], hand0=[6, 14, 26, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [26, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=849)


def test_marys_sheep_low_hp():
    sc = scenario([485], [1049, 1031], hand0=[6, 14, 26, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [26, True]]}}],
                  dice=SMALL_HIT, damage0=[6])
    assert_match(sc, expect_feat=849)


# ---------------- 252 光り輝く邪眼 (491 Lv1: 853 MS:S3+,A1+; 493 Lv3: 854 pow 6)
def test_evil_eye():
    sc = scenario([491], [1031], hand0=[5, 6, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [6, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=853)


def test_evil_eye_pow6():
    sc = scenario([493], [1031], hand0=[5, 6, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [6, True]]}}],
                  dice=SMALL_HIT, status1=[[C.STATE_CURSE, 1, 2]])
    assert_match(sc, expect_feat=854)


# ---------------- 253 超越者の邪法 (492 Lv2: 856 move LMS:D2)
def test_black_arts():
    sc = scenario([492], [1031], hand0=[24, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[24, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=856)


def test_black_arts_block_change():
    sc = scenario([492], [1031, 1001], hand0=[24, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[24, True]]}, "p1": {"dir": 3, "change": 1}}],
                  dice=ALL_MISS, status1=[[C.STATE_CURSE, 1, 5]])
    assert_match(sc, expect_feat=856)


# ---------------- 254 冒涜する呪詛 (493 Lv3: 859 LMS:E2+ attack)
def test_blasphemy_curse():
    sc = scenario([493], [1049], hand0=[14, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[14, True]]}}],
                  dice=SMALL_HIT, damage0=[4], status1=[[C.STATE_CURSE, 1, 3]])
    assert_match(sc, expect_feat=859)


# ---------------- 255 終焉の果て (495 Lv5: 863 S:S8+ attack)
def test_end_of_end():
    sc = scenario([495], [1049], hand0=[6, 56, 3, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[56, True], [3, True]]}}],
                  dice=SMALL_HIT, status1=[[C.STATE_CURSE, 1, 2]])
    assert_match(sc, expect_feat=863)


# ---------------- 256 玉座の凱旋門 (20020 炎の聖女: 867 LMS:W*1 attack)
def test_thrones_gate():
    sc = scenario([20020], [1031], hand0=[9, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=867)


# ---------------- 257 幽愁暗恨 (20010 ベアトリス: 868 LM:A2+,E1+ attack)
def test_ghost_resentment():
    sc = scenario([20010], [1049], hand0=[9, 11, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [11, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=868)


# ---------------- 258 Ex呪剣 (130 ベルンハルト Lv5: 227 LMS:A3+,S5+ attack)
def test_curse_sword():
    sc = scenario([130], [1031, 1001], hand0=[10, 28, 1, 2, 3], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [28, True]]}}],
                  dice=SMALL_HIT)
    assert_match(sc, expect_feat=227)
