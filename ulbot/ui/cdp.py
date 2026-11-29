"""透過 Chrome DevTools Protocol 操作遊戲（不移動系統游標，遊戲可在背景）。

前提：Steam 啟動選項加上 --remote-debugging-port=9222。
頁面視窗（viewport）即 760x680 的遊戲畫面 = 基準座標，不需換算。

鎖定模式（lock）：執行期間擋住使用者對遊戲的滑鼠 / 鍵盤 / 滾輪輸入（CDP Input.setIgnoreInputEvents），
只在機器人自己移動或點擊的瞬間放行；畫面外圍顯示一圈流動的漸層框表示「控制中」。
- 漸層框在截圖前會暫時隱藏，不影響畫面辨識。
- 機器人結束（或當掉、連線中斷）時輸入會自動恢復：CDP 連線關閉時 Chromium 會重設忽略狀態；
  漸層框有心跳檢查，超過 LOCK_TIMEOUT 秒沒有收到機器人的呼叫就自己移除。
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
LOCK_TIMEOUT = 45          # 秒：漸層框多久沒收到心跳就自行移除

_OVERLAY_JS = r"""
(() => {
  window.__ulbotBeat = Date.now();
  if (document.getElementById('ulbot-lock')) return 'exists';
  const st = document.createElement('style');
  st.id = 'ulbot-lock-style';
  st.textContent = `
    @property --ulbot-a { syntax: '<angle>'; initial-value: 0deg; inherits: false; }
    @keyframes ulbot-spin { to { --ulbot-a: 360deg; } }
    @keyframes ulbot-breathe { 0%,100% { opacity: .75; } 50% { opacity: 1; } }
    #ulbot-lock { position: fixed; inset: 0; z-index: 2147483647; pointer-events: none;
      border: 5px solid transparent; box-sizing: border-box;
      border-image: conic-gradient(from var(--ulbot-a), #7c4dff, #00e5ff, #69f0ae, #00e5ff, #7c4dff) 1;
      box-shadow: inset 0 0 22px rgba(124, 77, 255, .55);
      animation: ulbot-spin 3s linear infinite, ulbot-breathe 2.4s ease-in-out infinite;
      transition: opacity .08s; }
    #ulbot-lock.ulbot-hide { opacity: 0 !important; animation-play-state: paused; transition: none; }
    #ulbot-lock-tag { position: absolute; top: 0; left: 50%; transform: translateX(-50%);
      padding: 2px 10px 3px; border-radius: 0 0 8px 8px; font: 600 11px/1.3 -apple-system, sans-serif;
      color: #fff; background: linear-gradient(90deg, #7c4dff, #00b8d4); letter-spacing: .04em;
      white-space: nowrap; }`;
  const el = document.createElement('div');
  el.id = 'ulbot-lock';
  el.innerHTML = '<div id="ulbot-lock-tag">ulbot 控制中・輸入已鎖定</div>';
  document.head.appendChild(st);
  document.body.appendChild(el);
  window.__ulbotTimer = setInterval(() => {
    if (Date.now() - window.__ulbotBeat > __TIMEOUT__ * 1000) {
      el.remove(); st.remove(); clearInterval(window.__ulbotTimer);
    }
  }, 2000);
  return 'added';
})()
""".replace("__TIMEOUT__", str(LOCK_TIMEOUT))

_REMOVE_JS = """(() => { const e = document.getElementById('ulbot-lock'), s = document.getElementById('ulbot-lock-style');
  e && e.remove(); s && s.remove(); window.__ulbotTimer && clearInterval(window.__ulbotTimer); return 1; })()"""

# 隱藏漸層框，等到畫面真的重繪（requestAnimationFrame 兩次；視窗在背景時 rAF 可能停，最多等 80ms）
_HIDE_JS = """new Promise(r => { const e = document.getElementById('ulbot-lock'); if (!e) return r(0);
  e.classList.add('ulbot-hide'); let n = 0; const f = () => (++n >= 2 ? r(1) : requestAnimationFrame(f));
  requestAnimationFrame(f); setTimeout(() => r(2), 80); })"""
_SHOW_JS = """(() => { window.__ulbotBeat = Date.now(); const e = document.getElementById('ulbot-lock');
  e && e.classList.remove('ulbot-hide'); return 1; })()"""


class Game:
    def __init__(self, port: int = PORT):
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=3))
        top = next(t for t in targets if t["type"] == "page" and "UNLIGHT" in t["title"])
        self.ws = websocket.create_connection(top["webSocketDebuggerUrl"], timeout=10, suppress_origin=True)
        self._ids = itertools.count(1)
        self.locked = False

    def call(self, method: str, **params):
        i = next(self._ids)
        self.ws.send(json.dumps({"id": i, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == i:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error']}")
                return msg.get("result", {})

    def _js(self, expr: str, wait: bool = False):
        return self.call("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=wait)

    # ---------------- 鎖定模式
    def lock(self, on: bool = True):
        """on=True：擋住使用者輸入並顯示漸層框；False：恢復。"""
        if on:
            self._js(_OVERLAY_JS)
            self.call("Input.setIgnoreInputEvents", ignore=True)
        else:
            self.call("Input.setIgnoreInputEvents", ignore=False)
            self._js(_REMOVE_JS)
        self.locked = on

    def _pass(self, on: bool):
        """機器人自己要輸入時暫時放行（on=True 放行、False 恢復鎖定）。"""
        if self.locked:
            self.call("Input.setIgnoreInputEvents", ignore=not on)

    def screenshot(self) -> np.ndarray:
        """BGR，760x680（若裝置像素比 > 1 會縮回基準尺寸）。鎖定時先隱藏漸層框。"""
        if self.locked:
            self._js(_HIDE_JS, wait=True)
        try:
            r = self.call("Page.captureScreenshot", format="png",
                          clip={"x": 0, "y": 0, "width": 760, "height": 680, "scale": 1})
        finally:
            if self.locked:
                self._js(_SHOW_JS)
        im = cv2.imdecode(np.frombuffer(base64.b64decode(r["data"]), np.uint8), cv2.IMREAD_COLOR)
        if im.shape[:2] != (680, 760):
            im = cv2.resize(im, (760, 680), interpolation=cv2.INTER_AREA)
        return im

    def move(self, x: float, y: float):
        self._pass(True)
        try:
            self.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y, button="none")
        finally:
            self._pass(False)

    def click(self, x: float, y: float, hover: float = 0.15):
        self._pass(True)
        try:
            self.call("Input.dispatchMouseEvent", type="mouseMoved", x=x, y=y, button="none")
            time.sleep(hover)
            self.call("Input.dispatchMouseEvent", type="mousePressed", x=x, y=y, button="left", clickCount=1)
            time.sleep(0.08)
            self.call("Input.dispatchMouseEvent", type="mouseReleased", x=x, y=y, button="left", clickCount=1)
        finally:
            self._pass(False)

    def close(self):
        if self.locked:
            try:
                self.lock(False)
            except Exception:  # noqa: BLE001  連線已斷：Chromium 會自己重設，漸層框靠心跳移除
                pass
        self.ws.close()


if __name__ == "__main__":
    # 試用鎖定模式：.venv/bin/python -m ulbot.ui.cdp lock [秒數]（預設 30 秒），期間可以試著點遊戲確認被擋住
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "lock":
        sec = float(sys.argv[2]) if len(sys.argv) > 2 else 30
        g = Game()
        g.lock(True)
        print(f"已鎖定 {sec:.0f} 秒（Ctrl+C 提早解除）")
        try:
            end = time.time() + sec
            while time.time() < end:
                g.screenshot()                 # 維持心跳
                time.sleep(2)
        except KeyboardInterrupt:
            pass
        finally:
            g.close()
            print("已解除")
