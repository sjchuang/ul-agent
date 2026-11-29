"""用遊戲內建字型（SourceHanSerif）把候選名稱畫出來，與畫面上的文字比對，辨識角色與技能。

不需要 OCR：候選名稱全部來自資料（docs/chara_feats_tcn.csv），只要比哪個最像。
"""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
FONT = ROOT / "reference" / "fonts" / "SourceHanSerif-Bold.ttc"
CSV = ROOT / "docs" / "chara_feats_tcn.csv"

NAME_BOX = (58, 445, 140, 464)                       # 目前角色名稱（白字）
FEAT_BOXES = [(178, 442, 322, 462), (330, 442, 474, 462), (482, 442, 626, 462), (634, 442, 758, 462)]


@lru_cache(maxsize=4096)
def render(text: str, size: int) -> np.ndarray:
    # .ttc 內的字型索引：0=JP 1=KR 2=SC 3=TC（繁中字形）
    font = ImageFont.truetype(str(FONT), size, index=3)
    w, h = int(font.getlength(text)) + 4, size + 6
    img = Image.new("L", (w, h), 0)
    ImageDraw.Draw(img).text((2, 0), text, fill=255, font=font)
    a = np.array(img)
    ys, xs = np.where(a > 60)
    if len(xs) == 0:
        return np.zeros((2, 2), np.float32)
    return (a[ys.min():ys.max() + 1, xs.min():xs.max() + 1] / 255.0).astype(np.float32)


def text_mask(crop: np.ndarray) -> np.ndarray:
    """文字遮罩：白字或黃字（亮且與背景差異大）。暗底亮字。"""
    v = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)[..., 2].astype(np.float32)
    lo, hi = np.percentile(v, 20), v.max()
    if hi - lo < 50:
        return np.zeros(v.shape, np.float32)
    return np.clip((v - lo) / (hi - lo), 0, 1)


def score(mask: np.ndarray, text: str, sizes=(13, 14, 15, 16)) -> float:
    best = 0.0
    for s in sizes:
        t = render(text, s)
        if t.shape[0] > mask.shape[0] or t.shape[1] > mask.shape[1] or t.shape[0] < 4:
            continue
        r = cv2.matchTemplate(mask, t, cv2.TM_CCOEFF_NORMED)
        best = max(best, float(r.max()))
    return best


@lru_cache(maxsize=1)
def cards() -> dict[int, dict]:
    out: dict[int, dict] = {}
    with open(CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            cid = int(r["chara_card_id"])
            c = out.setdefault(cid, {"id": cid, "name": r["名稱"], "kind": int(r["kind"]), "lv": int(r["Lv"]),
                                     "hp": int(r["HP"]), "atk": int(r["ATK"]), "def": int(r["DEF"]), "feats": []})
            if r["技能"]:
                c["feats"].append(r["技能"])
    return out


def identify(im, hp_max: int | None = None, kinds=(0,)) -> dict | None:
    """辨識目前上場的我方角色卡：先比名稱，再用技能列（與最大 HP）在同名卡片中選出等級版本。"""
    x0, y0, x1, y1 = NAME_BOX
    nm = text_mask(im[y0:y1, x0:x1])
    names = sorted({c["name"] for c in cards().values() if c["kind"] in kinds})
    scored = sorted(((score(nm, n), n) for n in names), reverse=True)
    if not scored or scored[0][0] < 0.45:
        return None
    name = scored[0][1]
    fmasks = [text_mask(im[b[1]:b[3], b[0]:b[2]]) for b in FEAT_BOXES]
    # 卡片下方的 ATK / DEF 數字：同名同技能的不同等級版本靠它區分
    from . import digits

    def stat(x0, x1):
        t = digits.read(im[656:678, x0:x1], thr=170, max_sat=255)
        return int(t) if t.isdigit() else None
    atk, dfn = stat(70, 100), stat(134, 160)
    best, bs = None, -1.0
    for c in cards().values():
        if c["name"] != name or c["kind"] not in kinds:
            continue
        s = 0.0
        for i, m in enumerate(fmasks):
            if i < len(c["feats"]):
                s += score(m, c["feats"][i], sizes=(14, 15, 16))
            else:
                s += 0.5 if m.mean() < 0.08 else 0.0        # 沒有第 i 個技能：該格應該是空的
        if hp_max is not None and c["hp"] == hp_max:
            s += 0.3
        s += 0.4 * ((atk is not None and c["atk"] == atk) + (dfn is not None and c["def"] == dfn))
        if s > bs:
            best, bs = c, s
    return {"card": best, "name_score": scored[0][0], "feat_score": bs, "runner_up": scored[1] if len(scored) > 1 else None}


FOE_NAME_BOX = (28, 2, 108, 21)       # 左上敵方角色名稱（淺底深字）


def identify_foe(im, hp_max: int | None = None) -> dict | None:
    """辨識敵方目前角色：名稱比對後，在同名卡片中以最大 HP 選版本。"""
    x0, y0, x1, y1 = FOE_NAME_BOX
    crop = im[y0:y1, x0:x1]
    nm = text_mask(255 - crop)          # 深字 → 反相後當亮字處理
    names = sorted({c["name"] for c in cards().values()})
    scored = sorted(((score(nm, n, sizes=(12, 13, 14, 15)), n) for n in names), reverse=True)
    if not scored or scored[0][0] < 0.45:
        return None
    name = scored[0][1]
    cands = [c for c in cards().values() if c["name"] == name]
    cands.sort(key=lambda c: (c["kind"] == 0, 0 if (hp_max is not None and c["hp"] == hp_max) else 1, c["id"]))
    return {"card": cands[0], "name_score": scored[0][0], "runner_up": scored[1] if len(scored) > 1 else None}
