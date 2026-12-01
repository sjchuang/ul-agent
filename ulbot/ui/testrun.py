"""操作流程測試迴圈（簡單策略，只驗證點擊與畫面判斷，不追求打得好）。

.venv/bin/python -m ulbot.ui.testrun <log_dir> [秒數上限]
- 移動：停留 + OK
- 防守：出所有盾面（必要時翻面）+ OK
- 攻擊：出所有劍/槍面（必要時翻面）+ OK
- 其他畫面：只截圖記錄，不點擊（除了已知的 OK 彈窗）
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import cv2
import numpy as np

from . import layout as L
from .cdp import Game

OK_BTN = (568, 630)
# 遊戲 MovePhaseA 的按鈕：select_back (296,259) 是左邊的箭頭、select_front (464,259) 是右邊（2026-11-29 從遊戲資料確認；先前左右弄反）
MOVE_BTNS = {"forward": (464, 258), "stay": (352, 258), "change": (408, 258), "back": (296, 258)}
NEUTRAL = (700, 330)        # 滑鼠移開，避免提示框擋住手牌


def ok_active(im) -> bool:
    r = cv2.cvtColor(im[605:655, 543:593], cv2.COLOR_BGR2HSV)
    return float((r[..., 2] > 200).mean()) > 0.06


def card_center(x):
    return x + L.CARD_W / 2


def play_faces(g: Game, want: set[str], log) -> int:
    """把手牌中「任一面屬於 want」的牌出到桌上；需要時先翻面。回傳出牌數。"""
    n = 0
    for _ in range(12):
        g.move(*NEUTRAL)
        time.sleep(0.25)
        im = g.screenshot()
        hand = L.read_hand(im)
        target = None
        for h in hand:
            if h["down"] is None:
                continue
            if h["up"][0] in want:
                target = (h, False)
                break
            if h["down"][0] in want:
                target = (h, True)
                break
        if target is None:
            return n
        h, flip = target
        cx = card_center(h["x"])
        if flip:
            g.move(cx, 511)
            time.sleep(0.35)
            g.click(cx, 511, hover=0.05)      # 中間的旋轉鈕
            time.sleep(0.35)
            log(f"flip slot {h['slot']} {h['up']}->{h['down']}")
        g.click(cx, 482)                      # 上半部：出牌
        time.sleep(0.45)
        log(f"play slot {h['slot']} {h['down'] if flip else h['up']}")
        n += 1
    return n


def main():
    out = Path(sys.argv[1])
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 600
    out.mkdir(parents=True, exist_ok=True)
    logf = open(out / "log.txt", "a", encoding="utf-8")

    def log(s):
        line = f"{time.strftime('%H:%M:%S')} {s}"
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()

    g = Game()
    t0 = time.time()
    done_key = None
    k = 0
    while time.time() - t0 < limit:
        im = g.screenshot()
        k += 1
        if k % 3 == 0:
            cv2.imwrite(str(out / f"{k:05d}.png"), im)
        if not L.is_battle(im):
            done_key = None
            time.sleep(1.0)
            continue
        ph, seg = L.phase(im)
        turn = L.NUM_REGIONS and __import__("ulbot.ui.digits", fromlist=["read"]).read(
            im[52:82, 680:720])
        key = (turn, ph, seg)
        if ph is None or not ok_active(im) or key == done_key:
            time.sleep(0.4)
            continue
        log(f"turn {turn} phase {ph} seg {seg} hand {[(h['up'], h['down']) for h in L.read_hand(im)]}")
        cv2.imwrite(str(out / f"act_{k:05d}_{ph}.png"), im)
        if ph == "move":
            g.click(*MOVE_BTNS["stay"])
            time.sleep(0.3)
        elif ph == "defense":
            play_faces(g, {"DEF"}, log)
        elif ph == "attack":
            play_faces(g, {"SWD", "ARW"}, log)
        g.move(*NEUTRAL)
        time.sleep(0.3)
        cv2.imwrite(str(out / f"pre_ok_{k:05d}_{ph}.png"), g.screenshot())
        g.click(*OK_BTN)
        log("OK")
        done_key = key
        time.sleep(1.0)
    log("time limit")


if __name__ == "__main__":
    main()
