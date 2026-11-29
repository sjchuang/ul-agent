"""PvE 對戰測試：同一支玩家隊伍分別用「決策引擎」和「原版 CPU AI」去打同一批怪物。

用法：
  python3 -m ulbot.bench                      # 預設隊伍、隨機 100 隻怪物、每隻 5 場
  python3 -m ulbot.bench --party 5,10,15 --monsters 200 --games 3
  python3 -m ulbot.bench --replay 101 --seed 1  # 印出一場對戰的詳細紀錄
"""
from __future__ import annotations

import argparse
import random
import time

from .cpu import CpuAgent
from .data import chara_cards, cpu_monsters
from .game import Game
from .solver import SolverAgent


def default_party() -> list[int]:
    """各角色 Lv3 的一般卡，挑前三位角色。"""
    cc = chara_cards()
    out = []
    for c in sorted(cc.values(), key=lambda c: c.id):
        if c.kind == 0 and c.level == 3 and c.charactor_id not in {cc[i].charactor_id for i in out}:
            out.append(c.id)
        if len(out) == 3:
            break
    return out


def monster_pool(ranks: set[int] | None = None):
    cc = chara_cards()
    out = []
    for m in cpu_monsters().values():
        ids = [i for i in m.chara_card_ids if i in cc]
        if ids and (ranks is None or m.ai_rank in ranks):
            out.append((m, [cc[i] for i in ids]))
    return out


USE_EVENTS = True


def play(party, monster, foe_charas, agent, seed, log=False):
    g = Game(party, foe_charas, (agent, CpuAgent(monster.ai_rank)), seed=seed, log=log,
             events1=monster.event_card_ids, use_events=USE_EVENTS)
    r = g.run()
    return r, g


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--party", default=None, help="玩家角色卡 id，逗號分隔")
    ap.add_argument("--monsters", type=int, default=100)
    ap.add_argument("--games", type=int, default=5)
    ap.add_argument("--samples", type=int, default=24)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--replay", type=int, default=None, help="印出指定怪物 id 的一場對戰紀錄")
    ap.add_argument("--no-events", action="store_true", help="關閉事件卡")
    args = ap.parse_args()
    global USE_EVENTS
    USE_EVENTS = not args.no_events

    cc = chara_cards()
    party = [cc[int(x)] for x in args.party.split(",")] if args.party else [cc[i] for i in default_party()]
    print("玩家隊伍：", " / ".join(str(c) for c in party))

    if args.replay is not None:
        m = cpu_monsters()[args.replay]
        foes = [cc[i] for i in m.chara_card_ids]
        print("對手：", m.name, " / ".join(str(c) for c in foes), "rank", m.ai_rank)
        r, g = play(party, m, foes, SolverAgent(args.samples, m.ai_rank, seed=args.seed), args.seed, log=True)
        print("\n".join(g.lines))
        print("結果：", {0: "勝", 1: "敗", None: "平"}[r.winner], r.hp)
        return

    rng = random.Random(args.seed)
    pool = monster_pool()
    picks = rng.sample(pool, min(args.monsters, len(pool)))
    stats = {"solver": [0, 0, 0, 0.0], "nochg": [0, 0, 0, 0.0], "cpu": [0, 0, 0, 0.0]}  # 勝, 敗, 平, 剩餘 HP 總和
    t0 = time.time()
    for mi, (m, foes) in enumerate(picks):
        for gi in range(args.games):
            seed = args.seed * 100003 + mi * 101 + gi
            for name, agent in (("solver", SolverAgent(args.samples, m.ai_rank, seed=seed)),
                                ("nochg", SolverAgent(args.samples, m.ai_rank, seed=seed, allow_change=False)),
                                ("cpu", CpuAgent(10))):
                r, _ = play(party, m, foes, agent, seed)
                s = stats[name]
                s[{0: 0, 1: 1, None: 2}[r.winner]] += 1
                s[3] += sum(r.hp[0])
    n = len(picks) * args.games
    print(f"{len(picks)} 隻怪物 × {args.games} 場 = {n} 場，耗時 {time.time() - t0:.1f}s")
    for name, (w, l, d, hp) in stats.items():
        label = {"solver": "決策引擎", "nochg": "引擎(不主動換角)", "cpu": "原版CPU"}[name]
        print(f"  {label:10s} 勝 {w / n:6.1%}  敗 {l / n:6.1%}  平 {d / n:6.1%}  平均剩餘 HP {hp / n:.2f}")


if __name__ == "__main__":
    main()
