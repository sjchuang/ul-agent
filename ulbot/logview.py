"""ulbot log：分析 runs/<時間>/game.jsonl。"""
from __future__ import annotations

import collections
import json
import sys
from datetime import datetime
from pathlib import Path

from .journal import read

from .paths import RUNS


def _runs() -> list[Path]:
    return sorted(p.parent for p in RUNS.glob("*/game.jsonl")) if RUNS.exists() else []


def _resolve(name: str | None) -> Path | None:
    if not name:
        rs = _runs()
        return rs[-1] if rs else None
    p = Path(name)
    if not p.exists():
        p = RUNS / name
    return p if (p / "game.jsonl").exists() else None


def _hm(t: float) -> str:
    return datetime.fromtimestamp(t).strftime("%H:%M:%S")


def _face(c) -> str:
    if not isinstance(c, dict):
        return str(c)
    f = lambda x: f"{x[0]}{x[1]}" if x else ""
    return (c.get("event") or "") + f(c.get("up")) + (f"/{f(c.get('down'))}" if c.get("down") else "")


def _plays(ps) -> str:
    out = []
    for p in ps or []:
        if isinstance(p, list) and len(p) == 2:
            c, flip = p
            out.append(_face(c) + ("(翻)" if flip else ""))
    return " ".join(out)


def list_runs():
    rs = _runs()
    if not rs:
        print("還沒有任何紀錄（runs/*/game.jsonl）")
        return 0
    print(f"{'紀錄':<24}{'模式':<8}{'事件':>6}{'任務':>6}{'通關':>6}{'核對不一致':>10}")
    for r in rs:
        ev = read(r / "game.jsonl")
        mode = next((e.get("mode") for e in ev if e["kind"] == "session"), "?")
        q = [e for e in ev if e["kind"] == "quest" and e.get("event") in ("start", "resume")]
        cl = [e for e in ev if e["kind"] == "quest" and e.get("result") == "clear"]
        bad = sum(1 for e in ev if e["kind"] == "check" and not e.get("ok"))
        print(f"{r.name:<24}{mode:<8}{len(ev):>6}{len(q):>6}{len(cl):>6}{bad:>10}")
    return 0


def summary(run: Path):
    ev = read(run / "game.jsonl")
    if not ev:
        print(f"{run} 沒有事件")
        return 0
    kinds = collections.Counter(e["kind"] for e in ev)
    t0, t1 = ev[0]["t"], ev[-1]["t"]
    sess = [e for e in ev if e["kind"] == "session"]
    mode = sess[0].get("mode") if sess else "?"
    print(f"紀錄：{run}")
    print(f"模式：{mode}　時間：{_hm(t0)} – {_hm(t1)}（{(t1 - t0) / 60:.1f} 分鐘）　事件：{dict(kinds)}")
    if sess and sess[0].get("version"):
        v = sess[0]["version"]
        print(f"版本：{v.get('version')}（{v.get('commit')}，{v.get('date')}{'，含未提交的修改' if v.get('dirty') else ''}）")
    if sess and sess[0].get("deck"):
        print(f"隊伍：{sess[0].get('deck')} {sess[0].get('party')}　開始時行動力 {sess[0].get('ap')}")

    # 任務
    qs = [e for e in ev if e["kind"] in ("quest", "search")]
    if qs:
        print("\n任務：")
        for e in qs:
            if e["kind"] == "search":
                res = {"found": "找到任務", "searching": "還在搜索中", "error": "失敗", "none": "沒有反應"}.get(e.get("result"), e.get("result"))
                print(f"  {_hm(e['t'])} 搜索 {e.get('name') or ''}（進度 {e.get('progress')} / {e.get('goal')}，"
                      f"花費行動力 {e.get('cost')}，剩 {e.get('ap')}）：{res}")
            elif e.get("event") in ("start", "resume"):
                print(f"  {_hm(e['t'])} {'開始' if e['event'] == 'start' else '接續'} {e.get('name') or ''}"
                      f"（quest {e.get('quest_id')}，行動力 {e.get('ap')}）")
            else:
                print(f"  {_hm(e['t'])} 結束：{e.get('result')}")
    nq = [e for e in ev if e["kind"] == "note" and e.get("what") == "no_quest"]
    if nq:
        print(f"  停止原因：{nq[-1].get('reason')}")

    # 戰鬥：每個決策點
    states = [e for e in ev if e["kind"] == "state"]
    decs = [e for e in ev if e["kind"] == "decision"]
    by_phase = collections.Counter(e.get("phase") for e in decs)
    print(f"\n決策：{dict(by_phase)}　狀態快照：{len(states)}")
    feats = collections.Counter()
    for e in decs:
        for f in e.get("feats") or []:
            feats[f] += 1
    if feats:
        print("  宣告的技能：" + "、".join(f"{k}×{v}" for k, v in feats.most_common()))
    moves = collections.Counter((e.get("choice") or {}).get("kind") or "?" for e in decs if e.get("phase") == "move")
    mdir = collections.Counter((e.get("choice") or {}).get("dir") for e in decs
                               if e.get("phase") == "move" and (e.get("choice") or {}).get("kind") == "move")
    if moves:
        print(f"  移動階段：{dict(moves)}　方向：{dict(mdir)}")
    retr = sum(1 for e in decs if e.get("phase") == "move_retract")
    if retr:
        print(f"  收回移動牌：{retr} 次")

    # 核對
    checks = [e for e in ev if e["kind"] == "check"]
    if checks:
        bad = [e for e in checks if not e.get("ok")]
        print(f"\n核對：{len(checks)} 次，不一致 {len(bad)} 次")
        for e in bad:
            print(f"  {_hm(e['t'])} {e.get('phase')} 畫面 {e.get('screen')} / 沙盒 {e.get('sim')}　"
                  f"出牌 {_plays(e.get('plays'))} 技能 {e.get('feats')}")

    # HP 變化（依狀態快照）
    hp = []
    for e in states:
        gs = e.get("gs") or {}
        me = [c for c in gs.get("me") or [] if c]
        foe = [c for c in gs.get("foe") or [] if c]
        if me or foe:
            hp.append((e["t"], e.get("turn"), [c.get("hp") for c in me], [c.get("hp") for c in foe]))
    if hp:
        print(f"\nHP（第一筆 → 最後一筆）：我方 {hp[0][2]} → {hp[-1][2]}，對手 {hp[0][3]} → {hp[-1][3]}")

    # 問題
    notes = [e for e in ev if e["kind"] == "note" and e.get("what") != "no_quest"]
    errs = [e for e in decs if e.get("errors")]
    if notes or errs:
        print("\n問題：")
        for e in notes:
            print(f"  {_hm(e['t'])} {e.get('what')} {e.get('error') or e.get('left') or ''}")
        for e in errs:
            print(f"  {_hm(e['t'])} 引擎錯誤（{e.get('phase')}）：{e['errors'][:1]}")
    clicks = kinds.get("action", 0)
    if clicks:
        by = collections.Counter(e.get("by") for e in ev if e["kind"] == "action")
        print(f"\n點擊：{clicks} 次 {dict(by.most_common(8))}")
    print(f"\n原始事件：ulbot log {run.name} --events all（或指定種類，例如 --events decision,check）")
    return 0


def dump(run: Path, kinds: str):
    want = None if kinds in ("all", "") else set(kinds.split(","))
    for e in read(run / "game.jsonl"):
        if want is None or e["kind"] in want:
            sys.stdout.write(json.dumps(e, ensure_ascii=False) + "\n")
    return 0


def main(name: str | None, do_list: bool, events: str | None):
    if do_list:
        return list_runs()
    run = _resolve(name)
    if run is None:
        print("找不到紀錄（用 ulbot log --list 看有哪些）")
        return 1
    if events:
        return dump(run, events)
    return summary(run)
