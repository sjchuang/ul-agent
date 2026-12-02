"""ulbot 的視窗介面（macOS app 打開時看到的畫面）。

功能和指令列一樣：開始解任務、只記錄、停止，並即時顯示這次（或上一次）執行的紀錄。
機器人本身在背景程序執行，關掉視窗不會停止它（關閉時會詢問）。
"""
from __future__ import annotations

import contextlib
import io
import threading
import time
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, scrolledtext, ttk

from . import cli
from .paths import RUNS, WINDOWS, open_folder

POLL_MS = 1000
LOG_LINES = 400
LOG_TAIL_BYTES = 256 * 1024          # 紀錄框只讀檔尾這麼多（log.txt 會越寫越大）
GAME_POLL_S = 2.0


def _set(widget, **kw):
    """只在值真的不同時才設定。macOS 上每秒重設按鈕狀態，會把正在按下的那一下取消掉（按了沒反應）。"""
    changed = {k: v for k, v in kw.items() if str(widget.cget(k)) != str(v)}
    if changed:
        widget.config(**changed)


def _current_run() -> tuple[int | None, Path | None]:
    """(執行中的 pid, 紀錄資料夾)。沒在執行時回傳最近一次的紀錄。"""
    pid = cli._running()
    info = cli._pidinfo() if pid else None
    out = info[1] if info else None
    if out is None and RUNS.exists():
        logs = sorted(RUNS.glob("2*/log.txt"))
        out = logs[-1].parent if logs else None
    return pid, out


class App:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.busy = False
        self._shown: tuple | None = None
        root.title("ulbot")
        try:                                     # 視窗 / 工作列圖示（從原始碼執行時 macOS Dock 也會用它）
            self._icon = tk.PhotoImage(file=str(Path(__file__).resolve().parent / "icon.png"))
            root.iconphoto(True, self._icon)
        except tk.TclError:
            pass
        root.geometry("760x520")
        root.minsize(560, 360)

        top = ttk.Frame(root, padding=(12, 10, 12, 4))
        top.pack(fill="x")
        self.status = ttk.Label(top, text="", font=("", 13, "bold"))
        self.status.pack(side="left")
        self.game = ttk.Label(top, text="")
        self.game.pack(side="right")

        bar = ttk.Frame(root, padding=(12, 4))
        bar.pack(fill="x")
        self.btn_start = ttk.Button(bar, text="開始解任務", command=lambda: self.run_cmd(cli.cmd_start, False))
        self.btn_rec = ttk.Button(bar, text="只記錄（不操作）", command=lambda: self.run_cmd(cli.cmd_start, False, "record"))
        self.btn_stop = ttk.Button(bar, text="停止", command=lambda: self.run_cmd(cli.cmd_stop))
        for b in (self.btn_start, self.btn_rec, self.btn_stop):
            b.pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="開啟紀錄資料夾", command=self.open_runs).pack(side="right")

        self.where = ttk.Label(root, text="", padding=(12, 2), foreground="gray")
        self.where.pack(fill="x")
        self.log = scrolledtext.ScrolledText(root, wrap="none", height=20, font=("Consolas", 10) if WINDOWS else ("Menlo", 11), state="disabled")
        self.log.pack(fill="both", expand=True, padx=12, pady=(2, 6))

        foot = ttk.Frame(root, padding=(12, 0, 12, 8))
        foot.pack(fill="x")
        ttk.Label(foot, text=cli.version_str(), foreground="gray").pack(side="left")
        ttk.Label(foot, text="遊戲需以 --remote-debugging-port=9222 啟動，停在任務地圖並選好隊伍",
                  foreground="gray").pack(side="right")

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
            self._append(f"\n── {msg.strip()}\n")

    def open_runs(self):
        RUNS.mkdir(parents=True, exist_ok=True)
        open_folder(RUNS)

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
        if self.busy:
            _set(self.status, text="… 處理中", foreground="gray")
        elif pid:
            mode = "記錄中（不操作）" if out and out.name.endswith("-rec") else "解任務中"
            _set(self.status, text=f"● {mode}（pid {pid}）", foreground="#1a7f37")
        else:
            _set(self.status, text="○ 目前沒有在執行", foreground="")
        ok = self.game_ok
        _set(self.game, text="遊戲：已連線" if ok else "遊戲：未偵測到（port 9222）",
             foreground="#1a7f37" if ok else "#b35900")
        idle = not self.busy
        state = lambda on: "normal" if on else "disabled"
        _set(self.btn_start, state=state(idle and not pid))
        _set(self.btn_rec, state=state(idle and not pid))
        _set(self.btn_stop, state=state(idle and bool(pid)))
        _set(self.where, text=(f"{'這次' if pid else '上一次'}的紀錄：{out / 'log.txt'}" if out else f"紀錄資料夾：{RUNS}"))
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
        text = ""
        if st:
            try:
                with open(f, "rb") as fh:
                    start = max(0, st.st_size - LOG_TAIL_BYTES)
                    fh.seek(start)
                    data = fh.read().decode("utf-8", errors="replace")
                lines = data.splitlines()[1 if start else 0:]          # 從中間開始讀時，第一行是半行
                text = "\n".join(lines[-LOG_LINES:]) + "\n"
            except OSError:
                text = ""
        at_end = self.log.yview()[1] >= 0.999
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.insert("end", text)
        self.log.config(state="disabled")
        if at_end:
            self.log.see("end")

    def _append(self, s: str):
        self.log.config(state="normal")
        self.log.insert("end", s)
        self.log.config(state="disabled")
        self.log.see("end")


def main():
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
