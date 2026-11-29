from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# Batch 22: feat 420-442 (chara_card.rb 24315-25335)
# 牌: 劍=S 槍=A 盾=D 移=M 特=E。距離: 1 近(S) / 2 中(M) / 3 遠(L)，開場 2。
H1_PLAIN = [31, 32, 33, 34, 35]
# p1 (1052 ATK8) 中距離槍 4+5+3 攻擊（先出移動牌 36 取得先攻與否不影響）
H1_MID = [36, 55, 44, 40, 31]
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}
# p1 前進到近距離
H1_FWD = [36, 31, 32, 33, 34]
P1_FWD = {"dir": -1, "move": [[36, False]]}
DRAWS = [46, 47, 48, 49, 50, 51, 52, 53, 54, 57, 41, 42, 45, 37, 38, 39]


def _fired(r, feat):
    return any(x.get("event") == "use_feat" and x.get("feat_id") == feat for x in r)


def assert_fired(sc, expect_feat):
    """嚴格比對（testkit.assert_match：Ruby/Python 紀錄逐筆完全一致）且 Ruby 端技能確實發動。"""
    return assert_match(sc, expect_feat=expect_feat)


# ---------------- 420 クイックドロー：マリネラ 743 (1512 LM:A4+ 攻撃)
def test_quick_draw():
    sc = scenario([743], [1031], hand0=[10, 9, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}], dice=ALL_HIT)
    assert_fired(sc, 1512)


def test_quick_draw_long():
    # 後退到遠距離：ATK + pow + 3*2
    sc = scenario([743], [1031], hand0=[10, 9, 21, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[21, False]], "attack": [[10, True], [9, True]]}}],
                  dice=ALL_HIT)
    assert_fired(sc, 1512)


# ---------------- 421 ゲイズ：マリネラ 745 (1516 MS:D3+,E1+ 防御)
def test_gaze():
    sc = scenario([745], [1052], hand0=[25, 11, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [11, True]]}, "p1": P1_MID_ATK}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1516)


def test_gaze_one_card():
    # 對手只出 1 張攻擊牌
    sc = scenario([745], [1052], hand0=[25, 11, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [11, True]]},
                          "p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True]]}}, {}],
                  dice=ALL_MISS)
    assert_fired(sc, 1516)


# ---------------- 422 監視：モーガン 751 (1530 S:S2+,E1+ 攻撃) / 758 (1532 LMS)
def test_monitoring_close():
    sc = scenario([751], [1031], hand0=[6, 3, 11, 1, 2], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[3, True], [11, True]]}}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1530)


def test_monitoring_mid():
    # 758 中距離：距離不是 1，不加 ATK
    sc = scenario([758], [1031], hand0=[3, 11, 1, 2, 4], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[3, True], [11, True]]}}, {}], dice=ALL_HIT)
    assert_fired(sc, 1532)


# ---------------- 423 時差ドロー：モーガン 752 (1533 LM:D3+,M1+ 防御) / 758 (1535)
def test_time_lag_draw():
    sc = scenario([752], [1052], hand0=[25, 21, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [21, False]]}, "p1": P1_MID_ATK},
                         {"p0": {"dir": 0, "move": [[1, False]]}}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1533)


def test_time_lag_draw_ex():
    sc = scenario([758], [1052], hand0=[25, 21, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [21, False]]}, "p1": P1_MID_ATK}, {}, {}],
                  dice=ALL_MISS)
    assert_fired(sc, 1535)


# ---------------- 424 時差バフ：モーガン 753 (1536 LM:A3+,E1+ 攻撃)
def test_time_lag_buff():
    sc = scenario([753], [1031], hand0=[10, 11, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [11, True]]}}, {}, {}], dice=ALL_HIT)
    assert_fired(sc, 1536)


def test_time_lag_buff_party():
    sc = scenario([753, 743, 761], [1031], hand0=[10, 11, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [11, True]]}}, {}, {}], dice=ALL_HIT)
    assert_fired(sc, 1536)


# ---------------- 425 移転：モーガン 755 (1540 LM:D3+,E1+ 防御)
def test_damage_transfer_party3():
    sc = scenario([755, 743, 761], [1052], hand0=[25, 11, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [11, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_MISS, damage0=[2, 3, 5])
    assert_fired(sc, 1540)


def test_damage_transfer_party2_tie():
    # 兩人 HP 相同 -> shuffle
    for seed in (1, 2, 3):
        sc = scenario([755, 743], [1052], hand0=[25, 11, 1, 2, 3], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[25, True], [11, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_MISS, damage0=[3, 2], seed=seed)
        assert_fired(sc, 1540)


def test_damage_transfer_solo():
    sc = scenario([755], [1052], hand0=[25, 11, 1, 2, 3], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [11, True]]}, "p1": P1_MID_ATK}],
                  dice=ALL_HIT, damage0=[2])
    assert_fired(sc, 1540)


# ---------------- 426 シガレット：ジュディス 761 (1542 SM:D2 防御)
def test_cigarette():
    for seed in (1, 2):
        sc = scenario([761], [1052], hand0=[24, 1, 2, 3, 5], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[24, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed)
        assert_fired(sc, 1542)


def test_cigarette_no_damage():
    sc = scenario([761], [1052], hand0=[24, 1, 2, 3, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True]]}, "p1": P1_MID_ATK}], dice=ALL_MISS)
    assert_fired(sc, 1542)


def test_cigarette_one_damage():
    # 攻方只中 1 顆 -> 傷害 1，棄 1 張就停
    sc = scenario([761], [1052], hand0=[24, 1, 2, 3, 5], hand1=H1_MID,
                  turns=[{"p0": {"dir": 0, "defend": [[24, True]]}, "p1": P1_MID_ATK}],
                  dice=[5] + [0] * 200)
    assert_fired(sc, 1542)


# ---------------- 427 スリーカード：ジュディス 762 (1545 LM:W*3 攻撃)
def _three(cards, **kw):
    hand = [c for c, _ in cards] + [5, 10][:5 - len(cards)]
    sc = scenario([762], [1031], hand0=hand, hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[c, u] for c, u in cards]}}, {}], dice=ALL_HIT, **kw)
    assert_fired(sc, 1545)


def test_three_card_arw1():
    _three([(6, True), (7, True), (8, True)])


def test_three_card_swd1():
    _three([(1, True), (2, True), (16, True)])


def test_three_card_swd2():
    _three([(3, True), (4, True), (18, True)])


def test_three_card_def1():
    _three([(21, True), (22, True), (23, True)])


def test_three_card_move1():
    _three([(6, False), (7, False), (8, False)])


def test_three_card_spc1():
    _three([(11, True), (12, True), (13, True)])


def test_three_card_mixed():
    # 三張不同色：Ruby 端技能不成立（需同值同色），只比對兩邊紀錄一致
    sc = scenario([762], [1031], hand0=[1, 6, 11, 5, 10], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[1, True], [6, True], [11, True]]}}], dice=ALL_HIT)
    assert not _fired(assert_match(sc), 1545)


# ---------------- 428 カードサーチ：ジュディス 763 (1548 SM:A2+,M1+ 移動)
def test_card_search():
    for seed in (1, 2):
        sc = scenario([763], [1031], hand0=[9, 6, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                      turns=[{"p0": {"dir": 0, "move": [[9, True], [6, False]]}}, {}], dice=ALL_HIT, seed=seed)
        assert_fired(sc, 1548)


# ---------------- 429 オールインワン：ジュディス 770 (1553 LM:S1+,A1+,E1+,D1+ 攻撃)
def test_all_in_one():
    # 出牌後、決定攻擊力前把自己的牌隨機翻面；翻面後條件不成立時技能會被取消（Ruby 也一樣），
    # 所以跑多個 seed：全部都要逐筆一致，且至少一個 seed 真的發動。
    fired = 0
    for seed in range(1, 9):
        sc = scenario([770], [1031], hand0=[16, 6, 11, 21, 1], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[16, True], [6, True], [11, True], [21, True],
                                                          [1, False]]}}],
                      dice=ALL_HIT, seed=seed)
        fired += _fired(assert_match(sc), 1553)
    assert fired, "Ruby 端技能 1553 在所有 seed 都沒有發動"


# ---------------- 430 焼鳥：リーズ 2231 (1572 MS:E3+ 防御)
def test_fire_bird():
    for seed in (1, 2):
        sc = scenario([2231], [1052], hand0=[15, 1, 2, 3, 4], hand1=H1_MID,
                      turns=[{"p0": {"dir": 0, "defend": [[15, True]]}, "p1": P1_MID_ATK}],
                      dice=ALL_HIT, seed=seed, damage0=[4])
        assert_fired(sc, 1572)


# ---------------- 431 苔蔦：スルーズ 20089 (1578 LM:M1+ 移動)
def test_brambles():
    sc = scenario([20089], [1031], hand0=[6, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 1, "move": [[6, False]]}}], dice=ALL_HIT)
    assert_fired(sc, 1578)


def test_brambles_stay():
    # 距離不變 -> 無傷害
    sc = scenario([20089], [1031], hand0=[6, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]]}}], dice=ALL_HIT)
    assert_fired(sc, 1578)


# ---------------- 432 フランケンタックル：スルーズ 20089 (1581 LM:S3+ 攻撃)
def test_franken_tackle():
    sc = scenario([20089], [1031], hand0=[5, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True]]}, "p1": {"dir": 0, "defend": [[35, False]]}}],
                  dice=ALL_HIT)
    assert_fired(sc, 1581)


def test_franken_tackle_foe_more_cards():
    # 對手防禦牌較多 -> 不減半
    sc = scenario([20089], [1031], hand0=[5, 1, 2, 3, 4], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True]]},
                          "p1": {"dir": 0, "defend": [[35, False], [34, False]]}}],
                  dice=ALL_HIT)
    assert_fired(sc, 1581)


# ---------------- 433 フランケン充電：スルーズ 20089 (1584 S:E1+ 攻撃)
def test_franken_charging_double_roll():
    sc = scenario([20089], [1031], hand0=[11, 1, 2, 3, 4], hand1=H1_FWD,
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [1, True], [2, True], [3, True]]},
                          "p1": P1_FWD}],
                  dice=[5, 0, 5, 0, 0, 5] * 40)
    assert_fired(sc, 1584)


def test_franken_charging_single():
    sc = scenario([20089], [1031], hand0=[11, 1, 2, 3, 4], hand1=H1_FWD,
                  turns=[{"p0": {"dir": 0, "attack": [[11, True], [1, True]]}, "p1": P1_FWD}],
                  dice=ALL_HIT)
    assert_fired(sc, 1584)


# ---------------- 434 挑みかかるものR：スプラート 2161 (1587 LM:S3+ 移動)
def test_moving_one_r_transform():
    # 移動牌 0 張 -> 變身；之後被攻擊，回合結束回復一半
    sc = scenario([2161], [1052], hand0=[5, 1, 2, 3, 4], hand1=[31, 56, 43, 35, 32], draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "move": [[5, True]], "attack": [[1, True]]},
                          "p1": {"dir": 0, "attack": [[56, True], [35, True]]}}, {}],
                  dice=ALL_HIT, damage0=[3])
    assert_fired(sc, 1587)


def test_moving_one_r_with_move():
    sc = scenario([2161], [1052], hand0=[5, 6, 2, 3, 4], hand1=[31, 56, 43, 35, 32], draws=DRAWS,
                  turns=[{"p0": {"dir": 1, "move": [[5, True], [6, False]], "attack": [[2, True]]},
                          "p1": {"dir": 0, "attack": [[56, True], [35, True]]}}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1587)


# ---------------- 435 驕りたかぶるもの：スプラート 2161 (1590 LM:E2+,D3+ 防御)
def test_arrogant_one_r():
    sc = scenario([2161], [1052], hand0=[14, 25, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True], [25, True]]}, "p1": P1_MID_ATK}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1590)


def test_arrogant_one_r_low_hp():
    # 自己 HP 低於對手 -> 2 傷害
    sc = scenario([2161], [1052], hand0=[14, 25, 1, 2, 3], hand1=H1_MID, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "defend": [[14, True], [25, True]]}, "p1": P1_MID_ATK}, {}],
                  dice=ALL_MISS, damage0=[7])
    assert_fired(sc, 1590)


# ---------------- 436 貪り食うもの：スプラート 2161 (1593 S:S4+,M1+ 攻撃)
def test_eating_one_r():
    sc = scenario([2161], [1031], hand0=[26, 6, 1, 2, 3], hand1=H1_FWD,
                  turns=[{"p0": {"dir": 0, "attack": [[26, True], [6, False]]}, "p1": P1_FWD}],
                  dice=ALL_HIT)
    assert_fired(sc, 1593)


# ---------------- 437 ハーフデッド：ウォーケン 2251 (1596 M:S3+,A3+ 移動)
def test_harf_dead_foe_stay():
    sc = scenario([2251], [1031], hand0=[5, 10, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "move": [[5, True], [10, True]]}}, {}],
                  dice=ALL_HIT, damage0=[9])
    assert_fired(sc, 1596)


def test_harf_dead_foe_moves():
    sc = scenario([2251], [1031], hand0=[5, 10, 1, 2, 3], hand1=H1_FWD, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "move": [[5, True], [10, True]]}, "p1": P1_FWD}, {}],
                  dice=ALL_HIT)
    assert_fired(sc, 1596)


# ---------------- 438 マシンセル：エイダ 2191 (1606 MS:E2+M2+ 移動)
def test_machine_cell():
    sc = scenario([2191], [1031], hand0=[14, 30, 10, 9, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "move": [[14, True], [30, True]], "attack": [[9, True]]}}, {}, {}],
                  dice=ALL_HIT, damage0=[5])
    assert_fired(sc, 1606)


# ---------------- 439 ヒートシーカーR：エイダ 2191 (1609 LMS:E3+ 攻撃)
def test_heat_seeker_r():
    sc = scenario([2191], [1031], hand0=[15, 9, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [9, True]]}}, {}], dice=ALL_HIT)
    assert_fired(sc, 1609)


def test_heat_seeker_r_def_down():
    sc = scenario([2191], [1031], hand0=[15, 9, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[15, True], [9, True]]}}, {}], dice=ALL_HIT,
                  status0=[[C.STATE_DEF_DOWN, 3, 3]])
    assert_fired(sc, 1609)


# ---------------- 440 指向性エネルギー兵器：エイダ 2191 (1612 LM:A5+ 攻撃)
def test_directional_beam():
    for seed in (1, 2, 3):
        sc = scenario([2191], [1049], hand0=[10, 9, 1, 2, 3], hand1=H1_PLAIN,
                      turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}],
                      dice=[5, 5] + [0] * 200, seed=seed)
        assert_fired(sc, 1612)


def test_directional_beam_miss():
    sc = scenario([2191], [1049], hand0=[10, 9, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [9, True]]}}], dice=ALL_MISS)
    assert_fired(sc, 1612)


# ---------------- 441 デルタ：サルガド 2211 (1627 LM:A3+,M2+ 攻撃)
def test_delta():
    sc = scenario([2211], [1049], hand0=[10, 30, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [30, True]]}}], dice=ALL_MISS)
    assert_fired(sc, 1627)


def test_delta_bind():
    sc = scenario([2211], [1049], hand0=[10, 30, 1, 2, 3], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "attack": [[10, True], [30, True]]}}], dice=ALL_MISS,
                  status1=[[C.STATE_BIND, 1, 3]])
    assert_fired(sc, 1627)


# ---------------- 442 シグマ：サルガド 2211 (1630 MS:S3+,A3+ 攻撃)
def test_sigma():
    sc = scenario([2211], [1049], hand0=[5, 10, 1, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}, {}], dice=ALL_HIT)
    assert_fired(sc, 1630)


def test_sigma_bind_spc():
    sc = scenario([2211], [1049], hand0=[5, 10, 11, 2, 3], hand1=H1_PLAIN, draws=DRAWS,
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [11, True]]}}, {}], dice=ALL_HIT,
                  status1=[[C.STATE_BIND, 1, 3]])
    assert_fired(sc, 1630)
