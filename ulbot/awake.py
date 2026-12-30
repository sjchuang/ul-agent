"""執行中不讓電腦因為閒置而睡眠（只擋閒置睡眠：闔上螢幕、自己按睡眠照樣會睡；螢幕也照樣會關）。

2026-12-22 實例：用電池時閒置 1 分鐘就睡，一場任務中間停了四段 15 分鐘，最後逾時。
"""
from __future__ import annotations

import os
import subprocess
import sys


def keep() -> bool:
    """從現在到這個程序結束都不閒置睡眠。做不到回傳 False（不影響執行）。"""
    try:
        if sys.platform == "darwin":       # -i：不閒置睡眠；-w：這個程序結束（包括被強制結束）就跟著結束
            subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        if sys.platform == "win32":
            import ctypes
            return bool(ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | 0x00000001))   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
    except Exception:  # noqa: BLE001
        pass
    return False
