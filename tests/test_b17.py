from ulbot.engine.porting.testkit import *
import pytest
from ulbot.engine.generated import consts as C

# Batch 17: feat 303-323, 333 (chara_card.rb 18539-19796)
P1_IDLE = [31, 32, 33, 34, 35]
THIN = ([5] + [0] * 7) * 60          # 約 1/8 的骰子成功
FOE = 1076                            # 無技能怪物 9/6/5


def am(sc, expect_feat=None):
    """嚴格的 assert_match（Ruby/Python 紀錄逐筆完全一致）。"""
    return assert_match(sc, expect_feat=expect_feat)


def _fired(r, fid):
    return any(x.get("event") == "use_feat" and x.get("feat_id") == fid for x in r)


def _p1_atk(cards, move=36, dir=0):
    return {"dir": dir, "move": [[move, False]], "attack": [[c, True] for c in cards]}


# ---------------- 303 D・コントロール(復活) (2151 ドニタ: 1017 S:S6+,E2+；302 T・スタンピード 1014 會同時發動)
def test_death_control2():
    # 回合 1：對手沒有自壞 → 付與；回合 2：已有自壞 → 剩餘回合 -1
    sc = scenario([2151], [FOE], hand0=[14, 5, 20, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [5, True], [20, True]]}},
                         {"p0": {"dir": 0, "attack": [[28, True], [41, False], [15, True]]}}],
                  draws=[41, 28, 15, 29], dice=THIN)
    am(sc, expect_feat=1017)


def test_death_control2_miss():
    sc = scenario([2151], [FOE], hand0=[14, 5, 20, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [5, True], [20, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1017)


def test_death_control2_own_count():
    # 自己也有自壞（1..8）→ 吸收 1 回合
    sc = scenario([2151], [FOE], hand0=[14, 5, 20, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [5, True], [20, True]]}}],
                  dice=THIN, status0=[[C.STATE_DEAD_COUNT, 1, 3]], status1=[[C.STATE_DEAD_COUNT, 1, 3]])
    am(sc, expect_feat=1017)


def test_death_control2_last_count():
    # 對手自壞剩 2（開場即 1 會在技能發動前死亡）→ 本回合內歸零死亡、換角
    sc = scenario([2151], [FOE, 1031], hand0=[14, 5, 20, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[14, True], [5, True], [20, True]]}}],
                  dice=THIN, status1=[[C.STATE_DEAD_COUNT, 1, 2]])
    am(sc, expect_feat=1017)


# ---------------- 304 俺様の剣技に見惚れろ (531 ディノ Lv1: 1020 S:S1*2)
def test_kengi():
    sc = scenario([531], [FOE], hand0=[1, 2, 6, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True]]},
                          "p1": {"defend": [[31, False], [32, False], [35, False]]}}],
                  dice=ALL_HIT)
    am(sc, expect_feat=1020)


def test_kengi_three_ones():
    sc = scenario([531], [FOE], hand0=[1, 2, 6, 16, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True], [16, True]]},
                          "p1": {"defend": [[31, False]]}}],
                  dice=[5, 0, 5, 0, 4, 5, 0, 5] * 30, seed=3)
    am(sc, expect_feat=1020)


def test_kengi_all_miss():
    sc = scenario([531], [FOE], hand0=[1, 2, 6, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1020)


# ---------------- 305 何処を見てやがる (532 Lv2: 1023 LM:M1,E1)
def test_dokowo_forward():
    sc = scenario([532], [FOE], hand0=[6, 11, 1, 3, 4], hand1=[36, 37, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]},
                          "p1": {"dir": -1, "move": [[36, False]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1023)


def test_dokowo_backward():
    sc = scenario([532], [FOE], hand0=[6, 11, 1, 3, 4], hand1=[36, 37, 31, 32, 33],
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [11, True]]},
                          "p1": {"dir": 1, "move": [[36, False], [37, False]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1023)


def test_dokowo_stay():
    sc = scenario([532], [FOE], hand0=[6, 11, 1, 3, 4], hand1=[36, 37, 31, 32, 33],
                  turns=[{"p0": {"dir": -1, "move": [[6, False], [11, True]]},
                          "p1": {"dir": 0}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1023)


# ---------------- 306 お前の技は見切った (533 Lv3: 1026 S:D1,A1)
def test_mikitta():
    sc = scenario([533], [FOE], hand0=[1, 6, 21, 3, 4], hand1=[36, 37, 31, 35, 33],
                  turns=[{"p0": {"dir": 0, "defend": [[1, False], [6, True]]},
                          "p1": {"dir": -1, "move": [[36, False], [37, False]], "attack": [[35, True], [33, True]]}}],
                  dice=ALL_HIT)
    am(sc, expect_feat=1026)


# ---------------- 307 これが俺様の本当の力だ (535 Lv5: 1030 LMS:S1,A1,D1,M1,E1)
def test_hontou():
    sc = scenario([535], [FOE], hand0=[1, 6, 21, 22, 11], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [6, True], [21, True], [22, False], [11, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1030)


def test_hontou_pow6():
    sc = scenario([540], [FOE], hand0=[1, 6, 21, 22, 11], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [6, True], [21, True], [22, False], [11, True]]},
                          "p1": {"defend": [[31, False], [32, False]]}}],
                  dice=THIN)
    am(sc, expect_feat=1031)


# 304+307 同時發動需要 劍1×2、槍1、盾1、移1、特1 共 6 張牌，手牌上限 5 張 → 無法測試（見回報）


# ---------------- 308 招かれしものども (30034 深きもの: 1032 LMS:W*2, pow 3)
# Deck#draw_low_cards 是 `@deck_cards.sort_by{ |ac| [ac.u_value, ac.b_value] }.first`。MRI 的 sort_by 不穩定
# （macOS 上 8 個以上同值元素時 .first 不是牌庫中最前面的那張），核心 deck.py 用穩定排序。
# 為了能嚴格比對，_sc_low 先用兩回合把 (1,1) 的牌全部抽走並丟棄，第 3 回合再讓牌庫中最低的三張
# 各自唯一：12 (1,2)、41 (1,4)、54 (2,1)（其餘 (2,1) 的牌都在雙方手上）。
def _sc_low(move, events=False):
    ev = [260, 263, 259, 61] if events else []     # seed 1 發到的事件牌（當回合就丟掉，讓補牌數固定）
    up = lambda ids: [[i, True] for i in ids]
    h0, h1 = [1, 2, 6, 7, 8], [31, 32, 36, 37, 38]
    d2a, d2b = [11, 16, 17, 21, 22], [46, 47, 51, 52, 53]
    d3a, d3b = [23, 13, 42, 3, 9], [18, 24, 33, 39, 48]
    return scenario([30034], [FOE], hand0=h0, hand1=h1, draws=d2a + d2b + d3a + d3b,
                    turns=[{"p0": {"dir": 0, "attack": up(h0 + ev[0:1])}, "p1": {"dir": 0, "attack": up(h1 + ev[1:2])}},
                           {"p0": {"dir": 0, "attack": up(d2a + ev[2:3])}, "p1": {"dir": 0, "attack": up(d2b + ev[3:4])}},
                           {"p0": {"dir": 0, "move": up(move)}}],
                    dice=ALL_MISS, events=events)


def _drew_low(r):
    te = [x for x in r if x.get("event") == "turn_end" and x["turn"] == 3][0]
    assert {12, 41, 54} <= set(te["sides"][0]["hand"]), "沒有抽到最低的三張牌"


def test_invited():
    _drew_low(am(_sc_low([3, 9]), expect_feat=1032))


@pytest.mark.xfail(strict=True, reason="同值的牌 8 張以上時，Ruby 的 sort_by（不穩定）與 Python 的穩定排序挑到不同 id 的牌（數值相同）")
def test_invited_low_card_ties():
    # 同值的牌很多（牌庫中有 11 張 (1,1)）：Ruby（macOS MRI 2.6 的不穩定 sort_by）抽 53,38,23，
    # 核心 deck.py（穩定排序）抽 23,47,17 → 必定不一致，原因在排序的穩定性，不在 b17。
    # 照抄 Ruby 的排序只是重現本機 Ruby 2.6 的行為，不代表更接近實際遊戲，所以標成預期失敗。
    sc = scenario([30034], [FOE], hand0=[6, 7, 1, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False], [7, False]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1032)


# ---------------- 309 透き通る手 (30034: 1035 LM:E2+, pow 1)
def test_through_hand():
    sc = scenario([30034], [FOE], hand0=[14, 7, 1, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}],
                  dice=ALL_MISS, damage0=[5])
    am(sc, expect_feat=1035)


# ---------------- 310 深遠なる息 (30034: 1038 LMS:W*3；W*2 の 招かれしものども も同時に発動)
def test_prof_breath():
    r = am(_sc_low([3, 9, 23], events=True), expect_feat=1038)
    _drew_low(r)
    assert _fired(r, 1032)


def test_prof_breath_no_event_deck():
    r = am(_sc_low([3, 9, 23]), expect_feat=1038)
    _drew_low(r)
    assert _fired(r, 1032)


# ---------------- 311 7つの願い (2111 アイン: 1047 LM:E1+,D1+,M1+, pow 2)
def test_seven_wish_cat():
    sc = scenario([2111], [FOE], hand0=[11, 21, 22, 3, 4], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[11, True], [21, True], [22, False]]},
                          "p1": _p1_atk([40, 39])},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=ALL_MISS, damage0=[10])   # HP 1（回合開始回 1 → 2 ≤ pow 2）→ 對手變貓
    am(sc, expect_feat=1047)


def test_seven_wish_no_cat():
    sc = scenario([2111], [FOE], hand0=[11, 21, 22, 3, 4], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[11, True], [21, True], [22, False]]},
                          "p1": _p1_atk([40, 39])}],
                  dice=THIN)
    am(sc, expect_feat=1047)


# ---------------- 312 13の眼(復活) (2111: 1050 MS:S3,A3, pow 3)
def test_thirteen_eyes_r_extra_roll():
    sc = scenario([2111], [FOE], hand0=[5, 10, 6, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[5, True], [10, True]]}}],
                  dice=THIN)
    am(sc, expect_feat=1050)


def test_thirteen_eyes_r_big_damage():
    sc = scenario([2111], [FOE], hand0=[5, 10, 6, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[5, True], [10, True]]},
                          "p1": {"defend": [[35, False], [34, False]]}}],
                  dice=[5, 5, 0] * 80)
    am(sc, expect_feat=1050)


# ---------------- 313 茨の構え(復活) (2121 ベルンハルト: 1053 MS:E2+,M1+, pow 4)
def test_thorn_care_r_guard():
    sc = scenario([2121], [FOE], hand0=[14, 22, 1, 3, 4], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True], [22, False]]}, "p1": _p1_atk([40, 39])},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1053)


def test_thorn_care_r_hit():
    sc = scenario([2121], [FOE], hand0=[14, 22, 1, 3, 4], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[14, True], [22, False]]}, "p1": _p1_atk([40, 39])}],
                  dice=[5] * 13 + [0] * 200)
    am(sc, expect_feat=1053)


# ---------------- 314 解放剣(復活) (2121: 1056 S:S7+, pow 5)
def test_liberating_sword_r():
    sc = scenario([2121], [FOE], hand0=[5, 20, 4, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [20, True], [4, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_ATK_UP, 2, 3]],
                  status1=[[C.STATE_POISON, 1, 3], [C.STATE_DEF_DOWN, 2, 3]])
    am(sc, expect_feat=1056)


def test_liberating_sword_r_no_status():
    sc = scenario([2121], [FOE], hand0=[5, 20, 4, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [20, True], [4, True]]}}],
                  dice=THIN)
    am(sc, expect_feat=1056)


# ---------------- 315 呪剣(復活) (2121: 1059 LMS:A3+,S5+, pow 5)
def test_curse_sword_r():
    sc = scenario([2121], [FOE, 1031], hand0=[10, 5, 4, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [5, True], [4, True]]}}],
                  dice=THIN)
    am(sc, expect_feat=1059)


def test_curse_sword_r_poison2():
    sc = scenario([2121], [FOE, 1031], hand0=[10, 5, 4, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [5, True], [4, True]]}}],
                  dice=THIN, status0=[[C.STATE_POISON, 1, 3]])
    am(sc, expect_feat=1059)


def test_curse_sword_r_miss():
    sc = scenario([2121], [FOE, 1031], hand0=[10, 5, 4, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [5, True], [4, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1059)


# ---------------- 316 火の輪くぐり (543 オウラン Lv3: 1068 LS:A2+,S2+,M1+, pow 4；545 Lv5: 1069 pow 3)
def test_flame_ring():
    sc = scenario([545], [FOE], hand0=[9, 3, 21, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[9, True], [3, True], [21, False]]}}],
                  dice=THIN, status1=[[C.STATE_ATK_DOWN, 2, 3], [C.STATE_DEF_DOWN, 3, 3]])
    am(sc, expect_feat=1069)


def test_flame_ring_owner_discard():
    # 後手攻擊：先被打（不出防禦牌），手牌 5 張中出 3 張… 改用遠距離、手上留 4 張以上不可能，
    # 所以用 pow 2 的 Lv? 不存在 → 以 seed 不同再驗一次對手棄牌的洗牌順序
    sc = scenario([545], [FOE], hand0=[9, 3, 21, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[9, True], [3, True], [21, False]]}}],
                  dice=ALL_MISS, seed=5, status1=[[C.STATE_STATE_DOWN, 1, 2]])
    am(sc, expect_feat=1069)


# ---------------- 317 ピアノ (542 Lv2: 1065 LM:D3+,S1+, pow 2)
def test_piano():
    sc = scenario([542], [FOE], hand0=[25, 1, 2, 3, 4], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [1, True]]}, "p1": _p1_atk([40, 39])},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=THIN)
    am(sc, expect_feat=1065)


# ---------------- 318 玉乗り (541 Lv1: 1062 LMS:E2+,M0)
def test_ona_ball_seed1():
    sc = scenario([541], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}], dice=ALL_MISS, seed=1)
    am(sc, expect_feat=1062)


def test_ona_ball_seed2():
    sc = scenario([541], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}},
                         {"p0": {"dir": 0, "move": [[15, True]]}}],
                  draws=[15], dice=ALL_MISS, seed=2)
    am(sc, expect_feat=1062)


def test_ona_ball_seed3():
    sc = scenario([541], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}},
                         {"p0": {"dir": 0, "move": [[15, True]]}}],
                  draws=[15], dice=ALL_MISS, seed=3)
    am(sc, expect_feat=1062)


# ---------------- 319 暴れる (545 Lv5: 1072 M:S4+,A4+)
def test_violent():
    sc = scenario([545], [FOE, 1031], hand0=[5, 4, 10, 9, 6], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]],
                                 "attack": [[5, True], [4, True], [10, True], [9, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1072)


def test_violent_low_hp():
    sc = scenario([545], [FOE, 1031, 1049], hand0=[5, 4, 10, 9, 6], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]],
                                 "attack": [[5, True], [4, True], [10, True], [9, True]]}}],
                  dice=ALL_MISS, damage0=[6], seed=4)   # 每回合開始會回 1 HP → 發動時 HP 5 ≤ 10/2
    am(sc, expect_feat=1072)


# ---------------- 320 バランスライフ (561 Lv1: 1089 pow 1 / 563 Lv3: 1090 pow 2 / 568: 1091 pow 3；LMS:W2*2)
def _balance(cid, fid, dice, damage0=None, party=(531, 541)):
    sc = scenario([cid, *party], [FOE], hand0=[4, 24, 1, 2, 3], hand1=[36, 40, 39, 31, 32],
                  turns=[{"p0": {"dir": 0, "defend": [[4, False], [24, True]]}, "p1": _p1_atk([40, 39])}],
                  dice=dice, damage0=damage0)
    am(sc, expect_feat=fid)


def test_balance_life_pow1():
    _balance(561, 1089, [5] * 11 + [0] * 200)


def test_balance_life_pow2():
    _balance(563, 1090, [5] * 11 + [0] * 200)


def test_balance_life_pow3():
    _balance(568, 1091, [5] * 11 + [0] * 200, damage0=[0, 7, 6])


def test_balance_life_alone():
    _balance(561, 1089, [5] * 11 + [0] * 200, party=())


def test_balance_life_no_damage():
    _balance(563, 1090, ALL_MISS)


# ---------------- 321 ライフタイムサウンド (562 Lv2: 1092 LM:E4-,A3+ pow 0；565 Lv5: 1093 E5- pow 1)
def test_lifetime_sound():
    sc = scenario([562, 531, 541], [FOE], hand0=[10, 12, 13, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [12, True], [13, True]]}}],
                  dice=THIN, damage0=[6, 0, 0])
    am(sc, expect_feat=1092)


def test_lifetime_sound_save_hp():
    sc = scenario([565, 531], [FOE], hand0=[10, 14, 15, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [14, True], [15, True]]}}],
                  dice=THIN, damage0=[8, 5])
    am(sc, expect_feat=1093)


def test_lifetime_sound_kill_reserve():
    sc = scenario([562, 531], [FOE], hand0=[10, 14, 12, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [14, True], [12, True]]}}],
                  dice=THIN, damage0=[6, 6])
    am(sc, expect_feat=1092)


def test_lifetime_sound_alone():
    sc = scenario([562], [FOE], hand0=[10, 12, 13, 6, 1], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [12, True]]}}],
                  dice=THIN, damage0=[6])
    am(sc, expect_feat=1092)


# ---------------- 322 コマホワイト (563 Lv3: 1095 LS:E1+,S3+)
def test_coma_white():
    sc = scenario([563, 531, 541], [FOE], hand0=[5, 11, 6, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [11, True]]}}],
                  dice=THIN, damage0=[3, 2, 4])
    am(sc, expect_feat=1095)


# ---------------- 323 ゴーズトゥダーク (565 Lv5: 1099 LMS:E1,W2,W3, pow 2；570: 1100 pow 3)
def test_goes_to_dark():
    sc = scenario([565, 531, 541], [FOE], hand0=[11, 3, 5, 4, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [3, True], [5, True]]}},
                         {"p0": {"dir": 0, "move": [[12, True], [4, True], [10, True]]}}],
                  draws=[12, 10], dice=ALL_MISS, damage0=[0, 8, 3])
    r = am(sc, expect_feat=1099)
    assert sum(1 for x in r if x.get("event") == "use_feat" and x.get("feat_id") == 1099) == 1, "只能發動一次"


def test_goes_to_dark_nobody_dead():
    sc = scenario([565, 531], [FOE], hand0=[11, 3, 5, 1, 2], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[11, True], [3, True], [5, True]]}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1099)


# ---------------- 333 霧隠れ (571 イデリハ Lv1: 1127 LMS:E2+ pow 1；573: 1128 E1+；578: 1129 E1+ pow 2)
def test_kirigakure_idle():
    sc = scenario([571], [FOE], hand0=[14, 1, 2, 3, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]]}}, {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1127)


def test_kirigakure_hand_move():
    # 手牌裡的移動牌（21/22 背面移1、6 背面移1）換算成移動力；後退
    sc = scenario([571], [FOE], hand0=[14, 21, 22, 6, 4], hand1=[36, 37, 31, 32, 33],
                  turns=[{"p0": {"dir": 1, "move": [[14, True]]}, "p1": {"dir": -1, "move": [[36, False]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    am(sc, expect_feat=1127)


def test_kirigakure_foe_attacks():
    # 對手在霧中攻擊（距離限制解除）→ 受傷後霧隱解除
    sc = scenario([571], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "defend": [[1, False]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[40, True], [35, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0, "attack": [[39, True], [34, True]]}}],
                  dice=THIN)
    am(sc, expect_feat=1127)


def test_kirigakure_foe_attacks_hit():
    sc = scenario([571], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "defend": [[1, False]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[40, True], [35, True]]}}],
                  dice=[5] * 9 + [0] * 200)
    am(sc, expect_feat=1127)


def test_kirigakure_owner_attacks():
    # 自己先攻並造成傷害 → 霧隱解除
    sc = scenario([571], [FOE], hand0=[14, 10, 9, 21, 4], hand1=P1_IDLE,
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "attack": [[10, True], [9, True]]},
                          "p1": {"defend": [[31, False]]}},
                         {"p0": {"dir": 0}}],
                  dice=[5] * 6 + [0] * 200)
    am(sc, expect_feat=1127)


def test_kirigakure_pow2():
    sc = scenario([578], [FOE], hand0=[11, 21, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": -1, "move": [[11, True]], "attack": [[3, True]]},
                          "p1": {"dir": 0, "attack": [[40, True], [35, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=THIN)
    am(sc, expect_feat=1129)


def test_kirigakure_chara_change():
    sc = scenario([571, 531], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": 3, "move": [[14, True]], "change": 1},
                          "p1": {"dir": 0, "attack": [[40, True], [35, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=THIN)
    am(sc, expect_feat=1127)


def test_kirigakure_foe_range_ok():
    # 對手只出槍（射程含中距離）→ 霧中攻擊有效，命中後霧隱解除
    sc = scenario([571], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "defend": [[1, False]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[40, True], [39, True]]}},
                         {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                  dice=[5] * 3 + [0] * 200)
    am(sc, expect_feat=1127)


def test_kirigakure_foe_range_ng():
    # 對手只出劍（射程不含中距離）→ 攻擊力無效
    sc = scenario([571], [FOE], hand0=[14, 1, 2, 3, 4], hand1=[36, 40, 39, 35, 34],
                  turns=[{"p0": {"dir": 0, "move": [[14, True]], "defend": [[1, False]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[35, True], [34, True]]}}],
                  dice=ALL_HIT)
    am(sc, expect_feat=1127)
