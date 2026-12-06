"""CI 用（macOS 也能跑）：不需要遊戲，檢查視窗介面在各種連線狀態下的按鈕、說明文字與提示。

    python packaging/windows/test_gui.py [截圖.png]

用假的連線狀態 / 執行狀態打開視窗，送出按下、滑入等事件，確認：
沒連線時的說明（遊戲沒開 / 開著但沒開放連線 → 去哪裡設定啟動選項、複製按鈕）、
開始 / 停止 / 只記錄各按鈕什麼時候能按、「檢查更新」三種結果（已是最新、有新版 → 出現升級按鈕並問要不要升級、查不到）、
「自動搜索」勾選會存進設定檔、「自動設定」Steam 啟動選項的按鈕何時出現與按下後的確認、滑鼠停留的說明會出現與收起、有新版時出現升級按鈕、按鈕沒有另外設定游標。
有給檔名的話把視窗截圖存下來（看 Windows 上畫出來的樣子）。
"""
import sys
import tempfile
from pathlib import Path
import tkinter as tk

from ulbot import app as A
from ulbot import cli, icons, settings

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
A.cli.cmd_start = lambda fg, mode="start": calls.append(("start", fg, mode)) or print("start called")
settings.FILE = Path(tempfile.mkdtemp()) / "settings.json"     # 不動真的設定檔
A.open_folder = lambda p: opened.append(p)
A.GAME_POLL_S = 0.2
A.Tooltip.DELAY_MS = 200

root = tk.Tk()
app = A.App(root)
app.upgrade = lambda v: calls.append(("upgrade", v))          # 不真的升級
root.geometry("+40+40")
press = lambda b: b.event_generate("<ButtonPress-1>", x=5, y=5)
enabled = lambda *bs: tuple(b.state_["enabled"] for b in bs)
tip = app.btn_runs.tip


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
    app.btn_runs.event_generate("<Enter>")


def s_tip():
    res["滑鼠停留會出現說明"] = tip.win is not None
    res["有新版時出現升級按鈕"] = app.btn_upgrade.state_["text"] == "9.9.9" and "9.9.9" in app.btn_upgrade.tip.text
    if shot:                                        # 截圖只是給人看，失敗不算錯
        try:
            from PIL import ImageGrab
            root.attributes("-topmost", True)
            root.update()
            x, y = root.winfo_rootx(), root.winfo_rooty()
            ImageGrab.grab(bbox=(x - 10, y - 40, x + root.winfo_width() + 10, y + root.winfo_height() + 10)).save(shot)
            print(f"截圖：{shot}")
        except Exception as e:  # noqa: BLE001
            print(f"（沒有截圖：{e}）")
    press(app.btn_runs)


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


def s_end():
    res["按下會收起說明、打開紀錄資料夾"] = tip.win is None and len(opened) == 1
    buttons = (app.btn_main, app.btn_rec, app.btn_update, app.btn_runs, app.btn_copy, app.btn_upgrade)
    buttons += (app.chk_search,)
    res["一列按鈕在最小寬度下也放得下"] = app.bar.winfo_reqwidth() <= root.minsize()[0] - 2 * A.PAD
    res["按鈕用系統預設游標"] = all(b.cget("cursor") == "" for b in buttons) and app.log.cget("cursor") in ("", "xterm")
    if icons._mode() == "pil":
        res["圖示用 Pillow 畫（反鋸齒）"] = len(icons._cache) >= 4
    root.destroy()


t = 0
for step in (s_noport, s_setup, s_closed_missing, s_closed, s_unknown, s_idle, s_running, s_uptodate, s_update_failed,
             s_update_found, s_tip, s_unstick, s_end):
    t += 1500
    root.after(t, step)
root.mainloop()

for k, v in res.items():
    print("PASS" if v else "FAIL", k)
assert len(res) >= 22 and all(res.values()), "視窗介面檢查沒有全過"
print("gui test ok")
