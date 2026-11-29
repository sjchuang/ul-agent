"""原版資料表（data/csv/ja/*.csv）的通用存取，對應 Sequel model 的 Model[id] 查詢。"""
from __future__ import annotations

import re

import csv
import json
from functools import lru_cache
from pathlib import Path

CSV_DIR = Path(__file__).resolve().parents[2] / "reference/Unlight/app/server/data/csv/ja"
GEN = Path(__file__).resolve().parent / "generated"


REVIVE_DIR = Path(__file__).resolve().parents[2] / "data" / "revive"
# True：改用 Revive 版（實際營運中的遊戲）的資料 —— 角色卡數值、技能組合、技能條件與 pow。
# 預設 False = 原版開源資料（與 Ruby 對照測試一致）。實戰用的沙盒（ulbot/ui/sim.py）會開啟。
USE_REVIVE = False


def use_revive(on: bool = True):
    global USE_REVIVE
    if USE_REVIVE == on:
        return
    USE_REVIVE = on
    for fn in (table, feat_inventories, passive_inventories, feat_conditions, _cond_fn, _revive, _revive_new_feats):
        fn.cache_clear()


@lru_cache(maxsize=None)
def _revive(name: str):
    p = REVIVE_DIR / f"{name}.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def _conv(v: str):
    if v is None or v == "":
        return None
    try:
        return int(v)
    except ValueError:
        try:
            return float(v)
        except ValueError:
            return v


class Row(dict):
    """可用屬性存取的資料列：row.hp、row["hp"] 皆可。"""

    def __getattr__(self, k):
        try:
            return self[k]
        except KeyError:
            raise AttributeError(k)


@lru_cache(maxsize=None)
def _revive_new_feats() -> dict[int, dict]:
    """原版資料沒有、Revive 新增的技能（generated/feat_conditions_revive.json 裡帶 "new" 的項目）。

    由 porting/revive_conditions.py 產生；feat_no 的對應與效果實作在 ported/ext_revive.py。
    """
    p = GEN / "feat_conditions_revive.json"
    if not p.exists():
        return {}
    return {int(k): v for k, v in json.loads(p.read_text(encoding="utf-8")).items() if v.get("new")}


_PHASE_TAG = {":attack == phase": "攻撃", ":deffence == phase": "防御", ":move == phase": "移動"}


def _revive_extend(name: str, rows: dict[int, Row]):
    """Revive 模式：補上原版資料表沒有的列（新技能、新角色卡、新角色）。欄位比照原版 CSV，沒有的填 None。"""
    blank = dict.fromkeys(next(iter(rows.values())), None) if rows else {}
    if name == "Feats":
        new = _revive_new_feats()
        for f in _revive("Feats"):
            v = new.get(f["id"])
            if v is None or f["id"] in rows:
                continue
            # caption 開頭的 [階段:條件] 是原版的格式（get_feats_list_as_for 等靠它判斷技能屬於哪個階段）
            cap = f"[{_PHASE_TAG[v['phase']]}:__CONDITION__]" + (f.get("caption_tcn") or "").replace("\n", ",")
            rows[f["id"]] = Row(blank, id=f["id"], name=f.get("name_tcn"), feat_no=v["feat_no"], pow=v["pow"],
                                dice_attribute=v.get("dice_attribute") or None, effect_image=f.get("effect_image"),
                                caption=cap, condition=v["cond"], name_tcn=f.get("name_tcn"), caption_tcn=cap)
    elif name == "CharaCards":
        charas = _revive("Characters") or {}
        cards = _revive("CharaCards")
        ids = {c["id"] for c in cards}
        for c in cards:
            if c["id"] in rows:
                continue
            ch = charas.get(c.get("chara")) or {}
            nxt = next((n["id"] for n in c.get("next") or [] if n.get("id") in ids), None)
            rows[c["id"]] = Row(blank, id=c["id"], name=ch.get("name_tcn") or c.get("chara"),
                                ab_name=ch.get("name_another"), level=c["level"], hp=c["hp"], ap=c["atk"], dp=c["def"],
                                rarity=c["rarity"], deck_cost=c.get("cost"), charactor_id=ch.get("id") or 0,
                                next_id=nxt, kind=c.get("kind") or 0, name_tcn=ch.get("name_tcn"),
                                ab_name_tcn=ch.get("name_another"), caption_tcn=ch.get("info_tcn"))
    elif name == "Charactors":
        for ch in (_revive("Characters") or {}).values():
            if ch.get("id") and ch["id"] not in rows:
                rows[ch["id"]] = Row(blank, id=ch["id"], name=ch.get("name_tcn"), name_tcn=ch.get("name_tcn"),
                                     chara_attribute=",".join(ch.get("chara_attribute") or []) or None)


@lru_cache(maxsize=None)
def table(name: str) -> dict[int, Row]:
    with open(CSV_DIR / f"{name}.csv", encoding="utf-8") as f:
        rows = {int(r["id"]): Row({k: _conv(v) for k, v in r.items()}) for r in csv.DictReader(f)}
    if USE_REVIVE and name in ("Feats", "CharaCards", "Charactors"):
        _revive_extend(name, rows)
    if USE_REVIVE and name == "CharaCards":
        for c in _revive("CharaCards"):
            r = rows.get(c["id"])
            if r is not None:
                r["hp"], r["ap"], r["dp"] = c["hp"], c["atk"], c["def"]
    if USE_REVIVE and name == "PassiveSkills":
        # Revive 版的被動 pow 與原版沒有的被動（目前只有 id 152，passive_skill_no 32）
        for p in _revive("PassiveSkills"):
            r = rows.get(p["id"])
            if r is None:
                rows[p["id"]] = Row(id=p["id"], name=p.get("name_tcn"), passive_skill_no=p["passive_skill_no"],
                                    pow=p["pow"], caption_tcn=p.get("info_tcn"), name_tcn=p.get("name_tcn"))
            elif r["passive_skill_no"] == p["passive_skill_no"]:
                r["pow"] = p["pow"]
    return rows


def get(name: str, id_: int) -> Row | None:
    return table(name).get(int(id_)) if id_ is not None else None


@lru_cache(maxsize=None)
def feat_inventories() -> dict[int, list[int]]:
    """chara_card_id → [feat_id]（依 FeatInventories 的 id 順序）。"""
    out: dict[int, list[int]] = {}
    for r in sorted(table("FeatInventories").values(), key=lambda r: r.id):
        out.setdefault(r.chara_card_id, []).append(r.feat_id)
    if USE_REVIVE:
        feats = table("Feats")
        for c in _revive("CharaCards"):
            if c["id"] in table("CharaCards"):
                out[c["id"]] = [f for f in c.get("skill") or [] if f in feats]
    return out


@lru_cache(maxsize=None)
def passive_inventories() -> dict[int, list[int]]:
    out: dict[int, list[int]] = {}
    for r in sorted(table("PassiveSkillInventories").values(), key=lambda r: r.id):
        out.setdefault(r.chara_card_id, []).append(r.passive_skill_id)
    if USE_REVIVE:
        ps = table("PassiveSkills")
        for c in _revive("CharaCards"):
            if c["id"] in table("CharaCards"):
                out[c["id"]] = [x for x in c.get("passive") or [] if x in ps]
    return out


@lru_cache(maxsize=None)
def feat_conditions() -> dict[int, dict]:
    """原版 Feat.condition_check_gen 輸出的條件式（oracle/dump_conditions.rb 產生）。"""
    d = json.loads((GEN / "feat_conditions.json").read_text(encoding="utf-8"))
    out = {int(k): v for k, v in d.items()}
    p = GEN / "feat_conditions_revive.json"
    if USE_REVIVE and p.exists():
        for k, v in json.loads(p.read_text(encoding="utf-8")).items():
            if int(k) in out:
                out[int(k)] = dict(out[int(k)], **{x: v[x] for x in ("cond", "code", "pow") if x in v})
            elif v.get("new"):                  # 原版沒有的技能（Revive 新增）：整筆加入，欄位與原版項目相同
                out[int(k)] = {x: v[x] for x in ("feat_no", "pow", "cond", "code", "phase", "dice_attribute")}
        # 技能效果重審時補上的 pow（每個 ported 檔一份：porting/revive_audit/pow_bNN.json = {feat_id: pow}）
        for q in sorted((GEN.parent / "porting" / "revive_audit").glob("pow_*.json")):
            for k, v in json.loads(q.read_text(encoding="utf-8")).items():
                if int(k) in out:
                    out[int(k)] = dict(out[int(k)], pow=int(v))
    return out


class Feat:
    """對應 Unlight::Feat 的類別方法。"""

    @staticmethod
    def pow(fid: int) -> int:
        return feat_conditions()[fid]["pow"]

    @staticmethod
    def feat_no(fid: int) -> int:
        return feat_conditions()[fid]["feat_no"]

    @staticmethod
    def dice_attribute(fid: int) -> list[str]:
        return (feat_conditions()[fid].get("dice_attribute") or "").split(",")

    @staticmethod
    def check_feat(fid: int, owner, range_free: bool = False) -> bool:
        return _cond_fn(fid)(owner, range_free)

    @staticmethod
    def phase(fid: int) -> str | None:
        p = feat_conditions()[fid]["phase"]
        for k in ("attack", "deffence", "move"):
            if f":{k} ==" in p:
                return k
        return None


@lru_cache(maxsize=None)
def _cond_fn(fid: int):
    from .card import ARW, BLNK, DEF, EVT, FCS, MOVE, SPC, SWD
    code = feat_conditions()[fid]["code"] or "True"
    py = (code.replace("&&", " and ").replace("||", " or ").replace("!(", " not (")
          .replace("ActionCard::", "").replace("true", "True").replace("false", "False"))
    py = re.sub(r"owner\.table_count(?!\()", "owner.table_count()", py)     # W*n 條件：Ruby 省略括號的方法呼叫
    ns = {"SWD": SWD, "ARW": ARW, "DEF": DEF, "MOVE": MOVE, "SPC": SPC, "EVT": EVT, "FCS": FCS, "BLNK": BLNK}
    return eval(f"lambda owner, range_free: bool({py})", ns)


class PassiveSkill:
    @staticmethod
    def pow(pid: int) -> int:
        return get("PassiveSkills", pid).pow

    @staticmethod
    def passive_skill_no(pid: int) -> int:
        return get("PassiveSkills", pid).passive_skill_no


class Charactor:
    @staticmethod
    def attribute(cid: int) -> list[str]:
        r = get("Charactors", cid)
        a = (r.get("chara_attribute") if r else None) or ""
        return [x for x in str(a).split(",") if x]
