"""Batch 5 測試：chara_card.rb 5577-6569（技 27-53, 324）。

無法測試：36 ランドボム、37 リジェクトブレイド、38 呪縛の鎖 —— 原始碼註記「未使用」，
資料庫中沒有任何 Feat 的 feat_no 是 36/37/38，因此沒有角色能發動。
"""
from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *

FOE = 1031  # 7/3/5，沒有技能/被動
FOE_HAND = [31, 32, 33, 34, 35]
DRAWS = list(range(1, 58))
P1_FWD = {"dir": -1, "move": [[36, False]]}
# p1 中距離以槍 2+3 攻擊
P1_GUN = {"attack": [[39, True], [40, True]]}
P1_GUN_HAND = [39, 40, 31, 32, 33]


def _draws(*used):
    s = set(x for u in used for x in u)
    return [x for x in DRAWS if x not in s]


def sc_(p0, hand0, turns, hand1=FOE_HAND, p1=FOE, **kw):
    kw.setdefault("dice", ALL_HIT)
    return scenario([p0], [p1], hand0=hand0, hand1=hand1, draws=_draws(hand0, hand1), turns=turns, **kw)


def _ends(r):
    return [x for x in r if x.get("event") == "turn_end"]


# 27 地雷（71：移動 LM:E4+ → 相手に 2 ダメージ）
def test_land_mine():
    sc = sc_(71, [15, 11, 1, 2, 3], [{"p0": {"dir": 0, "move": [[15, True], [11, True]]}}])
    assert_match(sc, expect_feat=85)


# 28 デスペラード（72：LM:A1,A2,A3 ATK+8）
def test_desperado():
    sc = sc_(72, [6, 9, 10, 1, 2], [{"p0": {"attack": [[6, True], [9, True], [10, True]]}}])
    assert_match(sc, expect_feat=88)


# 29 リジェクトソード（81：LM:S1,A1 ATK+7）
def test_reject_sword():
    sc = sc_(81, [1, 6, 2, 3, 4], [{"p0": {"attack": [[1, True], [6, True]]}}])
    assert_match(sc, expect_feat=97)


# 30 カウンターガード（82：MS:D1*2，防禦力 = 對手攻撃力）
def test_counter_guard():
    sc = sc_(82, [21, 22, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[21, True], [22, True]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=100)


# 324 EXカウンターガード（88：LMS:D1*2，防禦力 = 對手攻撃力 + (2-距離)*6）
def test_ex_counter_guard():
    sc = sc_(88, [21, 22, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[21, True], [22, True]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=102)


def test_ex_counter_guard_short():
    sc = sc_(88, [21, 22, 1, 2, 3], [{"p1": {"dir": -1, "move": [[36, False]], "attack": [[31, True], [33, True]]},
                                      "p0": {"defend": [[21, True], [22, True]]}}],
             hand1=[36, 31, 33, 34, 35])
    assert_match(sc, expect_feat=102)


# 31 ペインフリー（83：移動 LMS:E4+ → バーサーク + ATK+4）
def test_pain_flee():
    sc = sc_(83, [15, 11, 1, 2, 3], [{"p0": {"dir": 0, "move": [[15, True], [11, True]]}}, {}])
    assert_match(sc, expect_feat=103)


# 32 光の移し身（91：LMS:E1,D1 防禦，傷害固定為 2）
def test_body_of_light():
    sc = sc_(91, [11, 21, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[11, True], [21, True]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=109)


# 33 封印の鎖（92：S:S3+,E3+ ATK+5，命中時封印 2 回合）
def test_seal_chain():
    sc = sc_(92, [6, 5, 15, 1, 2], [{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [15, True]]}}, {}])
    assert_match(sc, expect_feat=112)


# 34 降魔の光（93：LM:A1+,S1+,M1+ ATK+5，命中時スタン 1 回合）
def test_purification_light():
    sc = sc_(93, [9, 1, 21, 2, 3], [{"p0": {"attack": [[9, True], [1, True], [21, False]]}}, {}])
    assert_match(sc, expect_feat=115)


# 35 知略（6：移動 LMS:W*3 → 抽 2 張）
def test_craftiness():
    sc = sc_(6, [21, 22, 23, 1, 2], [{"p0": {"dir": 0, "move": [[21, True], [22, True], [23, True]]}}])
    assert_match(sc, expect_feat=10)


# 39 不屈の心（16：LMS:D1*2 防禦，HP 必定剩 1）
def test_indomitable_mind():
    sc = sc_(16, [21, 22, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[21, True], [22, True]]}}],
             hand1=P1_GUN_HAND, damage0=[10])
    r = assert_match(sc, expect_feat=22)
    assert _ends(r)[0]["sides"][0]["hp"][0] == 1


# 40 精神力吸収（26：移動 LMS:E1,A1,S1 → 奪取對手特殊牌最多 3 張）
def test_drain_soul():
    sc = sc_(26, [11, 6, 1, 2, 3], [{"p0": {"dir": 0, "move": [[11, True], [6, True], [1, True]]}}],
             hand1=[41, 42, 43, 44, 31])
    assert_match(sc, expect_feat=34)


# 41 バックスタブ（46：L:A3+,S3+ ATK+12，對手麻痺時）
def test_back_stab():
    sc = sc_(46, [7, 10, 5, 1, 2], [{"p0": {"dir": 1, "move": [[7, False]], "attack": [[10, True], [5, True]]}}],
             status1=[[C.STATE_PARALYSIS, 1, 3]])
    assert_match(sc, expect_feat=58)


# 42 見切り（36：移動 S:E3+ → 對手封印 1 回合）
def test_enlightened():
    sc = sc_(36, [15, 21, 22, 23, 24], [{"p1": P1_FWD}, {"p0": {"dir": 0, "move": [[15, True]]}}, {}],
             hand1=[36, 31, 32, 33, 34])
    assert_match(sc, expect_feat=46)


# 43 暗黒の渦（56：LMS:D1+,M1+ 防禦 DEF+3，雙方後退 1）
def test_dark_whirlpool():
    sc = sc_(56, [21, 6, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[21, True], [6, False]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=70)


# 44 因果の幻（66：LMS:M1+ ATK+4，擲骰兩次取大）
def test_karmic_phantom():
    sc = sc_(66, [1, 6, 2, 3, 4], [{"p0": {"attack": [[1, True], [6, False]]}}], dice=[5, 0] * 100)
    assert_match(sc, expect_feat=82)


# 45 治癒の波動（96：移動 M:E5+ → 全隊 HP+2）
def test_recovery_wave():
    sc = sc_(96, [15, 14, 1, 2, 3], [{"p0": {"dir": 0, "move": [[15, True], [14, True]]}}], damage0=[3])
    assert_match(sc, expect_feat=118)


# 46 自爆（86：S:E3+ → 雙方受到自身殘餘 HP 傷害）
def test_self_destruction():
    sc = sc_(86, [6, 15, 1, 2, 3], [{"p0": {"dir": -1, "move": [[6, False]], "attack": [[15, True]]}}],
             p1=1049)
    assert_match(sc, expect_feat=106)


# 47 防護射撃（76：LM:A1+ 防禦 DEF+槍+2）
def test_deffence_shooting():
    sc = sc_(76, [6, 7, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[6, True], [7, True]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=94)


# 48 再生（1035：移動 LMS:M1*2 → HP+1）
def test_recovery():
    sc = sc_(1035, [6, 7, 1, 2, 3], [{"p0": {"dir": 0, "move": [[6, False], [7, False]]}}], damage0=[3])
    assert_match(sc, expect_feat=139)


# 49 幻影（1040：LM:A3+ ATK+3，隨機移動）
def test_shadow_attack():
    for seed in (1, 2, 3):
        sc = sc_(1040, [10, 1, 2, 3, 4], [{"p0": {"attack": [[10, True]]}}], seed=seed)
        assert_match(sc, expect_feat=146)


# 50 スーサイダルテンデンシー（101：LMS:E1+ ATK+特殊×4，自身受特殊值傷害）
def test_suicidal_tendencies():
    sc = sc_(101, [11, 13, 1, 2, 3], [{"p0": {"attack": [[11, True], [13, True]]}}])
    assert_match(sc, expect_feat=151)


def test_suicidal_tendencies_lethal():
    sc = sc_(101, [11, 13, 1, 2, 3], [{"p0": {"attack": [[11, True], [13, True]]}}], damage0=[9])
    assert_match(sc, expect_feat=151)


# 51 ミスフィット（102：LMS:E3 防禦，致死時「不死」「自壊」「ATK+7」）
def test_misfit():
    sc = sc_(102, [15, 1, 2, 3, 4], [{"p1": P1_GUN, "p0": {"defend": [[15, True]]}}, {}],
             hand1=P1_GUN_HAND, damage0=[10])
    assert_match(sc, expect_feat=154)


def test_misfit_nonlethal():
    sc = sc_(102, [15, 1, 2, 3, 4], [{"p1": P1_GUN, "p0": {"defend": [[15, True]]}}],
             hand1=P1_GUN_HAND)
    assert_match(sc, expect_feat=154)


# 52 ビッグブラッグ（103：移動 MS:S3+ → 對手 DEF-3（3 回合））
def test_big_bragg():
    sc = sc_(103, [5, 1, 2, 3, 4], [{"p0": {"dir": 0, "move": [[5, True]]}}, {}])
    assert_match(sc, expect_feat=157)


# 53 レッツナイフ（105：L:M1 ATK+卡數×2）
def test_lets_knife():
    sc = sc_(105, [7, 8, 1, 2, 3], [{"p0": {"dir": 1, "move": [[7, False]], "attack": [[8, False]]}}])
    assert_match(sc, expect_feat=160)


# ---- 分支補測 ----
# 31 ペインフリー pow 4（89：feat 105，ATK+7 分支）
def test_pain_flee_pow4():
    sc = sc_(89, [15, 11, 1, 2, 3], [{"p0": {"dir": 0, "move": [[15, True], [11, True]]}}, {}])
    assert_match(sc, expect_feat=105)


# 33 封印の鎖：未命中（tmp_damage == 0）不附加封印
def test_seal_chain_miss():
    sc = sc_(92, [6, 5, 15, 1, 2], [{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [15, True]]}}, {}],
             dice=ALL_MISS)
    r = assert_match(sc, expect_feat=112)
    assert not any(k == C.STATE_SEAL for k, _ in _ends(r)[0]["sides"][1]["status"])


# 34 降魔の光：未命中不附加スタン
def test_purification_light_miss():
    sc = sc_(93, [9, 1, 21, 2, 3], [{"p0": {"attack": [[9, True], [1, True], [21, False]]}}, {}], dice=ALL_MISS)
    r = assert_match(sc, expect_feat=115)
    assert not any(k == C.STATE_STOP for k, _ in _ends(r)[0]["sides"][1]["status"])


# 39 不屈の心 pow 99（20：feat 24，is_indomitable 分支）
def test_indomitable_mind_ex():
    sc = sc_(20, [21, 22, 1, 2, 3], [{"p1": {"attack": [[39, True], [40, True], [36, True]]},
                                     "p0": {"defend": [[21, True], [22, True]]}}],
             p1=1046, hand1=[39, 40, 36, 31, 32], damage0=[14])
    r = assert_match(sc, expect_feat=24)
    dice = [x for x in r if x.get("event") == "dice" and x["turn"] == 1]
    assert any(x["atk_hits"] > x["def_hits"] for x in dice), "應該是致死傷害被壓到 0"
    assert _ends(r)[0]["sides"][0]["hp"][0] >= 1


# 42 見切り pow 2（40：feat 48，MS:E5+）
def test_enlightened_pow2():
    sc = sc_(40, [15, 14, 21, 22, 23], [{"p0": {"dir": 0, "move": [[15, True], [14, True]]}}, {}, {}])
    assert_match(sc, expect_feat=48)


# 44 因果の幻：重擲較差（保留原結果）／重擲較好
def test_karmic_phantom_reroll_worse():
    sc = sc_(66, [1, 6, 2, 3, 4], [{"p0": {"attack": [[1, True], [6, False]]}}], dice=[5] * 12 + [0] * 200)
    assert_match(sc, expect_feat=82)


def test_karmic_phantom_reroll_better():
    sc = sc_(66, [1, 6, 2, 3, 4], [{"p0": {"attack": [[1, True], [6, False]]}}], dice=[0] * 12 + [5] * 200)
    assert_match(sc, expect_feat=82)


# 45 治癒の波動：三人隊伍，只治療存活者
def test_recovery_wave_party():
    sc = scenario([96, 1, 6], [FOE, 1001, 1003], hand0=[15, 14, 1, 2, 3], hand1=FOE_HAND,
                  draws=_draws([15, 14, 1, 2, 3], FOE_HAND),
                  turns=[{"p0": {"dir": 0, "move": [[15, True], [14, True]]}}], dice=ALL_HIT, damage0=[3, 2, 0])
    assert_match(sc, expect_feat=118)


# 46 自爆：自己後攻（second_entrant 是自己）
def test_self_destruction_second():
    sc = sc_(86, [6, 15, 1, 2, 3], [{"p0": {"dir": -1, "move": [[6, False]], "attack": [[15, True]]},
                                    "p1": {"dir": -1, "move": [[36, False], [37, False]]}}],
             p1=1049, hand1=[36, 37, 31, 32, 33], dice=ALL_MISS)
    assert_match(sc, expect_feat=106)


# 51 ミスフィット：已是不死狀態時再次發動（不再附加狀態）
def test_misfit_already_undead():
    sc = sc_(102, [15, 45, 1, 2, 3], [{"p1": P1_GUN, "p0": {"defend": [[15, True]]}},
                                      {"p1": {"attack": [[6, True]]}, "p0": {"defend": [[45, True]]}}, {}],
             p1=1046, hand1=P1_GUN_HAND, damage0=[10])
    assert_match(sc, expect_feat=154)
