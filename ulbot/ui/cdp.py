"""透過 Chrome DevTools Protocol 操作遊戲（不移動系統游標，遊戲可在背景）。

前提：Steam 啟動選項加上 --remote-debugging-port=9222。
頁面視窗（viewport）即 760x680 的遊戲畫面 = 基準座標，不需換算。
"""
from __future__ import annotations

import base64
import itertools
import json
import time
import urllib.request

import cv2
import numpy as np
import websocket

PORT = 9222


class Game:
    def __init__(self, port: int = PORT):
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3))
        top = next(t for t in targets if t["type"] == "page" and "UNLIGHT" in t["title"])
        self.ws = websocket.create_connection(top["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
        self._ids = itertools.count(1)

    def call(self, method: str, **params):
        i = next(self._ids)
        self.ws.send(json.dumps({"id": i, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == i:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def screenshot(self) -> np.ndarray:
        """BGR，760x680（若裝置像素比 > 1 會縮回基準尺寸）。"""
        r = self.call("Page.captureScreenshot", format="png",
                      clip={"x": 0, "y": 0, "width": 760, "height": 680, "scale": 1})
        im = cv2.imdecode(np.frombuffer(base64.b64decode(r["data"]), np.uint8), cv2.IMREAD_COLOR)
        if im.shape[:2] != (680, 760):
            im = cv2.resize(im, (760, 680), interpolation=cv2.INTER_AREA)
        return im

    def move(self, x: float, y: float):
        self.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y, button="none")

    def click(self, x: float, y: float, hover: float = 0.15):
        self.move(x, y)
        time.sleep(hover)
        self.call("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", clickCount=1)
        time.sleep(0.08)
        self.call("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", clickCount=1)

    def close(self):
        self.ws.close()
