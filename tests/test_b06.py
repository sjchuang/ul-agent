from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C


# p1 前進 2（45 背面 移2）取得先攻並貼身，用 56 劍6 攻擊
P1_RUSH = {"dir": -1, "move": [[45, False]], "attack": [[56, True]]}
HAND1_RUSH = [45, 56, 31, 32, 33]
# p1 原地（36 背面 移1）取得先攻，中距離 55 槍4 攻擊
P1_ARROW = {"dir": 0, "move": [[36, False]], "attack": [[55, True]]}
HAND1_ARROW = [36, 55, 31, 32, 33]
# p0 前進 2（30 正面 移2）貼身
FWD = {"dir": -1, "move": [[30, True]]}


def _atk(cards, **kw):
    d = dict(FWD)
    d["attack"] = cards
    d.update(kw)
    return d


# 54 1つの心 (111: 163 M:E3) 中距離移動時に特3
def test_single_heart():
    sc = scenario([111], [1031], hand0=[15, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[15, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=163)


# 55 ２つの身体 (112: 166 LMS:M1) 防御時に移1 -> 反射ダメージ
def test_double_body():
    sc = scenario([112], [1031, 1001], hand0=[6, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=166)


# 55 ２つの身体 pow1 (切り上げ) (120: 168 LMS:M1+)
def test_double_body_ceil():
    sc = scenario([120], [1052], hand0=[6, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=168)


# 56 9の魂 (113: 169 LM:D5+,E1+) 中距離防御
def test_nine_soul():
    sc = scenario([113], [1031], hand0=[57, 11, 1, 2, 3], hand1=HAND1_ARROW,
                  turns=[{"p1": P1_ARROW, "p0": {"defend": [[57, True], [11, True]]}}],
                  dice=ALL_HIT, damage0=[3])
    assert_match(sc, expect_feat=169)


# 56 9の魂 pow14 (119: 171 LM:D4+,E1+)
def test_nine_soul_14():
    sc = scenario([119], [1031], hand0=[57, 14, 1, 2, 3], hand1=HAND1_ARROW,
                  turns=[{"p1": P1_ARROW, "p0": {"defend": [[57, True], [14, True]]}}],
                  dice=ALL_HIT, damage0=[4])
    assert_match(sc, expect_feat=171)


# 57 13の眼 (116: 172 MS:S3,A3)
def test_thirteen_eyes():
    sc = scenario([116], [1031], hand0=[30, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[5, True], [10, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=172)


# 325 EX13の眼 (120: 174 MS:S3,A3 pow24) ダメージ3以下で追加判定
def test_ex_thirteen_eyes():
    sc = scenario([120], [1031], hand0=[30, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[5, True], [10, True]])}], dice=[0] * 13 + [5] * 200)
    assert_match(sc, expect_feat=174)


# 58 ライフドレイン (1053: 181 S:S4+)
def test_life_drain():
    sc = scenario([1053], [1031], hand0=[30, 26, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True]])}], dice=ALL_HIT, damage0=[2])
    assert_match(sc, expect_feat=181)


# 59 ランダムカース (151: 252 LMS:E2+)
def test_random_curse():
    for seed in (1, 2, 3):
        sc = scenario([151], [1031], hand0=[14, 9, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                      turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=252)


# 60 癒しの声 (1059: 188 MS:D3+)
def test_heal_voice():
    sc = scenario([1059], [1031], hand0=[25, 1, 2, 3, 4], hand1=HAND1_ARROW,
                  turns=[{"p1": P1_ARROW, "p0": {"defend": [[25, True]]}}],
                  dice=ALL_HIT, damage0=[3])
    assert_match(sc, expect_feat=188)


# 61 ダブルアタック (1061: 190 S:S5+)
def test_double_attack():
    sc = scenario([1061], [1076], hand0=[30, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[28, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=190)


# 62 全体攻撃 (1065: 198 LM:A6+)
def test_party_damage():
    sc = scenario([1065], [1031, 1001], hand0=[55, 9, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[55, True], [9, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=198)


# 63 ダメージ軽減 (97: 111 LMS:D3+ pow2)
def test_guard():
    sc = scenario([97], [1052], hand0=[25, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[25, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=111)


# 64 自壊攻撃 (156: 262 S:S4+,E2+ pow8; 253 ランダムカースも同時発動)
def test_death_control():
    sc = scenario([156], [1031], hand0=[30, 26, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True], [14, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=262)


# 64 自壊攻撃 pow15 (160: 263 S:S6+,E2+) 相手が自壊でない -> 4ターン
def test_death_control_15_new():
    sc = scenario([160], [1031], hand0=[30, 56, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True], [14, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=263)


# 64 自壊攻撃 pow15 相手が自壊中 -> 残りターン吸収（自分も自壊中）
def test_death_control_15_absorb():
    sc = scenario([160], [1076], hand0=[30, 56, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True], [14, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_DEAD_COUNT, 1, 5]], status1=[[C.STATE_DEAD_COUNT, 1, 3]])
    assert_match(sc, expect_feat=263)


# 64 自壊攻撃 pow15 相手の自壊が残り1（移動フェイズで 2->1）-> 即死。攻撃は 1 ダメージだけ通す
def test_death_control_15_kill():
    sc = scenario([160], [1076], hand0=[30, 56, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True], [14, True]])}], dice=[5] + [0] * 200,
                  status1=[[C.STATE_DEAD_COUNT, 1, 2]])
    assert_match(sc, expect_feat=263)


# 65 機知 (121: 216 LMS:M2+)
def test_wit():
    sc = scenario([121], [1031], hand0=[30, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": FWD}], dice=ALL_HIT)
    assert_match(sc, expect_feat=216)


# 66 茨の構え (122: 219 MS:E2+,M1+) 防御成功で ATK/DEF+3
def test_thorn_care():
    sc = scenario([122], [1031], hand0=[14, 6, 1, 2, 3], hand1=HAND1_ARROW,
                  turns=[{"p1": P1_ARROW, "p0": {"defend": [[14, True], [6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=219)


# 66 茨の構え 防御失敗 (バフなし)
def test_thorn_care_fail():
    sc = scenario([122], [1073], hand0=[14, 6, 1, 2, 3], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[14, True], [6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=219)


# 67 解放剣 (123: 222 S:S4+) 状態異常数ダメージ
def test_liberating_sword():
    sc = scenario([123], [1076], hand0=[30, 26, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True]])}], dice=ALL_HIT,
                  status1=[[C.STATE_POISON, 1, 3]], status0=[[C.STATE_ATK_UP, 2, 3]])
    assert_match(sc, expect_feat=222)


# 67 解放剣 pow7 (129: 224 S:S5+) x1.5
def test_liberating_sword_7():
    sc = scenario([129], [1076], hand0=[30, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[28, True]])}], dice=ALL_HIT,
                  status1=[[C.STATE_POISON, 1, 3], [C.STATE_PARALYSIS, 1, 3]], status0=[[C.STATE_ATK_UP, 2, 3]])
    assert_match(sc, expect_feat=224)


# 68 一閃 (131: 228 LMS:M1+)
def test_one_slash():
    sc = scenario([131], [1031], hand0=[9, 6, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[9, True], [6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=228)


# 69 十閃 (132: 231 MS:S3+,A3+,M0)
def test_ten_slash():
    sc = scenario([132], [1031], hand0=[5, 10, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=231)


# 70 百閃 (133: 234 S:S6+,A0,M0) ATK/DEF 増加中は追加ダイス
def test_handled_slash():
    sc = scenario([133], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 2, 3], [C.STATE_DEF_UP, 2, 3]])
    assert_match(sc, expect_feat=234)


# 70 百閃 バフなし
def test_handled_slash_plain():
    sc = scenario([133], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=234)


# 71 修羅の構え (135: 237 LMS:E3+ pow3) HP0 以下で相手に ATK/DEF-3
def test_curse_care():
    sc = scenario([135], [1031], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=ALL_HIT, damage0=[9])
    assert_match(sc, expect_feat=237)


# 71 修羅の構え 生存（デバフなし）
def test_curse_care_survive():
    sc = scenario([135], [1031], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=237)


# 71 修羅の構え EX (140: 239 pow7) HP4 以下で回復3 + デバフ
def test_curse_care_ex():
    sc = scenario([140], [1031], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=ALL_HIT, damage0=[10])
    assert_match(sc, expect_feat=239)


# 328 八閃 (2131: 1101 LMS:M1+,A3+,S3+)
def test_hassen():
    sc = scenario([2131], [1031], hand0=[5, 10, 6, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [6, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1101)


# 328 八閃 ATK_UP > DEF_UP -> DEF_UP
def test_hassen_reverse():
    sc = scenario([2131], [1031], hand0=[5, 10, 6, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [6, False]]}}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 2, 3]])
    assert_match(sc, expect_feat=1101)


# 329 百閃R (2131: 1104 S:S6+,M0,A0) ATK_UP のみ -> 2～3回
def test_handled_slash_r():
    sc = scenario([2131], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 2, 3]])
    assert_match(sc, expect_feat=1104)


# 329 百閃R ATK/DEF 共に増加 -> pow 回
def test_handled_slash_r_both():
    sc = scenario([2131], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 2, 3], [C.STATE_DEF_UP, 2, 3]])
    assert_match(sc, expect_feat=1104)


# ---------------------------------------------------------------------------
# 追加分支（audit）
# ---------------------------------------------------------------------------
# 58 ライフドレイン 攻擊落空（不回復）
def test_life_drain_miss():
    sc = scenario([1053], [1031], hand0=[30, 26, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True]])}], dice=ALL_MISS, damage0=[2])
    assert_match(sc, expect_feat=181)


# 59 ランダムカース 攻擊落空（不付狀態、不消耗亂數）
def test_random_curse_miss():
    sc = scenario([151], [1031], hand0=[14, 9, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=252)


# 59 ランダムカース 更多 seed（涵蓋 rand(3) 三個分支）
def test_random_curse_more_seeds():
    seen = set()
    for seed in (4, 5, 6, 7, 8, 9):
        sc = scenario([151], [1031], hand0=[14, 9, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                      turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}],
                      dice=ALL_HIT, seed=seed)
        r = assert_match(sc, expect_feat=252)
        for x in r:
            if x.get("event") == "turn_end":
                seen |= {k[0] if isinstance(k, list) else k for k in x["sides"][1]["status"]}
    assert {C.STATE_PARALYSIS, C.STATE_POISON, C.STATE_SEAL} <= seen, f"未涵蓋全部分支：{seen}"


# 55 ２つの身体 傷害 0（不反射）
def test_double_body_no_damage():
    sc = scenario([112], [1031, 1001], hand0=[6, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[6, False]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=166)


# 325 EX13の眼 傷害 4 以上（不追加判定）
def test_ex_thirteen_eyes_no_extra():
    sc = scenario([120], [1031], hand0=[30, 5, 10, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[5, True], [10, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=174)


# 63 ダメージ軽減 傷害小於 pow（下限 0）
def test_guard_clamp():
    sc = scenario([97], [1052], hand0=[25, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[25, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=111)


# 64 自壊攻撃 攻擊落空（不付狀態）
def test_death_control_miss():
    sc = scenario([156], [1031], hand0=[30, 26, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True], [14, True]])}], dice=ALL_MISS)
    assert_match(sc, expect_feat=262)


# 64 自壊攻撃 pow15 自己的自壊為 9（不再吸收）
def test_death_control_15_own_cap():
    sc = scenario([160], [1076], hand0=[30, 56, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True], [14, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_DEAD_COUNT, 1, 10]], status1=[[C.STATE_DEAD_COUNT, 1, 4]])
    assert_match(sc, expect_feat=263)


# 64 自壊攻撃 pow16 (687: 1376 LM:A4+) 對手已自壊中 -> 仍走 set_state 分支
def test_death_control_16():
    sc = scenario([687], [1076], hand0=[55, 1, 2, 3, 4], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[55, True]]}}], dice=ALL_HIT,
                  status1=[[C.STATE_DEAD_COUNT, 1, 3]])
    assert_match(sc, expect_feat=1376)


# 66 茨の構え pow4 (128: 221 MS:E2+,M2+) 防禦成功 ATK/DEF+6
def test_thorn_care_pow4():
    sc = scenario([128], [1031], hand0=[14, 15, 1, 2, 3], hand1=HAND1_ARROW,
                  turns=[{"p1": P1_ARROW, "p0": {"defend": [[14, True], [15, False]]}}], dice=ALL_HIT)
    assert_match(sc, expect_feat=221)


# 67 解放剣 雙方都沒有狀態（0 傷害）
def test_liberating_sword_none():
    sc = scenario([123], [1076], hand0=[30, 26, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[26, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=222)


# 328 八閃 DEF_UP > ATK_UP -> ATK_UP（不洗牌、不反轉）
def test_hassen_def_gt():
    sc = scenario([2131], [1031], hand0=[5, 10, 6, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [6, False]]}}], dice=ALL_HIT,
                  status0=[[C.STATE_DEF_UP, 2, 3]])
    assert_match(sc, expect_feat=1101)


# 328 八閃 多 seed（shuffle 分支）
def test_hassen_seeds():
    for seed in (2, 3, 4):
        sc = scenario([2131], [1031], hand0=[5, 10, 6, 1, 2], hand1=[31, 32, 33, 34, 35],
                      turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [6, False]]}}],
                      dice=ALL_HIT, seed=seed)
        assert_match(sc, expect_feat=1101)


# 329 百閃R 沒有增益（不追加）
def test_handled_slash_r_none():
    sc = scenario([2131], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT)
    assert_match(sc, expect_feat=1104)


# 329 百閃R 只有 DEF_UP -> rand(2) 分支，多 seed
def test_handled_slash_r_def_only():
    for seed in (1, 2, 3):
        sc = scenario([2131], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                      turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT, seed=seed,
                      status0=[[C.STATE_DEF_UP, 2, 3]])
        assert_match(sc, expect_feat=1104)


# 70 百閃 只有 ATK_UP（不追加）
def test_handled_slash_atk_only():
    sc = scenario([133], [1076], hand0=[30, 56, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": _atk([[56, True]])}], dice=ALL_HIT,
                  status0=[[C.STATE_ATK_UP, 2, 3]])
    assert_match(sc, expect_feat=234)


# 71 修羅の構え EX 開場 HP<=4（heal1 分支：先回復再播 cut-in）
def test_curse_care_ex_low_start():
    sc = scenario([140], [1031], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=ALL_MISS, damage0=[9])
    assert_match(sc, expect_feat=239)


# 71 修羅の構え EX HP 充足（不回復、不減益）
def test_curse_care_ex_healthy():
    sc = scenario([140], [1031], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=ALL_MISS)
    assert_match(sc, expect_feat=239)


# 71 修羅の構え EX 被打死（HP<=0：不回復，仍減益）
def test_curse_care_ex_dead():
    sc = scenario([140], [1073], hand0=[15, 1, 2, 3, 4], hand1=HAND1_RUSH,
                  turns=[{"p1": P1_RUSH, "p0": {"defend": [[15, True]]}}], dice=[5] * 14 + [0] * 200,
                  damage0=[12])
    assert_match(sc, expect_feat=239)
