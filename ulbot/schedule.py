"""排程：在固定時間、或每隔一段時間自動開始解任務（視窗介面 app.py 每秒問一次 Planner 要不要開始）。

設定存在 settings.json：
    sched_on     啟用排程
    sched_mode   "every" 每隔一段時間；"times" 每天的固定時間
    sched_every  每隔幾分鐘（從上一次執行結束、或啟用排程 / 打開視窗的時候起算）
    sched_times  每天的時間，例如 "08:00, 20:30"
    sched_deck   排程執行時用哪一組隊伍（Deck 編號；0 = 遊戲裡目前選的）

排程由 ulbot 視窗計時：視窗關著就不會執行。時間到的時候機器人還在跑就跳過這一次。
固定時間晚了超過 LATE_S（例如電腦在睡眠）也跳過，等下一個時間；每隔一段時間的則是醒來就執行。
開不了遊戲或斷線救不回來時（cli.RETRYFILE），RETRY_MIN 分鐘後補試，連續最多 RETRIES 次。
"""
from __future__ import annotations

import re
from datetime import datetime, timedelta

LATE_S = 30 * 60        # 固定時間：晚了超過這麼久就不補跑
RETRY_MIN = 15          # 開不了遊戲 / 斷線而沒跑成：過這麼多分鐘再試（不等到下一次的時間）
RETRIES = 3             # 連續最多這樣補試幾次
MIN_EVERY = 5           # 每隔至少幾分鐘


def parse_times(text: str) -> list[tuple[int, int]]:
    """"8:00, 20:30" → [(8, 0), (20, 30)]（排序、去掉重複）。格式不對丟 ValueError（訊息給使用者看）。"""
    out = set()
    for part in re.split(r"[,，、;；\s]+", text.strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d{1,2})[:：](\d{2})", part)
        if not m or int(m.group(1)) > 23 or int(m.group(2)) > 59:
            raise ValueError(f"看不懂的時間「{part}」：請用 24 小時制，例如 08:00, 20:30")
        out.add((int(m.group(1)), int(m.group(2))))
    if not out:
        raise ValueError("請至少填一個時間，例如 08:00, 20:30")
    return sorted(out)


def format_times(times: list[tuple[int, int]]) -> str:
    return ", ".join(f"{h:02d}:{m:02d}" for h, m in times)


def next_time(times: list[tuple[int, int]], now: datetime) -> datetime:
    """now 之後（不含）最近的一個固定時間。"""
    for day in (0, 1):
        for h, m in times:
            t = (now + timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if t > now:
                return t
    raise AssertionError("times 是空的")


def config(s: dict) -> tuple | None:
    """從設定取出排程：(mode, 參數)；沒啟用或設定不能用回傳 None。"""
    if not s.get("sched_on"):
        return None
    if s.get("sched_mode") == "times":
        try:
            return "times", tuple(parse_times(s.get("sched_times") or ""))
        except ValueError:
            return None
    return "every", max(MIN_EVERY, int(s.get("sched_every") or 0))


def describe(cfg: tuple | None) -> str:
    if cfg is None:
        return "未啟用"
    if cfg[0] == "times":
        return "每天 " + format_times(list(cfg[1]))
    h, m = divmod(cfg[1], 60)
    return "每隔 " + " ".join(x for x in (f"{h} 小時" if h else "", f"{m} 分" if m else "") if x)


class Planner:
    """記住下一次執行的時間。每秒呼叫 due(cfg, now, running)，回傳 True 就該開始一次。"""

    def __init__(self):
        self.cfg: tuple | None = None
        self.next: datetime | None = None
        self.was_running = False
        self.tries = 0                    # 已經連續補試幾次

    def _plan(self, now: datetime) -> datetime:
        mode, arg = self.cfg
        return next_time(list(arg), now) if mode == "times" else now + timedelta(minutes=arg)

    def due(self, cfg: tuple | None, now: datetime, running: bool, failed=lambda: False) -> bool:
        """failed()：剛結束的那次執行要不要補試（只在執行結束時問一次）。"""
        ended, self.was_running = self.was_running and not running, running
        if cfg != self.cfg:                           # 設定改了（或剛啟用）：重新起算
            self.cfg, self.next = cfg, None
        if cfg is None:
            return False
        if self.next is None or (ended and cfg[0] == "every"):     # 每隔一段時間：從執行結束起算
            self.next = self._plan(now)
        if ended:
            self.tries = self.tries + 1 if failed() else 0
            if 0 < self.tries <= RETRIES:
                self.next = min(self.next, now + timedelta(minutes=RETRY_MIN))
            elif self.tries:                          # 補試也都不行：回到平常的時間，下次重新計數
                self.tries = 0
        if now < self.next:
            return False
        late = (now - self.next).total_seconds()
        self.next = self._plan(now)
        if running:                                   # 還在跑：這一次跳過
            return False
        return not (cfg[0] == "times" and late > LATE_S)
