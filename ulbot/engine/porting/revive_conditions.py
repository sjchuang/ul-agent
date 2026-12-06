"""Revive 版（實際營運中的遊戲）的技能發動條件與原版開源資料不同（約兩成技能被調整過）。

data/revive/Feats.json 是遊戲用戶端內建的技能表（gamestate 從 game.cache.json 讀出後存檔）。
這支工具把其中的 require / distance 轉成原版的條件字串，用原版的 Feat.condition_check_gen 重新產生判斷式，
寫到 generated/feat_conditions_revive.json（只含與原版不同的技能）。db.USE_REVIVE = True 時引擎會套用。
原版資料沒有的技能（Revive 新增，對應表在 ported/ext_revive.py）也走同一套流程，輸出成帶 "new": true 的完整項目。

    python3 -m ulbot.engine.porting.revive_conditions

與原版的差異驗證（Ruby 對照測試）一律用原版資料，不受影響。
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .. import db

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "data" / "revive" / "Feats.json"
OUT = Path(__file__).resolve().parents[1] / "generated" / "feat_conditions_revive.json"
TYPES = "SADME"          # 0 劍 1 槍 2 盾 3 移 4 特；5 = 任意（W）

# 實戰紀錄證明遊戲資料的條件和實際行為不同的技能：feat id → 條件（優先於遊戲資料）。
OBSERVED = {
    # 白疆兎的毒胞子（ATK+3）：資料寫 S1（要一張劍 1），但近距離出劍沒有劍 1 時 7 次有 6 次照樣 ATK+3；
    # 有劍 1 的 4 次全都發動（runs/20261203–20261206 的防守核對，見 tests/test_sim.py）。
    127: "S:S1+",
}


def game_items(feat: dict) -> list[str] | None:
    """遊戲的 require → 原版寫法的項目清單；有不認得的形式就回傳 None。"""
    items, wild_n = [], 0
    for r in feat["require"]:
        t, q, num = r["type"], r["quantity"], r["num"]
        if t == 5:
            if num == 0 and q == 0:
                continue                         # 沒有條件
            if num == 0 and q == 1:
                wild_n += 1                      # 任意一張牌
                continue
            if num == 1:
                items.append(f"W{q}")
                continue
            if num == 0:
                items.append(f"W{q}+")           # 任意種類、數值 q 以上的牌 1 張（Revive 新增的形式，見 oracle/gen_conditions.rb）
                continue
            return None
        if isinstance(t, list):
            if num != 0:
                return None
            items.append("[" + "".join(TYPES[i] for i in t) + f"]{q}+")
            continue
        items.append(f"{TYPES[t]}{q}" + {0: "+", 1: "", 2: "-"}[num])
    if wild_n:
        items.append(f"W*{wild_n}")
    return items


def canon(dist: str, items: list[str]):
    out = []
    for it in items:
        it = it.strip()
        if not it:
            continue
        m = re.match(r"(.+?)\*(\d+)$", it)
        if m and not m.group(1).endswith("W"):
            out += [m.group(1)] * int(m.group(2))
        elif m:
            out.append(f"W*{m.group(2)}")
        else:
            out.append(it)
    return "".join(sorted(set(dist), key="LMS".index)), tuple(sorted(out))


def to_cond(dist: str, items: list[str]) -> str:
    merged, seen = [], {}
    for it in items:
        seen[it] = seen.get(it, 0) + 1
    for it, n in seen.items():
        exact = re.fullmatch(r"[A-Z]\d+", it) is not None
        merged.append(f"{it}*{n}" if (n > 1 and exact) else ",".join([it] * n))
    return dist + ":" + ",".join(merged)


def build() -> tuple[dict, list]:
    feats = json.loads(SRC.read_text(encoding="utf-8"))
    base = db.feat_conditions()
    over, skipped = {}, []
    for f in feats:
        fid = f["id"]
        if fid not in base:
            continue
        orig = base[fid]["cond"] or ""
        if ":" not in orig:
            continue
        od, oi = orig.split(":", 1)
        if fid in OBSERVED:
            if OBSERVED[fid] != orig:
                over[fid] = OBSERVED[fid]
            continue
        items = game_items(f)
        dist = "".join("SML"[d] for d in f["distance"])
        dist = "".join(sorted(dist, key="LMS".index))
        if items is None:
            skipped.append((fid, f["name_tcn"], orig, f["require"]))
            continue
        if canon(od, oi.split(",")) == canon(dist, items):
            continue
        over[fid] = to_cond(dist, items)
    return over, skipped


PHASES = (":attack == phase", ":deffence == phase", ":move == phase")      # 遊戲的 phase 0/1/2


def build_new() -> tuple[dict, list]:
    """原版資料沒有的技能（Revive 新增）：feat id → 與 generated/feat_conditions.json 同格式的項目（code 之後由 Ruby 補上）。

    feat_no / pow 的對應表在 ported/ext_revive.py（REVIVE_NEW_FEATS）；效果與原版某技能相同的直接沿用那個 feat_no。
    """
    from ..ported.ext_revive import REVIVE_NEW_FEATS
    feats = {f["id"]: f for f in json.loads(SRC.read_text(encoding="utf-8"))}
    base = db.feat_conditions()
    out, skipped = {}, []
    for fid, (feat_no, pw, like) in sorted(REVIVE_NEW_FEATS.items()):
        f = feats.get(fid)
        if f is None or fid in base:
            skipped.append((fid, "遊戲資料沒有這個技能" if f is None else "原版已有這個 id"))
            continue
        items = game_items(f)
        if items is None:
            skipped.append((fid, f["name_tcn"], "", f["require"]))
            continue
        dist = "".join(sorted(("SML"[d] for d in f["distance"]), key="LMS".index))
        out[fid] = {"new": True, "feat_no": feat_no, "pow": pw, "cond": to_cond(dist, items), "code": None,
                    "phase": PHASES[f["phase"]], "dice_attribute": base[like]["dice_attribute"] if like else ""}
    return out, skipped


def build_pow() -> dict:
    """開頭是「ATK+N / DEF+N」的技能：遊戲說明上的 N 與原版 pow 不同就覆寫（只處理原版說明同樣以 ATK+pow / DEF+pow 開頭的）。"""
    feats = json.loads(SRC.read_text(encoding="utf-8"))
    base = db.feat_conditions()
    out = {}
    for f in feats:
        r = db.get("Feats", f["id"])
        if r is None or f["id"] not in base:
            continue
        m = re.search(r"\](ATK|DEF)\+__POW__", r.caption or "")
        g = re.match(r"(ATK|DEF)\+(\d+)(?![\d×xX*])", f["caption_tcn"] or "")
        if m and g and m.group(1) == g.group(1) and int(g.group(2)) != base[f["id"]]["pow"]:
            out[f["id"]] = int(g.group(2))
    return out


def main():
    assert not db.USE_REVIVE
    over, skipped = build()
    pows = build_pow()
    new, new_skipped = build_new()
    req = {str(k): v for k, v in over.items()}
    req.update({str(k): {"cond": v["cond"], "feat_no": v["feat_no"]} for k, v in new.items()})
    p = subprocess.run(["ruby", "-W0", "gen_conditions.rb"], input=json.dumps(req),
                       capture_output=True, text=True, cwd=ROOT / "oracle")
    if p.returncode != 0:
        raise SystemExit(p.stderr[-3000:])
    codes = json.loads(p.stdout)
    base = db.feat_conditions()
    out, bad = {}, []
    for fid, cond in over.items():
        code = codes.get(str(fid))
        if not code or code.startswith("ERROR"):
            bad.append((fid, cond, code))
            continue
        out[str(fid)] = {"cond": cond, "code": code, "cond_orig": base[fid]["cond"]}
    for fid, pw in pows.items():
        out.setdefault(str(fid), {"cond_orig": base[fid]["cond"]}).update(pow=pw, pow_orig=base[fid]["pow"])
    for fid, v in new.items():
        code = codes.get(str(fid))
        if code is None or code.startswith("ERROR"):
            bad.append((fid, v["cond"], code))
            continue
        out[str(fid)] = dict(v, code=code)
    skipped = skipped + new_skipped
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"pow 覆寫 {len(pows)} 個；新增技能 {len(new)} 個；覆寫 {len(over)} 個技能的條件 → {OUT.name}；無法轉換 {len(skipped)}；產生失敗 {len(bad)}")
    for x in skipped + bad:
        print("  略過", x)


if __name__ == "__main__":
    main()
