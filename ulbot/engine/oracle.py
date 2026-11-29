"""與原版 Ruby 引擎做差異比對（differential testing）。

scenario 格式見 oracle/harness.rb。用法：
    from ulbot.engine.oracle import compare
    ok, diff = compare(scenario)        # 同一個 scenario 分別在 Ruby 與 Python 跑，逐筆比對紀錄
"""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from .duel import MultiDuel
from .entrant import DIRECTION_STAY

ORACLE = Path(__file__).resolve().parents[2] / "oracle"


class ScriptedController:
    """照 scenario["turns"] 出牌，行為與 harness.rb 的 Driver#act 相同。"""

    def __init__(self, turns, auto=False, dirs=None):
        self.turns = turns or []
        self.auto = auto
        self.dirs = dirs or {}
        self.warnings = []

    def auto_list(self, duel, i, kind):
        from .card import ARW, DEF, MOVE, SWD
        e = duel.entrants[i]
        t = MOVE if kind == "move" else (SWD if e.distance == 1 else ARW) if kind == "attack" else DEF
        out = []
        for c in e.cards:
            if c.u_type == t:
                out.append([c.id, True])
            elif c.b_type == t:
                out.append([c.id, False])
        return out

    def auto_dir(self, duel, i):
        d = self.dirs.get(f"p{i}") or [0]
        return d[(duel.turn - 1) % len(d)]

    def plan(self, duel, i):
        t = duel.turn - 1
        return (self.turns[t] if t < len(self.turns) else {}).get(f"p{i}", {}) or {}

    def _put(self, duel, i, kind, lst):
        e = duel.entrants[i]
        for cid, up in lst or []:
            if not any(c.id == cid for c in e.cards):
                self.warnings.append({"warn": f"P{i} {kind}: card {cid} not in hand", "hand": [c.id for c in e.cards]})
                continue
            if kind == "move":
                e.move_card_add_action([cid], [up])
            elif kind == "attack":
                e.attack_card_add_action([cid], [up])
            else:
                e.deffence_card_add_action([cid], [up])

    def on_move(self, duel, i):
        pl = self.plan(duel, i)
        e = duel.entrants[i]
        if self.auto:
            e.set_direction_action(self.auto_dir(duel, i))
            self._put(duel, i, "move", self.auto_list(duel, i, "move"))
        else:
            e.set_direction_action(pl.get("dir") if pl.get("dir") is not None else DIRECTION_STAY)
            self._put(duel, i, "move", pl.get("move"))
        e.init_done_action()

    def on_attack(self, duel, i):
        self._put(duel, i, "attack", self.auto_list(duel, i, "attack") if self.auto else self.plan(duel, i).get("attack"))
        duel.entrants[i].attack_done_action()

    def on_defend(self, duel, i):
        self._put(duel, i, "defend", self.auto_list(duel, i, "defend") if self.auto else self.plan(duel, i).get("defend"))
        duel.entrants[i].deffence_done_action()

    def on_change(self, duel, i):
        e = duel.entrants[i]
        if not e.change_need_q():
            return
        idx = self.plan(duel, i).get("change")
        if idx is None:
            idx = next((k for k, h in enumerate(e.hit_points) if h > 0), None)
        e.chara_change_action(idx)


def build_duel(sc: dict) -> MultiDuel:
    p0, p1 = sc["p0"], sc["p1"]
    d = MultiDuel(p0["charas"], p1["charas"], stage=sc.get("stage", 0), seed=sc.get("seed", 0),
                  dice=sc.get("dice"), hp1_set=p0.get("damage") or [0, 0, 0],
                  hp2_set=p1.get("damage") or [0, 0, 0])
    for i, key in ((0, "p0"), (1, "p1")):
        cc = d.entrants[i].current_chara_card
        for no, pw, tn in sc[key].get("status") or []:
            cc.status[no] = [pw, tn, cc.status[no][2]]
        for no, pw, tn in sc[key].get("special_status") or []:
            cc.special_status[no] = [pw, tn, cc.special_status[no][2]]
    if sc.get("no_events"):
        for ed in d.event_decks:
            ed.deck_cards = []
    if sc.get("deck"):
        allc = d.deck.cards
        order = []
        for cid in sc["deck"]:
            c = next((x for x in allc if x.id == cid), None)
            if c is None:
                raise ValueError(f"card {cid} not in stage deck")
            order.append(c)
        rest = [c for c in allc if c not in order]
        d.deck.deck_cards = d.rng.shuffle(rest) + list(reversed(order))
    return d


def run_python(sc: dict) -> list[dict]:
    d = build_duel(sc)
    ctl = ScriptedController(sc.get("turns"), sc.get("auto", False), sc.get("dirs"))
    for e in d.entrants:
        e.start_ok()
    log = d.run(ctl)
    res = []
    a, b = d.alpha.total_hit_point(), d.beta.total_hit_point()
    if d.alpha.dead_q() or d.beta.dead_q() or d.timeout_q():
        res = [0, 1] if a > b else [1, 0] if a < b else [2, 2]
    return ctl.warnings + log + [{"event": "result", "result": res}]


def run_ruby(sc: dict) -> list[dict]:
    env = dict(os.environ, SEQUEL_NO_DEPRECATION_WARNINGS="1")
    p = subprocess.run(["ruby", "-W0", "harness.rb"], input=json.dumps(sc), capture_output=True, text=True,
                       cwd=ORACLE, env=env, timeout=600)
    if p.returncode != 0 or not p.stdout.strip():
        raise RuntimeError(f"ruby harness 失敗：\n{p.stderr[-3000:]}")
    return json.loads(p.stdout)


def _norm(log: list[dict]) -> list[dict]:
    out = []
    for x in log:
        x = dict(x)
        x.pop("steps", None)
        if x.get("event") == "result":
            x["result"] = list(x.get("result") or [])
        if "sides" in x:
            for s in x["sides"]:
                s["status"] = [[k, list(v)] for k, v in s.get("status", [])]
        out.append(x)
    return out


def compare(sc: dict, ruby_log: list[dict] | None = None):
    r = _norm(ruby_log if ruby_log is not None else run_ruby(sc))
    p = _norm(run_python(sc))
    diffs = []
    for i in range(max(len(r), len(p))):
        a = r[i] if i < len(r) else None
        b = p[i] if i < len(p) else None
        if a != b:
            diffs.append({"index": i, "ruby": a, "python": b})
            if len(diffs) >= 5:
                break
    return (not diffs), diffs
