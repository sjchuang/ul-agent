"""CI 用（macOS 也能跑）：不需要遊戲，檢查視窗介面在各種連線狀態下的按鈕、說明文字與提示。

    python packaging/windows/test_gui.py [截圖.png]

用假的連線狀態 / 執行狀態打開視窗，送出按下、滑入等事件，確認：
沒連線時的說明（遊戲沒開 / 開著但沒開放連線 → 去哪裡設定啟動選項、複製按鈕）、
開始 / 停止 / 只記錄各按鈕什麼時候能按、「檢查更新」三種結果（已是最新、有新版 → 出現升級按鈕並問要不要升級、查不到）、
「自動搜索」勾選會存進設定檔、排程視窗（填錯會說明、儲存後寫進設定、時間到會帶 launch 開始）、「自動設定」Steam 啟動選項的按鈕何時出現與按下後的確認、滑鼠停留的說明會出現與收起、有新版時出現升級按鈕、按鈕沒有另外設定游標。
有給檔名的話把視窗截圖存下來（看 Windows 上畫出來的樣子）。
"""
import os
import sys
import tempfile
from pathlib import Path
import tkinter as tk

from ulbot import app as A
from ulbot import autostart, cli, icons, settings

if cli.WINDOWS:                                    # 找遊戲程式用的程序清單要讀得到東西
    names = cli._windows_process_names()
    assert any(n.startswith("python") for n in names), f"tasklist 沒有列出 python：{names[:10]}"
    assert cli._game_process() is None and cli.game_state() == "closed", "沒有遊戲時應該是 closed"

shot = sys.argv[1] if len(sys.argv) > 1 else None
state = {"v": "noport"}
opt = {"v": "set"}                                 # Steam 設定檔裡的啟動選項（不讀真的檔）
asks = []
run = {"v": (None, None)}
calls, opened, res = [], [], {}
A.cli.game_state = lambda: state["v"]
A.steam.option_state_cached = lambda: opt["v"]
A.cli.cmd_setup_steam = lambda yes=False: calls.append(("setup", yes)) or print("setup called")
A.messagebox.askokcancel = lambda *a, **k: asks.append(a) or len(asks) > 1    # 第一次按取消，第二次按確定
A._current_run = lambda: run["v"]
latest = {"v": cli.version_info()["version"]}      # 「檢查更新」查到的最新版；例外 = 查不到
def fake_latest(timeout=5.0):
    if isinstance(latest["v"], Exception):
        raise latest["v"]
    return latest["v"]
A.cli.latest_version = fake_latest
A.cli.cmd_start = lambda fg, mode="start", *a: calls.append(("start", fg, mode, *a)) or print("start called")
settings.FILE = Path(tempfile.mkdtemp()) / "settings.json"     # 不動真的設定檔
login = {"on": False, "err": None}                 # 登入項目：不動真的系統設定
def fake_autostart(on):
    if login["err"]:
        raise RuntimeError(login["err"])
    login["on"] = on
autostart.set, autostart.enabled, autostart.refresh = fake_autostart, lambda: login["on"], lambda: None
A.open_folder = lambda p: opened.append(p)
A.GAME_POLL_S = 0.2
A.Tooltip.DELAY_MS = 200

root = tk.Tk()
app = A.App(root)
app.upgrade = lambda v: calls.append(("upgrade", v))          # 不真的升級
root.geometry("+40+40")
hidden_at_start = app.settings_win.state() == "withdrawn"
app.open_settings()                               # 自動搜索、檢查更新的按鈕在設定視窗裡：打開才按得到
def press(b):
    """按下按鈕；設定視窗裡的按鈕先切到它所在的那一頁（沒顯示的分頁收不到點擊）。"""
    w = b
    while w is not None:
        for name, page in app.pages.items():
            if w is page:
                app.show_page(name)
                app.settings_win.update_idletasks()
        w = w.master
    b.event_generate("<ButtonPress-1>", x=5, y=5)
enabled = lambda *bs: tuple(b.state_["enabled"] for b in bs)
tip = app.btn_settings.tip


def s_noport():
    sub = app.sub.cget("text")
    res["noport：說明去哪裡設定、有複製按鈕、不能開始"] = (
        "啟動選項" in sub and cli.PORT_OPTION in sub and bool(app.btn_copy.winfo_ismapped())
        and enabled(app.btn_main, app.btn_rec) == (False, False) and enabled(app.btn_update) == (True,))
    press(app.btn_copy)
    press(app.btn_main)
    res["複製按鈕把啟動選項放進剪貼簿"] = root.clipboard_get() == cli.PORT_OPTION
    res["不能按的按鈕按了沒有作用"] = calls == []
    res["noport：有「自動設定」按鈕"] = bool(app.btn_setup.winfo_ismapped()) and "自動設定" in app.sub.cget("text")
    press(app.btn_setup)
    res["自動設定：先問，按取消不做"] = len(asks) == 1 and "結束 Steam" in asks[0][1] and calls == []
    press(app.btn_setup)
    state["v"] = "closed"


def s_setup():
    res["自動設定：按確定後呼叫 cli.cmd_setup_steam(True)"] = calls == [("setup", True)] and not app.busy
    calls.clear()
    opt["v"] = "missing"


def s_closed_missing():
    res["closed、設定檔沒有啟動選項：有「自動設定」與複製"] = (
        bool(app.btn_setup.winfo_ismapped()) and bool(app.btn_copy.winfo_ismapped()) and "還沒開啟遊戲" in app.sub.cget("text"))
    opt["v"] = "set"


def s_closed():
    res["closed：提示開啟遊戲、沒有複製按鈕"] = (app.sub.cget("text").startswith("還沒開啟遊戲") and not app.btn_copy.winfo_ismapped()
                                         and not app.btn_setup.winfo_ismapped())
    res["closed：可以按開始（會自己開遊戲），只記錄不行"] = (
        enabled(app.btn_main, app.btn_rec) == (True, False) and "啟動遊戲" in app.sub.cget("text") and "啟動遊戲" in app.btn_main.tip.text)
    state["v"] = "unknown"


def s_unknown():
    res["unknown（Windows）：說明去哪裡設定"] = "啟動選項" in app.sub.cget("text") and bool(app.btn_copy.winfo_ismapped())
    res["unknown、設定檔已有啟動選項：不顯示「自動設定」（還在啟動）"] = not app.btn_setup.winfo_ismapped()
    state["v"] = "ok"


def s_idle():
    res["已連線、待命：可以開始與只記錄"] = (
        enabled(app.btn_main, app.btn_rec) == (True, True) and app.status.cget("text") == "● 待命")
    res["已連線時沒有多餘的說明列"] = not app.hint.winfo_ismapped()
    was = app.chk_search.value
    press(app.chk_search)
    off = (app.chk_search.value, settings.get("search"))
    press(app.chk_search)
    res["自動搜索：預設勾選，按一下取消並存進設定，再按一下恢復"] = (
        was is True and off == (False, False) and (app.chk_search.value, settings.get("search")) == (True, True))
    first = (app.route_ui["resources"].value, app.route_ui["fewest"].value)
    press(app.route_ui["fewest"])
    fewest = (app.route_ui["resources"].value, app.route_ui["fewest"].value, settings.get("route"))
    press(app.route_ui["resources"])
    res["任務選路：預設最多資源，選最少打鬥存進設定，再選回來"] = (
        first == (True, False) and fewest == (False, True, "fewest")
        and (app.route_ui["resources"].value, app.route_ui["fewest"].value, settings.get("route")) == (True, False, "resources"))
    press(app.chk_login)
    on = (login["on"], app.chk_login.value)
    press(app.chk_login)
    off = (login["on"], app.chk_login.value)
    login["err"] = "測試"
    press(app.chk_login)
    app.settings_win.update_idletasks()
    res["登入時自動開啟：開、關都寫進系統；失敗時撥回去並說明原因"] = (
        on == (True, True) and off == (False, False) and app.chk_login.value is False and "測試" in app.login_err.cget("text"))
    login["err"] = None
    run["v"] = (4242, Path(A.RUNS) / "20261205-135024")


def s_running():
    res["執行中：停止鈕、不能只記錄、可以檢查更新"] = (
        app.status.cget("text") == "● 解任務中" and (app.btn_main.state_["icon"], app.btn_main.state_["kind"]) == ("stop", "danger")
        and enabled(app.btn_main, app.btn_rec, app.btn_update) == (True, False, True))
    press(app.btn_update)


def s_uptodate():
    res["檢查更新：已是最新版 → 打勾、顯示訊息、沒有升級按鈕"] = (
        "已是最新版" in app.notice.cget("text") and bool(app.notice.winfo_ismapped()) and app.btn_upgrade is None
        and enabled(app.btn_update) == (True,) and calls == [])
    latest["v"] = RuntimeError("timeout")
    press(app.btn_update)


def s_update_failed():
    res["檢查更新：查不到 → 顯示失敗原因"] = "檢查更新失敗" in app.notice.cget("text") and "timeout" in app.notice.cget("text")
    latest["v"] = "9.9.9"
    A.FROZEN = True                                 # 打包版才會提供升級
    press(app.btn_update)


def s_update_found():
    A.FROZEN = False
    res["檢查更新：有新版 → 出現升級按鈕並問要不要升級"] = (
        app.btn_upgrade is not None and calls == [("upgrade", "9.9.9")])
    app.btn_settings.event_generate("<Enter>")


def s_tip():
    res["滑鼠停留會出現說明"] = tip.win is not None
    res["有新版時出現升級按鈕"] = app.btn_upgrade.state_["text"] == "9.9.9" and "9.9.9" in app.btn_upgrade.tip.text
    grab(shot)
    press(app.btn_runs)


def grab(path):
    if not path:                                    # 截圖只是給人看，失敗不算錯
        return
    try:
        from PIL import ImageGrab
        root.attributes("-topmost", True)
        root.update()
        x, y = root.winfo_rootx(), root.winfo_rooty()
        ImageGrab.grab(bbox=(x - 10, y - 40, x + root.winfo_width() + 10, y + root.winfo_height() + 10)).save(path)
        print(f"截圖：{path}")
    except Exception as e:  # noqa: BLE001
        print(f"（沒有截圖：{e}）")


def s_unstick():
    """macOS 的 Tk 8.6.12：視窗的「滑鼠在調整大小區」旗標卡住時，所有點擊都被丟掉；滑鼠在視窗裡面時要清掉。"""
    if sys.platform != "darwin":
        return
    from AppKit import NSApplication, NSMakePoint, NSMidX, NSMidY, NSMaxX
    w = next((w for w in NSApplication.sharedApplication().windows() if w.title() == root.title()), None)
    if w is None or not w.respondsToSelector_("mouseInResizeArea"):
        print("（這個 Tk 沒有調整大小區旗標，不用修）")
        return
    r = w.contentRectForFrameRect_(w.frame())
    w.setMouseInResizeArea_(True)
    A._unstick_clicks(where=NSMakePoint(NSMaxX(r) - 2, NSMidY(r)))          # 還在右邊緣：不動
    edge = bool(w.mouseInResizeArea())
    A._unstick_clicks(where=NSMakePoint(NSMidX(r), NSMidY(r)))              # 視窗中間：清掉
    res["macOS：調整大小區旗標卡住時，滑鼠在視窗中間就清掉，在邊緣不動"] = edge and not w.mouseInResizeArea()


# ── 升級：不關視窗，顯示下載進度（下載、準備、換程式都換成假的） ──
upg = {"mode": "wait", "finish": [], "quit": []}


def fake_fetch(version, progress=None, cancel=None):
    if upg["mode"] == "fail":
        raise RuntimeError("檢查碼不符（測試）")
    progress(30 * 1048576, 100 * 1048576)
    if upg["mode"] == "wait":                       # 停在 30%，等按取消
        while not cancel.wait(0.05):
            pass
        raise A.updater.Cancelled()
    return Path(tempfile.mkdtemp()) / "pkg.bin"


def fake_stage(pkg, app_dir, progress=None):
    progress(5, 10)
    return Path(tempfile.mkdtemp()) / "ulbot.app"


A.updater.fetch, A.updater.stage = fake_fetch, fake_stage
A.updater.app_path = lambda: Path(tempfile.mkdtemp()) / "ulbot.app"
A.updater.finish = lambda v, pkg, pid, mode: upg["finish"].append((v, pkg.name, pid, mode))
app._quit = lambda: upg["quit"].append(1)          # 不真的關掉視窗


def s_up_start():
    app.open_settings()                             # 從設定視窗的「檢查更新」開始升級：設定視窗要收起來
    A.App.upgrade(app, "9.9.9")                     # 上面把 app.upgrade 換掉了：呼叫真的
    res["升級：開始時收起設定視窗（進度顯示在主視窗）"] = app.settings_win.state() == "withdrawn"


def s_up_progress():
    t = app.up_text.cget("text")
    res["升級：視窗不關，顯示下載進度、進度條與取消鈕"] = (
        bool(app.up_row.winfo_ismapped()) and "30%" in t and "30.0 / 100.0 MB" in t
        and abs(app.up_frac - 0.3) < 1e-6 and len(app.up_bar.find_all()) == 2
        and bool(app.btn_up_cancel.winfo_ismapped()) and enabled(app.btn_update, app.btn_upgrade) == (False, False)
        and upg["quit"] == [])
    grab(shot and shot.replace(".png", "-upgrade.png"))
    press(app.btn_up_cancel)


def s_up_cancelled():
    res["升級：按取消 → 收起進度、顯示已取消、按鈕恢復"] = (
        not app.up_row.winfo_ismapped() and "已取消" in app.notice.cget("text") and app.upgrading is None
        and enabled(app.btn_update, app.btn_upgrade) == (True, True) and upg["finish"] == [])
    upg["mode"] = "fail"
    A.App.upgrade(app, "9.9.9")


def s_up_failed():
    n = app.notice.cget("text")
    res["升級：失敗時視窗留著並顯示原因"] = (
        "升級失敗" in n and "檢查碼不符" in n and not app.up_row.winfo_ismapped()
        and enabled(app.btn_update, app.btn_upgrade) == (True, True) and upg["quit"] == [])
    upg["mode"] = "ok"
    A.App.upgrade(app, "9.9.9")


def s_up_done():
    pkg = "pkg.bin" if cli.WINDOWS else "ulbot.app"   # Windows 直接交出安裝程式；macOS 交出先複製好的新版
    res["升級：準備好 → 交給換程式的小程序並關閉視窗"] = (
        upg["finish"] == [("9.9.9", pkg, os.getpid(), None)] and upg["quit"] == [1]
        and app.up_frac == 1.0 and not app.btn_up_cancel.winfo_ismapped())


def s_sched():
    from datetime import datetime, timedelta
    app.settings_win.withdraw()
    off = app.sched_cfg is None and "排程：未啟用" in app.btn_settings.tip.text and hidden_at_start
    press(app.btn_settings)
    app.settings_win.update()
    shown = app.settings_win.state() == "normal"
    ui = app.sched_ui
    ui["on"].set(True)
    ui["pick"]("times")
    ui["e_times"].delete(0, "end")
    ui["e_times"].insert(0, "25:00")
    app.show_page("排程")
    ui["save"]()
    app.settings_win.update()
    bad = "看不懂的時間" in ui["err"].cget("text") and bool(ui["err"].winfo_ismapped()) and app.sched_cfg is None
    if shot:
        _grab(app.settings_win, shot.replace(".png", "-settings.png"))
    ui["pick"]("every")
    ui["e_every"].delete(0, "end")
    ui["e_every"].insert(0, "1.5")
    ui["deck"].set(3)
    ui["save"]()
    saved = settings.load()
    app.settings_win.update()
    tip_s = app.btn_settings.tip.text
    ok = (saved["sched_on"] and saved["sched_mode"] == "every" and saved["sched_every"] == 90 and saved["sched_deck"] == 3
          and app.sched_cfg == ("every", 90) and not ui["err"].winfo_ismapped()
          and "每隔 1 小時 30 分，Deck3" in tip_s and "下一次" in tip_s and "下一次" in app.sched_next.cget("text"))
    res["設定視窗：按設定按鈕才出現；自動搜索、紀錄資料夾、檢查更新都在裡面"] = (
        shown and all(b.winfo_toplevel() is app.settings_win for b in (app.chk_search, app.btn_update, app.btn_runs))
        and app.btn_runs.winfo_toplevel() is not root)
    res["排程：預設未啟用；填錯時間會說明、不儲存；儲存後寫進設定、顯示下一次的時間"] = off and bad and ok
    n = len(calls)
    run["v"], state["v"] = (None, None), "closed"
    app.busy, app.upgrading = False, None
    A.cli._running = lambda: None                  # 這台電腦上真的有機器人在跑也不影響這項檢查
    app._sched_tick()                              # 先讓排程看到「沒有在執行」（剛結束執行會重新起算）
    app.planner.next = datetime.now() - timedelta(seconds=1)
    app._sched_tick()
    import time
    time.sleep(0.3)                                # cmd_start 在背景執行緒呼叫
    res["排程：時間到（遊戲沒開也一樣）→ 帶 launch 開始解任務"] = calls[n:] == [("start", False, "start", True, True, 3)]
    settings.put("sched_on", False)
    app.sched_cfg = None
    app.settings_win.withdraw()


def _grab(win, path):
    try:
        from PIL import ImageGrab
        x, y = win.winfo_rootx(), win.winfo_rooty()
        ImageGrab.grab((x, y, x + win.winfo_width(), y + win.winfo_height())).save(path)
    except Exception as e:  # noqa: BLE001  截不到圖不算失敗
        print(f"schedule screenshot failed: {e}")


def s_end():
    res["按下會收起說明、打開紀錄資料夾"] = tip.win is None and len(opened) == 1
    buttons = (app.btn_main, app.btn_rec, app.btn_update, app.btn_runs, app.btn_copy, app.btn_upgrade, app.btn_settings)
    buttons += (app.chk_search,)
    res["一列按鈕在最小寬度下也放得下"] = app.bar.winfo_reqwidth() <= root.minsize()[0] - 2 * A.PAD
    res["按鈕用系統預設游標"] = all(b.cget("cursor") == "" for b in buttons) and app.log.cget("cursor") in ("", "xterm")
    if icons._mode() == "pil":
        res["圖示用 Pillow 畫（反鋸齒）"] = len(icons._cache) >= 4
    root.destroy()


t = 0
for step in (s_noport, s_setup, s_closed_missing, s_closed, s_unknown, s_idle, s_running, s_uptodate, s_update_failed,
             s_update_found, s_tip, s_unstick, s_up_start, s_up_progress, s_up_cancelled, s_up_failed, s_up_done, s_sched, s_end):
    t += 1500
    root.after(t, step)
root.mainloop()

for k, v in res.items():
    print("PASS" if v else "FAIL", k)
assert len(res) >= 29 and all(res.values()), "視窗介面檢查沒有全過"
print("gui test ok")
