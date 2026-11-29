"""從原版 Ruby 原始碼自動產生：
- generated/rules.py：chara_card_event.rb 的所有 EventRule（hook 規則）與各註冊表
  （CHARA_FEAT_EVENT_NO / CHARA_PASSIVE_SKILL_EVENT_NO / CHARA_STATE_EVENT_NO /
    CHARA_SPECIAL_STATE_EVENT_NO / CHARA_OTHER_EVENT_NO）
- generated/consts.py：常數（FEAT_*, PASSIVE_*, STATE_*, 其他簡單數值常數）

用法：python3 -m ulbot.engine.gen_from_ruby
"""
from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "reference/Unlight/app/server/src"
OUT = Path(__file__).resolve().parent / "generated"


def snake(name: str) -> str:
    s = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return re.sub(r"([a-z\d])([A-Z])", r"\1_\2", s).lower()


def parse_rules(text: str) -> list[dict]:
    out = []
    for m in re.finditer(r"^\s*class (\w+) < EventRule\n(.*?)^\s*end\s*$", text, re.S | re.M):
        cls, body = m.group(1), m.group(2)
        r = {"name": snake(cls), "func": None, "kind": "instant", "obj": None, "hook": None,
             "priority": 0, "goal": []}
        fm = re.search(r"^\s*func\s+:(\w+[?!]?)", body, re.M)
        if fm:
            r["func"] = fm.group(1)
        tm = re.search(r"^\s*type\s+(.*)$", body, re.M)
        if tm:
            t = tm.group(1)
            k = re.search(r":type\s*=>\s*:(\w+)", t)
            o = re.search(r':obj\s*=>\s*"(\w+)"', t)
            h = re.search(r":hook\s*=>\s*:(\w+[?!]?)", t)
            p = re.search(r":priority\s*=>\s*(-?\d+)", t)
            r["kind"] = k.group(1) if k else "instant"
            r["obj"] = o.group(1) if o else None
            r["hook"] = h.group(1) if h else None
            r["priority"] = int(p.group(1)) if p else 0
        for gm in re.finditer(r"^\s*goal\s+(.*)$", body, re.M):
            pairs = re.findall(r'\["(\w+)",\s*:(\w+[?!]?)\]', gm.group(1))
            if pairs:
                r["goal"].append(pairs)
        out.append(r)
    return out


def parse_symbol_table(text: str, const: str) -> list[list[str]]:
    """CONST =[ nil, [ :a_event, :b_event ], # 1 ... ] → 以索引對應的事件名稱清單。"""
    m = re.search(const + r"\s*=\s*\[", text)
    if not m:
        return []
    i, depth = m.end(), 1
    start = i
    while depth:
        c = text[i]
        if c == "[":
            depth += 1
        elif c == "]":
            depth -= 1
        i += 1
    body = re.sub(r"#[^\n]*", "", text[start:i - 1])
    # 頂層元素：nil 或 [ ... ]
    items, j = [], 0
    while j < len(body):
        c = body[j]
        if body.startswith("nil", j):
            items.append([])
            j += 3
        elif c == "[":
            k = body.index("]", j)
            items.append(re.findall(r":(\w+)", body[j:k]))
            j = k + 1
        else:
            j += 1
    return items


def parse_consts(paths: list[Path]) -> dict[str, object]:
    consts: dict[str, object] = {}
    multi = re.compile(r"^\s*([A-Z][A-Z0-9_]*(?:\s*,\s*[A-Z][A-Z0-9_]*\s*,?\s*\n?\s*)+)=\s*\((-?\d+)\.\.(-?\d+)\)\.to_a", re.M)
    single = re.compile(r"^\s*([A-Z][A-Z0-9_]*)\s*=\s*(-?\d+)\s*(?:#.*)?$", re.M)
    for p in paths:
        t = p.read_text(encoding="utf-8")
        # 多行的 A, B,\n C = (1..N).to_a
        for m in re.finditer(r"((?:[A-Z][A-Z0-9_]*\s*,\s*)+[A-Z][A-Z0-9_]*)\s*=\s*\((-?\d+)\.\.(-?\d+)\)\.to_a", t):
            names = [x.strip() for x in m.group(1).replace("\n", " ").split(",") if x.strip()]
            lo = int(m.group(2))
            for k, n in enumerate(names):
                consts.setdefault(n, lo + k)
        for m in single.finditer(t):
            consts.setdefault(m.group(1), int(m.group(2)))
        # 簡單的整數陣列常數
        for m in re.finditer(r"^\s*([A-Z][A-Z0-9_]*)\s*=\s*\[([-\d,\s]*)\]", t, re.M):
            vals = [int(x) for x in m.group(2).split(",") if x.strip()]
            consts.setdefault(m.group(1), vals)
    return consts


def main():
    OUT.mkdir(exist_ok=True)
    cce = (SRC / "rule/event/chara_card_event.rb").read_text(encoding="utf-8")
    rules = parse_rules(cce)
    tables = {k: parse_symbol_table(cce, k) for k in
              ["CHARA_FEAT_EVENT_NO", "CHARA_PASSIVE_SKILL_EVENT_NO", "CHARA_STATE_EVENT_NO",
               "CHARA_SPECIAL_STATE_EVENT_NO", "CHARA_OTHER_EVENT_NO"]}
    lines = ['"""自動產生，請勿手動修改（python3 -m ulbot.engine.gen_from_ruby）。"""',
             "from ..events import RULES, Rule", "", "_R = ["]
    for r in rules:
        lines.append(f"    ({r['name']!r}, {r['func']!r}, {r['kind']!r}, {r['obj']!r}, {r['hook']!r}, "
                     f"{r['priority']}, {r['goal']!r}),")
    lines += ["]", "for _n, _f, _k, _o, _h, _p, _g in _R:",
              "    RULES[_n] = Rule(_n, _f, _k, _o, _h, _p, [list(map(tuple, g)) for g in _g])", ""]
    for k, v in tables.items():
        lines.append(f"{k} = {v!r}")
    (OUT / "rules.py").write_text("\n".join(lines) + "\n", encoding="utf-8")

    consts = parse_consts([SRC / "model/chara_card.rb", SRC / "constants/constants.rb",
                           SRC / "constants/common_constants.rb", SRC / "rule/entrant.rb",
                           SRC / "rule/event/chara_card_event.rb", SRC / "model/action_card.rb"])
    cl = ['"""自動產生的常數，請勿手動修改。"""']
    for k in sorted(consts):
        cl.append(f"{k} = {consts[k]!r}")
    (OUT / "consts.py").write_text("\n".join(cl) + "\n", encoding="utf-8")
    (OUT / "__init__.py").write_text("", encoding="utf-8")
    print(f"rules: {len(rules)}  consts: {len(consts)}  "
          + "  ".join(f"{k}: {len(v)}" for k, v in tables.items()))


if __name__ == "__main__":
    main()
