"""程式資料與可寫入資料的位置。

從原始碼執行時兩者都是專案根目錄（和以前一樣）。打包成 app（PyInstaller）時，
唯讀的資料表跟著 app 走，執行紀錄與學到的資料改寫到使用者資料夾：
macOS ~/Library/Application Support/ul-agent/，Windows %LOCALAPPDATA%\\ul-agent\\。
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))
WINDOWS = sys.platform == "win32"
ROOT = Path(__file__).resolve().parents[1]                     # 唯讀：data/、docs/、reference/ 的上層
if not FROZEN:
    HOME = ROOT
elif WINDOWS:
    HOME = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local") / "ul-agent"
else:
    HOME = Path.home() / "Library" / "Application Support" / "ul-agent"
RUNS = HOME / "runs"


def user_file(bundled: Path) -> Path:
    """執行時會改寫的檔案：從原始碼執行就是原檔；打包後第一次用時從 app 內的版本複製一份到 HOME。"""
    if not FROZEN:
        return bundled
    p = HOME / bundled.name
    if not p.exists():
        HOME.mkdir(parents=True, exist_ok=True)
        try:
            shutil.copyfile(bundled, p)
        except OSError:
            pass
    return p


def self_cmd(*args: str) -> list[str]:
    """重新啟動自己（背景程序）的指令。打包後 sys.executable 就是 app 本身，入口會把參數交給 cli。"""
    return [sys.executable, *args] if FROZEN else [sys.executable, "-m", "ulbot.cli", *args]


def open_folder(p: Path):
    if WINDOWS:
        os.startfile(p)  # noqa: S606
    else:
        # 不等它結束（不讓視窗卡住）；用完整路徑，不受 PATH 影響
        subprocess.Popen(["/usr/bin/open" if sys.platform == "darwin" else "xdg-open", str(p)],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
