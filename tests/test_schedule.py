"""排程（schedule.Planner）與自動開遊戲走到任務畫面（launch.goto_quest）：用假的時鐘和假的遊戲測。"""
from datetime import datetime, timedelta

import pytest

from ulbot import launch
from ulbot import schedule as S

T0 = datetime(2026, 12, 12, 7, 0, 0)


def test_parse_times():
    assert S.parse_times("20:30, 8:00，08:00") == [(8, 0), (20, 30)]
    assert S.format_times([(8, 0), (20, 30)]) == "08:00, 20:30"
    for bad in ("", "25:00", "8", "8:60", "abc"):
        with pytest.raises(ValueError):
            S.parse_times(bad)


def test_config_and_describe():
    assert S.config({"sched_on": False}) is None
    assert S.config({"sched_on": True, "sched_mode": "every", "sched_every": 1}) == ("every", S.MIN_EVERY)
    assert S.config({"sched_on": True, "sched_mode": "times", "sched_times": "oops"}) is None
    cfg = S.config({"sched_on": True, "sched_mode": "times", "sched_times": "20:00 8:00"})
    assert cfg == ("times", ((8, 0), (20, 0))) and S.describe(cfg) == "每天 08:00, 20:00"
    assert S.describe(("every", 180)) == "每隔 3 小時" and S.describe(("every", 90)) == "每隔 1 小時 30 分"
    assert S.describe(("every", 30)) == "每隔 30 分" and S.describe(None) == "未啟用"


def test_times_fire_once_at_each_time():
    p, cfg = S.Planner(), ("times", ((8, 0), (20, 0)))
    assert not p.due(cfg, T0, False) and p.next == T0.replace(hour=8)
    assert not p.due(cfg, T0.replace(hour=7, minute=59, second=59), False)
    assert p.due(cfg, T0.replace(hour=8, second=1), False)
    assert p.next == T0.replace(hour=20)
    assert not p.due(cfg, T0.replace(hour=8, second=2), False)          # 同一個時間不會開兩次
    assert p.due(cfg, T0.replace(hour=20), False) and p.next == T0.replace(hour=8) + timedelta(days=1)


def test_times_skip_when_running_or_too_late():
    p, cfg = S.Planner(), ("times", ((8, 0), (20, 0)))
    p.due(cfg, T0, False)
    assert not p.due(cfg, T0.replace(hour=8), True) and p.next == T0.replace(hour=20)     # 還在跑：跳過
    p = S.Planner()
    p.due(cfg, T0, False)
    assert not p.due(cfg, T0.replace(hour=9), False) and p.next == T0.replace(hour=20)    # 睡過頭一小時：不補跑
    p = S.Planner()
    p.due(cfg, T0, False)
    assert p.due(cfg, T0.replace(hour=8, minute=10), False)                               # 晚 10 分鐘：照跑


def test_every_counts_from_the_end_of_the_last_run():
    p, cfg = S.Planner(), ("every", 60)
    assert not p.due(cfg, T0, False) and p.next == T0 + timedelta(hours=1)
    assert p.due(cfg, T0 + timedelta(hours=1), False)
    assert not p.due(cfg, T0 + timedelta(hours=1, minutes=1), True)                       # 開始跑了
    assert not p.due(cfg, T0 + timedelta(hours=1, minutes=40), False)                     # 跑了 40 分鐘結束
    assert p.next == T0 + timedelta(hours=2, minutes=40)
    assert p.due(cfg, T0 + timedelta(hours=5), False)                                     # 電腦睡過頭：醒來就跑


def test_manual_run_also_restarts_the_interval():
    p, cfg = S.Planner(), ("every", 60)
    p.due(cfg, T0, False)
    p.due(cfg, T0 + timedelta(minutes=30), True)                                          # 自己按了開始
    assert not p.due(cfg, T0 + timedelta(minutes=70), True)                               # 到點時還在跑：跳過
    assert not p.due(cfg, T0 + timedelta(minutes=80), False)
    assert p.next == T0 + timedelta(minutes=140)


def test_changing_or_disabling_the_schedule_replans():
    p = S.Planner()
    p.due(("every", 60), T0, False)
    assert not p.due(None, T0 + timedelta(hours=2), False) and p.next is None
    assert not p.due(("every", 30), T0 + timedelta(hours=2), False)                       # 重新啟用：從現在起算
    assert p.next == T0 + timedelta(hours=2, minutes=30)


# ---------------- launch.goto_quest
class Clock:
    def __init__(self):
        self.t = 0.0

    def time(self):
        return self.t

    def sleep(self, s):
        self.t += s


class FakePage:
    """scene：boot（載入中）→ title → loading → lobby（有 dialogs 個 Information 視窗）→ loading → quest。"""

    def __init__(self, clock, scene="boot", dialogs=2, unknown=False, late=0):
        self.clock, self.scene, self.dialogs, self.unknown = clock, scene, dialogs, unknown
        self.clicks, self.until = [], 0.0
        self.late, self.entered = late, None         # late：進大廳 1 秒後才跳出來的視窗

    def state(self):
        if self.scene == "boot":
            if self.clock.t < 5:
                return None
            self.scene = "title"
        if self.scene in ("to_lobby", "to_quest") and self.clock.t >= self.until:
            self.scene = self.scene[3:]
        if self.scene == "lobby":
            self.entered = self.clock.t if self.entered is None else self.entered
            if self.late and self.clock.t - self.entered >= 1.0:
                self.dialogs, self.late = self.dialogs + self.late, 0
        st = {"active": ["Session"], "title": None, "ok": [], "quest": None, "ready": False, "blockers": 0}
        if self.scene == "title":
            st["active"], st["title"] = ["Unlight", "Session"], {"x": 380, "y": 340}
        elif self.scene == "lobby":
            st["active"], st["ready"], st["quest"] = ["Lobby", "Session"], True, {"x": 464, "y": 243}
            if self.dialogs:
                st["ok"], st["blockers"] = [{"x": 380, "y": 529}], 1
            elif self.unknown:
                st["blockers"] = 1
        elif self.scene == "quest":
            st["active"], st["back"] = ["Quest", "Session"], {"scene": "Quest", "x": 736, "y": 16}
        elif self.scene == "battle":                 # 對人對戰：沒有進行中的任務
            st["active"] = ["MainA", "Session"]
        elif self.scene == "quest_duel":             # 任務的對戰打到一半
            st["active"], st["duel"] = ["MainA", "Session"], 462
        elif self.scene == "edit":
            st["active"], st["back"] = ["Edit", "Session"], {"scene": "Edit", "x": 736, "y": 16}
        return st

    def click(self, x, y):
        self.clicks.append((x, y, self.scene))
        if self.scene == "title" and (x, y) == (380, 340):
            self.scene, self.until = "to_lobby", self.clock.t + 4
        elif self.scene in ("edit", "quest") and (x, y) == (736, 16):
            self.scene, self.until = "to_lobby", self.clock.t + 2
        elif self.scene == "lobby" and (x, y) == (380, 529) and self.dialogs:
            self.dialogs -= 1
        elif self.scene == "lobby" and (x, y) == (464, 243) and not self.dialogs and not self.unknown:
            self.scene, self.until = "to_quest", self.clock.t + 2


def go(page, clock, fresh=True):
    log = []
    launch.goto_quest(page, log.append, fresh=fresh, clock=clock)
    return log


def test_goto_quest_from_a_fresh_start():
    c = Clock()
    p = FakePage(c)
    log = go(p, c)
    assert p.scene == "quest"
    assert [k[2] for k in p.clicks] == ["title", "lobby", "lobby", "lobby"]               # 標題、兩個視窗、QUEST
    assert p.clicks[-1][:2] == (464, 243) and log[-1] == "已在任務畫面"


def test_goto_quest_when_already_there_or_in_lobby():
    c = Clock()
    p = FakePage(c, "quest")
    assert go(p, c, fresh=False) == ["已在任務畫面"] and p.clicks == []
    c = Clock()
    p = FakePage(c, "lobby", dialogs=0)
    go(p, c, fresh=False)
    assert p.clicks == [(464, 243, "lobby")]


def test_goto_quest_leaves_other_screens_alone():
    c = Clock()
    p = FakePage(c, "battle")
    with pytest.raises(launch.LaunchError, match="不動它"):
        go(p, c, fresh=False)
    assert p.clicks == [] and c.t < 60


def test_goto_quest_backs_out_of_a_lobby_sub_screen():
    c = Clock()
    p = FakePage(c, "edit", dialogs=0)
    log = go(p, c, fresh=False)
    assert p.scene == "quest" and [k[2] for k in p.clicks] == ["edit", "lobby"]
    assert log[0] == "牌組畫面 → 返回大廳" and log[-1] == "已在任務畫面"


def test_goto_quest_resumes_a_quest_duel():
    c = Clock()
    p = FakePage(c, "quest_duel")
    assert go(p, c, fresh=False) == ["任務 462 的對戰進行中：接著打"] and p.clicks == []


def test_goto_quest_gives_up_on_an_unknown_dialog():
    c = Clock()
    p = FakePage(c, "lobby", dialogs=1, unknown=True)
    with pytest.raises(launch.LaunchError, match="不認得的視窗"):
        go(p, c)
    assert p.clicks == [(380, 529, "lobby")]                                              # 認得的那個有按，QUEST 沒按


# ---------------- launch.collect_gifts（排程開的遊戲關掉之前）
def gifts(page, clock):
    log = []
    return launch.collect_gifts(page, log.append, clock=clock), log


def test_collect_gifts_goes_back_to_the_lobby_and_presses_every_ok():
    c = Clock()
    p = FakePage(c, "quest", dialogs=1, late=2)
    n, log = gifts(p, c)
    assert n == 3 and p.scene == "lobby" and p.dialogs == 0
    assert [k[2] for k in p.clicks] == ["quest", "lobby", "lobby", "lobby"]               # 返回、三個視窗（兩個晚一秒才跳出來）
    assert log[0] == "回大廳收獎勵：任務畫面 → 返回大廳" and log[-1] == "大廳：收下 3 個獎勵視窗"


def test_collect_gifts_with_nothing_to_collect():
    c = Clock()
    p = FakePage(c, "lobby", dialogs=0)
    assert gifts(p, c) == (0, ["大廳：看有沒有獎勵視窗", "大廳：沒有新的獎勵"]) and p.clicks == []


def test_collect_gifts_leaves_an_unknown_dialog_alone():
    c = Clock()
    p = FakePage(c, "quest", dialogs=0, unknown=True)
    n, log = gifts(p, c)
    assert n is None and p.clicks == [(736, 16, "quest")] and "不認得的視窗" in log[-1]
    c = Clock()
    p = FakePage(c, "battle")                                                             # 回不了大廳：時間到就放棄
    n, log = gifts(p, c)
    assert n is None and p.clicks == [] and "沒有回到大廳" in log[-1]


class _G:
    def __init__(self, seq):
        self.seq = seq

    def lock(self, on):
        pass

    def close(self):
        self.seq.append("unlock")


class _Runner:
    lock, seq = True, None
    broken, restarts = False, 0

    def __init__(self, out, search=True):
        self.done = 1
        self.bot = type("B", (), {})()
        self.bot.g, self.bot.party = _G(self.seq), []
        self.bot.jr = type("J", (), {"write": lambda _s, *a, **k: None})()

    def log(self, m):
        self.seq.append(m)

    def quest_state(self):
        return {}

    def run(self):
        self.seq.append("run")


@pytest.mark.parametrize("env,opened,want", [
    ("1", True, ["run", "gifts", "unlock", "close"]),          # 排程開的：解完 → 回大廳收獎勵（還鎖著）→ 關遊戲
    ("1", False, ["run", "unlock"]),                           # 遊戲本來就開著：不動
    (None, True, ["run", "unlock"]),                           # 自己按開始：不關、也不回大廳
])
def test_run_collects_gifts_before_closing_a_game_it_opened(tmp_path, monkeypatch, env, opened, want):
    from ulbot import cli, steam
    seq = []
    monkeypatch.setattr(cli, "PIDFILE", tmp_path / "ulbot.pid")
    monkeypatch.setattr(cli, "RETRYFILE", tmp_path / "ulbot.retry")
    monkeypatch.setattr(cli, "_prune_note", lambda log: None)
    monkeypatch.setattr(cli, "Runner", type("R", (_Runner,), {"seq": seq}))
    monkeypatch.setattr(launch, "open_game", lambda log: opened)
    monkeypatch.setattr(launch, "collect_gifts", lambda page, log: seq.append("gifts") or 0)
    monkeypatch.setattr(steam, "close_game", lambda log: seq.append("close"))
    monkeypatch.delenv("ULBOT_DECK", raising=False)
    if env:
        monkeypatch.setenv("ULBOT_LAUNCH", env)
    else:
        monkeypatch.delenv("ULBOT_LAUNCH", raising=False)
    assert cli._run(tmp_path / "out") == 0
    assert [s for s in seq if s in ("run", "gifts", "unlock", "close")] == want


@pytest.mark.parametrize("broken,want", [(False, ["run", "gifts", "unlock", "close"]), (True, ["run", "unlock", "close"])])
def test_run_closes_a_game_it_had_to_restart(tmp_path, monkeypatch, broken, want):
    """本來就開著、但中途因為斷線重開過的遊戲：算我們開的，解完關掉。救不回來的不收獎勵，留記號請視窗補試。"""
    from ulbot import cli, steam
    seq = []
    for name in ("PIDFILE", "RETRYFILE"):
        monkeypatch.setattr(cli, name, tmp_path / name)
    monkeypatch.setattr(cli, "_prune_note", lambda log: None)
    monkeypatch.setattr(cli, "Runner", type("R", (_Runner,), {"seq": seq, "restarts": 1, "broken": broken}))
    monkeypatch.setattr(launch, "open_game", lambda log: False)
    monkeypatch.setattr(launch, "collect_gifts", lambda page, log: seq.append("gifts") or 0)
    monkeypatch.setattr(steam, "close_game", lambda log: seq.append("close"))
    monkeypatch.delenv("ULBOT_DECK", raising=False)
    monkeypatch.setenv("ULBOT_LAUNCH", "1")
    assert cli._run(tmp_path / "out") == 0
    assert [s for s in seq if s in ("run", "gifts", "unlock", "close")] == want
    assert cli.take_retry() is broken


def test_failed_run_is_retried_soon_but_not_forever():
    p, cfg, now = S.Planner(), ("every", 360), datetime(2026, 12, 24, 10, 0)
    p.due(cfg, now, False)
    for i in range(S.RETRIES):
        p.due(cfg, now, True)
        assert not p.due(cfg, now, False, lambda: True)
        assert p.next == now + timedelta(minutes=S.RETRY_MIN)
        now = p.next
        assert p.due(cfg, now, False)
    p.due(cfg, now, True)
    p.due(cfg, now, False, lambda: True)
    assert p.next == now + timedelta(minutes=360)           # 連續補試都不行：回到平常的間隔
    p.due(cfg, now, True)
    p.due(cfg, now, False, lambda: False)
    assert p.tries == 0


def test_retry_mark_is_read_once(tmp_path, monkeypatch):
    from ulbot import cli
    monkeypatch.setattr(cli, "RETRYFILE", tmp_path / "ulbot.retry")
    assert not cli.take_retry()
    cli._ask_retry()
    assert cli.take_retry() and not cli.take_retry()


def test_autostart_macos(tmp_path, monkeypatch):
    import pytest
    from pathlib import Path
    from ulbot import autostart as AS
    monkeypatch.setattr(AS, "WINDOWS", False)
    monkeypatch.setattr(AS, "PLIST", tmp_path / "LaunchAgents" / "x.plist")
    app = [Path("/Applications/ulbot.app")]
    monkeypatch.setattr(AS, "_app", lambda: app[0])
    monkeypatch.setattr(AS, "FROZEN", False)
    with pytest.raises(RuntimeError):
        AS.set(True)
    monkeypatch.setattr(AS, "FROZEN", True)
    AS.refresh()
    assert not AS.enabled()                                  # 沒開的不會被 refresh 打開
    AS.set(True)
    assert AS.enabled() and AS._current()["ProgramArguments"][-1] == "/Applications/ulbot.app"
    app[0] = Path("/Users/x/Applications/ulbot.app")
    AS.refresh()
    assert AS._current()["ProgramArguments"][-1] == str(app[0])
    AS.set(False)
    AS.set(False)
    assert not AS.enabled()
    app[0] = Path("/private/var/folders/x/AppTranslocation/y/d/ulbot.app")
    with pytest.raises(RuntimeError):
        AS.set(True)
