"""ulbot 的視窗介面（macOS app / Windows 程式打開時看到的畫面）。

功能和指令列一樣：開始解任務、只記錄、停止、檢查更新、升級，並即時顯示這次（或上一次）執行的紀錄。
設定按鈕打開設定視窗，裡面有三項：
  自動搜索：勾選項目存在 settings.json（settings.py），背景的機器人每次要搜索前重新讀，執行中改也會生效。
  排程：在固定時間、或每隔一段時間自動開遊戲解任務（schedule.py 計時、launch.py 開遊戲）；視窗開著才會執行。
  軟體更新：檢查有沒有新版。有新版時主視窗狀態左邊會出現升級按鈕（打開視窗時也會自動檢查一次）。
機器人本身在背景程序執行，關掉視窗不會停止它（關閉時會詢問）。

外觀：深色主題，配合 app 圖示（黑底、白玫瑰、紫色線條）。小視窗：一列按鈕加狀態，下面是紀錄；
連不上遊戲時才多一行說明，版本在標題列，其餘說明都放提示。按鈕用 Canvas 自己畫，
因為 macOS 的原生按鈕不能改顏色。按鈕只放圖示（icons.py），說明放在滑鼠停留時出現的提示（Tooltip）。
"""
from __future__ import annotations

import contextlib
import io
import os
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from . import autostart, cli, icons, schedule, settings, steam
from . import upgrade as updater
from .paths import FROZEN, RUNS, WINDOWS, open_folder, self_cmd

POLL_MS = 1000
LOG_LINES = 400
LOG_TAIL_BYTES = 256 * 1024          # 紀錄框只讀檔尾這麼多（log.txt 會越寫越大）
GAME_POLL_S = 2.0
HERE = Path(__file__).resolve().parent

# 配色
BG = "#0D0D12"          # 視窗底色
PANEL = "#15151C"       # 紀錄框
LINE = "#25252F"        # 邊框、分隔線
TEXT = "#ECECF2"
MUTED = "#8B8B9C"
FAINT = "#5A5A6A"
ACCENT = "#8B5CF6"      # 紫（圖示的線條）
ACCENT_HI = "#A07BFA"
ACCENT_SOFT = "#C4B0FF"
GOOD = "#3DDC97"
WARN = "#F5B454"
BAD = "#FF6B7A"
BAD_HI = "#FF8591"

MONO = ("Consolas", 9) if WINDOWS else ("Menlo", 10)
PAD = 14                # 視窗邊距
BTN = 34                # 按鈕邊長


def _current_run() -> tuple[int | None, Path | None]:
    """(執行中的 pid, 紀錄資料夾)。沒在執行時回傳最近一次的紀錄。"""
    pid = cli._running()
    info = cli._pidinfo() if pid else None
    out = info[1] if info else None
    if out is None and RUNS.exists():
        logs = sorted(RUNS.glob("2*/log.txt"))
        out = logs[-1].parent if logs else None
    return pid, out


def _run_time(out: Path | None) -> str:
    """紀錄資料夾名稱（20261205-114637[-rec]）→「12/05 11:46」。"""
    m = re.match(r"(\d{8}-\d{6})", out.name) if out else None
    if not m:
        return ""
    t = datetime.strptime(m.group(1), "%Y%m%d-%H%M%S")
    return f"{t.month}/{t.day:02d} {t:%H:%M}"


_EDGE = 10              # 離視窗內容區邊緣幾點以內，仍可能是調整大小的區域
_appkit = None


def _unstick_clicks(_e=None, where=None) -> None:
    """macOS：修「按鈕按了沒反應，拖一下視窗才好」。

    Tk 8.6.12（python.org 的 Python 3.10 附的版本）在滑鼠進入視窗邊緣的調整大小區時，會在視窗上設一個旗標
    （TKWindow.mouseInResizeArea）。旗標設著的時候，所有左鍵按下都被當成要拉視窗大小而丟掉，要等到「離開」事件才清掉。
    離開事件常常收不到（滑鼠很快劃過邊緣、從別的 app 移過來），旗標就卡住：怎麼按都沒反應，直到拖一下視窗。
    Tk 8.6.13 拿掉了這個旗標。這裡在滑鼠確實在視窗裡面、離邊緣夠遠時把它清掉：
    滑鼠在視窗裡移動時清（<Motion>），每秒的 tick 也清。
    沒有這個旗標的 Tk（新版、Windows）什麼都不做。where：測試用的滑鼠位置（螢幕座標，左下角是原點）。
    """
    global _appkit
    if sys.platform != "darwin" or _appkit is False:
        return
    try:
        if _appkit is None:
            import AppKit
            _appkit = AppKit
        ak = _appkit
        p = where or ak.NSEvent.mouseLocation()
        for w in ak.NSApplication.sharedApplication().windows():
            if (w.respondsToSelector_("mouseInResizeArea") and w.mouseInResizeArea()
                    and ak.NSPointInRect(p, ak.NSInsetRect(w.contentRectForFrameRect_(w.frame()), _EDGE, _EDGE))):
                w.setMouseInResizeArea_(False)
    except ImportError:                     # 沒有 PyObjC：放棄這個修正
        _appkit = False
    except Exception:                       # 不要影響視窗
        pass


class Tooltip:
    """滑鼠停在元件上一會兒就在下方出現的說明。

    Enter / Leave 在 macOS 的副螢幕上不一定收得到（見 Button 的說明），所以滑鼠移動（Motion）也會觸發，
    而且顯示幾秒後自己消失，不會卡在畫面上。
    """

    DELAY_MS, SHOW_MS = 500, 6000

    def __init__(self, widget: tk.Widget, text: str = "", font=None):
        self.widget, self.text, self.font = widget, text, font
        self.win: tk.Toplevel | None = None
        self._job = self._hide_job = None
        self._quiet_until = 0.0
        widget.bind("<Enter>", self._arm, add="+")
        widget.bind("<Motion>", self._arm, add="+")
        widget.bind("<Leave>", lambda e: self.hide(), add="+")

    def _arm(self, _e=None):
        if self.win or self._job or not self.text or time.monotonic() < self._quiet_until:
            return
        self._job = self.widget.after(self.DELAY_MS, self._show)

    def _show(self):
        self._job = None
        w = self.widget
        if self.win or not self.text:
            return
        try:
            self.win = tw = tk.Toplevel(w)
            tw.wm_overrideredirect(True)
            with contextlib.suppress(tk.TclError):
                if sys.platform == "darwin":             # 不搶焦點、不出現在視窗切換裡
                    tw.tk.call("::tk::unsupported::MacWindowStyle", "style", tw._w, "help", "noActivates")
                tw.wm_attributes("-topmost", True)
            tk.Label(tw, text=self.text, justify="left", bg="#2A2A36", fg=TEXT, font=self.font, padx=9, pady=6,
                     wraplength=360, highlightthickness=1, highlightbackground="#3A3A48").pack()
            tw.update_idletasks()
            x, y = w.winfo_rootx(), w.winfo_rooty() + w.winfo_height() + 6
            top = w.winfo_toplevel()
            if w.winfo_rootx() + w.winfo_width() / 2 > top.winfo_rootx() + top.winfo_width() / 2:
                x += w.winfo_width() - tw.winfo_reqwidth()        # 視窗右半邊的元件：說明靠右對齊，不要超出視窗
            tw.wm_geometry(f"+{x}+{y}")
        except tk.TclError:
            self.win = None
            return
        self._hide_job = w.after(self.SHOW_MS, self.hide)

    def hide(self, quiet_s: float = 0.0):
        """收起說明。quiet_s：接下來幾秒內不要再出現（剛按下按鈕時）。"""
        if quiet_s:
            self._quiet_until = time.monotonic() + quiet_s
        with contextlib.suppress(tk.TclError):
            for job in (self._job, self._hide_job):
                if job:
                    self.widget.after_cancel(job)
            if self.win:
                self.win.destroy()
        self.win = self._job = self._hide_job = None


class Button(tk.Canvas):
    """圓角按鈕：圖示、文字，或兩者都有。只在外觀真的改變時重畫（避免按下的那一下被重設取消）。

    按下（ButtonPress）就執行，不等放開：macOS 的 Tk 8.6 在副螢幕（和主螢幕 Retina 倍率不同、座標為負）上，
    放開事件的座標與 Enter/Leave 都可能不準，只有「按下」一定會送到游標底下的按鈕。按下時會變暗，讓人看到有按到。
    游標用系統預設的箭頭（Tk 的 hand2 在 macOS 上是一隻很粗的舊式手指）。
    """

    STYLES = {   # kind: (底色, 滑過底色, 按下底色, 文字色, 邊框)
        "primary": (ACCENT, ACCENT_HI, "#7346E0", "#FFFFFF", None),
        "danger": (BAD, BAD_HI, "#E5505F", "#FFFFFF", None),
        "ghost": (BG, "#1C1C25", "#2A2A36", TEXT, LINE),
        "soft": ("#251D3D", "#30264F", "#3B2E63", ACCENT_SOFT, None),     # 不搶眼的提示（升級）
    }
    GAP = 6          # 圖示和文字的間距

    def __init__(self, master, command, kind: str = "ghost", width: int = 42, height: int = 42, icon: str | None = None,
                 text: str = "", font=None, tip: str = "", tip_font=None, icon_size: int = 18):
        super().__init__(master, width=width, height=height, bg=master["bg"], highlightthickness=0, bd=0)
        self.command, self.font = command, font
        self.w, self.h, self.icon_size = width, height, icon_size
        self.state_ = {"icon": icon, "text": text, "kind": kind, "enabled": True}
        self.hover = self.pressed = False
        self.flash_: dict | None = None
        self._flash_job = None
        self.tip = Tooltip(self, tip, tip_font)
        self.bind("<Enter>", lambda e: self._hover(True), add="+")
        self.bind("<Leave>", lambda e: self._hover(False), add="+")
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    def set(self, tip: str | None = None, **kw):
        if tip is not None:
            self.tip.text = tip
        new = {**self.state_, **kw}
        if new != self.state_:
            self.state_ = new
            self._draw()

    def flash(self, icon: str | None = None, text: str = "", ms: int = 1500):
        """暫時把按鈕內容換掉（例如打勾），ms 毫秒後換回來。"""
        if self._flash_job:
            self.after_cancel(self._flash_job)
        self.flash_ = {"icon": icon, "text": text}
        self._draw()

        def back():
            self.flash_, self._flash_job = None, None
            self._draw()
        self._flash_job = self.after(ms, back)

    def _hover(self, on: bool):
        self.hover = on
        self._draw()

    def _press(self, _e):
        self.tip.hide(quiet_s=2.0)
        if not self.state_["enabled"]:
            return
        self.pressed = True
        self._draw()
        self.update_idletasks()                      # 先把按下的樣子畫出來，再執行（指令可能要一點時間）
        self.command()
        with contextlib.suppress(tk.TclError):       # 指令可能把視窗關了（升級）
            self.after(150, self._unpress)           # 放開事件可能收不到：自己恢復

    def _release(self, _e):
        self._unpress()

    def _unpress(self):
        if self.pressed:
            self.pressed = False
            self._draw()

    def _draw(self):
        self.delete("all")
        s = self.state_
        bg, hi, down, fg, border = self.STYLES[s["kind"]]
        if not s["enabled"]:
            bg, fg, border = ("#1A1A22", FAINT, None) if border is None else (BG, FAINT, LINE)
        elif self.pressed:
            bg = down
        elif self.hover:
            bg = hi
        r, w, h = 10, self.w - 1, self.h - 1
        pts = [r, 0, w - r, 0, w, 0, w, r, w, h - r, w, h, w - r, h, r, h, 0, h, 0, h - r, 0, r, 0, 0]
        self.create_polygon(pts, smooth=True, fill=bg, outline=border or bg)

        icon, text = (self.flash_ or s)["icon"], (self.flash_ or s)["text"]
        tw = self.font.measure(text) if text and self.font else len(text) * 8
        total = (self.icon_size if icon else 0) + (self.GAP if icon and text else 0) + tw
        x, cy = (self.w - total) / 2, self.h / 2
        if icon:
            icons.draw(self, icon, x + self.icon_size / 2, cy, self.icon_size, fg)
            x += self.icon_size + self.GAP
        if text:
            self.create_text(x, cy, text=text, fill=fg, font=self.font, anchor="w")


class Check(tk.Canvas):
    """勾選方塊加一小段文字。和 Button 一樣按下（ButtonPress）就切換、用系統預設游標，整塊（方塊和文字）都能按。"""

    BOX, GAP, PAD = 18, 8, 2

    def __init__(self, master, text: str, command, value: bool = False, font=None, height: int = 42,
                 tip: str = "", tip_font=None):
        self.font, self.text, self.command, self.value = font, text, command, bool(value)
        tw = font.measure(text) if font else len(text) * 12
        self.w, self.h = self.PAD + self.BOX + self.GAP + tw + self.PAD + 2, height
        super().__init__(master, width=self.w, height=height, bg=master["bg"], highlightthickness=0, bd=0)
        self.hover = False
        self.tip = Tooltip(self, tip, tip_font)
        self.bind("<Enter>", lambda e: self._hover(True), add="+")
        self.bind("<Leave>", lambda e: self._hover(False), add="+")
        self.bind("<ButtonPress-1>", self._press)
        self._draw()

    def set(self, value: bool):
        if bool(value) != self.value:
            self.value = bool(value)
            self._draw()

    def _hover(self, on: bool):
        if on != self.hover:
            self.hover = on
            self._draw()

    def _press(self, _e):
        self.tip.hide(quiet_s=1.5)
        self.value = not self.value
        self._draw()
        self.command(self.value)

    def _draw(self):
        self.delete("all")
        b, r = self.BOX, 5
        x0, y0 = self.PAD, (self.h - b) / 2
        x1, y1 = x0 + b, y0 + b
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1, x0 + r, y1,
               x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        if self.value:
            fill = ACCENT_HI if self.hover else ACCENT
            self.create_polygon(pts, smooth=True, fill=fill, outline=fill)
            icons.draw(self, "check", x0 + b / 2, y0 + b / 2, 14, "#FFFFFF")
        else:
            self.create_polygon(pts, smooth=True, fill="#1C1C25" if self.hover else BG, outline=MUTED if self.hover else FAINT)
        self.create_text(x1 + self.GAP, self.h / 2, text=self.text, font=self.font, anchor="w",
                         fill=TEXT if self.value or self.hover else MUTED)


class Radio(Check):
    """單選圓鈕（排程的「每隔 / 每天」）：按下只會選上，不會取消。"""

    def _press(self, _e):
        self.tip.hide(quiet_s=1.5)
        self.set(True)
        self.command(True)

    def _draw(self):
        self.delete("all")
        b = self.BOX
        x0, y0 = self.PAD, (self.h - b) / 2
        ring = ACCENT_HI if self.value and self.hover else ACCENT if self.value else MUTED if self.hover else FAINT
        self.create_oval(x0 + 1, y0 + 1, x0 + b - 1, y0 + b - 1, outline=ring, width=2,
                         fill="#1C1C25" if self.hover and not self.value else BG)
        if self.value:
            self.create_oval(x0 + 5, y0 + 5, x0 + b - 5, y0 + b - 5, fill=ring, outline=ring)
        self.create_text(x0 + b + self.GAP, self.h / 2, text=self.text, font=self.font, anchor="w",
                         fill=TEXT if self.value or self.hover else MUTED)


class Switch(tk.Canvas):
    """開關（自動搜索、啟用排程）。和 Check 一樣：value、set()、按下就切換並呼叫 command(value)。"""

    W, H = 40, 22

    def __init__(self, master, command, value: bool = False, tip: str = "", tip_font=None):
        super().__init__(master, width=self.W, height=self.H, bg=master["bg"], highlightthickness=0, bd=0)
        self.command, self.value, self.hover = command, bool(value), False
        self.tip = Tooltip(self, tip, tip_font)
        self.bind("<Enter>", lambda e: self._hover(True), add="+")
        self.bind("<Leave>", lambda e: self._hover(False), add="+")
        self.bind("<ButtonPress-1>", self._press)
        self._draw()

    def set(self, value: bool):
        if bool(value) != self.value:
            self.value = bool(value)
            self._draw()

    def _hover(self, on: bool):
        self.hover = on
        self._draw()

    def _press(self, _e):
        self.tip.hide(quiet_s=1.5)
        self.value = not self.value
        self._draw()
        self.command(self.value)

    def _draw(self):
        self.delete("all")
        w, h = self.W - 1, self.H - 1
        r = h / 2
        fill = (ACCENT_HI if self.hover else ACCENT) if self.value else ("#353543" if self.hover else "#2A2A36")
        self.create_line(r, r, w - r, r, fill=fill, width=h, capstyle="round")
        cx = w - r if self.value else r
        self.create_oval(cx - r + 3, 3, cx + r - 3, h - 3, fill="#FFFFFF" if self.value else MUTED, outline="")


class NavItem(tk.Canvas):
    """設定視窗左邊的分頁：圖示加名稱，選到的那一頁有底色。"""

    def __init__(self, master, text: str, icon: str, command, font, width: int):
        super().__init__(master, width=width, height=32, bg=master["bg"], highlightthickness=0, bd=0)
        self.text, self.icon, self.command, self.font, self.w = text, icon, command, font, width
        self.selected = self.hover = False
        self.bind("<Enter>", lambda e: self._hover(True), add="+")
        self.bind("<Leave>", lambda e: self._hover(False), add="+")
        self.bind("<ButtonPress-1>", lambda e: self.command())
        self._draw()

    def select(self, on: bool):
        self.selected = on
        self._draw()

    def _hover(self, on: bool):
        self.hover = on
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h, r = self.w - 1, 31, 8
        if self.selected or self.hover:
            bg = "#252033" if self.selected else "#1A1A22"
            pts = [r, 0, w - r, 0, w, 0, w, r, w, h - r, w, h, w - r, h, r, h, 0, h, 0, h - r, 0, r, 0, 0]
            self.create_polygon(pts, smooth=True, fill=bg, outline=bg)
        fg = TEXT if self.selected else MUTED if not self.hover else TEXT
        icons.draw(self, self.icon, 20, 16, 16, ACCENT_SOFT if self.selected else fg)
        self.create_text(36, 16, text=self.text, font=self.font, anchor="w", fill=fg)


class Stepper(tk.Frame):
    """‹ Deck2 › ：0 = 用遊戲裡目前選的，1–9 = Deck 編號。改了就呼叫 command(value)。"""

    def __init__(self, master, command, font, value: int = 0, top: int = 9):
        super().__init__(master, bg=master["bg"])
        self.command, self.value, self.top = command, int(value), top
        self.b_dn = Button(self, lambda: self._step(-1), "ghost", 26, 26, icon="left", icon_size=12)
        self.b_dn.pack(side="left")
        self.lbl = tk.Label(self, text="", font=font, fg=TEXT, bg=master["bg"], width=8)
        self.lbl.pack(side="left")
        self.b_up = Button(self, lambda: self._step(1), "ghost", 26, 26, icon="right", icon_size=12)
        self.b_up.pack(side="left")
        self._show()

    def set(self, value: int):
        self.value = max(0, min(self.top, int(value)))
        self._show()

    def _step(self, d: int):
        self.set(self.value + d)
        self.command(self.value)

    def _show(self):
        self.lbl.config(text=f"Deck{self.value}" if self.value else "目前選的", fg=TEXT if self.value else MUTED)
        self.b_dn.set(enabled=self.value > 0)
        self.b_up.set(enabled=self.value < self.top)


class _Progress(io.StringIO):
    """收集指令印出的訊息，同時把最新的一行交給 cb（顯示目前進行到哪一步）。"""

    def __init__(self, cb):
        super().__init__()
        self.cb = cb

    def write(self, s: str) -> int:
        lines = [x.strip() for x in s.splitlines() if x.strip()]
        if lines:
            self.cb(lines[-1])
        return super().write(s)


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.busy = False
        self._shown: tuple | None = None
        self._view: tuple | None = None
        root.title(cli.version_str().split("（")[0])     # 版本放在標題列
        root.configure(bg=BG)
        root.geometry("440x300")
        if sys.platform == "darwin":                     # 標題列也用深色
            with contextlib.suppress(tk.TclError):
                root.tk.call("::tk::unsupported::MacWindowStyle", "appearance", root, "darkaqua")
        try:                                             # 視窗 / 工作列圖示（macOS 是 Dock 圖示：用四周留白的版本）
            self._icon = tk.PhotoImage(file=str(HERE / ("icon_mac.png" if sys.platform == "darwin" else "icon.png")))
            root.iconphoto(True, self._icon)
        except tk.TclError:
            pass

        family = tkfont.nametofont("TkDefaultFont").actual("family")
        if WINDOWS:
            family = "Segoe UI"
        F = lambda size, weight="normal": tkfont.Font(family=family, size=size, weight=weight)
        self.f_body, self.f_small, self.f_status = F(12), F(11), F(12, "bold")
        tf = self.f_small

        # ── 一列：開始 / 只記錄 / 設定（自動搜索、排程、紀錄資料夾、軟體更新都在設定視窗裡）；右邊是狀態（含遊戲連線） ──
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=PAD, pady=(PAD, 10))
        self.btn_main = Button(bar, self.toggle, "primary", 52, BTN, icon="play", icon_size=17, tip="開始解任務", tip_font=tf)
        self.btn_main.pack(side="left")
        self.btn_rec = Button(bar, lambda: self.run_cmd(cli.cmd_start, False, "record"), width=BTN, height=BTN, icon="record",
                              icon_size=16, tip_font=tf, tip="只記錄：你自己玩，ulbot 在背景記下遊戲狀態，不操作遊戲")
        self.btn_rec.pack(side="left", padx=(6, 0))
        self.btn_settings = Button(bar, self.open_settings, width=BTN, height=BTN, icon="settings", icon_size=16, tip_font=tf)
        self.btn_settings.pack(side="left", padx=(6, 0))
        autostart.refresh()                             # app 搬過位置的話，更新登入項目裡的路徑
        self.planner = schedule.Planner()
        self.sched_cfg = schedule.config(settings.load())
        self.status = tk.Label(bar, text="", font=self.f_status, fg=TEXT, bg=BG)
        self.status.pack(side="right")
        self.status_tip = Tooltip(self.status, "", tf)
        self.bar = bar
        self.btn_upgrade: Button | None = None          # 有新版時才出現在狀態左邊

        # ── 紀錄 ──
        self.panel = panel = tk.Frame(root, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        panel.pack(fill="both", expand=True, padx=PAD, pady=(0, PAD))
        self.log = tk.Text(panel, wrap="none", font=MONO, bg=PANEL, fg="#B9B9C8", bd=0, highlightthickness=0, height=4,
                           padx=10, pady=8, insertbackground=PANEL, selectbackground="#3A2F5C", state="disabled")
        self.log.pack(fill="both", expand=True)
        for tag, color in (("time", FAINT), ("turn", ACCENT_SOFT), ("detail", "#6E6E80"), ("good", GOOD),
                           ("bad", BAD), ("msg", WARN)):
            self.log.tag_configure(tag, foreground=color)

        # ── 只在需要時出現在紀錄框上方：連不上遊戲的說明（要改啟動選項時多一個「複製」按鈕）、升級結果 ──
        self.hint = tk.Frame(root, bg=BG)
        self.sub = tk.Label(self.hint, text="", font=self.f_body, fg=WARN, bg=BG, anchor="w", justify="left")
        self.sub.pack(side="top", fill="x")
        self.hint_btns = tk.Frame(self.hint, bg=BG)     # 說明下方：「自動設定」、複製
        self.btn_copy = Button(self.hint_btns, self.copy_option, "ghost", 30, 30, icon="copy", icon_size=14,
                               tip=f"複製 {cli.PORT_OPTION}，自己貼到 {cli.STEAM_PATH}", tip_font=tf)
        self.btn_setup = Button(self.hint_btns, self.setup_steam, "soft", 12 + self.f_small.measure("自動設定") + 12, 30,
                                text="自動設定", font=self.f_small, tip_font=tf,
                                tip=f"自動在 Steam 啟動選項加上 {cli.PORT_OPTION}：\n會關閉遊戲、結束 Steam，改好後重新打開並啟動遊戲")
        self.progress = tk.Label(root, text="", font=self.f_small, fg=MUTED, bg=BG, anchor="w")   # 執行中指令的目前步驟
        self.hint.bind("<Configure>", lambda e: self.sub.config(wraplength=max(200, e.width - 4)))
        self.notice = tk.Label(root, text="", font=self.f_body, bg=BG, anchor="w", justify="left")
        self._notice_job = None
        # 升級中：目前步驟、進度條、取消
        self.up_row = tk.Frame(root, bg=BG)
        top = tk.Frame(self.up_row, bg=BG)
        top.pack(fill="x")
        self.up_text = tk.Label(top, text="", font=self.f_small, fg=TEXT, bg=BG, anchor="w")
        self.up_text.pack(side="left", fill="x", expand=True)
        self.btn_up_cancel = Button(top, self.cancel_upgrade, "ghost", 24, 24, icon="close", icon_size=12,
                                    tip="取消升級", tip_font=tf)
        self.btn_up_cancel.pack(side="right")
        self.up_bar = tk.Canvas(self.up_row, height=6, bg=BG, highlightthickness=0, bd=0)
        self.up_bar.pack(fill="x", pady=(4, 0))
        self.up_bar.bind("<Configure>", lambda e: self._draw_up_bar())
        self.up_frac = 0.0
        self.upgrading: str | None = None               # 升級中的目標版本
        self._up_cancel = threading.Event()

        self._build_settings()
        self._fit()
        root.bind_all("<Motion>", _unstick_clicks, add="+")
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.game_state = "closed"                      # cli.game_state() 的結果，由背景執行緒更新
        self.steam_opt = "unknown"                      # steam.option_state()：Steam 設定檔裡有沒有啟動選項
        threading.Thread(target=self._poll_game, daemon=True).start()
        self.tick()
        self._show_upgrade_result()
        threading.Thread(target=self._check_update, daemon=True).start()

    def _fit(self):
        """最小寬度 = 那一列按鈕放得下的寬度（狀態文字留最長的那一種；多了升級按鈕就變寬）。"""
        self.root.update_idletasks()
        spare = max(self.f_status.measure(t) for t in ("● 解任務中", "處理中…")) - self.f_status.measure(self.status.cget("text"))
        self.root.minsize(self.bar.winfo_reqwidth() + max(0, spare) + 2 * PAD, 200)

    # ── 新版 ──────────────────────────────────────────────
    def _check_update(self):
        """打開視窗時檢查一次有沒有新版（背景執行緒，查不到就算了）。從原始碼執行時不檢查。"""
        if not FROZEN:
            return
        try:
            latest = cli.latest_version()
        except RuntimeError:
            return
        if cli._newer(latest, cli.version_info()["version"]):
            self.root.after(0, self._offer_upgrade, latest)

    def check_update_now(self):
        """按「檢查更新」：在背景查 GitHub 上的最新版，查完回到主執行緒顯示結果。"""
        self.btn_update.set(enabled=False)
        threading.Thread(target=self._check_now, daemon=True).start()

    def _check_now(self):
        try:
            latest, err = cli.latest_version(), None
        except RuntimeError as e:
            latest, err = None, str(e)
        with contextlib.suppress(RuntimeError, tk.TclError):          # 視窗已經關了
            self.root.after(0, self._checked, latest, err)

    def _checked(self, latest: str | None, err: str | None):
        self.btn_update.set(enabled=True)
        cur = cli.version_info()["version"]
        said = lambda text, color: self.update_msg.config(text=text, fg=color)     # 設定視窗裡、按鈕旁邊也寫結果
        if latest is None:
            said("檢查更新失敗", BAD)
            self.show_notice(f"檢查更新失敗：{(err or '')[:100]}", BAD, 15_000)
        elif not cli._newer(latest, cur):
            self.btn_update.flash(icon="check")
            said(f"✓ 已是最新版（{cur}）", GOOD)
            self.show_notice(f"✓ 已是最新版（{cur}）", GOOD, 5_000)
        elif not FROZEN:                              # 從原始碼執行：不能用升級程序換掉自己
            said(f"有新版 {latest}（目前 {cur}）", WARN)
            self.show_notice(f"有新版 {latest}（目前 {cur}）；從原始碼執行，請用 git pull 更新", WARN, 15_000)
        else:
            said(f"有新版 {latest}（目前 {cur}）", WARN)
            if self._notice_job:                      # 之前的訊息（例如上次查不到）收掉
                self.root.after_cancel(self._notice_job)
                self._hide_notice()
            self._offer_upgrade(latest)
            self.upgrade(latest)

    def _offer_upgrade(self, latest: str):
        if self.btn_upgrade is None:
            width = 14 + Button.GAP + self.f_small.measure(latest) + 26
            self.btn_upgrade = Button(self.bar, lambda: self.upgrade(latest), "soft", width, 28, icon="upgrade", text=latest,
                                      font=self.f_small, icon_size=14, tip=f"有新版：升級到 {latest}", tip_font=self.f_small)
            self.btn_upgrade.pack(side="right", padx=(0, 10))
            self._fit()

    def upgrade(self, latest: str):
        """下載與準備新版都在這個視窗裡做（顯示進度、可以取消），最後才關掉視窗換程式（ulbot/upgrade.py）。"""
        if self.upgrading:
            return
        msg = f"要升級到 {latest} 嗎？\n\n先在這個視窗下載新版（可以取消），好了之後視窗會關閉"
        msg += "，安裝程式顯示進度，裝好自動重新打開。" if WINDOWS else "幾秒，換好自動重新打開。"
        if cli._running():
            msg += "\n背景執行中的機器人在換版本時會停止，裝好後自動重新開始。"
        if not messagebox.askokcancel("ulbot", msg):
            return
        self.settings_win.withdraw()                  # 升級進度顯示在主視窗：設定視窗（開著的話）收起來
        self.upgrading = latest
        self._up_cancel.clear()
        for b in (self.btn_upgrade, self.btn_update):
            if b:
                b.set(enabled=False)
        self.btn_up_cancel.set(enabled=True)
        self.btn_up_cancel.pack(side="right")
        self._up_show(f"下載 {latest}⋯", 0.0)
        threading.Thread(target=self._upgrade_work, args=(latest,), daemon=True).start()

    def _upgrade_work(self, latest: str):
        def ui(fn, *a):
            with contextlib.suppress(RuntimeError, tk.TclError):      # 視窗已經關了
                self.root.after(0, fn, *a)

        def dl(done: int, total: int):
            mb = f"{done / 1048576:.1f} / {total / 1048576:.1f} MB" if total else f"{done / 1048576:.1f} MB"
            frac = done / total if total else 0.0
            ui(self._up_show, f"下載 {latest}　{int(frac * 100)}%　{mb}", frac)

        try:
            pkg = updater.fetch(latest, dl, self._up_cancel)
            if not WINDOWS:
                def cp(done: int, total: int):           # 每一步的進度條各自從 0 跑到 100%
                    frac = done / total if total else 0.0
                    ui(self._up_show, f"準備安裝 {latest}　{int(frac * 100)}%", frac, False)
                cp(0, 0)
                try:
                    pkg_app = updater.stage(pkg, updater.app_path(), cp)
                finally:
                    pkg.unlink(missing_ok=True)
                pkg = pkg_app
            ui(self._up_finish, latest, pkg)
        except updater.Cancelled:
            ui(self._up_end, "已取消升級", MUTED)
        except updater.Missing:
            ui(self._upgrade_by_script)
        except Exception as e:  # noqa: BLE001  任何失敗都留在視窗裡顯示，不要關掉
            ui(self._up_end, f"升級失敗：{e}", BAD)

    def _up_show(self, text: str, frac: float, cancel: bool = True):
        if not self.upgrading:
            return
        self.up_text.config(text=text)
        self.up_frac = max(0.0, min(1.0, frac))
        if not cancel:
            self.btn_up_cancel.pack_forget()             # 開始複製新版之後不能取消
        if not self.up_row.winfo_ismapped():
            self.up_row.pack(fill="x", padx=PAD, pady=(0, 10), before=self.panel)
        self._draw_up_bar()

    def _draw_up_bar(self):
        c = self.up_bar
        c.delete("all")
        w, h = c.winfo_width(), int(c.cget("height"))
        if w < 2 * h:
            return
        r = h / 2
        c.create_line(r, r, w - r, r, fill=LINE, width=h, capstyle="round")
        if self.up_frac > 0:
            c.create_line(r, r, r + (w - h) * self.up_frac, r, fill=ACCENT, width=h, capstyle="round")

    def cancel_upgrade(self):
        self._up_cancel.set()
        self.btn_up_cancel.set(enabled=False)

    def _up_end(self, text: str, color: str):
        """升級沒有完成（取消或失敗）：收起進度，按鈕恢復，可以再按一次。"""
        self.upgrading = None
        self.up_row.pack_forget()
        for b in (self.btn_upgrade, self.btn_update):
            if b:
                b.set(enabled=True)
        self.show_notice(text, color, 8_000 if color == MUTED else 60_000)

    def _up_finish(self, latest: str, package: Path):
        """新版準備好了：交給換程式的小程序，關掉視窗（它會等這個程序結束）。"""
        self._up_show("重新啟動⋯" if not WINDOWS else "安裝中⋯（視窗會關閉，安裝好自動打開）", 1.0, False)
        try:
            updater.finish(latest, package, os.getpid(), cli._bot_mode())
        except OSError as e:
            self._up_end(f"升級失敗：{e}", BAD)
            return
        self.root.after(400, self._quit)               # 讓「重新啟動」顯示一下

    def _quit(self):
        self.root.destroy()

    def _upgrade_by_script(self):
        """這個版本找不到對應的安裝檔（打包方式改了）：改用新版的安裝腳本（ulbot upgrade），視窗先關閉。"""
        self.upgrading = None
        try:
            cli.HOME.mkdir(parents=True, exist_ok=True)
            with open(cli.UPGRADE_LOG, "wb") as f:
                subprocess.Popen(self_cmd("upgrade", "--gui-pid", str(os.getpid())), stdout=f, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"}, **cli._detach())
        except OSError as e:
            self._up_end(f"無法開始升級：{e}", BAD)
            return
        self.root.destroy()                           # 程式要被換掉：先關掉視窗（機器人由升級程序負責停止與重開）

    def _show_upgrade_result(self):
        """上一次從視窗按「升級」的結果（一小時內的才顯示，顯示過就刪掉）。"""
        f = cli.UPGRADE_RESULT
        try:
            if time.time() - f.stat().st_mtime > 3600:
                return
            r = f.read_text(encoding="utf-8-sig", errors="replace").strip()
        except OSError:
            return
        if r.startswith("ok "):
            self.show_notice(f"✓ 已升級到 {r[3:]}", GOOD, 20_000)
        elif r.startswith("failed:") and r[7:].strip():      # 換程式的小程序寫下的原因
            self.show_notice(f"升級失敗：{r[7:].strip()[:120]}（已開回原本的版本）", BAD, 120_000)
        else:
            why = ""
            with contextlib.suppress(OSError):
                lines = [x for x in cli.UPGRADE_LOG.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
                why = lines[-1].strip()[:120] if lines else ""
            self.show_notice(f"升級失敗{'：' + why if why else ''}（詳細：{cli.UPGRADE_LOG}）", BAD, 120_000)
        with contextlib.suppress(OSError):
            f.unlink()

    def show_notice(self, text: str, color: str, ms: int):
        if self._notice_job:                          # 上一則的計時不能把這一則提早收掉
            self.root.after_cancel(self._notice_job)
        self.notice.config(text=text, fg=color)
        self.notice.pack(fill="x", padx=PAD, pady=(0, 8), before=self.panel)
        self._notice_job = self.root.after(ms, self._hide_notice)

    def _hide_notice(self):
        self._notice_job = None
        self.notice.pack_forget()

    def _poll_game(self):
        """遊戲連線檢查在背景執行緒做：遊戲忙的時候 HTTP 可能要等上一秒，放在畫面執行緒會讓視窗卡住、點擊漏掉。"""
        while True:
            self.game_state = cli.game_state()
            if self.game_state != "ok":                  # 連不上時才看 Steam 設定檔（決定要不要顯示「自動設定」）
                try:
                    self.steam_opt = steam.option_state_cached()
                except Exception:  # noqa: BLE001
                    self.steam_opt = "unknown"
            time.sleep(GAME_POLL_S)

    def tick(self):
        _unstick_clicks()
        self._sched_tick()
        self.refresh()
        self.root.after(POLL_MS, self.tick)

    # ── 排程 ──────────────────────────────────────────────
    def _sched_tick(self):
        """每秒看一次排程：時間到了、機器人沒在跑，就開遊戲開始解任務（cli.cmd_start 的 launch）。"""
        running = bool(cli._running()) or self.busy or bool(self.upgrading)
        if self.planner.due(self.sched_cfg, datetime.now(), running, cli.take_retry):
            self._append(f"\n{datetime.now():%H:%M} 排程（{schedule.describe(self.sched_cfg)}）：開始解任務\n", "msg")
            self.run_cmd(cli.cmd_start, False, "start", True, True, settings.get("sched_deck"))
        text = self._sched_text()
        self.sched_next.config(text=text.replace("\n", "　"), fg=MUTED if self.sched_cfg is None else ACCENT_SOFT)
        self.btn_settings.set(tip="設定：自動搜索、排程、紀錄、軟體更新\n" + text)

    def _sched_text(self) -> str:
        """排程目前的狀態（設定按鈕的提示、設定視窗裡都顯示這一段）。"""
        if self.sched_cfg is None:
            return "排程：未啟用"
        nxt, today = self.planner.next, datetime.now().date()
        deck = settings.get("sched_deck")
        text = f"排程：{schedule.describe(self.sched_cfg)}" + (f"，Deck{deck}" if deck else "")
        if nxt:
            days = (nxt.date() - today).days
            text += f"\n下一次：{'' if days == 0 else '明天 ' if days == 1 else f'{nxt.month}/{nxt.day} '}{nxt:%H:%M}"
        return text

    # ── 設定視窗 ──────────────────────────────────────────
    def _build_settings(self):
        """設定視窗：左邊分頁（一般 / 排程 / 紀錄 / 關於），右邊是那一頁的內容。開視窗時就建好、先藏著
        （按設定按鈕才顯示，關閉只是藏起來），所以裡面的按鈕一直都在。每一項改了就存，沒有「儲存」按鈕；
        排程的欄位填錯時框變紅、下面寫原因，排程維持上一次正確的設定。"""
        w = self.settings_win = tk.Toplevel(self.root)
        w.withdraw()
        w.title("設定")
        w.configure(bg=BG)
        w.resizable(False, False)
        w.transient(self.root)
        w.protocol("WM_DELETE_WINDOW", w.withdraw)
        if sys.platform == "darwin":
            with contextlib.suppress(tk.TclError):
                w.tk.call("::tk::unsupported::MacWindowStyle", "appearance", w, "darkaqua")
        tf = self.f_small
        SIDE = "#111117"
        side = tk.Frame(w, bg=SIDE, padx=8, pady=10)
        side.pack(side="left", fill="y")
        tk.Frame(w, bg=LINE, width=1).pack(side="left", fill="y")
        body = tk.Frame(w, bg=BG, padx=PAD + 4, pady=PAD)
        body.pack(side="left", fill="both", expand=True)
        self.pages: dict[str, tk.Frame] = {}
        self.nav: dict[str, NavItem] = {}
        nav_w = 16 + 16 + 12 + max(self.f_body.measure(t) for t in ("一般", "排程", "紀錄", "關於")) + 28
        for name, icon in (("一般", "settings"), ("排程", "clock"), ("紀錄", "folder"), ("關於", "update")):
            self.pages[name] = tk.Frame(body, bg=BG)
            self.nav[name] = NavItem(side, name, icon, lambda n=name: self.show_page(n), self.f_body, nav_w)
            self.nav[name].pack(pady=(0, 2))

        muted = lambda parent, text, **kw: tk.Label(parent, text=text, font=self.f_small, fg=MUTED, bg=BG,
                                                    justify="left", anchor="w", wraplength=330, **kw)

        def info(parent, text):                      # ⓘ：細節放在滑鼠提示裡，平常不佔版面
            lb = tk.Label(parent, text="ⓘ", font=self.f_small, fg=FAINT, bg=BG)
            Tooltip(lb, text, tf)
            return lb

        def heading(page, title):
            row = tk.Frame(page, bg=BG)
            row.pack(fill="x", pady=(0, 10))
            tk.Label(row, text=title, font=self.f_status, fg=TEXT, bg=BG).pack(side="left")
            return row

        # 一般
        pg = self.pages["一般"]
        heading(pg, "一般")
        row = tk.Frame(pg, bg=BG)
        row.pack(fill="x")
        tk.Label(row, text="自動搜索", font=self.f_body, fg=TEXT, bg=BG).pack(side="left")
        self.chk_search = Switch(row, self.set_search, settings.get("search"), tip_font=tf)
        self.chk_search.pack(side="right")
        muted(pg, "清單沒有可以開的任務時，行動力夠就搜索還沒完成的地圖再繼續打。執行中改也會生效。").pack(fill="x", pady=(4, 0))
        row = tk.Frame(pg, bg=BG)
        row.pack(fill="x", pady=(16, 0))
        tk.Label(row, text="任務選路", font=self.f_body, fg=TEXT, bg=BG).pack(side="left")
        info(row, "最多資源：走能拿到最多寶箱、寶石、EXP 的路線（數量一樣時依 EXP > 藍 > 紅 > 綠 > 寶石；"
                  "隊伍 HP 低於一半時沒獎勵的戰鬥能避就避，低於 30% 寧可少拿也不打）。\n"
                  "最少打鬥：戰鬥越少越好，一樣少時拿最多獎勵。\n"
                  "紅寶箱多是角色卡、綠寶箱是武器 / 事件卡、藍寶箱是頭像道具。").pack(side="left", padx=(6, 0))
        r2 = tk.Frame(pg, bg=BG)
        r2.pack(fill="x")
        self.route_ui = {}
        for key, text in (("resources", "最多資源（寶箱、卡牌）"), ("fewest", "最少打鬥")):
            self.route_ui[key] = Radio(r2, text, lambda v, k=key: self.set_route(k), False, font=self.f_body, height=30)
            self.route_ui[key].pack(side="left", padx=(0, 14))
        muted(pg, "下一步選路時就會用新的設定。").pack(fill="x", pady=(2, 0))

        # 排程
        pg = self.pages["排程"]
        hd = heading(pg, "排程")
        on = Switch(hd, lambda v: save(), False)
        on.pack(side="right")
        grid = tk.Frame(pg, bg=BG)
        grid.pack(fill="x")
        lab = lambda text, r: tk.Label(grid, text=text, font=self.f_body, fg=MUTED, bg=BG).grid(row=r, column=0, sticky="nw",
                                                                                              padx=(0, 14), pady=(4, 0))
        lab("頻率", 0)
        r1 = tk.Frame(grid, bg=BG)
        r1.grid(row=0, column=1, sticky="w")
        every = Radio(r1, "每隔", lambda v: (pick("every"), save()), True, font=self.f_body, height=30)
        every.pack(side="left")
        e_every = self._entry(r1, "", 4)
        e_every.pack(side="left", padx=(4, 6))
        tk.Label(r1, text="小時", font=self.f_body, fg=MUTED, bg=BG).pack(side="left")
        info(r1, "從上一次執行結束起算；可以填小數，例如 1.5").pack(side="left", padx=(6, 0))
        r2 = tk.Frame(grid, bg=BG)
        r2.grid(row=1, column=1, sticky="w")
        times = Radio(r2, "每天", lambda v: (pick("times"), save()), False, font=self.f_body, height=30)
        times.pack(side="left")
        e_times = self._entry(r2, "", 15)
        e_times.pack(side="left", padx=(4, 6))
        info(r2, "24 小時制，用逗號分開，例如 08:00, 20:30。\n晚了超過 30 分鐘（例如電腦在睡覺）就不補跑，等下一個時間。").pack(side="left")
        lab("隊伍", 2)
        r3 = tk.Frame(grid, bg=BG)
        r3.grid(row=2, column=1, sticky="w", pady=(8, 0))
        deck = Stepper(r3, lambda v: save(), self.f_body)
        deck.pack(side="left")
        info(r3, "任務畫面左下的隊伍編號。「目前選的」= 用遊戲裡選好的那一組。\n沒有這一組或是空的就不開始，紀錄裡會寫原因。").pack(side="left", padx=(6, 0))
        err = tk.Label(pg, text="", font=self.f_small, fg=BAD, bg=BG, anchor="w", justify="left", wraplength=330)
        row = tk.Frame(pg, bg=BG)
        row.pack(fill="x", pady=(14, 0))
        tk.Label(row, text="登入時自動開啟 ulbot", font=self.f_body, fg=TEXT, bg=BG).pack(side="left")
        info(row, "登入電腦（重開機後）自動打開 ulbot 視窗，排程才會繼續執行。\n「每隔」的排程從視窗打開時重新起算。").pack(side="left", padx=(6, 0))
        self.chk_login = Switch(row, self.set_autostart, False, tip_font=tf)
        self.chk_login.pack(side="right")
        self.login_err = tk.Label(pg, text="", font=self.f_small, fg=BAD, bg=BG, anchor="w", justify="left", wraplength=330)
        self.login_row = row
        foot = tk.Frame(pg, bg=BG)
        foot.pack(fill="x", pady=(14, 0))
        self.sched_next = tk.Label(foot, text="", font=self.f_small, fg=MUTED, bg=BG, anchor="w", justify="left")
        self.sched_next.pack(fill="x")
        muted(foot, "時間到會自己開遊戲、走到任務畫面；排程開的遊戲，解完會回大廳收下獎勵再關掉。ulbot 視窗要開著（可以縮小）。").pack(fill="x", pady=(4, 0))

        def pick(mode):                              # 兩個選項只能選一個
            every.set(mode == "every")
            times.set(mode == "times")
        for e, mode in ((e_every, "every"), (e_times, "times")):
            e.bind("<FocusIn>", lambda _e, m=mode: (pick(m), save()), add="+")    # 點進哪一格就是用哪一種
            e.bind("<KeyRelease>", lambda _e: save(), add="+")

        def mark(bad: set):
            for key, e in (("every", e_every), ("times", e_times)):
                e.config(highlightbackground=BAD if key in bad else LINE, highlightcolor=BAD if key in bad else ACCENT)

        def fill():                                  # 把設定檔目前的值填進欄位（每次打開視窗都重填）
            c = settings.load()
            self.chk_search.set(c["search"])
            self._show_route(c["route"])
            self.chk_login.set(autostart.enabled())
            self.login_err.pack_forget()
            on.set(c["sched_on"])
            pick(c["sched_mode"] if c["sched_mode"] == "times" else "every")
            for e, v in ((e_every, f"{c['sched_every'] / 60:g}"), (e_times, c["sched_times"])):
                e.delete(0, "end")
                e.insert(0, v)
            deck.set(c["sched_deck"] or 0)
            mark(set())
            err.pack_forget()

        def save():
            """每改一項就存。欄位填錯：框變紅、寫原因，排程維持上一次正確的設定。"""
            c = settings.load()
            mode = "times" if times.value else "every"
            bad, why = set(), ""
            try:
                tm = schedule.format_times(schedule.parse_times(e_times.get())) if mode == "times" else c["sched_times"]
            except ValueError as e:
                tm, bad, why = c["sched_times"], {"times"}, str(e)
            mins = c["sched_every"]
            if mode == "every":
                try:
                    mins = round(float(e_every.get().strip()) * 60)
                    if mins < schedule.MIN_EVERY:
                        bad, why = {"every"}, f"「每隔」至少要 {schedule.MIN_EVERY} 分鐘"
                except ValueError:
                    bad, why = {"every"}, "「每隔」請填小時數，例如 3 或 1.5"
            mark(bad)
            if bad:
                err.config(text=why)
                err.pack(fill="x", pady=(8, 0), after=grid)
                return
            new = {"sched_on": on.value, "sched_mode": mode, "sched_every": int(mins), "sched_times": tm,
                   "sched_deck": deck.value}
            if not all(settings.put(k, v) for k, v in new.items()):
                err.config(text=f"設定存不了（{settings.FILE}）")
                err.pack(fill="x", pady=(8, 0), after=grid)
                return
            err.pack_forget()
            self.sched_cfg = schedule.config(settings.load())
            self._sched_tick()

        # 紀錄
        pg = self.pages["紀錄"]
        heading(pg, "紀錄")
        muted(pg, "每次執行的 log.txt、game.jsonl 和截圖都在這裡；截圖保留 7 天，文字紀錄一直保留。").pack(fill="x")
        txt = "打開紀錄資料夾"
        self.btn_runs = Button(pg, self.open_runs, "ghost", 14 + 16 + Button.GAP + self.f_body.measure(txt) + 14, 30,
                               icon="folder", icon_size=15, text=txt, font=self.f_body)
        self.btn_runs.pack(anchor="w", pady=(12, 6))
        self.runs_last = tk.Label(pg, text="", font=self.f_small, fg=MUTED, bg=BG, anchor="w")
        self.runs_last.pack(fill="x")
        tk.Label(pg, text=str(RUNS), font=MONO, fg=FAINT, bg=BG, anchor="w", justify="left",
                 wraplength=330).pack(fill="x", pady=(2, 0))

        # 關於
        pg = self.pages["關於"]
        heading(pg, "關於")
        ver, _, detail = cli.version_str().partition("（")          # 「ulbot 0.1.23（提交，時間）」：版本一行、細節一行
        tk.Label(pg, text=ver, font=self.f_body, fg=TEXT, bg=BG, anchor="w").pack(fill="x")
        if detail:
            muted(pg, detail.rstrip("）")).pack(fill="x", pady=(2, 0))
        txt = "檢查更新"
        self.btn_update = Button(pg, self.check_update_now, "ghost", 14 + 16 + Button.GAP + self.f_body.measure(txt) + 14, 30,
                                 icon="update", icon_size=15, text=txt, font=self.f_body)
        self.btn_update.pack(anchor="w", pady=(12, 6))
        self.update_msg = tk.Label(pg, text="查 GitHub 上有沒有新版；有的話會問要不要升級。", font=self.f_small, fg=MUTED, bg=BG,
                                   anchor="w", justify="left")
        self.update_msg.pack(fill="x")

        # 每一頁一樣大（換頁時視窗不跳動）：量最大的那一頁
        mw = mh = 0
        for page in self.pages.values():
            page.pack(fill="both", expand=True)
            body.update_idletasks()
            mw, mh = max(mw, page.winfo_reqwidth()), max(mh, page.winfo_reqheight())
            page.pack_forget()
        body.config(width=max(mw, 340) + 2 * (PAD + 4), height=mh + 2 * PAD + 30)
        body.pack_propagate(False)
        self.sched_ui = {"on": on, "every": every, "times": times, "e_every": e_every, "e_times": e_times, "deck": deck, "err": err,
                         "pick": pick, "save": save, "fill": fill}     # 給介面檢查（packaging/windows/test_gui.py）用
        fill()
        self.show_page("一般")

    def show_page(self, name: str):
        for n, page in self.pages.items():
            if n == name:
                page.pack(fill="both", expand=True)
            else:
                page.pack_forget()
            self.nav[n].select(n == name)
        self.page = name

    def set_autostart(self, on: bool):
        """登入時自動開啟：直接改系統的登入項目（autostart.py），改不了就說明原因、開關撥回去。"""
        self.login_err.pack_forget()
        try:
            autostart.set(on)
        except (OSError, RuntimeError) as e:
            self.login_err.config(text=f"設定不了：{e}")
            self.login_err.pack(fill="x", pady=(4, 0), after=self.login_row)
        self.chk_login.set(autostart.enabled())

    def open_settings(self):
        w = self.settings_win
        if w.state() == "withdrawn":
            self.sched_ui["fill"]()
            w.update_idletasks()
            w.geometry(f"+{self.root.winfo_rootx() + 24}+{self.root.winfo_rooty() + 44}")
            w.deiconify()
        w.lift()

    @staticmethod
    def _entry(parent, text: str, width: int) -> tk.Entry:
        e = tk.Entry(parent, width=width, font=MONO, bg=PANEL, fg=TEXT, insertbackground=TEXT, relief="flat",
                     highlightthickness=1, highlightbackground=LINE, highlightcolor=ACCENT)
        e.insert(0, text)
        return e

    # ── 動作 ──────────────────────────────────────────────
    def toggle(self):
        if cli._running():
            self.run_cmd(cli.cmd_stop)
        else:
            self.run_cmd(cli.cmd_start, False)       # 遊戲沒開會先開、不在任務畫面會自己走過去；解完不關（排程才關）

    def run_cmd(self, fn, *args):
        """在背景執行緒跑 cli 指令（啟動最多要等 10 秒），把它印出的訊息加到紀錄框。"""
        if self.busy:
            return
        self.busy = True
        self.refresh()

        def work():
            buf = _Progress(lambda line: self.root.after(0, self._progress, line))
            try:
                with contextlib.redirect_stdout(buf):
                    fn(*args)
            except BaseException as e:  # noqa: BLE001  SystemExit 等也要顯示
                buf.write(f"\n錯誤：{e}\n")
            self.root.after(0, self.done, buf.getvalue())

        threading.Thread(target=work, daemon=True).start()

    def _progress(self, line: str):
        if self.busy:
            self.progress.config(text=line)
            self.progress.pack(fill="x", padx=PAD, pady=(0, 8), before=self.panel)

    def done(self, msg: str):
        self.progress.pack_forget()
        self.busy = False
        self._shown = None
        self.refresh()
        if msg.strip():
            self._append(f"\n{msg.strip()}\n", "msg")

    def open_runs(self):
        try:
            RUNS.mkdir(parents=True, exist_ok=True)
            open_folder(RUNS)
        except Exception as e:  # noqa: BLE001  打不開也要讓人看到原因，不要靜靜失敗
            self._append(f"\n無法打開紀錄資料夾（{RUNS}）：{e}\n", "bad")
            return
        self.btn_runs.flash("check", "打開紀錄資料夾")

    def set_search(self, on: bool):
        """勾選 / 取消「自動搜索」：存進設定，背景的機器人下次要搜索前會讀到。"""
        if not settings.put("search", on):
            self.chk_search.set(not on)
            self._append(f"\n無法儲存設定（{settings.FILE}）\n", "bad")

    def _show_route(self, mode: str):
        mode = mode if mode in self.route_ui else "resources"
        for k, r in self.route_ui.items():
            r.set(k == mode)

    def set_route(self, mode: str):
        """選「最多資源 / 最少打鬥」：存進設定，背景的機器人下一步選路時會讀到。"""
        old = settings.get("route")
        self._show_route(mode)
        if not settings.put("route", mode):
            self._show_route(old)
            self._append(f"\n無法儲存設定（{settings.FILE}）\n", "bad")

    @staticmethod
    def _can_setup(state: str, opt: str) -> bool:
        """要不要顯示「自動設定」：遊戲開著但沒開放連線，或遊戲沒開而 Steam 設定檔裡沒有啟動選項。
        Windows 看不到遊戲的啟動選項（unknown）：設定檔已經有了就是還在啟動，不顯示。"""
        if state == "closed":
            return opt == "missing"
        if state == "unknown":
            return opt != "set"
        return cli.needs_port_setup(state)

    @staticmethod
    def _hint(state: str, opt: str, auto: bool) -> str:
        if not auto:
            if state == "closed":
                return "還沒開啟遊戲：按 ▶ 會從 Steam 啟動遊戲、走到任務畫面，再開始解任務。"
            return cli.game_hint(state)
        if state == "closed":
            return (f"還沒開啟遊戲，Steam 啟動選項也還沒有\n{cli.PORT_OPTION}：\n"
                    "按「自動設定」會加上並啟動遊戲，或複製後自己貼上。")
        what = f"連接埠是 {state[5:]}，ulbot 要用 {cli.GAME_PORT}" if state.startswith("port:") else "沒有開放連線"
        return (f"遊戲開著，但{what}。\nSteam 啟動選項要加上 {cli.PORT_OPTION}：\n"
                "按「自動設定」（會關閉並重開遊戲和 Steam），或複製後自己貼上。")

    def setup_steam(self):
        steps = [] if self.game_state == "closed" else ["關閉遊戲（進行中的對戰會中斷）"]
        steps += ["結束 Steam", f"在 Unlight: Revive 的啟動選項加上 {cli.PORT_OPTION}（原本的其他選項保留，設定檔先備份）",
                  "重新打開 Steam 並啟動遊戲"]
        msg = "要自動設定 Steam 啟動選項嗎？\n\n" + "\n".join(f"・{x}" for x in steps)
        if messagebox.askokcancel("ulbot", msg):
            self.run_cmd(cli.cmd_setup_steam, True)

    def copy_option(self):
        """把 Steam 啟動選項要填的那一段放進剪貼簿。"""
        self.root.clipboard_clear()
        self.root.clipboard_append(cli.PORT_OPTION)
        self.btn_copy.flash("check")

    def on_close(self):
        if self.upgrading:
            if not messagebox.askokcancel("ulbot", "正在升級，關閉視窗會取消升級。\n要關閉嗎？"):
                return
            self._up_cancel.set()
        if cli._running():
            ans = messagebox.askyesnocancel("ulbot", "機器人還在背景執行。\n要一併停止嗎？\n\n是：停止後關閉　否：讓它繼續跑，只關閉視窗")
            if ans is None:
                return
            if ans:
                with contextlib.redirect_stdout(io.StringIO()):
                    cli.cmd_stop()
        self.root.destroy()

    # ── 畫面更新 ──────────────────────────────────────────
    def refresh(self):
        pid, out = _current_run()
        state = self.game_state
        ok = state == "ok"
        rec = bool(out and out.name.endswith("-rec"))
        opt = self.steam_opt
        view = (self.busy, bool(pid), rec, state, str(out), opt)
        if view != self._view:                       # 只在狀態改變時更新文字與按鈕
            self._view = view
            when = _run_time(out)
            if self.busy:
                status, color, tip = "處理中…", MUTED, ""
            elif pid:
                status, color = ("● 記錄中" if rec else "● 解任務中"), GOOD
                tip = f"{when} 開始 · " + ("只記錄，不會操作遊戲" if rec else "執行時會鎖定遊戲的輸入")
            elif ok:
                status, color, tip = "● 待命", MUTED, f"已連上遊戲（127.0.0.1:{cli.GAME_PORT}）"
            else:
                status, color, tip = ("○ 啟動中" if state == "starting" else "○ 未連線"), (MUTED if state == "starting" else WARN), ""
            if pid and not ok:
                tip += "\n" + cli.game_hint(state)
            self.status.config(text=status, fg=color)
            self.status_tip.text = tip

            idle = not self.busy
            if ok:                                   # 沒連上才多一行：說明原因；遊戲開著卻連不上時告訴使用者去哪裡設定
                self.hint.pack_forget()
            else:
                auto = self._can_setup(state, opt) and not pid
                manual = cli.needs_port_setup(state) or auto
                self.sub.config(text=self._hint(state, opt, auto), fg=MUTED if state == "starting" else WARN)
                self.btn_copy.pack_forget()
                self.btn_setup.pack_forget()
                if auto:
                    self.btn_setup.pack(side="left", padx=(0, 6))
                    self.btn_setup.set(enabled=idle)
                if manual:
                    self.btn_copy.pack(side="left")
                if manual or auto:
                    self.hint_btns.pack(side="top", anchor="w", pady=(6, 0))
                else:
                    self.hint_btns.pack_forget()
                self.hint.pack(fill="x", padx=PAD, pady=(0, 8), before=self.panel)

            if pid:
                self.btn_main.set(icon="stop", kind="danger", enabled=idle, tip="停止")
            else:
                can = ok or state == "starting" or (state == "closed" and opt != "missing")   # 遊戲沒開：開始時自己開
                self.btn_main.set(icon="play", kind="primary", enabled=idle and can,
                                  tip="開始解任務（不在任務畫面會自己走過去；用遊戲裡目前選的隊伍）" if ok else
                                  "開始解任務（會先啟動遊戲、走到任務畫面）" if can else "開始解任務（要先連上遊戲）")
            self.btn_rec.set(enabled=idle and not pid and ok)
            self.runs_last.config(text=f"{'這次' if pid else '上一次'}的紀錄：{out.name}" if out else "還沒有紀錄")
        self._show_log(out)

    def _show_log(self, out: Path | None):
        f = out / "log.txt" if out else None
        try:
            st = f.stat() if f else None
        except OSError:
            st = None
        key = (str(f), st.st_size if st else None, st.st_mtime if st else None)
        if key == self._shown:
            return
        self._shown = key
        lines: list[str] = []
        if st:
            try:
                with open(f, "rb") as fh:
                    start = max(0, st.st_size - LOG_TAIL_BYTES)
                    fh.seek(start)
                    data = fh.read().decode("utf-8", errors="replace")
                lines = data.splitlines()[1 if start else 0:][-LOG_LINES:]     # 從中間開始讀時，第一行是半行
            except OSError:
                lines = []
        first = key[0] != getattr(self, "_shown_file", None)     # 換了一個紀錄檔（或剛打開）：直接捲到底
        self._shown_file = key[0]
        at_end = first or self.log.yview()[1] >= 0.999
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        if not lines:
            self.log.insert("end", "還沒有紀錄。開始解任務後，這裡會即時顯示進度。", "detail")
        for line in lines:
            self._insert_line(line)
        self.log.config(state="disabled")
        if at_end:
            self.log.see("end")
            if first:                                # 視窗剛建立時還沒有版面，等畫出來後再捲一次
                self.log.after(300, lambda: self.log.see("end"))

    def _insert_line(self, line: str):
        """依內容上色：時間淡灰、回合開頭紫、細節灰、錯誤紅、過關 / 開始綠。"""
        m = re.match(r"(\d\d:\d\d:\d\d )(.*)", line)
        if not m:
            self.log.insert("end", line + "\n", "detail")
            return
        t, body = m.groups()
        if "!!" in body or "錯誤" in body:
            tag = "bad"
        elif re.match(r"(QUEST CLEAR|開始任務|搜索任務|結束：|ulbot start)", body):
            tag = "good"
        elif re.match(r"T\d+ ", body):
            tag = "turn"
        elif body.startswith("    "):
            tag = "detail"
        else:
            tag = None
        self.log.insert("end", t, "time")
        self.log.insert("end", body + "\n", tag)

    def _append(self, s: str, tag: str | None = None):
        self.log.config(state="normal")
        self.log.insert("end", s, tag)
        self.log.config(state="disabled")
        self.log.see("end")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
