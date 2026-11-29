"""批次 2 測試：被動 57/58/60/61/62/63/64 與狀態 1-17、23-25。"""
from ulbot.engine.porting.testkit import *
from ulbot.engine.generated import consts as C
from ulbot.engine.oracle import run_python


def match(sc, expect_passive=None, expect_status=None, expect_feat=None):
    """嚴格比對（testkit.assert_match：Ruby 與 Python 紀錄逐筆完全一致，含每回合狀態值）。"""
    return assert_match(sc, expect_feat=expect_feat, expect_passive=expect_passive, expect_status=expect_status)


H0 = [1, 2, 6, 21, 3]
H1 = [31, 32, 36, 51, 33]
DRAWS = [4, 5, 7, 8, 9, 10, 22, 23, 24, 34, 35, 37, 38, 39, 40, 52, 53, 54]
STAY3 = [{"p0": {"dir": 0}, "p1": {"dir": 0}}] * 3


def _st(state, power, turn, p0=1031, p1=1076, turns=None, dice=ALL_HIT, side=0, hand0=H0, hand1=H1,
        draws=DRAWS, **kw):
    key = "status0" if side == 0 else "status1"
    kw[key] = [[state, power, turn]]
    return scenario([p0], [p1], hand0=hand0, hand1=hand1, draws=draws, turns=turns or STAY3, dice=dice, **kw)


def test_poison():
    match(_st(C.STATE_POISON, 1, 3), expect_status=(0, C.STATE_POISON))


# 戰鬥用回合：中距離，雙方用槍互射
FIGHT = [
    {"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [10, True]], "defend": [[21, False]]},
     "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True], [40, True]], "defend": [[31, False]]}},
    {"p0": {"dir": 0, "attack": [[7, True], [8, True]], "defend": [[22, False], [23, False]]},
     "p1": {"dir": 0, "attack": [[37, True], [38, True]], "defend": [[51, False]]}},
    {"p0": {"dir": 0}, "p1": {"dir": 0}},
]
FH0 = [6, 9, 10, 21, 1]
FH1 = [36, 39, 40, 31, 32]
FDRAWS = [7, 8, 22, 23, 2, 37, 38, 51, 33, 34, 3, 4, 5, 52, 53, 54, 35, 24]


def _fight(state, power, turn, side=0, dice=ALL_HIT, turns=None, **kw):
    return _st(state, power, turn, side=side, dice=dice, turns=turns or FIGHT, hand0=FH0, hand1=FH1,
               draws=FDRAWS, **kw)


def test_poison_expire():
    match(_st(C.STATE_POISON, 1, 1))


def test_poison2():
    match(_st(C.STATE_POISON2, 1, 2), expect_status=(0, C.STATE_POISON2))


def test_paralysis():
    match(_fight(C.STATE_PARALYSIS, 1, 2), expect_status=(0, C.STATE_PARALYSIS))


def test_attack_up():
    match(_fight(C.STATE_ATK_UP, 3, 2), expect_status=(0, C.STATE_ATK_UP))


def test_attack_down():
    match(_fight(C.STATE_ATK_DOWN, 2, 2), expect_status=(0, C.STATE_ATK_DOWN))


def test_deffence_up():
    match(_fight(C.STATE_DEF_UP, 3, 2), expect_status=(0, C.STATE_DEF_UP))


def test_deffence_down():
    match(_fight(C.STATE_DEF_DOWN, 2, 2, side=1), expect_status=(1, C.STATE_DEF_DOWN))


# 對手第 1 回合只出一張槍、第 2 回合不攻擊：p0 不會在第 1 回合就被擊倒，turn_end 看得到狀態
FIGHT_SOFT = [dict(FIGHT[0], p1=dict(FIGHT[0]["p1"], attack=[[39, True]])),
              dict(FIGHT[1], p1={"dir": 0}), FIGHT[2]]


def test_berserk():
    r = match(_fight(C.STATE_BERSERK, 1, 2, turns=FIGHT_SOFT), expect_status=(0, C.STATE_BERSERK))
    d = [x for x in r if x.get("event") == "dice" and x["turn"] == 1]
    # 攻擊與受到的傷害都加倍
    assert d[0]["damage"] == 2 * (d[0]["atk_hits"] - d[0]["def_hits"]) > 0
    assert d[1]["damage"] == 2 * (d[1]["atk_hits"] - d[1]["def_hits"]) > 0


STOP_TURNS = [
    {"p0": {"dir": 0, "move": [[6, False]]},
     "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True]], "defend": [[31, False]]}},
    {"p0": {"dir": 0}, "p1": {"dir": 0, "attack": [[40, True]]}},
    {"p0": {"dir": 0, "attack": [[9, True], [10, True]]}, "p1": {"dir": 0}},
]


def test_stop():
    match(_fight(C.STATE_STOP, 1, 2, turns=STOP_TURNS), expect_status=(0, C.STATE_STOP))


def test_seal():
    match(_fight(C.STATE_SEAL, 1, 2), expect_status=(0, C.STATE_SEAL))


def test_undead():
    match(_fight(C.STATE_UNDEAD, 1, 2), expect_status=(0, C.STATE_UNDEAD))


def test_undead2():
    match(_fight(C.STATE_UNDEAD2, 1, 2), expect_status=(0, C.STATE_UNDEAD2))


def test_stone():
    match(_fight(C.STATE_STONE, 1, 2, side=1), expect_status=(1, C.STATE_STONE))


def test_move_up():
    match(_fight(C.STATE_MOVE_UP, 2, 2), expect_status=(0, C.STATE_MOVE_UP))


def test_move_down():
    match(_fight(C.STATE_MOVE_DOWN, 1, 2), expect_status=(0, C.STATE_MOVE_DOWN))


def test_regene():
    match(_fight(C.STATE_REGENE, 1, 2), expect_status=(0, C.STATE_REGENE))


def test_bind():
    match(_fight(C.STATE_BIND, 2, 2, turns=FIGHT_SOFT), expect_status=(0, C.STATE_BIND))


def test_chaos():
    # 骰子 1/4 命中，避免第 1 回合就擊倒對手
    match(_fight(C.STATE_CHAOS, 1, 2, turns=FIGHT_SOFT[:1] + [FIGHT[2]] * 2, dice=[5, 0, 0, 0] * 50),
          expect_status=(0, C.STATE_CHAOS))


def test_dead_count():
    match(_st(C.STATE_DEAD_COUNT, 1, 2), expect_status=(0, C.STATE_DEAD_COUNT))


def test_control():
    match(_st(C.STATE_CONTROL, 1, 2), expect_status=(0, C.STATE_CONTROL))


# ---------------- 被動 ----------------
# 這批被動都沒有呼叫 use_passive_event（harness 只記錄 use_passive），所以用效果驗證是否發動。

def _bp(log, turn, initi0):
    """第 turn 回合、p0 先攻(initi0=True)/後攻 的 battle_point。"""
    return [x["bp"] for x in log if x.get("event") == "battle_point" and x["turn"] == turn
            and x["initi"][0] == (0 if initi0 else 1)]


def _buffs(sc):
    """Python 端跑一次，回傳所有 on_buff 的 state_no。"""
    from ulbot.engine.chara_card import CharaCardEvent
    seen = []
    orig = CharaCardEvent.on_buff

    def rec(self, *a):
        seen.append(a[2])
        return orig(self, *a)
    CharaCardEvent.on_buff = rec
    try:
        run_python(sc)
    finally:
        CharaCardEvent.on_buff = orig
    return seen


def test_awakening_one():
    # 目覚めしもの（スプラート 2161）先攻時，對手的石化不會把傷害減半
    sc = scenario([2161], [1031], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT,
                  status1=[[C.STATE_STONE, 1, 3]])
    r = match(sc)
    d = [x for x in r if x.get("event") == "dice"][0]
    assert d["damage"] == d["atk_hits"] - d["def_hits"] > 1


def test_awakening_one_off():
    # 對照：沒有先攻（被攻擊）時石化有效
    sc = scenario([1031], [2161], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT,
                  status0=[[C.STATE_STONE, 1, 3]])
    match(sc)


def test_servo_skull():
    # サーボスカル（ウォーケン 2251，pow 7）：先攻且 HP >= 最大/2 時攻擊 +7
    sc = scenario([2251], [1031], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT)
    r = match(sc)
    assert _bp(r, 1, True)[0][0] == 8 + 5 + 7


def test_servo_skull_low_hp():
    # HP 不足一半時不發動（12 HP，受 7 傷）
    sc = scenario([2251], [1031], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT,
                  damage0=[9, 0, 0])
    r = match(sc)
    assert _bp(r, 1, True)[0][0] == 8 + 5


HP_TURNS = [
    {"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True]], "defend": [[21, True], [24, True]]},
     "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True], [40, True]], "defend": [[31, False]]}},
    {"p0": {"dir": 0, "attack": [[7, True]], "defend": [[22, True]]},
     "p1": {"dir": 0, "attack": [[37, True], [38, True]], "defend": [[51, False]]}},
    {"p0": {"dir": 0}, "p1": {"dir": 0}},
]


def test_high_protection():
    # ハイプロテクション（エイダ 2191，pow 4）：防禦時盾牌點數 x4 加到防禦，之後自身 DEF_DOWN
    sc = scenario([2191], [1076], hand0=[6, 9, 21, 24, 1], hand1=FH1, draws=[7, 22, 37, 38, 51, 2, 3], turns=HP_TURNS[:1] + STAY3[:2],
                  dice=ALL_HIT)
    r = match(sc, expect_status=(0, C.STATE_DEF_DOWN))
    assert _bp(r, 1, False)[0][0] == 9 + 3 + 3 * 4


def test_puppet_master():
    # パペットマスター（サルガド 2211）：防禦時對手呪縛中 → 奪取對手手牌與出牌
    sc = scenario([2211], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT[:1] + STAY3[:2], dice=ALL_HIT,
                  status1=[[C.STATE_BIND, 1, 3]])
    r = match(sc)
    end1 = [x for x in r if x.get("event") == "turn_end"][0]
    assert 40 in end1["sides"][0]["hand"]  # 奪走對手打出的牌


def test_puppet_master_no_bind():
    sc = scenario([2211], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT)
    match(sc)


OGRE_TURNS = [
    {"p0": {"dir": -1, "move": [[6, False]], "attack": [[1, True], [2, True]], "defend": [[21, True]]},
     "p1": {"dir": 0, "attack": [[31, True], [32, True]], "defend": [[33, False]]}},
    {"p0": {"dir": 0}, "p1": {"dir": 0}},
]


def test_ogre_arm():
    # オーガアーム（フロレンス 2261，pow 2）：近距離先攻時傷害 x2
    sc = scenario([2261], [1031], hand0=[6, 1, 2, 21, 9], hand1=[31, 32, 33, 34, 35], draws=[7, 8, 36, 37, 38],
                  turns=OGRE_TURNS, dice=ALL_HIT)
    r = match(sc)
    d = [x for x in r if x.get("event") == "dice"][0]
    assert d["atk_hits"] - d["def_hits"] > 0


CW_TURNS = [dict(FIGHT[0], p0=dict(FIGHT[0]["p0"], attack=[[9, True]]))] + STAY3[:2]


def test_crimson_will():
    # 紅の意志（マキシマス 2081，pow 3）：防禦時受到 1~3 傷害 → バーサーク
    # バーサーク(1,1) 在同回合 finish_turn 就到期，turn_end 看不到；改用 Python 端 on_buff 紀錄確認有發動
    sc = scenario([2081], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=CW_TURNS, dice=ALL_HIT)
    match(sc)
    assert C.STATE_BERSERK in _buffs(sc)


def test_guardian_of_life():
    # 生命の守り人（パルモ 2271，pow 1）：防禦時受傷 / 攻擊未造成傷害 → 聖痕
    sc = scenario([2271], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=FIGHT, dice=ALL_HIT)
    match(sc, expect_status=(0, C.STATE_STIGMATA))


# ---------------- 補充分支（audit） ----------------

def test_crimson_will_big_damage():
    # 紅の意志：防禦時受到的傷害超過 pow(3) → 不發動（不設定バーサーク）
    t = [dict(FIGHT[0], p0=dict(FIGHT[0]["p0"], attack=[[9, True]], defend=[]))] + STAY3[:2]
    # 自身 DEF_DOWN 3 讓受到的傷害 > 3
    sc = scenario([2081], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=t, dice=ALL_HIT,
                  status0=[[C.STATE_DEF_DOWN, 3, 1]])
    r = match(sc)
    dice = [x for x in r if x.get("event") == "dice" and x["turn"] == 1]
    assert any(x["damage"] > 3 for x in dice[1:2])
    assert C.STATE_BERSERK not in _buffs(sc)


def test_guardian_of_life_stack_cap():
    # 生命の守り人：已有聖痕時累加並封頂 9（開場 8 → 觸發後 9）
    # 第 1 回合不攻擊（攻擊未造成傷害 → 聖痕 +1），對局不會在第 1 回合結束
    t = [dict(FIGHT[0], p0=dict(FIGHT[0]["p0"], attack=[])), FIGHT[2], FIGHT[2]]
    sc = scenario([2271], [1076], hand0=FH0, hand1=FH1, draws=FDRAWS, turns=t, dice=ALL_HIT,
                  status0=[[C.STATE_STIGMATA, 1, 8]])
    r = match(sc, expect_status=(0, C.STATE_STIGMATA))
    te = [x for x in r if x.get("event") == "turn_end"]
    assert dict(te[0]["sides"][0]["status"])[C.STATE_STIGMATA][1] == 9
    assert dict(te[-1]["sides"][0]["status"])[C.STATE_STIGMATA][1] == 9


MOVE_BACK = [{"p0": {"dir": 1, "move": [[6, False]]}, "p1": {"dir": 0}},
             {"p0": {"dir": 1, "move": [[7, False]]}, "p1": {"dir": 0}}]


def test_move_down_backward():
    # MOVEダウン：後退（tmp_power < 0）時往 0 方向修正
    sc = _st(C.STATE_MOVE_DOWN, 1, 3, turns=MOVE_BACK, hand0=FH0, hand1=FH1, draws=FDRAWS)
    match(sc, expect_status=(0, C.STATE_MOVE_DOWN))


def test_move_up_backward():
    sc = _st(C.STATE_MOVE_UP, 1, 3, turns=MOVE_BACK, hand0=FH0, hand1=FH1, draws=FDRAWS)
    match(sc, expect_status=(0, C.STATE_MOVE_UP))


def test_high_protection_no_shield():
    # ハイプロテクション：防禦沒有出盾牌 → 點數 0，finish 不設定 DEF_DOWN
    t = [{"p0": {"dir": 0, "move": [[6, False]], "defend": [[1, True]]},
          "p1": {"dir": 0, "move": [[36, False]], "attack": [[39, True], [40, True]], "defend": [[31, False]]}}] + STAY3[:2]
    sc = scenario([2191], [1076], hand0=[6, 9, 21, 24, 1], hand1=FH1, draws=[7, 22, 37, 38, 51, 2, 3], turns=t,
                  dice=ALL_HIT)
    r = match(sc)
    assert not any(x.get("event") == "turn_end" and any(k == C.STATE_DEF_DOWN for k, _ in x["sides"][0]["status"])
                   for x in r)
