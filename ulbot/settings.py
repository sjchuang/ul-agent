"""使用者的設定（settings.json，放在 paths.HOME）：視窗介面的勾選項目寫在這裡，背景的機器人每次要用時重新讀。

    search       清單沒有可以開的任務時，自動搜索還沒完成的地圖（預設開）
    route        任務地圖的選路：resources 最多資源（預設）/ fewest 最少打鬥（見 ui/questdata.py）
    sched_*      排程（見 schedule.py）：啟用、方式（every / times）、每隔幾分鐘、每天的時間、用哪一組隊伍（0 = 遊戲裡目前選的）
"""
from __future__ import annotations

import json
import os

from .paths import HOME

FILE = HOME / "settings.json"
DEFAULTS = {"search": True, "route": "resources", "sched_on": False, "sched_mode": "every", "sched_every": 180, "sched_times": "08:00, 20:00",
            "sched_deck": 0}


def load() -> dict:
    """讀設定；檔案不存在、壞掉或型別不對的項目都用預設值。"""
    out = dict(DEFAULTS)
    try:
        data = json.loads(FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return out
    if isinstance(data, dict):
        for k, v in DEFAULTS.items():
            if type(data.get(k)) is type(v):
                out[k] = data[k]
    return out


def get(key: str):
    return load()[key]


def put(key: str, value) -> bool:
    """改一項設定並存檔（先寫暫存檔再換名，背景程序不會讀到寫一半的檔）。存不了回傳 False。"""
    data = load()
    data[key] = value
    tmp = FILE.with_name(FILE.name + ".tmp")
    try:
        FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, FILE)
    except OSError:
        return False
    return True
