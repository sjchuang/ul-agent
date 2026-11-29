"""依指定節點順序走完一個任務（戰鬥與彈窗由 bot.py 處理，兩者同時執行）。

.venv/bin/python -m ulbot.ui.questrun <log_dir> <任務在清單的第幾列(0起)> "x,y x,y ..."
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2

from . import perception as P
from .cdp import Game


def on_map(im) -> bool:
    """任務地圖（無彈窗）：左上 Quest 標題 + 下方牌組列 + 沒有 OK 彈窗。"""
    if P.is_battle(im):
        return False
    if P.find_buttons(im, "result_ok", (560, 590, 760, 650)) or P.find_buttons(im, "treasure_ok", (150, 330, 610, 520), thr=0.75):
        return False
    deck = im[636:652, 60:110]
    return float(im[480:490, 400:600].std()) > 20 and float(deck.mean()) > 60 and float(im[40:470, 10:460].mean()) > 60


def wait_map(g, out, tag, timeout=900):
    ok = 0
    t = time.time()
    while time.time() - t < timeout:
        im = g.screenshot()
        ok = ok + 1 if on_map(im) else 0
        if ok >= 4:
            cv2.imwrite(str(out / f"map_{tag}.png"), im)
            return im
        time.sleep(1.0)
    raise TimeoutError(tag)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    row = int(sys.argv[2])
    nodes = [tuple(int(v) for v in p.split(",")) for p in sys.argv[3].split()]
    g = Game()
    wait_map(g, out, "world", 30)
    g.click(580, 51 + 16 * row)
    time.sleep(1.5)
    g.click(38, 88)                       # START
    time.sleep(2.5)
    for i, (x, y) in enumerate(nodes):
        wait_map(g, out, f"before_{i}")
        g.click(x, y)
        print(time.strftime("%H:%M:%S"), "node", i, (x, y), flush=True)
        time.sleep(6)
    wait_map(g, out, "end")
    print(time.strftime("%H:%M:%S"), "quest finished", flush=True)


if __name__ == "__main__":
    main()
