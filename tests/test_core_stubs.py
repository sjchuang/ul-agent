"""核心 CharaCardEvent 汎用事件本體的測試（chara_card.py 內原本只是 `return a` 的替身）。

涵蓋：
  * on_buff → check_exclusive_state（毒 / 猛毒不能共存）＋ state_adjust
  * open_trap（蛛網 276 / 蝶舞 277 / 蜂巣 278 / 蟲笛 279 / 地雷 395）
  * get_feat_ids / get_feat_nos（@override_feats）、on/off_transform、霧（on/off_lost_in_the_fog、in_the_fog）、
    update_buff、update_feat_condition 的回傳值與副作用（對照 chara_card.rb 原文的單元測試）

無法用情境測到的：state_adjust 的回合延長只在 PASSIVE_CURSE_SIGN（呪印符，passive id 39）啟用時發生，
這個被動只存在於武器上，harness 沒有裝備武器的入口（weapon_cards 固定為空）；這裡改用單元測試直接驗證。
"""
from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C
from ulbot.engine.oracle import build_duel

H1_PLAIN = [31, 32, 33, 34, 35]


def _statuses(r, turn, side):
    """Ruby 紀錄中某回合結束時某方當前角色的狀態 {state_no: [power, turn, resistance]}。"""
    for x in r:
        if x.get("event") == "turn_end" and x.get("turn") == turn:
            return {k: v for k, v in x["sides"][side]["status"]}
    raise AssertionError(f"Ruby 紀錄沒有第 {turn} 回合的 turn_end")


def _hp(r, turn, side):
    for x in r:
        if x.get("event") == "turn_end" and x.get("turn") == turn:
            return x["sides"][side]["hp"][0]
    raise AssertionError(f"Ruby 紀錄沒有第 {turn} 回合的 turn_end")


# ---------------------------------------------------------------------------
# on_buff：毒 / 猛毒互斥
# ---------------------------------------------------------------------------
def test_poison_clears_poison2_on_foe():
    # 42 的 赫い牙（feat 52）命中後給對手「毒」；對手開場帶「猛毒」→ 猛毒被消掉，只剩毒
    sc = scenario([42], [1049], hand0=[6, 5, 15, 1, 2], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": -1, "move": [[6, False]], "attack": [[5, True], [15, True]]}}],
                  dice=[5] * 4 + [0] * 200, status1=[[C.STATE_POISON2, 1, 3]])
    r = assert_match(sc, expect_feat=52, expect_status=(1, C.STATE_POISON))
    st = _statuses(r, 1, 1)
    assert C.STATE_POISON in st and C.STATE_POISON2 not in st, st


def test_poison_clears_poison2_on_self():
    # 2121 的 呪剣(復活)（feat 1059）：自己沒有毒 → 給自己「毒」2 回合；開場帶「猛毒」→ 猛毒被消掉
    sc = scenario([2121], [1076], hand0=[10, 5, 4, 6, 1], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [5, True], [4, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_POISON2, 1, 3]])
    r = assert_match(sc, expect_feat=1059, expect_status=(0, C.STATE_POISON))
    st = _statuses(r, 1, 0)
    assert C.STATE_POISON in st and C.STATE_POISON2 not in st, st


def test_poison2_clears_poison_on_self():
    # 2121 的 呪剣(復活)：自己有毒 → 變成「猛毒」，原本的毒被消掉
    sc = scenario([2121], [1076], hand0=[10, 5, 4, 6, 1], hand1=H1_PLAIN,
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[10, True], [5, True], [4, True]]}}],
                  dice=ALL_MISS, status0=[[C.STATE_POISON, 1, 3]])
    r = assert_match(sc, expect_feat=1059, expect_status=(0, C.STATE_POISON2))
    st = _statuses(r, 1, 0)
    assert C.STATE_POISON2 in st and C.STATE_POISON not in st, st


# ---------------------------------------------------------------------------
# open_trap（林奈烏斯 511-520、勞爾 691-）
# ---------------------------------------------------------------------------
def _sc_batafly_mov(foe_dir_turn1):
    # 517：蛛網 946（LMS:E1+,[SAD]4+,M0，pow 2）。特1 + 劍4 → 近距離的陷阱；對手走進去 →「封印」2 回合
    t1 = {"p0": {"dir": 0, "move": [[11, True], [26, True]]},
          "p1": {"dir": -1, "move": [[36, False]]} if foe_dir_turn1 else {"dir": 0}}
    t2 = {"p0": {"dir": 0}, "p1": {"dir": 0} if foe_dir_turn1 else {"dir": -1, "move": [[36, False]]}}
    return scenario([517], [1076], hand0=[11, 26, 1, 2, 3], hand1=[36, 31, 32, 33, 34],
                    turns=[t1, t2, {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                    draws=[4, 6, 7, 8, 9, 10, 12, 13, 14, 15, 16], dice=ALL_MISS)


def test_open_trap_batafly_mov_same_turn():
    r = assert_match(_sc_batafly_mov(True), expect_feat=946, expect_status=(1, C.STATE_SEAL))
    assert C.STATE_SEAL in _statuses(r, 1, 1)


def test_open_trap_batafly_mov_next_turn():
    r = assert_match(_sc_batafly_mov(False), expect_feat=946, expect_status=(1, C.STATE_SEAL))
    assert C.STATE_SEAL not in _statuses(r, 1, 1) and C.STATE_SEAL in _statuses(r, 2, 1)


def _sc_batafly_atk():
    # 513：蝶舞 950（pow 4）。移1 + 劍3 → 近距離的陷阱；第 2 回合對手走進去 → 4 點固定傷害
    return scenario([513], [1076], hand0=[6, 5, 1, 2, 3], hand1=[36, 37, 32, 33, 34],
                    turns=[{"p0": {"dir": 0, "attack": [[6, False], [5, True]]}},
                           {"p0": {"dir": 0}, "p1": {"dir": -1, "move": [[36, False]]}},
                           {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                    draws=[4, 7, 8, 9, 10, 12, 13, 14, 15, 16], dice=ALL_MISS)


def test_open_trap_batafly_atk():
    r = assert_match(_sc_batafly_atk(), expect_feat=950)
    assert _hp(r, 1, 1) == 9 and _hp(r, 2, 1) == 5, (_hp(r, 1, 1), _hp(r, 2, 1))


def _sc_batafly_def():
    # 513：蜂巣 947（pow 2）。移1 + 劍3 → 近距離的陷阱；第 2 回合對手走進去 →「石化」＋棄 2 張手牌
    return scenario([513], [1076], hand0=[21, 5, 1, 2, 3], hand1=[36, 55, 44, 40, 37],
                    turns=[{"p0": {"dir": 0, "defend": [[21, False], [5, True]]},
                            "p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}},
                           {"p0": {"dir": 0}, "p1": {"dir": -1, "move": [[37, False]]}},
                           {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                    draws=[4, 7, 8, 9, 10, 12, 13, 14, 15, 16], dice=ALL_MISS)


def test_open_trap_batafly_def():
    for seed in (1, 2):                      # 棄牌用 shuffle：換種子確認亂數順序一致
        sc = _sc_batafly_def()
        sc["seed"] = seed
        r = assert_match(sc, expect_feat=947, expect_status=(1, C.STATE_STONE))
        assert C.STATE_STONE in _statuses(r, 2, 1)


def _sc_batafly_sld():
    # 515：蟲笛 954。特2 + 盾1 → 中距離的無敵領域；第 2 回合對手 9 顆全中、自己防禦全失敗仍不受傷
    return scenario([515], [1076], hand0=[14, 21, 1, 2, 3], hand1=[36, 55, 44, 40, 37],
                    turns=[{"p0": {"dir": 0, "defend": [[14, True], [21, True]]},
                            "p1": {"dir": 0, "move": [[36, False]], "attack": [[55, True], [44, False], [40, True]]}},
                           {"p0": {"dir": 0, "defend": [[1, False]]}, "p1": {"dir": 0, "attack": [[50, False]]}},
                           {"p0": {"dir": 0}, "p1": {"dir": 0}}],
                    draws=[4, 7, 50, 8, 9, 10, 12, 13, 16, 17, 18, 19], dice=[5] * 50 + [0] * 200)


def test_open_trap_batafly_sld():
    r = assert_match(_sc_batafly_sld(), expect_feat=954)
    d = [x for x in r if x.get("event") == "dice" and x.get("turn") == 2]
    assert any(x["atk_hits"] == 9 and x["def_hits"] == 0 for x in d), d   # 攻擊確實全中
    assert _hp(r, 2, 0) >= _hp(r, 1, 0)                                   # 但沒有受傷


def _sc_claymore(seed=1):
    # 691：地雷 1386。第 2 回合對手後退到中距離 → 1 點傷害＋強制移動
    sc = scenario([691], [1049], hand0=[21, 14, 6, 1, 2], hand1=[51, 31, 32, 33, 34],
                  draws=[22],
                  turns=[{"p0": {"dir": -1, "move": [[21, False]]}},
                         {"p0": {"dir": 0, "move": [[14, True], [6, True], [1, True]]},
                          "p1": {"dir": 1, "move": [[51, False]]}}],
                  dice=ALL_MISS)
    sc["seed"] = seed
    return sc


def test_open_trap_claymore():
    for seed in (1, 2, 3):                   # 劍槍同數時用 shuffle 決定方向
        assert_match(_sc_claymore(seed), expect_feat=1386)


def test_core_open_trap_body():
    """open_trap_check（b23）目前呼叫 b23 自己的 _open_trap；這裡改接核心的 CharaCardEvent.open_trap，
    確認核心版本的本體同樣與 Ruby 逐筆一致。"""
    from ulbot.engine.ported import b23
    orig = b23._open_trap
    called = []

    def via_core(ev, kind, status):
        called.append(int(kind))
        return ev.open_trap(kind, status)

    b23._open_trap = via_core
    try:
        assert_match(_sc_batafly_mov(True), expect_feat=946, expect_status=(1, C.STATE_SEAL))
        assert_match(_sc_batafly_atk(), expect_feat=950)
        assert_match(_sc_batafly_def(), expect_feat=947, expect_status=(1, C.STATE_STONE))
        assert_match(_sc_batafly_sld(), expect_feat=954)
        assert_match(_sc_claymore(), expect_feat=1386)
    finally:
        b23._open_trap = orig
    assert {C.FEAT_BATAFLY_MOV, C.FEAT_BATAFLY_ATK, C.FEAT_BATAFLY_DEF, C.FEAT_BATAFLY_SLD,
            C.FEAT_CLAYMORE} <= set(called), called


# ---------------------------------------------------------------------------
# 單元測試：回傳值與副作用（對照 chara_card.rb 原文）
# ---------------------------------------------------------------------------
def _duel(p0=(1,), p1=(1031,)):
    sc = scenario(list(p0), list(p1), hand0=[1, 2, 3, 4, 5], hand1=H1_PLAIN, turns=[])
    d = build_duel(sc)
    return d, d.entrants[0], d.entrants[1]


def test_unit_core_overrides_not_replaced():
    # ext_b17 / ext_b19 的替換只在核心還是替身時才需要；確認現在生效的是核心版本
    from ulbot.engine.chara_card import CharaCard, CharaCardEvent
    for cls, name in ((CharaCardEvent, "on_buff"), (CharaCardEvent, "in_the_fog"),
                      (CharaCardEvent, "on_lost_in_the_fog"), (CharaCardEvent, "off_lost_in_the_fog"),
                      (CharaCardEvent, "get_feat_nos"), (CharaCardEvent, "get_feat_ids"),
                      (CharaCard, "get_feat_ids"), (CharaCardEvent, "open_trap")):
        fn = getattr(cls, name)
        assert fn.__module__ == "ulbot.engine.chara_card" and fn.__qualname__ == f"{cls.__name__}.{name}", \
            (name, fn.__module__, fn.__qualname__)


def test_unit_on_buff_exclusive_and_return():
    d, a, b = _duel()
    ev = a.current_chara_card.event
    st = b.current_chara_card.status
    st[C.STATE_POISON2][1] = 3
    st[C.STATE_POISON][0], st[C.STATE_POISON][1] = 1, 2
    ret = ev.on_buff_event(False, 0, C.STATE_POISON, 1, 2)
    assert ret == [False, 0, C.STATE_POISON, 1, 2], ret
    assert st[C.STATE_POISON2][1] == 0 and st[C.STATE_POISON][1] == 2
    # 反向：猛毒消掉毒
    st[C.STATE_POISON2][1] = 3
    ev.on_buff_event(False, 0, C.STATE_POISON2, 1, 3)
    assert st[C.STATE_POISON][1] == 0 and st[C.STATE_POISON2][1] == 3


def test_unit_state_adjust_curse_sign():
    # PASSIVE_CURSE_SIGN 啟用中：回合 +1（上限 9），STOP 等除外
    d, a, b = _duel()
    ev = a.current_chara_card.event
    bcc = b.current_chara_card
    bcc.event.passives_enable[C.PASSIVE_CURSE_SIGN] = True
    bcc.status[C.STATE_PARALYSIS][1] = 2
    assert ev.on_buff_event(False, 0, C.STATE_PARALYSIS, 1, 2) == [False, 0, C.STATE_PARALYSIS, 1, 3]
    assert bcc.status[C.STATE_PARALYSIS][1] == 3
    bcc.status[C.STATE_PARALYSIS][1] = 9
    assert ev.on_buff_event(False, 0, C.STATE_PARALYSIS, 1, 9) == [False, 0, C.STATE_PARALYSIS, 1, 9]
    assert bcc.status[C.STATE_PARALYSIS][1] == 9
    bcc.status[C.STATE_STOP][1] = 2
    assert ev.on_buff_event(False, 0, C.STATE_STOP, 1, 2) == [False, 0, C.STATE_STOP, 1, 2]
    assert bcc.status[C.STATE_STOP][1] == 2
    # turn 0（解除通知）不延長
    bcc.status[C.STATE_SEAL][1] = 0
    assert ev.on_buff_event(False, 0, C.STATE_SEAL, 1, 0) == [False, 0, C.STATE_SEAL, 1, 0]
    assert bcc.status[C.STATE_SEAL][1] == 0


def test_unit_buff_events_return():
    d, a, b = _duel()
    ev = a.current_chara_card.event
    assert ev.off_buff_event(True, 0, C.STATE_SEAL, 1) == [True, 0, C.STATE_SEAL, 1]
    # update_buff：idx < 0 → 對象的當前角色 index
    assert ev.update_buff_event(True, C.STATE_SEAL, 1) == [True, C.STATE_SEAL, 1, a.current_chara_card_no, -1]
    assert ev.update_buff_event(False, C.STATE_SEAL, 2, 0, 3) == [False, C.STATE_SEAL, 2, 0, 3]
    assert ev.update_cat_state_event(True, 0, 1) == [True, 0, 1]
    assert ev.stuffed_toys_set_event(True, 2) == [True, 2]
    assert ev.on_passive_event(True, 5) == [True, 5]
    assert ev.off_passive_event(True, 5) == [True, 5]
    assert ev.on_rage_against_event([1, 2]) == [1, 2]
    assert ev.update_feat_condition_event(True, 0, 1, "LS:S2+,A1+,E1,D3,M0,W2") == \
        [True, 0, 1, "遠近:近2+,遠1+,特1,防3,移0,無2"]
    assert ev.update_feat_condition_event(True, 0, 1, "S2+") == [True, 0, 1, "近2+"]


def test_unit_transform_and_fog():
    d, a, b = _duel()
    ev = a.current_chara_card.event
    assert ev.on_transform_event(True) == [True, C.TRANSFORM_TYPE_STANDARD]
    assert a.is_transforming is True and not b.is_transforming
    assert ev.on_transform_event(False, C.TRANSFORM_TYPE_CAT) == [False, C.TRANSFORM_TYPE_CAT]
    assert b.is_transforming is True
    assert ev.off_transform_event(True) is True and a.is_transforming is False
    assert ev.off_transform_event(False) is False and b.is_transforming is False

    a.hiding_was_finished = True
    assert ev.on_lost_in_the_fog_event(True) == [True, 4, a.distance]
    assert a.hiding_was_finished is False
    assert ev.off_lost_in_the_fog_event(True) == [True, a.distance]
    assert a.hiding_was_finished is True
    b.hiding_was_finished = True
    ev.on_lost_in_the_fog_event(False)
    assert b.hiding_was_finished is False

    assert ev.in_the_fog_event(True, [2, 3]) == [True, "2,3"]
    assert ev.target_range == [2, 3]
    assert ev.in_the_fog_event(True, [2, 3]) == [True, None]      # 沒變 → 不通知
    assert ev.in_the_fog_event(True, [1]) == [True, "1"]


def test_unit_check_feat_range_free_keeps_target_range():
    # check_feat 結尾：@check_feat_range_free 時只有「有效範圍非空」才呼叫 in_the_fog_event。
    # 沒有任何技能成立（範圍為空）時不能把 @target_range 改成 []。
    d, a, b = _duel()
    cc = a.current_chara_card
    ev = cc.event
    cc.using = True
    ev.check_feat_range_free = True
    ev.target_range = [2, 3]
    fno = ev.get_feat_nos()[0]
    ev.check_feat(fno)                         # 桌上沒牌 → 技能不成立 → 範圍為空
    assert not ev.feats_enable.get(fno)
    assert ev.target_range == [2, 3], ev.target_range


def test_unit_get_feat_ids_nos_override():
    d, a, b = _duel(p0=(513,))
    cc = a.current_chara_card
    ev = cc.event
    inv = list(cc.feat_inventory_ids)
    assert inv == [945, 947, 950]
    assert ev.get_feat_ids() == inv and cc.get_feat_ids() == inv
    assert ev.get_feat_nos() == [276, 278, 277]                    # 技能清單順序
    ev.override_feats = {1: {"feat_id": 1386, "feat_no": 395}}
    assert ev.get_feat_ids() == [945, 1386, 950] and cc.get_feat_ids() == [945, 1386, 950]
    assert ev.get_feat_nos() == [276, 395, 277]
    ev.override_feats = {}
    assert ev.get_feat_ids() == inv and ev.get_feat_nos() == [276, 278, 277]


def test_prune_shots_keeps_text_and_recent(tmp_path):
    """ulbot start / record 開始時：7 天前那幾次執行的截圖刪掉，文字紀錄和最近的截圖留著。"""
    from datetime import datetime
    from ulbot import cli
    now = datetime(2026, 12, 8, 12, 0, 0)
    runs = {"20261130-100000": True, "20261201-115959-rec": True, "20261201-120001": False, "20261208-090000": False}
    for name in runs:
        d = tmp_path / name
        d.mkdir()
        for f in ("log.txt", "game.jsonl", "stdout.txt", "0001_move.png", "0002_nonbattle.jpg"):
            (d / f).write_bytes(b"x" * 10)
    (tmp_path / "ulbot.pid").write_text("1")
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "a.png").write_bytes(b"x")
    assert cli.prune_shots(tmp_path, 7, now) == (4, 40)
    for name, old in runs.items():
        d = tmp_path / name
        assert (d / "log.txt").exists() and (d / "game.jsonl").exists() and (d / "stdout.txt").exists()
        assert (d / "0001_move.png").exists() is not old and (d / "0002_nonbattle.jpg").exists() is not old
    assert (tmp_path / "notes" / "a.png").exists()
    assert cli.prune_shots(tmp_path, 7, now) == (0, 0)
