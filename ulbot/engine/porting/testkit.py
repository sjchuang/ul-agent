"""翻譯代理用的測試工具。

    from ulbot.engine.porting.testkit import *
    cid = charas_with_feat(252)[0]                       # 找出帶有某 feat_no 的角色卡
    sc = scenario([cid], [1031], hand0=[5, 6, 15, 7, 10], hand1=[1, 2, 3, 4, 8],
                  turns=[{"p0": {"dir": 0, "move": [[15, False]], "attack": [[5, True], [6, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=854)                    # Ruby 與 Python 逐筆一致，且該技能有發動

執行某批測試：python3 -m ulbot.engine.porting.testkit tests/test_b05.py
"""
from __future__ import annotations

import importlib.util
import json
import sys
import traceback

from .. import db
from ..card import TYPE_NAME
from ..oracle import compare, run_python, run_ruby

# 沒有技能也沒有被動的怪物（適合當對手）：(id, HP/ATK/DEF)
NOFEAT_FOES = {1001: "3/2/2", 1003: "6/5/3", 1022: "5/3/3", 1031: "7/3/5", 1046: "7/5/4",
               1049: "10/5/2", 1052: "5/8/5", 1055: "8/7/3", 1073: "8/8/4", 1076: "9/6/5"}
ALL_HIT = [5] * 200            # 擲骰全部成功
ALL_MISS = [0] * 200           # 擲骰全部失敗


def stage0_cards() -> str:
    """關卡 0 的牌（id: 正面/反面），寫測試挑牌時參考。"""
    from ...data import stage_decks
    out = []
    for i in stage_decks()[0]:
        r = db.get("ActionCards", i)
        out.append(f"{i}:{TYPE_NAME[r.u_type]}{r.u_value}/{TYPE_NAME[r.b_type]}{r.b_value}")
    return "  ".join(out)


def charas_with_feat(feat_no: int, kind: int | None = None) -> list[int]:
    """帶有該 feat_no 的角色卡 id（先列玩家卡 kind 0）。"""
    fc = db.feat_conditions()
    out = []
    for cid, fids in db.feat_inventories().items():
        if any(fc[f]["feat_no"] == feat_no for f in fids if f in fc):
            c = db.get("CharaCards", cid)
            if c and (kind is None or c.kind == kind):
                out.append(cid)
    return sorted(out, key=lambda i: (db.get("CharaCards", i).kind != 0, i))


def charas_with_passive(passive_no: int) -> list[int]:
    out = []
    for cid, pids in db.passive_inventories().items():
        if any(db.get("PassiveSkills", p).passive_skill_no == passive_no for p in pids):
            out.append(cid)
    return sorted(out)


def feat_info(feat_no: int) -> list[dict]:
    fc = db.feat_conditions()
    return [{"feat_id": k, **{x: v[x] for x in ("pow", "cond", "phase")}, "caption": db.get("Feats", k).caption}
            for k, v in fc.items() if v["feat_no"] == feat_no]


def scenario(p0, p1, hand0, hand1, turns, draws=None, dice=None, seed=1, stage=0,
             damage0=None, damage1=None, events=False, status0=None, status1=None,
             special0=None, special1=None) -> dict:
    """第 1 回合 p0 手牌 = hand0、p1 = hand1；之後每回合補牌依 draws 順序（先補 p0 缺的，再補 p1）。

    牌 id 必須在該關卡牌庫內且不重複；turns[i] = {"p0": {...}, "p1": {...}}，
    每方可有 dir（-1 前進/0 停留/1 後退/3 換角）、move、attack、defend（[[card_id, 正面?], ...]）、change。
    """
    deck = list(hand0) + list(hand1) + list(draws or [])
    assert len(set(deck)) == len(deck), "牌庫中有重複的牌"
    sc = {"p0": {"charas": list(p0)}, "p1": {"charas": list(p1)}, "seed": seed, "stage": stage,
          "no_events": not events, "deck": deck, "turns": turns}
    if dice is not None:
        sc["dice"] = list(dice)
    if damage0:
        sc["p0"]["damage"] = damage0
    if damage1:
        sc["p1"]["damage"] = damage1
    # 開場狀態（套用在雙方當前角色）：[[state_no, power, turn], ...]
    for key, st, sp in (("p0", status0, special0), ("p1", status1, special1)):
        if st:
            sc[key]["status"] = st
        if sp:
            sc[key]["special_status"] = sp
    return sc


def assert_match(sc: dict, expect_feat: int | None = None, expect_passive: int | None = None,
                 expect_status: tuple[int, int] | None = None):
    """Ruby 與 Python 紀錄完全一致；並確認預期的技能/被動有發動（以 Ruby 紀錄為準）。

    expect_status=(side, state_no)：某回合結束時該方當前角色身上有該狀態。
    """
    r = run_ruby(sc)
    warns = [x for x in r if "warn" in x]
    assert not warns, f"scenario 有問題（牌不在手上）：{warns[:2]}"
    if expect_feat is not None:
        assert any(x.get("event") == "use_feat" and x.get("feat_id") == expect_feat for x in r), \
            f"Ruby 端技能 {expect_feat} 沒有發動，請調整 scenario"
    if expect_passive is not None:
        assert any(x.get("event") == "use_passive" and x.get("passive_id") == expect_passive for x in r), \
            f"Ruby 端被動 {expect_passive} 沒有發動"
    if expect_status is not None:
        side, st = expect_status
        assert any(x.get("event") == "turn_end" and any(k == st for k, _ in x["sides"][side]["status"])
                   for x in r), f"Ruby 端沒有出現狀態 {st}"
    ok, diffs = compare(sc, ruby_log=r)
    assert ok, "Ruby/Python 不一致：\n" + json.dumps(diffs[:3], ensure_ascii=False, indent=1)[:4000]
    return r


def run_test_file(path: str) -> dict:
    spec = importlib.util.spec_from_file_location("t", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    res = {"passed": [], "failed": {}}
    for name in sorted(n for n in dir(mod) if n.startswith("test_")):
        try:
            getattr(mod, name)()
            res["passed"].append(name)
            print("PASS", name, flush=True)
        except Exception as e:  # noqa: BLE001
            res["failed"][name] = f"{type(e).__name__}: {e}"[:1500]
            print("FAIL", name, res["failed"][name][:600], flush=True)
            traceback.print_exc(limit=3)
    from .. import ported
    if ported.LOAD_ERRORS:
        print("LOAD_ERRORS", ported.LOAD_ERRORS)
    print(f"{len(res['passed'])} passed, {len(res['failed'])} failed")
    return res


if __name__ == "__main__":
    for p in sys.argv[1:]:
        run_test_file(p)
