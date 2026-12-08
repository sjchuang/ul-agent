"""實戰沙盒（ulbot/ui/sim.py）的牌對應：遊戲裡有、資料表沒有的牌不能被丟掉或重複。

數字取自實戰紀錄（2026-12-05）：對手攻擊點數畫面和沙盒差 2～4，原因是
ARW2/DEF1、SWD4/ARW4 這類面值組合不在 ActionCards 表（被丟掉），以及怪物牌組裡兩張一樣的牌只有一個 id
（重複 id 讓翻面錯亂）。
"""
import pytest

from ulbot.engine import db

sim = None


@pytest.fixture(autouse=True, scope="module")
def revive():
    """sim 一載入就切到 Revive 資料；其他測試（和 Ruby 對照）要原版資料：用完切回來。"""
    global sim
    from ulbot.ui import sim as s
    sim = s
    db.use_revive(True)
    yield
    db.use_revive(False)


def card(up, down=None):
    return {"up": up, "down": down, "event": None, "event_id": None}


def foe_atk(my_id, foe_id, dist, cards):
    plays = [sim.card_id(c) for c in cards]
    assert all(plays)
    return sim.simulate_phase(my_id, foe_id, dist, False, [], plays, samples=1)["bp"][0]


def test_missing_face_combo_gets_a_card():
    ci = sim.card_id(card(("ARW", 2), ("DEF", 1)))
    assert ci is not None and ci[1] is True
    r = db.get("ActionCards", ci[0])
    assert (r.u_type, r.u_value, r.b_type, r.b_value) == (sim.T["ARW"], 2, sim.T["DEF"], 1)
    assert sim.card_id(card(("DEF", 1), ("ARW", 2))) == (ci[0], False)        # 同一張牌翻面
    assert sim.card_id(card(("ARW", 2), ("DEF", 1))) == ci                    # 不會一直補新的


def test_foe_attack_matches_screen():
    # 夜鬼（ATK 12）遠距離：ARW4 + ARW3 + ARW2（ARW2/DEF1 不在資料表）= 21（畫面 21，修正前沙盒 19）
    assert foe_atk(498, 1070, 3, [card(("ARW", 4), ("SPC", 1)), card(("ARW", 3), ("MOVE", 1)),
                                  card(("ARW", 2), ("DEF", 1))]) == 21
    # 夜鬼近距離：SWD5+4+3+2+1（SWD4/ARW4 不在資料表）+ ATK+ 事件牌 = 31（修正前 27）
    assert foe_atk(498, 1070, 1, [card(("SWD", 5), ("ARW", 5)), card(("SWD", 4), ("ARW", 4)),
                                  card(("SWD", 3), ("ARW", 3)), card(("SWD", 2), ("DEF", 2)),
                                  {"up": ("SWD", 1), "down": None, "event": "ATK+", "event_id": 1}]) == 31


def test_duplicate_cards_with_a_flipped_one():
    # 呪われし剣（ATK 8）：SWD1 + SWD4 ×2（同面值只有一個 id）+ SWD5 + SWD2（資料表是 SPC1/SWD2，要翻面）= 24（修正前 22）
    assert foe_atk(498, 1052, 1, [card(("SWD", 1), ("DEF", 1)), card(("SWD", 4), ("SPC", 1)),
                                  card(("SWD", 5), ("SPC", 2)), card(("SWD", 2), ("SPC", 1)),
                                  card(("SWD", 4), ("SPC", 1))]) == 24


def _swd(v, down):
    return card(("SWD", v), down)


# 白疆兎（1014，ATK 4）近距離出劍時，畫面上的對手攻擊合計（runs/ 的防守核對；不含事件牌的 9 筆）
POISON_SPORE = [
    ("20261203-180252", [_swd(3, ("ARW", 3)), _swd(4, ("SPC", 1)), _swd(2, ("DEF", 2))], 16),
    ("20261204-094604", [_swd(4, ("SPC", 1)), _swd(2, ("DEF", 1)), _swd(5, ("SPC", 2))], 18),
    ("20261204-131423", [_swd(2, ("ARW", 1)), _swd(2, ("DEF", 2)), _swd(6, ("SWD", 6))], 17),
    ("20261204-165105", [_swd(3, ("DEF", 3)), _swd(2, ("ARW", 2))], 12),
    ("20261205-130943", [_swd(4, ("SPC", 1)), _swd(2, ("ARW", 2)), _swd(1, ("ARW", 1)), _swd(2, ("DEF", 1))], 16),
    ("20261205-171259", [_swd(6, ("SWD", 6)), _swd(1, ("ARW", 1)), _swd(2, ("DEF", 2))], 16),
    ("20261206-185402", [_swd(2, ("DEF", 2)), _swd(5, ("SPC", 2)), _swd(3, ("ARW", 3))], 17),
    ("20261206-203237", [_swd(6, ("SWD", 6)), _swd(3, ("DEF", 3)), _swd(2, ("ARW", 2))], 18),
    ("20261204-161242", [_swd(2, ("DEF", 1)), _swd(5, ("SPC", 2)), _swd(2, ("ARW", 2))], 13),    # 唯一沒發動的一次，原因不明
]


def test_poison_spore_needs_any_sword():
    """毒胞子（feat 127）的遊戲資料寫 S1（劍 1），實際上沒有劍 1 也發動：條件改成 S1+（revive_conditions.OBSERVED）。"""
    got = {run: foe_atk(498, 1014, 1, cards) for run, cards, _ in POISON_SPORE}
    miss = [run for run, _, screen in POISON_SPORE if got[run] != screen]
    assert miss == ["20261204-161242"], got
    assert foe_atk(498, 1014, 1, [card(("ARW", 3), ("SPC", 2))]) == 0        # 沒出劍：不發動


def test_synthetic_cards_survive_table_reload():
    ci = sim.card_id(card(("SWD", 4), ("ARW", 4)))
    db.use_revive(False)                                                       # 切換資料會重新載入資料表
    db.use_revive(True)
    assert db.get("ActionCards", ci[0]) is None
    assert foe_atk(498, 1052, 1, [card(("SWD", 4), ("ARW", 4))]) == 12


def _defend(my_id, foe_id, dist, mine, foes, turn=1):
    """防守：回傳沙盒的 (畫面當下的對手攻擊, 結算後的對手攻擊)。mine = [(牌, 是否翻面)]。"""
    fp = [sim.face_card(card(c["up"], c.get("down")) | {k: c[k] for k in ("event", "event_id") if k in c}, f)
          for c, f in mine]
    foe = [sim.card_id(card(c["up"], c.get("down"))) for c in foes]
    assert all(fp) and all(foe)
    old, sim.TURN = sim.TURN, turn
    try:
        r = sim.simulate_phase(my_id, foe_id, dist, False, fp, foe, samples=1)
    finally:
        sim.TURN = old
    return r["bp_shown"][0], r["bp"][0]


# 時間追獵（386 防守）：實戰紀錄。畫面上的對手攻擊是技能生效前的值，結算時才減去回合數。
TIME_HUNT_T1 = (386, 1058, 1, [({"up": ("SPC", 1), "down": ("ARW", 2)}, False), ({"up": ("MOVE", 1), "down": ("DEF", 1)}, True)],
                [{"up": ("SWD", 3), "down": ("DEF", 3)}, {"up": ("SWD", 1), "down": ("ARW", 1)},
                 {"up": ("SWD", 2), "down": ("DEF", 2)}, {"up": ("SWD", 1), "down": ("ARW", 1)}])     # 20261208-045351，畫面 10


def test_time_hunt_shown_before_it_applies():
    """核對要比「畫面當下」的值（2026-12-08：19 次時間追獵全部「差 1」的誤報）。"""
    assert _defend(*TIME_HUNT_T1) == (10, 9)


def test_time_hunt_uses_the_real_turn():
    """沙盒的對戰從第 1 回合開始：要帶真的回合數，否則第 2 回合以後少算（20261208-091702 第 2 回合，畫面 8）。"""
    t2 = (386, 1020, 1, [({"up": ("DEF", 3), "down": ("MOVE", 1)}, False),
                         ({"up": ("SPC", 2), "event": "SPC+", "event_id": 28}, False)], [{"up": ("SWD", 4), "down": ("SPC", 1)}])
    assert _defend(*t2, turn=2) == (8, 6)
    assert _defend(*t2, turn=1) == (8, 7)
    assert _defend(*TIME_HUNT_T1, turn=3) == (10, 7)
