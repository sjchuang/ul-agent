"""登入電腦時自動開啟 ulbot 視窗（排程要視窗開著才會執行；重開機後不必自己打開）。

macOS：~/Library/LaunchAgents/<LABEL>.plist，登入時執行 `open -g ulbot.app`（下次登入生效；系統會通知「已加入背景項目」）。
Windows：登錄檔 HKCU\\...\\CurrentVersion\\Run 的 ulbot（解除安裝時由 ulbot.iss 清掉）。
開或關以系統裡的項目為準，不另外存在 settings.json。只有安裝版能用。
"""
from __future__ import annotations

import os
import plistlib
import sys
from pathlib import Path

from .paths import FROZEN, WINDOWS

LABEL = "io.github.sjchuang.ulbot.login"
PLIST = Path.home() / "Library" / "LaunchAgents" / f"{LABEL}.plist"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "ulbot"


def _app() -> Path:
    from .upgrade import app_path
    return app_path()


def _wanted():
    """登入項目該有的內容：macOS 是 plist 的 dict，Windows 是指令字串。"""
    if WINDOWS:
        return f'"{Path(sys.executable).with_name("ulbot.exe")}"'
    return {"Label": LABEL, "ProgramArguments": ["/usr/bin/open", "-g", str(_app())], "RunAtLoad": True}


def _current():
    """系統裡現在的登入項目；沒有（或讀不懂）回傳 None。"""
    try:
        if WINDOWS:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
                return winreg.QueryValueEx(k, NAME)[0]
        return plistlib.loads(PLIST.read_bytes())
    except (OSError, ValueError, plistlib.InvalidFileException):
        return None


def enabled() -> bool:
    return _current() is not None


def set(on: bool) -> None:  # noqa: A001
    """開 / 關。做不到丟 OSError / RuntimeError（訊息給使用者看）。"""
    if not on:
        if WINDOWS:
            import winreg
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, NAME)
            except FileNotFoundError:
                pass
        else:
            PLIST.unlink(missing_ok=True)
        return
    if not FROZEN:
        raise RuntimeError("只有安裝版可以用（現在是從原始碼執行）")
    want = _wanted()
    if WINDOWS:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, want)
        return
    if "/AppTranslocation/" in want["ProgramArguments"][-1] or want["ProgramArguments"][-1].startswith("/Volumes/"):
        raise RuntimeError("請先把 ulbot 放進「應用程式」資料夾再打開")
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    tmp = PLIST.with_name(PLIST.name + ".tmp")
    tmp.write_bytes(plistlib.dumps(want))
    os.replace(tmp, PLIST)


def refresh() -> None:
    """已經開啟、但 app 換了位置：改成現在的路徑。失敗就算了（設定裡可以重開一次）。"""
    try:
        if FROZEN and enabled() and _current() != _wanted():
            set(True)
    except Exception:  # noqa: BLE001
        pass
