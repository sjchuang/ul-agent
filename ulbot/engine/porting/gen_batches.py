"""把 chara_card.rb 的 CharaCardEvent 方法依原始碼區段切成翻譯批次。

輸出 ulbot/engine/porting/batches.json：
  [{"batch": 0, "lines": [起, 迄], "methods": [...], "feat_nos": [...], "passive_nos": [...],
    "state_nos": [...], "special_state_nos": [...], "skip": [...]}, ...]
行號為 1-based、含頭尾，對應 reference/Unlight/app/server/src/model/chara_card.rb。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RB = ROOT / "reference/Unlight/app/server/src/model/chara_card.rb"
OUT = Path(__file__).resolve().parent / "batches.json"
N_BATCH = 24

# 核心已實作（ulbot/engine/chara_card.py），代理不要重複翻譯
CORE_IMPLEMENTED = {
    "initialize", "init_feats_enable", "init_passives_enable", "reset_feats_enable", "reset_passives_enable",
    "finalize_event", "use_feat", "origin_feat?", "use_passive", "change_chara_card", "on_feat", "off_feat",
    "change_feat", "off_feat_all", "owner", "foe", "duel", "deck", "check_feat", "check_feat_core",
    "check_feat_bg", "get_enable_feats", "check_passive", "check_and_on_passive", "force_on_passive",
    "force_off_passive", "set_state", "set_state_raid", "use_end?", "get_active_status", "steal_deal",
    "discard", "regist_dice_attribute", "get_hps", "get_feats_list_as_for", "move_feat_forbidden?",
    "on_passive", "off_passive", "on_buff", "off_buff", "update_buff", "update_feat_condition",
    "on_transform", "off_transform", "on_lost_in_the_fog", "off_lost_in_the_fog", "in_the_fog", "open_trap",
    "on_rage_against", "update_cat_state", "stuffed_toys_set", "get_feat_nos",
}


def main():
    from ulbot.engine.events import RULES
    from ulbot.engine.generated import rules as R

    src = RB.read_text(encoding="utf-8").split("\n")
    start = next(i for i, l in enumerate(src) if l.startswith("  class CharaCardEvent"))
    defs = []
    for i in range(start, len(src)):
        m = re.match(r"    def (\S+?)(\(|$| )", src[i])
        if m:
            defs.append((i, m.group(1)))
    secs = [i for i in range(start, len(src) - 2)
            if src[i].strip() == "# ------------------" and src[i + 2].strip() == "# ------------------"]
    cuts = [start] + secs
    # 依方法數平均切，但只能切在區段開頭
    per = len(defs) / N_BATCH
    bounds = [start]
    count = 0
    di = 0
    for s in secs:
        while di < len(defs) and defs[di][0] < s:
            di += 1
            count += 1
        if count >= per * len(bounds):
            bounds.append(s)
    bounds.append(len(src))
    bounds = sorted(set(bounds))

    # func 名稱 → 哪些 feat/passive/state 用到
    owners: dict[str, list] = {}
    for kind, table in (("feat", R.CHARA_FEAT_EVENT_NO), ("passive", R.CHARA_PASSIVE_SKILL_EVENT_NO),
                        ("state", R.CHARA_STATE_EVENT_NO), ("special_state", R.CHARA_SPECIAL_STATE_EVENT_NO),
                        ("other", R.CHARA_OTHER_EVENT_NO)):
        for no, names in enumerate(table):
            for g in names:
                owners.setdefault(RULES[g].func, []).append((kind, no))

    batches = []
    for b in range(len(bounds) - 1):
        lo, hi = bounds[b], bounds[b + 1]
        meths = [n for i, n in defs if lo <= i < hi]
        tags = {"feat": set(), "passive": set(), "state": set(), "special_state": set(), "other": set()}
        for n in meths:
            for kind, no in owners.get(n, []):
                tags[kind].add(no)
        batches.append({
            "batch": b, "lines": [lo + 1, hi],
            "methods": [n for n in meths if n not in CORE_IMPLEMENTED],
            "skip": [n for n in meths if n in CORE_IMPLEMENTED],
            "feat_nos": sorted(tags["feat"]), "passive_nos": sorted(tags["passive"]),
            "state_nos": sorted(tags["state"]), "special_state_nos": sorted(tags["special_state"]),
            "other_nos": sorted(tags["other"]),
        })
    OUT.write_text(json.dumps(batches, ensure_ascii=False, indent=1), encoding="utf-8")
    for b in batches:
        print(b["batch"], b["lines"], len(b["methods"]), "feats", len(b["feat_nos"]), "passives",
              len(b["passive_nos"]), "states", len(b["state_nos"]) + len(b["special_state_nos"]))


if __name__ == "__main__":
    main()
