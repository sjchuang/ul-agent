"""ulbot 的視窗介面（macOS app / Windows 程式打開時看到的畫面）。

功能和指令列一樣：開始解任務、只記錄、停止，並即時顯示這次（或上一次）執行的紀錄。
機器人本身在背景程序執行，關掉視窗不會停止它（關閉時會詢問）。

外觀：深色主題，配合 app 圖示（黑底、白玫瑰、紫色線條）。按鈕用 Canvas 自己畫，
因為 macOS 的原生按鈕不能改顏色。
"""
from __future__ import annotations

import contextlib
import io
import re
import sys
import threading
import time
import tkinter as tk
import tkinter.font as tkfont
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from . import cli
from .paths import RUNS, WINDOWS, open_folder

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


class Button(tk.Canvas):
    """圓角按鈕。只在外觀真的改變時重畫（避免按下的那一下被重設取消）。

    按下（ButtonPress）就執行，不等放開：macOS 的 Tk 8.6 在副螢幕（和主螢幕 Retina 倍率不同、座標為負）上，
    放開事件的座標與 Enter/Leave 都可能不準，只有「按下」一定會送到游標底下的按鈕。按下時會變暗，讓人看到有按到。
    """

    STYLES = {   # kind: (底色, 滑過底色, 按下底色, 文字色, 邊框)
        "primary": (ACCENT, ACCENT_HI, "#7346E0", "#FFFFFF", None),
        "danger": (BAD, BAD_HI, "#E5505F", "#FFFFFF", None),
        "ghost": (BG, "#1C1C25", "#2A2A36", TEXT, LINE),
    }

    def __init__(self, master, text: str, command, kind: str = "primary", width: int = 150, height: int = 40, font=None):
        super().__init__(master, width=width, height=height, bg=master["bg"], highlightthickness=0, bd=0, cursor="hand2")
        self.command, self.font = command, font
        self.w, self.h = width, height
        self.state_ = {"text": text, "kind": kind, "enabled": True}
        self.hover = self.pressed = False
        self.flash_text: str | None = None
        self._flash_job = None
        self.bind("<Enter>", lambda e: self._hover(True))
        self.bind("<Leave>", lambda e: self._hover(False))
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    def set(self, **kw):
        new = {**self.state_, **kw}
        if new != self.state_:
            self.state_ = new
            self.config(cursor="hand2" if new["enabled"] else "arrow")
            self._draw()

    def flash(self, text: str, ms: int = 1500):
        """暫時把按鈕文字換成 text（例如「已打開 ✓」），ms 毫秒後換回來。"""
        if self._flash_job:
            self.after_cancel(self._flash_job)
        self.flash_text = text
        self._draw()

        def back():
            self.flash_text, self._flash_job = None, None
            self._draw()
        self._flash_job = self.after(ms, back)

    def _hover(self, on: bool):
        self.hover = on
        self._draw()

    def _press(self, _e):
        if not self.state_["enabled"]:
            return
        self.pressed = True
        self._draw()
        self.update_idletasks()                      # 先把按下的樣子畫出來，再執行（指令可能要一點時間）
        self.command()
        self.after(150, self._unpress)               # 放開事件可能收不到：自己恢復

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
        self.create_text(self.w / 2, self.h / 2, text=self.flash_text or s["text"], fill=fg, font=self.font)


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

        # ── 狀態 ──
        mid = tk.Frame(root, bg=BG)
        mid.pack(fill="x", padx=24, pady=(22, 0))
        self.status = tk.Label(mid, text="", font=self.f_status, fg=TEXT, bg=BG, anchor="w")
        self.status.pack(fill="x")
        self.sub = tk.Label(mid, text="", font=self.f_body, fg=MUTED, bg=BG, anchor="w", justify="left")
        self.sub.pack(fill="x", pady=(4, 0))

        # ── 按鈕 ──
        bar = tk.Frame(root, bg=BG)
        bar.pack(fill="x", padx=24, pady=(18, 14))
        self.btn_main = Button(bar, "開始解任務", self.toggle, "primary", 150, 42, self.f_btn)
        self.btn_main.pack(side="left")
        self.btn_rec = Button(bar, "只記錄", lambda: self.run_cmd(cli.cmd_start, False, "record"), "ghost", 96, 42, self.f_body)
        self.btn_rec.pack(side="left", padx=(10, 0))
        self.btn_runs = Button(bar, "紀錄資料夾", self.open_runs, "ghost", 112, 42, self.f_body)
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
                           padx=14, pady=12, insertbackground=PANEL, selectbackground="#3A2F5C", state="disabled",
                           cursor="arrow")
        self.log.pack(fill="both", expand=True)
        for tag, color in (("time", FAINT), ("turn", ACCENT_SOFT), ("detail", "#6E6E80"), ("good", GOOD),
                           ("bad", BAD), ("msg", WARN)):
            self.log.tag_configure(tag, foreground=color)

        root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.game_ok = False
        threading.Thread(target=self._poll_game, daemon=True).start()
        self.tick()

    def _poll_game(self):
        """遊戲連線檢查在背景執行緒做：遊戲忙的時候 HTTP 可能要等上一秒，放在畫面執行緒會讓視窗卡住、點擊漏掉。"""
        while True:
            self.game_ok = cli._game_reachable()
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
        self.btn_runs.flash("已打開 ✓")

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
        ok = self.game_ok
        rec = bool(out and out.name.endswith("-rec"))
        view = (self.busy, bool(pid), rec, ok, str(out))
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
            if not ok:
                sub, sfg = "沒有偵測到遊戲：請以 --remote-debugging-port=9222 啟動，停在任務地圖並選好隊伍", WARN
            elif pid:
                sub, sfg = (f"{when} 開始 · 只記錄，不會操作遊戲" if rec else f"{when} 開始 · 執行時會鎖定遊戲的輸入"), MUTED
            else:
                sub, sfg = (f"上一次：{when}" if when else "遊戲已就緒，停在任務地圖並選好隊伍後按開始"), MUTED
            self.sub.config(text=sub, fg=sfg)

            self.game.config(text="● 遊戲已連線" if ok else "○ 未連線", fg=GOOD if ok else WARN)
            idle = not self.busy
            if pid:
                self.btn_main.set(text="停止", kind="danger", enabled=idle)
            else:
                self.btn_main.set(text="開始解任務", kind="primary", enabled=idle and ok)
            self.btn_rec.set(enabled=idle and not pid and ok)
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
            self.log.insert("end", "還沒有紀錄。按「開始解任務」後，這裡會即時顯示進度。", "detail")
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
        elif re.match(r"(QUEST CLEAR|開始任務|結束：|ulbot start)", body):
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
