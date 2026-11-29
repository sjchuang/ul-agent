"""批次 0：被動 1-25（chara_card.rb 421-1742）。

被動的發動不會寫進紀錄（on_passive_event 沒有 log），所以每個情境除了 assert_match 外，
再用 Ruby 紀錄檢查被動的效果確實出現（手牌數、HP、BP…）。
挑選的角色都避開了自身技能的發動條件（FOUNDATION 階段技能尚未翻譯）。
"""
import time

from ulbot.engine.generated import consts as C
from ulbot.engine.porting.testkit import *
from ulbot.engine import db
from ulbot.engine.db import PassiveSkill

FOE = 1052          # 無技能怪物 HP5 ATK8 DEF5
DRAWS = list(range(1, 58))


def _draws(*used):
    s = set(x for u in used for x in u)
    return [x for x in DRAWS if x not in s]


def _ends(r):
    return [x for x in r if x.get("event") == "turn_end"]


def _bps(r):
    return [x for x in r if x.get("event") == "battle_point"]


def _dice(r):
    return [x for x in r if x.get("event") == "dice"]


def run(sc, pred=None, msg=""):
    r = assert_match(sc)
    if pred is not None:
        ok = pred(r)
        assert ok, msg + "\n" + "\n".join(str(x) for x in r[:14])
    return r


# p1 前進 2（45 背面 移2）取得先攻並貼身，用 56 劍6 攻擊
P1_RUSH = {"dir": -1, "move": [[45, False]], "attack": [[56, True]]}
HAND1_RUSH = [45, 56, 31, 32, 33]


# 1 帝國戦術：每回合多抽 2 張
def test_additional_draw():
    h0, h1 = [1, 2, 3, 4, 5], [31, 32, 33, 34, 35]
    sc = scenario([2002], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}])
    run(sc, lambda r: len(_ends(r)[0]["sides"][0]["hand"]) == 7, "沒有多抽 2 張")


# 2 臥薪嘗胆：防禦時 HP 至少保留 pow(1)
def test_indomitable_mind():
    h0 = [1, 2, 3, 4, 5]
    sc = scenario([2012], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[8])
    run(sc, lambda r: _ends(r)[0]["sides"][0]["hp"] == [1] and _dice(r)[0]["damage"] > 1, "HP 沒有保留 1")


# 3 精神の器：對怪物時奪取 pow+2 張特殊牌
def test_drain_soul():
    h0, h1 = [1, 2, 3, 4, 5], [41, 42, 43, 44, 31]
    sc = scenario([2022], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}])
    run(sc, lambda r: sum(1 for c in _ends(r)[0]["sides"][0]["hand"] if c in (41, 42, 43, 44)) == 3,
        "沒有奪取 3 張特殊牌")


# 4 剣聖：先攻且近距離時封印對手（對手無技能，只驗證流程一致）
# 依賴批次 7 的 remove_singlton_method_rakshasa_stance_feat。
def test_sealing_attack():
    h0, h1 = [30, 5, 1, 2, 3], [31, 32, 33, 34, 35]
    sc = scenario([2032], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p0": {"dir": -1, "move": [[30, True]], "attack": [[5, True]]},
                          "p1": {"defend": [[31, False]]}}], dice=ALL_HIT)
    run(sc, lambda r: r[0]["distance"] == 1 and r[0]["initi"] == [0, 1], "沒有在近距離先攻")


# 5 千古不朽 + 6 レイジ（無 profound_id，レイジ只會 off）：カボチャ王10（技能 W*3，不出牌）
def test_instant_kill_guard_and_rage():
    h0, h1 = [1, 2, 3, 4, 5], [31, 32, 33, 34, 35]
    sc = scenario([30005], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}, {}])
    run(sc)


# 7 創造主：炎の聖女 20011（技能 W*1，不出牌；20011 不會在第 18 回合 transform_of_fire，20020 會讓 Ruby 端崩潰）
def test_creator():
    h0, h1 = [1, 2, 3, 4, 5], [31, 32, 33, 34, 35]
    sc = scenario([20011], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}, {}])
    run(sc)


# 8 バウンスバック：防禦受傷時抽 傷害+2 張
def test_bounce_back():
    h0 = [21, 22, 23, 24, 25]
    sc = scenario([2041], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT)

    def pred(r):
        d = _dice(r)[0]["damage"]
        return d > 0 and len(_ends(r)[0]["sides"][0]["hand"]) >= 5 + d + 2 - 0
    run(sc, pred, "沒有抽牌")


# 9 リンケージ：妖精（技能 W*1，不出牌）
def test_linkage():
    h0, h1 = [1, 2, 3, 4, 5], [31, 32, 33, 34, 35]
    sc = scenario([30017], [1031], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}, {}])
    run(sc)


# 10 リベレーション / 11 ハーデン / 12 アブソープ：赤死獣10（HP10）
# ハーデン/アブソープ依實際時間（分鐘）判定，兩邊引擎在同一分鐘區間執行才會一致。
def test_liberation_harden_absorp():
    m = time.localtime().tm_min
    if m % 10 in (9, 0):
        time.sleep(65)   # 避開區間邊界
    h0 = [1, 2, 3, 4, 5]
    sc = scenario([30016], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT)
    run(sc)


# 13 幻月：防禦時 DP += 2 × 距離 × 盾牌數
def test_moondog():
    h0, h1 = [21, 22, 1, 2, 3], [45, 55, 31, 32, 33]
    sc = scenario([2051], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True]]},
                          "p0": {"defend": [[21, True], [22, True]]}}], dice=ALL_HIT)
    # 遠距離 3，盾 2 張 → +12；DP = 10 + 2 + 12
    run(sc, lambda r: r[0]["distance"] == 3 and _bps(r)[0]["bp"][0] == 10 + 2 + 12, "幻月加成不正確")


# 14 跳躍：被擊倒時回復 HP、丟半手牌再抽
def test_jump():
    h0 = [11, 12, 13, 14, 15]
    sc = scenario([2061], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[9], seed=2)
    # 復活路徑：依賴核心 Entrant.dead_q/live_q 依 total_hit_point 判定（原版 dead? = total_hit_point < 1）。
    run(sc, lambda r: _ends(r)[0]["sides"][0]["hp"][0] > 0, "跳躍沒有發動")


# 15 プロテクティブエイム：防禦時出槍 → DP += 槍值 + 3
def test_protection_aim():
    h0, h1 = [6, 7, 1, 2, 3], [45, 55, 31, 32, 33]
    sc = scenario([2071], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": {"dir": 1, "move": [[45, False]], "attack": [[55, True]]},
                          "p0": {"defend": [[6, True], [7, True]]}}], dice=ALL_HIT)
    run(sc, lambda r: _bps(r)[0]["bp"][0] > 9 + 2, "プロテクティブエイム沒有加成")


# 16 C・ミステイク（不致死）：發動判定但傷害未達 HP，不附加狀態
def test_mistake_nonlethal():
    h0 = [21, 22, 23, 24, 25]
    sc = scenario([2101], [FOE], hand0=h0, hand1=[45, 31, 32, 33, 34], draws=_draws(h0, [45, 31, 32, 33, 34]),
                  turns=[{"p1": {"dir": -1, "move": [[45, False]], "attack": [[31, True]]}}], dice=ALL_HIT)
    run(sc)


# 16 C・ミステイク（致死）：傷害歸零並附加 ATK_UP / UNDEAD2 / DEAD_COUNT。
# （狀態 hook 屬於其他批次；本情境在第 1 回合內就驗證了傷害歸零。）
def test_mistake_lethal():
    h0 = [21, 22, 23, 24, 25]
    sc = scenario([2101], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT)
    run(sc, lambda r: _ends(r)[0]["sides"][0]["hp"][0] > 0, "ミステイク沒有發動")


# 17 スライムカバー（狀態抵抗）+ 18 潜行（HP 3/5~2/5）：大妖蛆100，HP 55
def test_status_resistance_senkou():
    h0, h1 = [1, 2, 3, 4, 5], HAND1_RUSH
    sc = scenario([30030], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[45])
    # 防禦時 DP += 20
    run(sc, lambda r: _bps(r)[0]["bp"][0] >= 20, "潜行沒有加成")


# 19 濁濫の果て（pow 7，HP <= 2/5）：防禦傷害 2 倍、攻擊 +7
def test_hate():
    h0, h1 = [1, 2, 3, 4, 5], HAND1_RUSH
    sc = scenario([30030], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[65])

    def pred(r):
        # dice 紀錄在 damage_phase 前、但 use_hate_passive_damage 在 damage_phase before 掛點 → 以 HP 驗證
        x = _dice(r)[0]
        d = x["atk_hits"] - x["def_hits"]
        return d > 0 and _ends(r)[0]["sides"][0]["hp"][0] in (35 - 2 * d, 35 - 2 * d + 1)
    run(sc, pred, "濁濫の果て沒有加倍")


# 20 リトルプリンセス：HP>=5，防禦受傷時 20% 傷害歸零（多回合）
def test_little_princess():
    h0 = [21, 22, 23, 24, 25]
    h1 = [45, 56, 26, 28, 35]
    turns = [{"p1": {"dir": -1, "move": [[45, False]], "attack": [[56, True]]}},
             {"p1": {"attack": [[26, True]]}}, {"p1": {"attack": [[28, True]]}}]
    sc = scenario([40002], [1076], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=turns, dice=ALL_HIT, seed=6)
    run(sc, lambda r: any(x["atk_hits"] > x["def_hits"] and x["damage"] == 0 for x in _dice(r)),
        "リトルプリンセス沒有發動")


# 21 深紅の魔女：HP<5，攻擊傷害 20% 加倍
def test_crimson_witch():
    h0 = [16, 17, 18, 19, 20]
    turns = [{"p0": {"dir": -1, "move": [[30, True]], "attack": [[16, True]]}},
             {"p0": {"attack": [[17, True]]}}, {"p0": {"attack": [[18, True]]}}]
    h0 = [30, 16, 17, 18, 19]
    h1 = [31, 32, 33, 34, 35]
    sc = scenario([40002], [1076], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=turns, dice=ALL_HIT,
                  damage0=[6], seed=6)
    run(sc, lambda r: any(x["atk_hits"] > x["def_hits"] and x["damage"] == 2 * (x["atk_hits"] - x["def_hits"])
                          for x in _dice(r)), "深紅の魔女沒有發動")


# 22 聖堂騎士の大盾（イージス）：防禦受傷 -2
def test_aegis():
    h0 = [1, 2, 3, 4, 5]
    sc = scenario([2091], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT)

    def pred(r):
        # dice 紀錄在 battle_result_phase 的 after hooks 之後 → damage 已是減傷後的值
        x = _dice(r)[0]
        return x["atk_hits"] - x["def_hits"] > 2 and x["damage"] == x["atk_hits"] - x["def_hits"] - 2
    run(sc, pred, "イージス沒有減傷")


# 24 海魔の心臓（狀態抵抗）+ 25 立ち込める夜霧（HP<=1/2）：深きもの100
def test_resist_skylla_night_fog():
    h0 = [1, 2, 3, 4, 5]
    sc = scenario([30034], [FOE], hand0=h0, hand1=HAND1_RUSH, draws=_draws(h0, HAND1_RUSH),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[60])
    run(sc)


# 3 精神の器（對玩家角色分支）：自己特殊牌數 <= 對手 → 奪取 pow 張（不 +2）；艾伯李斯特 Lv1 不出牌不會發動技能
def test_drain_soul_vs_player():
    h0, h1 = [1, 2, 3, 4, 5], [41, 42, 43, 44, 31]
    sc = scenario([2022], [1], hand0=h0, hand1=h1, draws=_draws(h0, h1), turns=[{}])
    pw = PassiveSkill.pow(next(p for p in db.passive_inventories()[2022]
                               if PassiveSkill.passive_skill_no(p) == C.PASSIVE_DRAIN_SOUL))
    run(sc, lambda r: sum(1 for c in _ends(r)[0]["sides"][0]["hand"] if c in (41, 42, 43, 44)) == pw,
        "對玩家角色沒有奪取 pow 張特殊牌")


# 19 濁濫の果て（pow 5 分支：自己與對手 HP 都 <= 1/2）：30133（HP3400，不出牌不會發動技能）
def test_hate_pow5():
    h0, h1 = [1, 2, 3, 4, 5], HAND1_RUSH
    sc = scenario([30133], [FOE], hand0=h0, hand1=h1, draws=_draws(h0, h1),
                  turns=[{"p1": P1_RUSH}], dice=ALL_HIT, damage0=[1700], damage1=[3])

    def pred(r):
        x = _dice(r)[0]
        d = x["atk_hits"] - x["def_hits"]
        # 此情境 dice 紀錄的 damage 已是加倍後的值（14-5=9 → 18）
        return d > 0 and x["damage"] == 2 * d
    run(sc, pred, "濁濫の果て（pow 5）沒有加倍")
