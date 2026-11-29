from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C

# フロレンス Lv1 (2261): スタンプ 1633 (S:S5+), アクセラレーション 1636 (LM:M2+), FOAB 1639 (MS:E3+)
#   passive オーガアーム(62): 近距離攻撃時ダメージ倍率 -> ダメージ 0 (ALL_MISS) で回避
# マキシマス Lv1 (2081): 白き玉桂 1648 (S:S3+,A3+,E1+); 29 (LM:...) / 324 (D1*2) は条件外
#   passive 紅の意志(63): 防御時 1..pow ダメージで発動 -> 相手攻撃 0 ダメージで回避
# パルモ Lv1 (2271): 憤怒の背中 1723 (MS:S3+,A3+); 128 (LM:S5+) / 129 (S:S7+) は条件外
#   passive 生命の守人(64): 攻撃失敗/防御失敗で聖痕+ -> 攻撃成功・相手は攻撃しない
FLORENCE, MAXIMUS, PALMO = 2261, 2081, 2271


def test_stamp():
    # 前進して近距離、剣5で攻撃 -> スタンプ (ATK+14, AX_GUARD)
    sc = scenario([FLORENCE], [1031], hand0=[6, 28, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[28, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1633)


def test_acceleration():
    # 中距離で移動2 -> アクセラレーション (移動力0, MOVE_UP / DEF_UP 3ターン)
    # 2 回合目まで回して MOVE_UP / DEF_UP のターン減少も逐筆比較する
    sc = scenario([FLORENCE], [1076], hand0=[15, 16, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[15, False]], "attack": [[16, False]]}}, {}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1636, expect_status=(0, C.STATE_MOVE_UP))


def test_acceleration_doll_skip():
    # 人形状態 (STATE_DOLL) では移動技が skip_check_feat で封じられる
    sc = scenario([FLORENCE], [1031], hand0=[15, 16, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[15, False]], "attack": [[16, False]]}}, {}],
                  dice=ALL_MISS, status0=[[C.STATE_DOLL, 1, 3]])
    r = assert_match(sc)
    assert not any(x.get("event") == "use_feat" and x.get("feat_id") == 1636 for x in r)


def test_foab():
    # 中距離で特3 -> FOAB: 相手パーティ全員に 3、自身に 3
    sc = scenario([FLORENCE], [1031, 1001], hand0=[15, 16, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1639)


def test_foab_ax_guard():
    # AX_GUARD 中は自傷ダメージ半減
    sc = scenario([FLORENCE], [1031], hand0=[15, 16, 1, 2, 3], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[15, True]]}}],
                  dice=ALL_MISS, special0=[[C.SPECIAL_STATE_AX_GUARD, 1, 2]])
    assert_match(sc, expect_feat=1639)


def test_white_moon():
    # 前進して近距離、剣3+槍3+特1 -> 白き玉桂
    sc = scenario([MAXIMUS], [1031], hand0=[6, 5, 10, 11, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True], [11, True]]}},
                         {"p0": {"dir": 0}}],
                  dice=ALL_MISS)
    assert_match(sc, expect_feat=1648)


def test_white_moon_hit():
    sc = scenario([MAXIMUS], [1031], hand0=[6, 5, 10, 11, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1648)


def test_white_moon_berserk():
    # バーサーク中かつ 特 >= HP -> 自傷は HP-1
    sc = scenario([MAXIMUS], [1031], hand0=[6, 5, 10, 11, 1], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_MISS, damage0=[12], status0=[[C.STATE_BERSERK, 1, 1]])
    assert_match(sc, expect_feat=1648)


def test_anger_back():
    # 中距離で剣3+槍3+特1 -> 憤怒の背中 (聖痕=特, ダメージ+聖痕+1)
    sc = scenario([PALMO], [1031], hand0=[5, 10, 11, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [11, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1723)


def test_anger_back_existing_stigmata():
    sc = scenario([PALMO], [1031], hand0=[5, 10, 14, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [14, True]]}}],
                  dice=ALL_HIT, status0=[[C.STATE_STIGMATA, 1, 1]])
    assert_match(sc, expect_feat=1723)


def test_condition_check_gen_all_feats():
    # Feat.condition_check_gen port vs Ruby output (feat_conditions.json "code") for all 1728 feats
    from ulbot.engine.ported import b23
    bad = b23.verify_condition_check_gen()
    assert not bad, bad[:5]


def test_anger_back_cap6():
    # 剣3+槍3+特3+特3+特2 (特=8) -> 聖痕は Max 6 に制限される (s = 6 if s > 6)
    sc = scenario([PALMO], [1031], hand0=[5, 10, 15, 45, 14], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "attack": [[5, True], [10, True], [15, True], [45, True], [14, True]]}}],
                  dice=ALL_HIT)
    r = assert_match(sc, expect_feat=1723)
    # 聖痕 6 (cap) -> 戦闘終了後 1 減って 5 (cap なしなら 7)
    assert any(x.get("event") in ("turn_end", "game_end")
               and [C.STATE_STIGMATA, [1, 5, 0]] in x["sides"][0]["status"] for x in r)


def test_easing_code_fn_evaluates_all_codes():
    # eval_easing_condition の Ruby->Python 変換: 全 feat の条件文が評価可能
    # (owner.table_count は Python ではメソッド -> 括弧付きで呼ぶ)
    from ulbot.engine import db
    from ulbot.engine.ported import b23

    class Owner:
        distance = 2
        table = [1, 2, 3]

        def table_count(self):
            return len(self.table)

        def __getattr__(self, name):
            return lambda *a: True

    errs = []
    for fid, v in db.feat_conditions().items():
        try:
            b23._code_fn(v["code"] or "")(Owner(), False)
        except Exception as e:  # noqa: BLE001
            errs.append((fid, v["code"], repr(e)))
    assert not errs, errs[:3]
    assert b23._code_fn("owner.table_count >= 3")(Owner(), False)
    assert not b23._code_fn("owner.table_count >= 4")(Owner(), False)
