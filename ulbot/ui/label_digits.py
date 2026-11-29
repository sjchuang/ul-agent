"""從截圖收集白色數字片段並分群，輸出拼圖供人工標註。

1) .venv/bin/python -m ulbot.ui.label_digits collect <frames_dir> <out_dir>
   → out_dir/clusters.png（每格標號）+ clusters.pkl
2) .venv/bin/python -m ulbot.ui.label_digits save <out_dir> "0=1,1=2,2=x,..."
   → 寫入 ulbot/ui/templates/digits.npz（與既有樣板合併）
"""
from __future__ import annotations

import glob
import pickle
import sys
from pathlib import Path

import cv2
import numpy as np

from . import digits
from .layout import NUM_REGIONS, card_digit_crops, is_battle


def collect(frames: str, out: str):
    outp = Path(out)
    outp.mkdir(parents=True, exist_ok=True)
    vecs = []
    for f in sorted(glob.glob(f"{frames}/*.png")):
        im = cv2.imread(f)
        if not is_battle(im):
            continue
        crops = [im[y0:y1, x0:x1] for (x0, y0, x1, y1) in NUM_REGIONS.values()] + card_digit_crops(im)
        for c in crops:
            b = digits.binarize(c)
            for box in digits.components(b):
                vecs.append(digits.normalize(b, box))
    cl: list[list] = []
    for v in vecs:
        for c in cl:
            if np.abs(c[0] - v).mean() < 0.10:
                c[1] += 1
                break
        else:
            cl.append([v, 1])
    cl.sort(key=lambda c: -c[1])
    cl = [c for c in cl if c[1] >= 2][:120]
    tiles = []
    for k, (v, n) in enumerate(cl):
        t = cv2.resize((v * 255).astype(np.uint8), (36, 54), interpolation=cv2.INTER_NEAREST)
        t = cv2.copyMakeBorder(t, 2, 14, 2, 2, cv2.BORDER_CONSTANT, value=70)
        cv2.putText(t, str(k), (2, 66), cv2.FONT_HERSHEY_SIMPLEX, 0.38, 255, 1)
        tiles.append(t)
    while len(tiles) % 12:
        tiles.append(np.zeros_like(tiles[0]))
    rows = [np.hstack(tiles[r:r + 12]) for r in range(0, len(tiles), 12)]
    cv2.imwrite(str(outp / "clusters.png"), np.vstack(rows))
    pickle.dump(cl, open(outp / "clusters.pkl", "wb"))
    print(len(vecs), "pieces,", len(cl), "clusters")


def save(out: str, spec: str):
    cl = pickle.load(open(Path(out) / "clusters.pkl", "rb"))
    store = {}
    if digits.TPL.exists():
        z = np.load(digits.TPL)
        store = {k: z[k] for k in z.files}
    n0 = len(store)
    for item in spec.split(","):
        k, lab = item.split("=")
        store[f"{lab}__{len(store)}"] = cl[int(k)][0]
    digits.TPL.parent.mkdir(parents=True, exist_ok=True)
    np.savez(digits.TPL, **store)
    print("templates", n0, "→", len(store))


if __name__ == "__main__":
    {"collect": collect, "save": save}[sys.argv[1]](*sys.argv[2:])
