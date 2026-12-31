"""斷線處理：遊戲的「錯誤」視窗（和伺服器斷線）、和遊戲的連線中斷後重新連上（用假的遊戲，不碰真的遊戲）。

實例：2026-12-05 23:09，遊戲先顯示「サーバーから切断されました。再接続中です。」，20 秒後變成
「錯誤 無法跟服務器通信, 請重新連線」；機器人認不得、輸入又鎖著，最後遊戲重新整理，機器人連線中斷而結束。
"""
import types

import cv2
import numpy as np
import pytest
import websocket

from ulbot import cli
from ulbot.ui import bot as BOT
from ulbot.ui import perception as P

TITLE = cv2.imread(str(P.TPL_DIR / "error_title.png"))


def screen(error: bool):
    im = np.zeros((680, 760, 3), np.uint8)
    if error:
        im[296:296 + TITLE.shape[0], 264:264 + TITLE.shape[1]] = TITLE     # 「錯誤」視窗標題的位置
    return im


class FakeGame:
    def __init__(self, shots, locked=True):
        self.shots, self.locked, self.calls = list(shots), locked, []

    def screenshot(self):
        s = self.shots.pop(0)
        if isinstance(s, Exception):
            raise s
        return s

    def lock(self, on):
        self.calls.append(("lock", on))
        self.locked = on

    def connect(self):
        self.calls.append("connect")
        self.locked = False


class FakeJournal:
    def __init__(self):
        self.rows = []

    def write(self, kind, **kw):
        self.rows.append((kind, kw))


@pytest.fixture
def clock(monkeypatch):
    """假時鐘：sleep 直接把時間往前推。"""
    now = [1000.0]
    monkeypatch.setattr(BOT.time, "time", lambda: now[0])
    monkeypatch.setattr(BOT.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))
    monkeypatch.setattr(cli.time, "time", lambda: now[0])
    monkeypatch.setattr(cli.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))
    return now


def make_bot(tmp_path, shots, locked=True):
    b = object.__new__(BOT.Bot)
    b.g, b.gs, b.out, b.k, b.jr = FakeGame(shots, locked), None, tmp_path, 0, FakeJournal()
    b.logs = []
    b.log = b.logs.append
    return b


def test_template_only_matches_error_dialog():
    assert P.find_buttons(screen(True), "error_title", BOT.ERROR_BOX, thr=0.85)
    assert not P.find_buttons(screen(False), "error_title", BOT.ERROR_BOX, thr=0.85)


def test_no_dialog(tmp_path, clock):
    b = make_bot(tmp_path, [])
    assert b.server_error(screen(False)) is False and b.logs == []


def test_short_dialog_keeps_lock(tmp_path, clock):
    """遊戲自己重新連上（幾秒內消失）：不解除鎖定。"""
    b = make_bot(tmp_path, [screen(True)] * 3 + [screen(False)])
    assert b.server_error(screen(True)) is True
    assert b.g.calls == [] and b.g.locked
    assert ("note", {"what": "server_error"}) in b.jr.rows
    assert any("斷線" in s for s in b.logs) and any("已消失" in s for s in b.logs)
    assert list(tmp_path.glob("*_server_error.jpg"))


def test_long_dialog_unlocks_then_relocks(tmp_path, clock):
    n = BOT.ERROR_UNLOCK_S + 5
    b = make_bot(tmp_path, [screen(True)] * n + [screen(False)])
    assert b.server_error(screen(True)) is True
    assert b.g.calls == [("lock", False), ("lock", True)]
    assert any("解除輸入鎖定" in s for s in b.logs)


def test_reload_while_waiting_raises_lost(tmp_path, clock):
    """使用者按了重新連線、遊戲重新整理：連線斷掉的例外往上丟（由 Runner.reconnect 處理）。"""
    b = make_bot(tmp_path, [screen(True)] * 20 + [websocket.WebSocketConnectionClosedException("gone")])
    with pytest.raises(BOT.LOST):
        b.server_error(screen(True))


def test_until_stops_waiting(tmp_path, clock):
    b = make_bot(tmp_path, [screen(True)] * 100)
    assert b.server_error(screen(True), until=clock[0] + 10) is True
    assert len(b.g.shots) > 80


class FakeGS:
    def __init__(self, fail=0):
        self.fail, self.n = fail, 0

    def connect(self):
        self.n += 1
        if self.n <= self.fail:
            raise ConnectionRefusedError("not yet")


def make_runner(tmp_path, quest_states, gs_fail=0, lock=True):
    r = object.__new__(cli.Runner)
    r.bot = make_bot(tmp_path, [])
    r.bot.gs = FakeGS()
    r.gs = FakeGS(gs_fail)
    r.lock, r.done = lock, 0
    qs = list(quest_states)
    r.quest_state = lambda: qs.pop(0) if qs else {"current": 377}
    r.log = r.bot.log
    return r


def test_reconnect_waits_for_quest_screen(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(cli, "game_state", lambda: "ok")
    r = make_runner(tmp_path, [None, None], gs_fail=2)          # 先連不上，再停在非任務畫面兩次
    assert r.reconnect(websocket.WebSocketConnectionClosedException("x")) is True
    assert r.bot.g.calls == ["connect", ("lock", True)] and r.bot.gs.n == 1
    kinds = [kw.get("what") for k, kw in r.bot.jr.rows]
    assert kinds == ["connection_lost", "reconnected"]
    assert any("已重新連上" in s for s in r.bot.logs)


def test_reconnect_without_lock(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(cli, "game_state", lambda: "ok")
    r = make_runner(tmp_path, [], lock=False)
    assert r.reconnect(ConnectionResetError()) is True
    assert r.bot.g.calls == ["connect"]


def test_reconnect_gives_up_when_game_closed(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(cli, "game_state", lambda: "closed")
    r = make_runner(tmp_path, [])
    t0 = clock[0]
    assert r.reconnect(ConnectionResetError()) is False
    assert clock[0] - t0 < cli.GAME_GONE_S + 10
    assert any("關閉" in s for s in r.bot.logs)


def test_reconnect_gives_up_after_timeout(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(cli, "game_state", lambda: "ok")
    r = make_runner(tmp_path, [None] * 1000)
    assert r.reconnect(ConnectionResetError()) is False
    assert r.bot.g.calls == []


def test_run_resumes_after_connection_lost(tmp_path, clock, monkeypatch):
    """loop 中途連線中斷 → 重新連線 → 再跑 loop；完成的任務數累計。"""
    monkeypatch.setattr(cli, "game_state", lambda: "ok")
    r = make_runner(tmp_path, [])
    calls = []

    def loop():
        calls.append(1)
        r.done += 1
        if len(calls) == 1:
            raise websocket.WebSocketConnectionClosedException("reload")
        return r.done
    r.loop = loop
    assert r.run() == 2 and len(calls) == 2


def test_run_stops_when_reconnect_fails(tmp_path, clock, monkeypatch):
    monkeypatch.setattr(cli, "game_state", lambda: "closed")
    r = make_runner(tmp_path, [])
    r.done = 1

    def loop():
        raise ConnectionResetError()
    r.loop = loop
    assert r.run() == 1


def _paste(im, name, x, y):
    t = cv2.imread(str(P.TPL_DIR / f"{name}.png"))
    im[y:y + t.shape[0], x:x + t.shape[1]] = t
    return im


def test_quest_failed_popup_is_dismissed(tmp_path, clock):
    """全滅：「QUEST FAILED !」視窗要按 OK 才會消失，不按會擋住之後的搜索和選任務（2026-12-08 10:53）。"""
    failed = _paste(_paste(np.zeros((680, 760, 3), np.uint8), "quest_failed", 290, 299), "treasure_ok", 300, 358)
    ok_at = P.find_buttons(failed, "treasure_ok", (150, 330, 610, 520), thr=0.75)
    assert ok_at and not P.find_buttons(failed, "quest_clear", (200, 290, 560, 380), thr=0.8)
    b = make_bot(tmp_path, [failed, np.zeros((680, 760, 3), np.uint8)] * 3)
    clicks = []
    b.g.click = lambda x, y, *a, **k: clicks.append((x, y))
    b.save = lambda *a: None
    assert b.run(60) == "failed"
    assert clicks == [ok_at[0]]
    assert ("quest", {"event": "end", "result": "failed"}) in b.jr.rows
    assert "QUEST FAILED → 結束" in b.logs


def test_quest_failed_template_is_not_quest_clear():
    clear = _paste(np.zeros((680, 760, 3), np.uint8), "quest_clear", 260, 300)
    assert not P.find_buttons(clear, "quest_failed", (200, 290, 560, 380), thr=0.8)


@pytest.mark.parametrize("screen_foe, ok", [(10, True), (9, False)])
def test_check_compares_foe_attack_shown_on_screen(tmp_path, clock, screen_foe, ok):
    """防守技能改對手攻擊（時間追獵：結算時 −回合數）：畫面當下的值對得上就不算不一致。"""
    b = make_bot(tmp_path, [])
    b.gs = types.SimpleNamespace(read=lambda: {"pts": {"me": 8, "foe": screen_foe}})
    b.check_sim({"exact": {"bp": (9, 8), "shown": (10, 8)}, "feats": ["時間追獵"], "plays": []}, "defense")
    line = b.logs[-1]
    assert ("!! 不一致" not in line) is ok
    assert "沙盒 10（我方技能結算時改成 9）" in line
    kind, row = b.jr.rows[-1]
    assert kind == "check" and row["ok"] is ok and row["sim"] == [9, 8] and row["shown"] == [10, 8]


# ── 排程執行（沒有人在旁邊）：自己重開遊戲 ──
def test_unattended_dialog_raises_disconnected(tmp_path, clock):
    """實例：2026-12-23 04:44 起「錯誤」視窗沒人按，空等 4.5 小時。"""
    b = make_bot(tmp_path, [screen(True)] * 400)
    b.restart_after = BOT.ERROR_RESTART_S
    t = clock[0]
    with pytest.raises(BOT.Disconnected):
        b.server_error(screen(True))
    assert BOT.ERROR_RESTART_S <= clock[0] - t < BOT.ERROR_RESTART_S + 5


@pytest.fixture
def steam_ok(monkeypatch):
    from ulbot import launch, steam
    did = []
    monkeypatch.setattr(steam, "close_game", lambda log=None: did.append("close"))
    monkeypatch.setattr(launch, "open_game", lambda log, **k: did.append("open") or True)
    monkeypatch.setattr(launch, "snapshot", lambda p: did.append(p.name) or True)
    return did


def loops(r, *results):
    seq = list(results)

    def loop():
        x = seq.pop(0)
        if isinstance(x, Exception):
            raise x
        return x
    r.loop = loop


def test_run_relaunches_and_continues(tmp_path, clock, steam_ok):
    r = make_runner(tmp_path, [])
    r.unattended = True
    loops(r, BOT.Disconnected("x"), 3)
    assert r.run() == 3
    assert steam_ok == ["close", "open"] and r.restarts == 1 and not r.broken
    assert r.bot.g.calls == ["connect", ("lock", True)]


def test_run_gives_up_after_max_restarts(tmp_path, clock, steam_ok):
    r = make_runner(tmp_path, [])
    r.unattended = True
    loops(r, *[BOT.Disconnected("x")] * 5)
    r.run()
    assert steam_ok.count("open") == cli.MAX_RESTARTS and r.broken


@pytest.mark.parametrize("unattended, state, opens", [(True, "ok", 1), (True, "closed", 0), (False, "ok", 0)])
def test_lost_connection_relaunch_only_when_unattended_and_still_open(tmp_path, clock, steam_ok, monkeypatch, unattended, state, opens):
    monkeypatch.setattr(cli, "game_state", lambda: state)
    r = make_runner(tmp_path, [])
    r.unattended, r.reconnect = unattended, lambda e: False
    loops(r, websocket.WebSocketConnectionClosedException("x"), 1)
    r.run()
    assert steam_ok.count("open") == opens


def test_open_or_restart(tmp_path, monkeypatch, steam_ok):
    from ulbot import launch
    seq = []

    def open_game(log, **k):
        x = seq.pop(0)
        if isinstance(x, Exception):
            raise x
        return x
    monkeypatch.setattr(launch, "open_game", open_game)
    bad = lambda retry=True: launch.LaunchError("壞了", retry=retry)
    go = lambda restart: launch.open_or_restart(lambda _m: None, tmp_path, restart)
    seq[:] = [bad(), False]
    assert go(True) is True and steam_ok == ["launch_failed_1.jpg", "close"]      # 重開後是我們開的
    steam_ok.clear()
    seq[:] = [bad(), bad()]
    with pytest.raises(launch.LaunchError):
        go(True)
    assert steam_ok == ["launch_failed_1.jpg", "close", "launch_failed_2.jpg", "close"]
    for restart, retry in ((False, True), (True, False)):       # 自己按開始的、或重開沒有用的：不關遊戲
        steam_ok.clear()
        seq[:] = [bad(retry)]
        with pytest.raises(launch.LaunchError):
            go(restart)
        assert steam_ok == ["launch_failed_1.jpg"]


# ── 結算的抽卡小遊戲（Bonus 場景）──
BLACK = np.zeros((680, 760, 3), np.uint8)


def bonus_bot(tmp_path, buttons):
    """buttons：每次問 bonus_button 依序回傳的值；用完之後畫面變成 QUEST FAILED（讓 run 結束）。"""
    failed = _paste(_paste(BLACK.copy(), "quest_failed", 290, 299), "treasure_ok", 300, 358)
    b = make_bot(tmp_path, [])
    seq, clicks = list(buttons), []

    def button():
        x = seq.pop(0)
        if isinstance(x, Exception):
            raise x
        return x
    b.g.screenshot = lambda: BLACK if seq else failed
    b.g.click = lambda x, y, *a, **k: clicks.append((x, y))
    b.gs = types.SimpleNamespace(bonus_button=button, quest_info=lambda: {"quest_id": 553, "active": False})
    b.read, b.save = lambda im: None, lambda *a: None
    return b, clicks


@pytest.mark.parametrize("kind, text", [("get", "得到卡片"), ("quit", "放棄")])
def test_bonus_game_takes_card(tmp_path, clock, kind, text):
    """實例：2026-12-31 20:25，結算停在「下一個卡片 / 得到卡片」沒人按，重複接續同一個任務 46 次以上。"""
    btn = {"kind": kind, "x": 450, "y": 188, "step": 30, "dice": 10, "reward": {"type": 9, "id": 2, "amount": 600}}
    b, clicks = bonus_bot(tmp_path, [None, RuntimeError("場景切換中"), btn, None])
    assert b.run(600) == "failed"
    assert clicks[0] == (450, 188) and len(clicks) == 2          # 只按一次，另一次是 QUEST FAILED 的 OK
    assert any("結算抽卡" in s and text in s for s in b.logs)
    assert ("bonus", {"action": kind, "step": 30, "dice": 10, "reward": btn["reward"]}) in b.jr.rows


def test_bonus_game_connection_lost(tmp_path, clock):
    b, clicks = bonus_bot(tmp_path, [ConnectionResetError()])
    with pytest.raises(BOT.LOST):
        b.run(60)
    assert clicks == []


def stuck_runner(tmp_path, results):
    r = make_runner(tmp_path, [])
    r.quest_state = lambda: {"current": 553, "active": False, "found": None, "ap": 2}
    r.is_stale = lambda st: False
    r.wait_state = lambda *a, **k: None
    seq = list(results)
    r.bot.server_error = lambda **k: False
    r.bot.run = lambda limit: seq.pop(0)
    return r, seq


def test_loop_stops_when_stuck(tmp_path, clock):
    r, seq = stuck_runner(tmp_path, ["stale"] * 10)
    r.loop()
    assert len(seq) == 10 - cli.MAX_STUCK
    assert ("note", {"what": "stuck", "quest_id": 553, "n": cli.MAX_STUCK}) in r.bot.jr.rows


def test_stuck_count_resets_after_progress(tmp_path, clock):
    r, seq = stuck_runner(tmp_path, ["stale", "stale", "clear", "stale", "stale", "timeout"])
    r.loop()
    assert seq == [] and r.done == 1
