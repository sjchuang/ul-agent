"""Batch 16（feat 279-302）：Ruby 原版與 Python 移植逐筆比對。"""
from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

H1_PLAIN = [31, 32, 33, 34, 35]
# p1 中距離：移1 取得先攻，槍 4+5+3 攻擊
H1_MID = [36, 55, 44, 40, 31]
P1_MID_ATK = {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}
PARTY1 = [1031, 1001, 1003]


def check(sc, expect_feat, also=()):
    """嚴格的 assert_match（Ruby/Python 紀錄逐筆完全一致），另外確認 also 中的技能在 Ruby 端也有發動。"""
    r = assert_match(sc, expect_feat=expect_feat)
    for f in also:
        assert any(x.get("event") == "use_feat" and x.get("feat_id") == f for x in r), \
            f"Ruby 端技能 {f} 沒有發動，請調整 scenario"
    return r


# ---- 279 インセクタービア：リンナエウス 515（防御 LMS:E2+,[SAD]1+，feat 954）
def sc_batafly_sld(defend=((14, True), (1, False)), cid=515):
    # 第 1 回合防禦時設置無敵領域；第 2 回合 p1 再攻擊一次
    return scenario([cid], [1052], hand0=[14, 1, 16, 9, 2], hand1=H1_MID,
                    draws=[3, 4, 8][:len(defend)] + [37, 39, 50, 32],
                    turns=[{"p0": {"dir": 0, "defend": [list(x) for x in defend]}, "p1": P1_MID_ATK},
                           {"p0": {"dir": 0},
                            "p1": {"dir": 0, "move": [[37, False]], "attack": [[39, True], [50, False]]}}],
                    dice=ALL_HIT)


def test_batafly_sld_def():
    check(sc_batafly_sld(), expect_feat=954)


def test_batafly_sld_sword():
    check(sc_batafly_sld(defend=((14, True), (16, True))), expect_feat=954)


def test_batafly_sld_arrow():
    check(sc_batafly_sld(defend=((14, True), (9, True), (1, False))), expect_feat=954)


def test_batafly_sld_r():
    check(sc_batafly_sld(defend=((14, True), (1, False)), cid=520), expect_feat=955)


# ---- 280 ベンダーカクテル：アーチボルト 2071（攻擊 LMS:E2+，feat 956）
def sc_grace_cocktail(seed=1, dice=ALL_HIT):
    return scenario([2071], [1031], hand0=[14, 9, 12, 10, 2], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}},
                           {"p0": {"dir": 0, "attack": [[12, True], [13, True], [10, True]]}}],
                    draws=[13], dice=dice, seed=seed)


def test_grace_cocktail():
    for seed in (1, 2, 3, 4):
        check(sc_grace_cocktail(seed), expect_feat=956)


def test_grace_cocktail_miss():
    check(sc_grace_cocktail(5, ALL_MISS), expect_feat=956)


# ---- 281 ランドマイン(復活)：アーチボルト 2071（移動 LMS:S1+,E3+，feat 959）
def sc_land_mine_r():
    return scenario([2071], [1031], hand0=[15, 1, 2, 3, 4], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "move": [[15, True], [1, True]]}}], dice=ALL_HIT)


def test_land_mine_r():
    check(sc_land_mine_r(), expect_feat=959)


# ---- 282 ナパーム・デス：アーチボルト 2071（攻擊 L:A7+，feat 962）
def sc_napalm_death(p1=(1031,), cocktail=True, seed=1, dice=ALL_HIT):
    t1 = {"dir": 1, "move": [[6, False]]}
    if cocktail:
        t1["attack"] = [[14, True], [9, True]]
    return scenario([2071], list(p1), hand0=[14, 9, 6, 29, 10], hand1=H1_PLAIN,
                    turns=[{"p0": t1},
                           {"p0": {"dir": 0, "attack": [[29, True], [10, True]]}}],
                    dice=dice, seed=seed)


def test_napalm_death_plain():
    check(sc_napalm_death(cocktail=False), expect_feat=962)


def test_napalm_death_cocktail():
    check(sc_napalm_death(dice=ALL_MISS), expect_feat=962, also=(956,))


def test_napalm_death_party():
    for seed in (1, 2):
        check(sc_napalm_death(p1=PARTY1, seed=seed), expect_feat=962, also=(956,))
        check(sc_napalm_death(p1=PARTY1, seed=seed, dice=ALL_MISS), expect_feat=962, also=(956,))


# ---- 283 スーサイダル・F：シェリ 2101（攻擊 LMS:E2+，feat 965）
def sc_suicidal_failure():
    return scenario([2101], [1031], hand0=[14, 9, 1, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}], dice=ALL_HIT)


def test_suicidal_failure():
    check(sc_suicidal_failure(), expect_feat=965)


# ---- 284 ビッグブラッグ(復活)：シェリ 2101（移動 MS:S4+，feat 968）
def sc_big_bragg_r(spc=()):
    """spc：每回合在攻擊階段出的特殊牌（スーサイダル・F 累積量），最後一回合移動階段出 劍4。"""
    cards = [c for t in spc for c in t]
    hand0 = (cards + [1, 2, 3, 4, 5])[:5]
    draws = cards[5:] + [26]
    turns = [{"p0": {"dir": 0, "attack": [[c, True] for c in t]}} for t in spc]
    turns.append({"p0": {"dir": 0, "move": [[26, True]]}})
    if not spc:
        hand0, draws = [26, 1, 2, 3, 4], None
    return scenario([2101], [1076], hand0=hand0, hand1=H1_PLAIN, draws=draws, turns=turns, dice=ALL_MISS)


def test_big_bragg_r_lv0():
    check(sc_big_bragg_r(), expect_feat=968)


def test_big_bragg_r_lv1():
    check(sc_big_bragg_r([(15, 14)]), expect_feat=968)            # 5


def test_big_bragg_r_lv2():
    check(sc_big_bragg_r([(15, 45, 14, 43, 44)]), expect_feat=968)  # 12


def test_big_bragg_r_lv3():
    check(sc_big_bragg_r([(15, 45, 14, 43, 44), (11, 12)]), expect_feat=968)  # 14


# ---- 285 レッツナイフ(復活)：シェリ 2101（攻擊 LM:M1，feat 971）
def sc_lets_knife_r():
    return scenario([2101], [1031], hand0=[6, 9, 10, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [[6, False], [9, True], [10, True]]}}], dice=ALL_HIT)


def test_lets_knife_r():
    check(sc_lets_knife_r(), expect_feat=971)


# ---- 286 捕食：大妖蛆100 30030（移動 LMS:M3+，feat 975）
def sc_prey(p1=(1031,), damage1=None):
    return scenario([30030], list(p1), hand0=[30, 6, 1, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "move": [[30, True], [6, False]]}}, {"p0": {"dir": 0}}],
                    dice=ALL_HIT, damage1=damage1)


def test_prey():
    check(sc_prey(), expect_feat=975)


def test_prey_kill():
    check(sc_prey(p1=(1001, 1031), damage1=[1, 0]), expect_feat=975)


# ---- 287 反芻：大妖蛆100 30030（移動 LS:M2+，feat 974）
def sc_rumination(seed=1, hand1=(56, 28, 55, 32, 33)):
    return scenario([30030], [1031], hand0=[6, 30, 1, 2, 3], hand1=list(hand1),
                    turns=[{"p0": {"dir": -1, "move": [[6, False]]}},
                           {"p0": {"dir": 0, "move": [[30, True]]}},
                           {"p0": {"dir": 0}}],
                    dice=ALL_MISS, seed=seed)


def test_rumination():
    for seed in (1, 2):
        check(sc_rumination(seed), expect_feat=974)


def test_rumination_nothing_to_steal():
    check(sc_rumination(hand1=H1_PLAIN), expect_feat=974)


# ---- 288 ピルム：大妖蛆100 30030（攻擊 MS:W*3，feat 976）
def sc_pilum(p1=1031, attack=((29, True), (9, True), (10, True))):
    return scenario([30030], [p1], hand0=[29, 9, 10, 28, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [list(x) for x in attack]}}], dice=ALL_HIT)


def test_pilum():
    check(sc_pilum(), expect_feat=976)


def test_pilum_no_kill():
    check(sc_pilum(p1=1001, attack=((29, True), (28, True), (10, True))), expect_feat=976)


# ---- 289 地中の路：大妖蛆100 30030（攻擊 LMS:E3+，feat 977）
def sc_road_of_underground(dir2=0, p1dir2=0):
    return scenario([30030], [1076], hand0=[15, 9, 6, 2, 3], hand1=[36, 31, 32, 33, 34],
                    turns=[{"p0": {"dir": 0, "attack": [[15, True], [9, True]]}},
                           {"p0": {"dir": dir2, "move": [[6, False]]},
                            "p1": {"dir": p1dir2, "move": [[36, False]]}},
                           {"p0": {"dir": 0}}],
                    dice=ALL_HIT)


def test_road_of_underground_stay():
    check(sc_road_of_underground(), expect_feat=977)


def test_road_of_underground_move():
    check(sc_road_of_underground(dir2=-1, p1dir2=-1), expect_feat=977)


def test_road_of_underground_foe_back():
    check(sc_road_of_underground(dir2=0, p1dir2=1), expect_feat=977)


# ---- 290 狐分身：ナディーン 521（防御 LM:D3+，feat 986）
def sc_fox_shadow(cid=521, defend=((5, False), (16, True), (6, True))):
    return scenario([cid], [1052], hand0=[5, 16, 6, 2, 3], hand1=H1_MID,
                    turns=[{"p0": {"dir": 0, "defend": [list(x) for x in defend]}, "p1": P1_MID_ATK}],
                    dice=ALL_HIT)


def test_fox_shadow():
    check(sc_fox_shadow(), expect_feat=986)


def test_fox_shadow_pow4():
    check(sc_fox_shadow(cid=530, defend=((5, False), (16, True))), expect_feat=988)


# ---- 291 狐シュート：ナディーン 522（攻擊 LM:A4+，feat 989）
def sc_fox_shoot(attack=((10, True), (7, True), (6, False), (11, True)), dice=ALL_HIT):
    # 6 反面（移1/槍1）→ 麻痺；11 正面（特1/劍1）→ 毒
    return scenario([522], [1076], hand0=[10, 6, 11, 16, 7], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [list(x) for x in attack]}}, {"p0": {"dir": 0}}],
                    dice=dice)


def test_fox_shoot_both():
    check(sc_fox_shoot(), expect_feat=989)


def test_fox_shoot_paralysis_only():
    check(sc_fox_shoot(attack=((10, True), (7, True), (6, False))), expect_feat=989)


def test_fox_shoot_poison_only():
    check(sc_fox_shoot(attack=((10, True), (7, True), (11, True))), expect_feat=989)


def test_fox_shoot_none():
    check(sc_fox_shoot(attack=((10, True), (16, False))), expect_feat=989)


def test_fox_shoot_miss():
    check(sc_fox_shoot(dice=ALL_MISS), expect_feat=989)


# ---- 292 狐空間：ナディーン 523（移動 LMS:E1+,A4-，feat 992）
def sc_fox_zone(move=((11, True), (9, True), (6, True)), events=False, p1move=None):
    p1 = {"dir": 0}
    if p1move:
        p1["move"] = [list(x) for x in p1move]
    return scenario([523], [1031], hand0=[11, 9, 6, 7, 3], hand1=[36, 39, 31, 32, 33],
                    turns=[{"p0": {"dir": 0, "move": [list(x) for x in move]}, "p1": p1}, {"p0": {"dir": 0}}],
                    dice=ALL_HIT, events=events)


def test_fox_zone():
    check(sc_fox_zone(), expect_feat=992)


def test_fox_zone_events():
    check(sc_fox_zone(events=True), expect_feat=992)


def test_fox_zone_single():
    check(sc_fox_zone(move=((11, True), (6, True))), expect_feat=992)


def test_fox_zone_foe_first():
    # 對手移動點較高取得先攻（且 foe.tmp_power -1）
    check(sc_fox_zone(move=((11, True), (9, True), (7, True)), p1move=((36, False), (39, False))),
                 expect_feat=992)


# ---- 293 アローレイン：ナディーン 525（攻擊 L:S5+,E1+，feat 996）
def sc_arrow_rain(attack=((28, True), (11, True), (16, True), (17, True)), p1=PARTY1, seed=1,
                  hand0=(21, 28, 11, 16, 17), dice=ALL_HIT):
    return scenario([525], list(p1), hand0=list(hand0), hand1=H1_PLAIN, draws=[27],
                    turns=[{"p0": {"dir": 1, "move": [[21, False]]}},
                           {"p0": {"dir": 0, "attack": [list(x) for x in attack]}},
                           {"p0": {"dir": 0}}],
                    dice=dice, seed=seed)


def test_arrow_rain():
    for seed in (1, 2):
        check(sc_arrow_rain(seed=seed), expect_feat=996)


def test_arrow_rain_high_rarity():
    # 對手稀有度 5（リンナエウス 515）：箭雨次數 = 上下皆 1 的牌數 3
    for seed in (1, 2):
        check(sc_arrow_rain(p1=(515, 1031, 1003), seed=seed, dice=ALL_MISS), expect_feat=996)


def test_arrow_rain_single():
    check(sc_arrow_rain(p1=(1031,)), expect_feat=996)


def test_arrow_rain_with_fox_shoot():
    # 夜雨（狐シュート）同時發動：狀態異常撒向被箭雨打到的角色
    for seed in (1, 3):
        check(sc_arrow_rain(attack=((28, True), (11, True), (27, True), (6, False), (16, True)),
                            hand0=(21, 28, 11, 16, 6), seed=seed), expect_feat=996, also=(990,))
        check(sc_arrow_rain(attack=((28, True), (11, True), (27, True), (6, False), (16, True)),
                            hand0=(21, 28, 11, 16, 6), seed=seed, p1=(515, 1031, 1003), dice=ALL_MISS),
              expect_feat=996, also=(990,))
    check(sc_arrow_rain(attack=((28, True), (11, True), (27, True), (6, False), (16, True)),
                        hand0=(21, 28, 11, 16, 6), p1=(515,), dice=ALL_MISS), expect_feat=996, also=(990,))


# ---- 294 光輝強迫：リリィ 40001（移動 LMS:E2+，feat 998）
def sc_atemwende():
    return scenario([40001], [1031], hand0=[14, 1, 2, 3, 4], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "move": [[14, True]]}}, {"p0": {"dir": 0}}], dice=ALL_HIT)


def test_atemwende():
    check(sc_atemwende(), expect_feat=998)


# ---- 295 雪の重唱：リリィ 40001（防御 LM:D4+，feat 999）
def sc_fadensonnen(seed=1, atem=False):
    p0 = {"dir": 0, "defend": [[57, True]]}
    if atem:
        p0["move"] = [[14, True]]
    return scenario([40001], [1052], hand0=[57, 14, 2, 3, 4], hand1=H1_MID,
                    turns=[{"p0": p0, "p1": {"dir": 0, "move": [[36, False], [31, False]],
                                             "attack": [[55, True], [44, False], [40, True]]}}],
                    dice=ALL_HIT, seed=seed)


def test_fadensonnen():
    for seed in range(1, 9):
        check(sc_fadensonnen(seed), expect_feat=999)


def test_fadensonnen_atemwende():
    for seed in range(1, 5):
        check(sc_fadensonnen(seed, atem=True), expect_feat=999)


# ---- 296 紡がれる陽：リリィ 40001（攻擊 LMS:S5+，feat 1000）
def sc_lichtzwang(seed=1, atem=False, schnee=False, p1=PARTY1):
    p0 = {"dir": 0, "attack": [[28, True]] + ([[9, True], [1, False]] if schnee else [])}
    if atem:
        p0["move"] = [[14, True]]
    return scenario([40001], list(p1), hand0=[28, 14, 9, 1, 4], hand1=H1_PLAIN,
                    turns=[{"p0": p0}], dice=ALL_HIT, seed=seed, damage0=[4])


def test_lichtzwang():
    for seed in range(1, 7):
        check(sc_lichtzwang(seed), expect_feat=1000)


def test_lichtzwang_atemwende():
    for seed in range(1, 5):
        check(sc_lichtzwang(seed, atem=True), expect_feat=1000)


# ---- 297 溜息の転換：リリィ 40001（攻擊 MS:D1+,A2+,S2+，feat 1001）
def sc_schneepart_only():
    return scenario([40001], [1031], hand0=[3, 9, 1, 2, 4], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [[3, True], [9, True], [1, False]]}}],
                    dice=ALL_HIT, damage0=[4])


def test_schneepart_only():
    check(sc_schneepart_only(), expect_feat=1001)


def test_schneepart_with_lichtzwang():
    for seed in range(1, 5):
        check(sc_lichtzwang(seed, atem=True, schnee=True), expect_feat=1001, also=(1000,))


# ---- 298 ハイゲート：ブレイズ 2091（移動 LMS:D1+,S1+，feat 1002）
def sc_highgate(p0=(2091,), p1atk=True, change=None):
    t1p0 = {"dir": 0, "move": [[1, True], [21, True]]}
    t1p1 = {"dir": 0, "move": [[36, False], [31, False]]}
    if p1atk:
        t1p1["attack"] = [[55, True], [44, False], [40, True]]
    turns = [{"p0": t1p0, "p1": t1p1}]
    if change is not None:
        turns.append({"p0": {"dir": 3, "change": change},
                      "p1": {"dir": 0, "move": [[37, False]],
                             "attack": [[55, True], [44, False], [40, True]]}})
    return scenario(list(p0), [1052], hand0=[1, 21, 2, 3, 4], hand1=[36, 31, 55, 44, 40],
                    draws=[5, 22, 37, 39, 50, 32, 33],
                    turns=turns, dice=ALL_HIT)


def test_highgate_harbour():
    check(sc_highgate(), expect_feat=1002)


def test_highgate_party_change():
    # 第 1 回合發動後不被攻擊，第 2 回合換角，由後排的ブレイズ代受一半傷害
    check(sc_highgate(p0=(2091, 1), p1atk=False, change=1), expect_feat=1002)


# ---- 299 ドルフルフト：ブレイズ 2091（防御 LM:D3+,M1+，feat 1005）
def sc_dorfloft(defend=((25, True), (6, False))):
    return scenario([2091], [1052], hand0=[25, 6, 30, 3, 4], hand1=H1_MID,
                    turns=[{"p0": {"dir": 0, "defend": [list(x) for x in defend]}, "p1": P1_MID_ATK},
                           {"p0": {"dir": 0}}],
                    dice=ALL_HIT)


def test_dorfloft():
    check(sc_dorfloft(), expect_feat=1005)


def test_dorfloft_long():
    # 先被拉到遠距離再發動：前進 1 仍是中距離，不會暈眩
    sc = scenario([2091], [1052], hand0=[25, 6, 30, 3, 4], hand1=[36, 37, 55, 44, 40],
                  turns=[{"p0": {"dir": 0, "defend": [[25, True], [6, False]]},
                          "p1": {"dir": 1, "move": [[36, False], [37, False]],
                                 "attack": [[55, True], [44, False], [40, True]]}}],
                  dice=ALL_HIT)
    check(sc, expect_feat=1005)


# ---- 300 ルミネセンス：ブレイズ 2091（攻擊 S:E3+,S5+，feat 1008）
def sc_lumines(dice=ALL_HIT, extra=()):
    return scenario([2091], [1076], hand0=[6, 15, 28, 1, 4], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": -1, "move": [[6, False]],
                                   "attack": [[15, True], [28, True]] + [list(x) for x in extra]}},
                           {"p0": {"dir": 0}}],
                    dice=dice)


def test_lumines():
    check(sc_lumines(), expect_feat=1008)


def test_lumines_with_def():
    check(sc_lumines(extra=((1, False),)), expect_feat=1008)


def test_lumines_miss():
    check(sc_lumines(dice=ALL_MISS), expect_feat=1008)


# ---- 301 スーパーヒロイン(復活)：ドニタ 2151（移動 LMS:S3+,A3+,E2+，feat 1011）
def sc_super_heroine():
    return scenario([2151], [1031], hand0=[5, 10, 14, 1, 2], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "move": [[5, True], [10, True], [14, True]]}},
                           {"p0": {"dir": 0}}],
                    dice=ALL_HIT)


def test_super_heroine():
    check(sc_super_heroine(), expect_feat=1011)


# ---- 302 スタンピード：ドニタ 2151（攻擊 LMS:E2+，feat 1014）
def sc_stampede(seed=1, dice=ALL_HIT, status1=None):
    return scenario([2151], [1076], hand0=[14, 9, 1, 2, 3], hand1=H1_PLAIN,
                    turns=[{"p0": {"dir": 0, "attack": [[14, True], [9, True]]}}, {"p0": {"dir": 0}}],
                    dice=dice, seed=seed, status1=status1)


def test_stampede():
    for seed in range(1, 7):
        check(sc_stampede(seed), expect_feat=1014)


def test_stampede_dead_count_already():
    for seed in (1, 2, 3):
        check(sc_stampede(seed, status1=[[C.STATE_DEAD_COUNT, 1, 5]]), expect_feat=1014)


def test_stampede_miss():
    check(sc_stampede(dice=ALL_MISS), expect_feat=1014)
