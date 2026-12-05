"""ulbot 的視窗介面（macOS app / Windows 程式打開時看到的畫面）。

功能和指令列一樣：開始解任務、只記錄、停止、重新啟動、升級，並即時顯示這次（或上一次）執行的紀錄。
機器人本身在背景程序執行，關掉視窗不會停止它（關閉時會詢問）。

外觀：深色主題，配合 app 圖示（黑底、白玫瑰、紫色線條）。按鈕用 Canvas 自己畫，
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

from . import cli, icons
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

MONO = ("Consolas", 10) if WINDOWS else ("Menlo", 11)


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


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.busy = False
        self._shown: tuple | None = None
        self._view: tuple | None = None
        root.title("ulbot")
        root.configure(bg=BG)
        root.geometry("780x560")
        root.minsize(600, 420)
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
        self.f_brand, self.f_status = F(15, "bold"), F(22, "bold")
        self.f_body, self.f_small, self.f_btn = F(12), F(11), F(13, "bold")

        # ── 頂列：logo、名稱、遊戲連線 ──
        top = tk.Frame(root, bg=BG)
        top.pack(fill="x", padx=24, pady=(18, 0))
        try:
            self._logo = tk.PhotoImage(file=str(HERE / "logo_small.png"))
            tk.Label(top, image=self._logo, bg=BG, bd=0).pack(side="left")
        except tk.TclError:
            pass
        tk.Label(top, text="ulbot", font=self.f_brand, fg=TEXT, bg=BG).pack(side="left", padx=(10, 0))
        self.game = tk.Label(top, text="", font=self.f_small, bg=BG)
        self.game.pack(side="right")
        self.game_tip = Tooltip(self.game, "", self.f_small)
        self.top = top
        self.btn_upgrade: Button | None = None          # 有新版時才出現在連線狀態左邊

        # ── 狀態 ──
        mid = tk.Frame(root, bg=BG)
        mid.pack(fill="x", padx=24, pady=(22, 0))
        self.status = tk.Label(mid, text="", font=self.f_status, fg=TEXT, bg=BG, anchor="w")
        self.status.pack(fill="x")
        hint = tk.Frame(mid, bg=BG)                      # 說明文字；要改 Steam 啟動選項時右邊多一個「複製」按鈕
        hint.pack(fill="x", pady=(4, 0))
        self.sub = tk.Label(hint, text="", font=self.f_body, fg=MUTED, bg=BG, anchor="w", justify="left")
        self.sub.pack(side="left", fill="x", expand=True)
        self.btn_copy = Button(hint, self.copy_option, "ghost", 32, 32, icon="copy", icon_size=15,
                               tip=f"複製 {cli.PORT_OPTION}", tip_font=self.f_small)
        mid.bind("<Configure>", lambda e: self.sub.config(wraplength=max(240, e.width - 56)))
        self.notice = tk.Label(mid, text="", font=self.f_body, bg=BG, anchor="w", justify="left")   # 升級結果等短暫提示

        # ── 按鈕 ──
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=24, pady=(18, 14))
        tf = self.f_small
        self.btn_main = Button(bar, self.toggle, "primary", 76, 42, icon="play", icon_size=20, tip="開始解任務", tip_font=tf)
        self.btn_main.pack(side="left")
        self.btn_rec = Button(bar, lambda: self.run_cmd(cli.cmd_start, False, "record"), icon="record", tip_font=tf,
                              tip="只記錄：你自己玩，ulbot 在背景記下遊戲狀態，不操作遊戲")
        self.btn_rec.pack(side="left", padx=(10, 0))
        self.btn_restart = Button(bar, lambda: self.run_cmd(cli.cmd_restart, False), icon="restart", tip_font=tf)
        self.btn_restart.pack(side="left", padx=(10, 0))
        self.btn_runs = Button(bar, self.open_runs, icon="folder", tip="打開紀錄資料夾", tip_font=tf)
        self.btn_runs.pack(side="right")

        # ── 底列（先放：視窗變矮時紀錄框縮，底列不會被擠掉）──
        foot = tk.Frame(root, bg=BG)
        foot.pack(side="bottom", fill="x", padx=24, pady=(10, 14))
        tk.Label(foot, text=cli.version_str().split("（")[0], font=self.f_small, fg=FAINT, bg=BG).pack(side="left")
        self.where = tk.Label(foot, text="", font=self.f_small, fg=FAINT, bg=BG)
        self.where.pack(side="right")

        # ── 紀錄 ──
        panel = tk.Frame(root, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        panel.pack(fill="both", expand=True, padx=24)
        self.log = tk.Text(panel, wrap="none", font=MONO, bg=PANEL, fg="#B9B9C8", bd=0, highlightthickness=0, height=8,
                           padx=14, pady=12, insertbackground=PANEL, selectbackground="#3A2F5C", state="disabled")
        self.log.pack(fill="both", expand=True)
        for tag, color in (("time", FAINT), ("turn", ACCENT_SOFT), ("detail", "#6E6E80"), ("good", GOOD),
                           ("bad", BAD), ("msg", WARN)):
            self.log.tag_configure(tag, foreground=color)

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.game_state = "closed"                      # cli.game_state() 的結果，由背景執行緒更新
        threading.Thread(target=self._poll_game, daemon=True).start()
        self.tick()
        self._show_upgrade_result()
        threading.Thread(target=self._check_update, daemon=True).start()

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

    def _offer_upgrade(self, latest: str):
        if self.btn_upgrade is None:
            width = 14 + Button.GAP + self.f_small.measure(latest) + 26
            self.btn_upgrade = Button(self.top, lambda: self.upgrade(latest), "soft", width, 30, icon="upgrade", text=latest,
                                      font=self.f_small, icon_size=14, tip=f"有新版：升級到 {latest}", tip_font=self.f_small)
            self.btn_upgrade.pack(side="right", padx=(0, 14))

    def upgrade(self, latest: str):
        msg = f"要升級到 {latest} 嗎？\n\n視窗會先關閉，裝好後自動重新打開（約半分鐘到一分鐘）。"
        if cli._running():
            msg += "\n背景執行中的機器人會先停止，裝好後自動重新開始。"
        if not messagebox.askokcancel("ulbot", msg):
            return
        try:
            cli.HOME.mkdir(parents=True, exist_ok=True)
            with open(cli.UPGRADE_LOG, "wb") as f:
                subprocess.Popen(self_cmd("upgrade", "--gui-pid", str(os.getpid())), stdout=f, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"}, **cli._detach())
        except OSError as e:
            self._append(f"\n無法開始升級：{e}\n", "bad")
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
        else:
            why = ""
            with contextlib.suppress(OSError):
                lines = [x for x in cli.UPGRADE_LOG.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
                why = lines[-1].strip()[:120] if lines else ""
            self.show_notice(f"升級失敗{'：' + why if why else ''}（詳細：{cli.UPGRADE_LOG}）", BAD, 120_000)
        with contextlib.suppress(OSError):
            f.unlink()

    def show_notice(self, text: str, color: str, ms: int):
        self.notice.config(text=text, fg=color)
        self.notice.pack(fill="x", pady=(6, 0))
        self.root.after(ms, self.notice.pack_forget)

    def _poll_game(self):
        """遊戲連線檢查在背景執行緒做：遊戲忙的時候 HTTP 可能要等上一秒，放在畫面執行緒會讓視窗卡住、點擊漏掉。"""
        while True:
            self.game_state = cli.game_state()
            time.sleep(GAME_POLL_S)

    def tick(self):
        self.refresh()
        self.root.after(POLL_MS, self.tick)

    # ── 動作 ──────────────────────────────────────────────
    def toggle(self):
        if cli._running():
            self.run_cmd(cli.cmd_stop)
        else:
            self.run_cmd(cli.cmd_start, False)

    def run_cmd(self, fn, *args):
        """在背景執行緒跑 cli 指令（啟動最多要等 10 秒），把它印出的訊息加到紀錄框。"""
        if self.busy:
            return
        self.busy = True
        self.refresh()

        def work():
            buf = io.StringIO()
            try:
                with contextlib.redirect_stdout(buf):
                    fn(*args)
            except BaseException as e:  # noqa: BLE001  SystemExit 等也要顯示
                buf.write(f"\n錯誤：{e}\n")
            self.root.after(0, self.done, buf.getvalue())

        threading.Thread(target=work, daemon=True).start()

    def done(self, msg: str):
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
        self.btn_runs.flash("check")

    def copy_option(self):
        """把 Steam 啟動選項要填的那一段放進剪貼簿。"""
        self.root.clipboard_clear()
        self.root.clipboard_append(cli.PORT_OPTION)
        self.btn_copy.flash("check")

    def on_close(self):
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
        view = (self.busy, bool(pid), rec, state, str(out))
        if view != self._view:                       # 只在狀態改變時更新文字與按鈕
            self._view = view
            if self.busy:
                status, color = "處理中…", MUTED
            elif pid:
                status, color = ("● 記錄中" if rec else "● 解任務中"), GOOD
            else:
                status, color = "待命", TEXT
            self.status.config(text=status, fg=color)

            when = _run_time(out)
            if not ok:                               # 沒連上：說明原因；遊戲開著卻連不上時告訴使用者去哪裡設定
                sub, sfg = cli.game_hint(state), (MUTED if state == "starting" else WARN)
            elif pid:
                sub, sfg = (f"{when} 開始 · 只記錄，不會操作遊戲" if rec else f"{when} 開始 · 執行時會鎖定遊戲的輸入"), MUTED
            else:
                sub, sfg = (f"上一次：{when}" if when else "停在任務地圖、選好隊伍後按開始"), MUTED
            self.sub.config(text=sub, fg=sfg)
            if cli.needs_port_setup(state):
                self.btn_copy.pack(side="right", anchor="n", padx=(12, 0))
            else:
                self.btn_copy.pack_forget()

            label = "● 已連線" if ok else ("○ 啟動中" if state == "starting" else "○ 未連線")
            self.game.config(text=label, fg=GOOD if ok else (MUTED if state == "starting" else WARN))
            self.game_tip.text = f"已連上遊戲（127.0.0.1:{cli.GAME_PORT}）" if ok else cli.game_hint(state)
            idle = not self.busy
            need = "" if ok else "（要先連上遊戲）"
            if pid:
                self.btn_main.set(icon="stop", kind="danger", enabled=idle, tip="停止")
            else:
                self.btn_main.set(icon="play", kind="primary", enabled=idle and ok, tip="開始解任務" + need)
            self.btn_rec.set(enabled=idle and not pid and ok)
            self.btn_restart.set(enabled=idle and bool(pid) and ok,
                                 tip="重新啟動：停止後重新開始，進行中的任務會接續打" if pid else "重新啟動（機器人執行中才能用）")
            self.where.config(text=f"{'這次' if pid else '上一次'}的紀錄 · {out.name}" if out else "")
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
