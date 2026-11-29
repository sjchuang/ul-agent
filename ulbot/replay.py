"""用 game.jsonl 重播戰鬥決策：拿紀錄裡當時的局面（手牌、距離、對手的牌、雙方狀態與 HP），
用目前的決策程式重新選一次，和當時實際的選擇比較。改決策規則前後各跑一次，就知道改了哪些局面。

    .venv/bin/python -m ulbot.replay [紀錄資料夾...] [--exact]
"""
from __future__ import annotations

import sys
from pathlib import Path

from .journal import read


def _face(c, flip):
    f = c.get("down") if flip else c.get("up")
    return f"{c.get('event') or ''}{f[0]}{f[1]}" if f else "?"


def fmt_plays(ps) -> str:
    return " ".join(_face(c, fl) for c, fl in ps) or "（不出）"


def norm(c: dict) -> dict:
    """紀錄裡的牌（None 的欄位被省略、tuple 變 list）→ 決策程式用的格式。"""
    t = lambda f: tuple(f) if f else None
    return {"up": t(c.get("up")), "down": t(c.get("down")), "event": c.get("event"), "event_id": c.get("event_id")}


def decisions(run: Path):
    """依序產生 (state, decision)：每個戰鬥決策配上它之前最近的一筆 state。"""
    last = None
    for e in read(Path(run) / "game.jsonl"):
        if e["kind"] == "state":
            last = e
        elif e["kind"] == "decision" and e.get("phase") in ("attack", "defense") and last is not None:
            yield last, e


def redo(state: dict, dec: dict, exact: bool = False) -> dict:
    """用目前的程式重新決策。exact=True 會跑引擎精算（慢，但和實戰一樣）。"""
    from .ui import brain as B
    from .ui import gamestate as G
    from .ui import sim
    gs = state.get("gs") or {}
    charas = [c for c in (gs.get("me") or []) + (gs.get("foe") or []) if c]
    sim.STATES = {c["id"]: G.engine_states(c["state"]) for c in charas if c.get("state")}
    sim.WEAPONS = {c["id"]: G.weapon_bonus(c.get("weapon")) for c in charas}
    sim.TRAPS = list(gs.get("traps") or [])
    sim.TEAMS = {"me": [c["id"] for c in gs.get("me") or [] if c], "foe": [c["id"] for c in gs.get("foe") or [] if c]}
    me = B.chara(dec["me"])
    st = {"hand": [norm(c) for c in dec["hand"]], "dist": dec["dist"],
          "foe_cards": [norm(c) for c in dec.get("foe_cards") or []]}
    ctx = None
    if exact and dec.get("foe"):
        ctx = {"my_id": dec["me"], "foe_id": dec["foe"], "my_hp": state.get("my_hp"), "foe_hp": state.get("foe_hp"),
               "foe_plays": [x for x in (sim.card_id(c) for c in st["foe_cards"]) if x], "samples": 12,
               "foe_last": all((c.get("hp") or 0) <= 0 for c in (gs.get("foe") or []) if c and c.get("id") != dec["foe"])}
    return B.choose_battle(st, me, dec["phase"], dec.get("seg") == 3, dec.get("foe_pts"), ctx)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    exact = "--exact" in argv
    runs = [Path(a) for a in argv if not a.startswith("--")]
    if not runs:
        runs = sorted(p.parent for p in (Path(__file__).resolve().parents[1] / "runs").glob("*/game.jsonl"))
    n = diff = 0
    for run in runs:
        for state, dec in decisions(run):
            n += 1
            r = redo(state, dec, exact)
            old = [(norm(c), fl) for c, fl in dec.get("plays") or []]
            if fmt_plays(old) != fmt_plays(r["plays"]):
                diff += 1
                print(f"{run.name} T{dec.get('turn')} {dec['phase']}#{dec.get('seg')} d={dec['dist']} "
                      f"對手 {dec.get('foe_pts')}　手牌 {' '.join(_face(norm(c), False) + ('/' + _face(norm(c), True) if c.get('down') else '') for c in dec['hand'])}")
                print(f"    當時：{fmt_plays(old)}　→　現在：{fmt_plays(r['plays'])}")
    print(f"\n共 {n} 個戰鬥決策，{diff} 個和當時不同")


if __name__ == "__main__":
    main()
