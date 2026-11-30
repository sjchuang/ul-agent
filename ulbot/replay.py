"""用 game.jsonl 重播戰鬥決策：拿紀錄裡當時的局面（手牌、距離、對手的牌、雙方狀態與 HP），
用目前的決策程式重新選一次，和當時實際的選擇比較。改決策規則前後各跑一次，就知道改了哪些局面。

    .venv/bin/python -m ulbot.replay [紀錄資料夾...] [--exact]
    .venv/bin/python -m ulbot.replay --move [紀錄資料夾...]     # 移動階段（移動 / 換角），一律精算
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


def _setup_sim(gs: dict):
    from .ui import gamestate as G
    from .ui import sim
    charas = [c for c in (gs.get("me") or []) + (gs.get("foe") or []) if c]
    sim.STATES = {c["id"]: G.engine_states(c["state"]) for c in charas if c.get("state")}
    sim.WEAPONS = {c["id"]: G.weapon_bonus(c.get("weapon")) for c in charas}
    sim.TRAPS = list(gs.get("traps") or [])
    sim.TEAMS = {"me": [c["id"] for c in gs.get("me") or [] if c], "foe": [c["id"] for c in gs.get("foe") or [] if c]}


def move_decisions(run: Path):
    """依序產生 (state, decision)：每個移動階段的決策配上它之前最近的一筆移動階段 state。
    舊紀錄沒有 last_atk（上回合對手攻擊的類型）：從之前的防守決策補上。"""
    import collections
    last, atk = None, None
    for e in read(Path(run) / "game.jsonl"):
        if e["kind"] == "state":
            last = e if e.get("phase") == "move" else None
        elif e["kind"] == "decision" and e.get("phase") == "defense" and e.get("foe_cards"):
            kinds = collections.Counter(c["up"][0] for c in e["foe_cards"] if c["up"][0] in ("SWD", "ARW"))
            if kinds:
                atk = {"foe": e.get("foe"), "turn": e.get("turn"), "type": kinds.most_common(1)[0][0]}
        elif e["kind"] == "decision" and e.get("phase") == "move" and last is not None and last.get("gs"):
            if "last_atk" not in e:
                ok = atk and atk["foe"] == e.get("foe") and atk["turn"] == e.get("turn", 0) - 1
                e = dict(e, last_atk=atk["type"] if ok else None)
            yield last, e


def redo_move(state: dict, dec: dict) -> dict | None:
    """用目前的程式重新做移動階段的決策（引擎精算）。"""
    from .ui import brain as B
    from .ui import gamestate as G
    from .ui import movebrain as M
    gs = state["gs"]
    _setup_sim(gs)
    cur = G.current(gs["me"])
    if not cur or not dec.get("foe"):
        return None
    me = B.chara(cur["id"])
    foe = B.chara(dec["foe"])
    rest = sorted((c for c in gs["me"] if c and c is not cur), key=lambda c: c.get("x") or 0)
    res = [{"slot": i, "hp": c["hp"], "chara": B.chara(c["id"])} for i, c in enumerate(rest) if c["hp"] > 0]
    st = {"hand": [norm(c) for c in gs.get("hand") or []], "dist": state.get("dist"), "my_hp": state.get("my_hp"),
          "my_max": cur.get("hp_max"), "foe_hp": state.get("foe_hp")}
    foe_n = dec.get("foe_n", (gs.get("foe_backs") or 0) + len(gs.get("foe_table") or []))
    return M.plan_move(st, me, foe, res, foe_n=foe_n, last_atk=dec.get("last_atk"))


def _choice(o: dict | None) -> str:
    if not o:
        return "-"
    if o["kind"] == "change":
        return f"換角 slot{o.get('slot')}"
    return f"{o.get('dir')}→{o.get('target')}"


def main_move(runs: list[Path]):
    n = diff = 0
    for run in runs:
        for state, dec in move_decisions(run):
            r = redo_move(state, dec)
            if r is None:
                continue
            n += 1
            old, new = _choice(dec.get("choice")), _choice(r["choice"])
            mark = "" if old == new else "  ← 不同"
            diff += old != new
            dt = (r["choice"] or {}).get("detail") or {}
            print(f"{run.name} T{dec.get('turn')} d={dec['dist']} hp={state.get('my_hp')} 我方 {dec['me']} 對手 {dec['foe']}"
                  f"（蓋 {dec.get('foe_n', '?')}，上回合 {dec.get('last_atk') or '?'}）：當時 {old}　現在 {new}{mark}　"
                  f"距離機率 {dt.get('probs')} 預期受傷 {dt.get('threat', 0):.1f} 倒下 {dt.get('dead', 0):.2f}")
    print(f"\n共 {n} 個移動決策，{diff} 個和當時不同")


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    exact = "--exact" in argv
    runs = [Path(a) for a in argv if not a.startswith("--")]
    if not runs:
        runs = sorted(p.parent for p in (Path(__file__).resolve().parents[1] / "runs").glob("*/game.jsonl"))
    if "--move" in argv:
        return main_move(runs)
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
