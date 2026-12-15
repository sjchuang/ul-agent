"""ulbot start 的自動搜索（cli.Runner.try_search / loop）：用假的任務畫面測，不連遊戲。

假畫面照遊戲 Quest 場景的行為回應點擊：左下 MAP → 選區域；地圖名稱 → 搜索視窗；OK → 扣行動力、
跳出「取得任務」通知（或錯誤視窗、或搜索時間不是 0 時只多一列搜索中）。時間是虛擬的（sleep 只把時鐘往前撥）。
"""
import types
from datetime import datetime, timedelta, timezone

import pytest

from ulbot import cli, settings

LAB = {12: (310, 71), 13: (127, 110), 14: (114, 204), 15: (285, 167)}
MAPS = [{"id": 14, "progress": 35, "clear": True, "region": 2, "ap": 3, "goal": 35, "name": "夜影步道"},
        {"id": 15, "progress": 20, "clear": False, "region": 2, "ap": 3, "goal": 40, "name": "羅瑪爾人的要塞"}]
SEARCH_OK, SEARCH_CLOSE, FOUND_OK, ERROR_OK, MAP_BTN, START_BTN = (380, 396), (552, 276), (380, 367), (380, 400), (28, 444), (38, 88)
DECK_NEXT = (46, 644)                                 # 任務畫面左下「下一組隊伍」的箭頭
RESUME_OK = (335, 376)
SLIDER0 = (228, 334)                                  # 搜索時間滑桿的最左端（0 分）


class Clock:
    def __init__(self):
        self.now = datetime.now(timezone.utc).timestamp()

    def time(self):
        return self.now

    def sleep(self, s):
        self.now += s


class FakeGame:
    """mode：found（馬上找到）/ skew（找到，但時間比本機晚 3 秒）/ timer（搜索時間不是 0）/ error / dead（按了沒反應）。"""

    def __init__(self, clock, ap=5, mode="found", region=2, rows=None, maps=None, full=0, quest_ap=3):
        self.clock, self.ap, self.mode, self.region, self.quest_ap = clock, ap, mode, region, quest_ap
        self.rows = list(rows or [])
        self.full = full                              # 清單裡不在這一頁的任務數
        self.maps = maps if maps is not None else MAPS
        self.dialog, self.t_open, self.search_map, self.current = None, 0.0, None, None
        self.clicks = []
        self.stime, self.slider_ok = 0, True          # 搜索時間滑桿（0–10）；slider_ok=False：點了沒反應
        self.deck_no, self.decks = 2, {1: [], 2: [1], 3: [1, 5]}    # 目前第幾組隊伍；每組的角色卡

    def _iso(self, dt=0.0):
        return datetime.fromtimestamp(self.clock.time() + dt, timezone.utc).isoformat()

    def state(self):
        vis = lambda p, a=1: {"x": p[0], "y": p[1], "inp": True, "a": a}
        st = {"active": True, "current": self.current, "ap": self.ap, "page": 1, "pages": 1, "listvis": bool(self.rows),
              "rows": [{"y": 52 + 16 * i, "data": r, "name": r["name"]} for i, r in enumerate(self.rows)],
              "start": None, "found": None, "party": self.decks[self.deck_no], "deck": f"Deck{self.deck_no}",
              "deck_no": self.deck_no, "deck_max": len(self.decks), "deck_next": vis(DECK_NEXT),
              "decks": [{"id": i, "n": len(c)} for i, c in self.decks.items()],
              "maps": self.maps, "region": self.region,
              "count": self.full + len(self.rows), "max": 4, "land": False, "map_select": vis(MAP_BTN),
              "labels": [{"id": i, **vis(p)} for i, p in LAB.items()] if self.region == 2 else [],
              "regions": [], "search": None, "error": None}
        age = self.clock.time() - self.t_open
        if self.dialog == "select":                   # 選區域的按鈕 0.3 秒淡入
            st["regions"] = [vis((64 + 80 * i, 168), 1 if age >= 0.3 else 0.5) for i in range(3)]
        elif self.dialog == "closing":                # 選完 0.3 秒後按鈕才消失
            if age >= 0.3:
                self.dialog, st["regions"] = None, [None, None, None]
            else:
                st["regions"] = [vis((96 + 80 * i, 168), 0.5) for i in range(3)]
        elif self.dialog == "search":
            st["search"] = {"ok": vis(SEARCH_OK), "close": vis(SEARCH_CLOSE), "map": self.search_map, "time": self.stime,
                            "label": f"{self.stime * 30}分", "zero": {"x": SLIDER0[0], "y": SLIDER0[1]},
                            "cost": next(m["ap"] for m in self.maps if m["id"] == self.search_map)}
        elif self.dialog == "resume":                 # 「有中斷的任務。繼續這項任務嗎?」
            st["resume"] = {"x": RESUME_OK[0], "y": RESUME_OK[1], "inp": True}
        elif self.dialog == "found":
            st["found"] = {"x": FOUND_OK[0], "y": FOUND_OK[1], "inp": True}
        elif self.dialog == "error":
            st["error"] = vis(ERROR_OK)
        elif self.dialog == "land":
            st["start"] = {"x": START_BTN[0], "y": START_BTN[1], "inp": True}
        return st

    def click(self, x, y, *a, **k):
        p, d = (x, y), self.dialog
        self.clicks.append((p, d))
        if d is None:
            if p == DECK_NEXT:
                self.deck_no = self.deck_no % len(self.decks) + 1
            elif p == MAP_BTN:
                self.dialog, self.t_open = "select", self.clock.time()
            elif self.region == 2 and p in LAB.values():
                self.search_map = next(i for i, q in LAB.items() if q == p)
                self.dialog = "search"
            elif x == 580 and self.rows:
                self.dialog = "land"
        elif d == "select":
            for i in range(3):
                if p == (64 + 80 * i, 168):
                    self.region, self.dialog, self.t_open = i, "closing", self.clock.time()
        elif d == "search":
            cost = next(m["ap"] for m in self.maps if m["id"] == self.search_map)
            if p == SEARCH_CLOSE:
                self.dialog = None
            elif p == SLIDER0:
                self.stime = 0 if self.slider_ok else self.stime
            elif p == SEARCH_OK and self.mode != "dead":
                if self.mode == "error" or self.ap < cost:
                    self.dialog = "error"
                    return
                self.ap -= cost
                if self.mode == "timer" or self.stime:
                    self.rows.append({"quest_id": None, "quest_find": self._iso(180), "name": "搜索中"})
                    self.dialog = None
                else:
                    self.rows.append({"quest_id": 341, "quest_find": self._iso(3 if self.mode == "skew" else -1), "name": "羅瑪爾人的要塞2"})
                    self.dialog = "found"
        elif d in ("found", "error"):
            self.dialog = None
        elif d == "resume" and p == RESUME_OK:
            self.dialog = None
        elif d == "land" and p == START_BTN:
            self.ap -= self.quest_ap
            self.rows.pop(0)
            self.current, self.dialog = 341, None

    def searches(self):
        return sum(1 for p, d in self.clicks if d == "search" and p == SEARCH_OK)


@pytest.fixture
def make(monkeypatch, tmp_path):
    clock = Clock()
    monkeypatch.setattr(cli, "time", clock)
    monkeypatch.setattr(settings, "FILE", tmp_path / "settings.json")      # 不讀、不寫真的設定檔

    def _make(search=True, **kw):
        g = FakeGame(clock, **kw)
        r = cli.Runner.__new__(cli.Runner)
        r.search_on, r.searched, r.short, r.done = search, False, False, 0
        r.ap_of = {341: g.quest_ap, 399: 4}
        r.logs, r.events = [], []
        r.bot = types.SimpleNamespace(g=g, log=r.logs.append, server_error=lambda **k: False,
                                      jr=types.SimpleNamespace(write=lambda kind, **d: r.events.append((kind, d))))
        r.quest_state = g.state
        r.on_quest_screen = lambda: False
        r.is_stale = lambda st, *a, **k: False

        def run(limit):                               # 任務一開始就過關
            g.current = None
            return "clear"
        r.bot.run = run
        return g, r
    return _make


def attempt(r, g):
    st = g.state()
    assert r.pick(st)[0] is None
    return r.try_search(st)


def last_search(r):
    return [d for k, d in r.events if k == "search"][-1]


def test_found(make):
    g, r = make(ap=5)
    assert attempt(r, g) is None
    assert g.clicks == [(LAB[15], None), (SEARCH_OK, "search"), (FOUND_OK, "found")]
    assert g.ap == 2 and [x["name"] for x in g.rows] == ["羅瑪爾人的要塞2"]
    assert last_search(r) == {"map": 15, "name": "羅瑪爾人的要塞", "progress": 20, "goal": 40, "cost": 3, "time": 0,
                              "result": "found", "ap": 2}


@pytest.mark.parametrize("kw, reason", [
    (dict(ap=2), "行動力 2 不夠搜索「羅瑪爾人的要塞」（需要 3）"),
    (dict(ap=9, full=4), "任務清單已滿（4 / 4），不能搜索"),
    (dict(ap=9, maps=[dict(MAPS[1], clear=True)]), "所有地圖都已完成，沒有要搜索的地圖"),
    (dict(ap=9, maps=[{"id": 5008, "progress": 0, "clear": False, "region": 13, "ap": 1, "goal": 5, "name": "活動"}]),
     "所有地圖都已完成，沒有要搜索的地圖"),
    (dict(ap=3, rows=[{"quest_id": 399, "quest_find": "2026-12-01T00:00:00Z", "name": "頭目"}]), ""),
])
def test_no_search(make, kw, reason):
    g, r = make(**kw)
    assert attempt(r, g) == reason
    assert g.clicks == []                             # 不能搜索時什麼都不按


def test_target_is_latest_unfinished_map(make):
    maps = [dict(MAPS[0], clear=False), MAPS[1], {"id": 6001, "progress": 0, "clear": False, "region": 18, "ap": 99, "goal": 1}]
    g, r = make(maps=maps)
    assert r.search_target(g.state())[0]["id"] == 15


def test_switches_region_first(make):
    g, r = make(ap=5, region=1)
    assert attempt(r, g) is None
    assert g.clicks[:3] == [(MAP_BTN, None), ((64 + 80 * 2, 168), "select"), (LAB[15], None)]
    assert g.region == 2 and last_search(r)["result"] == "found"


def test_found_with_clock_skew(make):
    g, r = make(ap=9, mode="skew")
    assert attempt(r, g) is None
    i, row = r.pick(g.state())                        # 等到任務可以開始才回來
    assert i == 0 and last_search(r)["result"] == "found"


@pytest.mark.parametrize("mode, result, ap", [("timer", "searching", 2), ("error", "error", 5), ("dead", "none", 5)])
def test_other_results(make, mode, result, ap):
    g, r = make(ap=5, mode=mode)
    assert attempt(r, g) is None
    assert last_search(r)["result"] == result and g.ap == ap
    assert g.dialog in (None, "search")               # 錯誤視窗已按掉
    assert attempt(r, g) == "剛才搜索的任務還不能開始，不再搜索"   # 不會一直搜索下去
    assert g.searches() == 1


def test_sets_search_time_to_zero_first(make):
    g, r = make(ap=5)
    g.stime = 3                                       # 遊戲記著上次的搜索時間
    assert attempt(r, g) is None
    assert g.clicks == [(LAB[15], None), (SLIDER0, "search"), (SEARCH_OK, "search"), (FOUND_OK, "found")]
    assert last_search(r)["result"] == "found" and last_search(r)["time"] == 0


def test_no_search_when_time_cannot_be_zeroed(make):
    g, r = make(ap=5)
    g.stime, g.slider_ok = 3, False
    assert "調不回 0 分" in attempt(r, g)
    assert g.searches() == 0 and g.ap == 5 and g.dialog is None and g.clicks[-1] == (SEARCH_CLOSE, "search")


def test_select_deck(make):
    g, r = make()
    assert r.select_deck(2) is None and g.clicks == []                   # 已經是這一組
    assert r.select_deck(3) is None and g.deck_no == 3 and g.clicks == [(DECK_NEXT, None)]
    assert [c["id"] for c in r.bot.party] == [1, 5] and r.logs[-1] == "隊伍：Deck2 → Deck3"
    assert r.select_deck(2) is None and g.deck_no == 2 and len(g.clicks) == 3      # 3 → 1 → 2（繞一圈）


def test_select_deck_refuses_missing_or_empty_decks(make):
    g, r = make()
    assert r.select_deck(1) == "Deck1 是空的" and r.select_deck(4) == "沒有 Deck4（共 3 組）"
    g.current = 341                                   # 任務進行中：不換，照原本的接著打
    assert r.select_deck(3) is None and g.deck_no == 2 and g.clicks == []


def test_closes_dialog_when_it_shows_something_else(make):
    g, r = make(ap=9)
    st = g.state()
    st["maps"] = [dict(MAPS[1], ap=2)]                # 讀到的花費和搜索視窗顯示的不一樣
    r.pick(st)
    assert "已關閉不搜索" in r.try_search(st)
    assert g.clicks == [(LAB[15], None), (SEARCH_CLOSE, "search")] and g.ap == 9 and g.dialog is None


def test_loop_searches_and_plays_until_ap_runs_out(make):
    g, r = make(ap=14)
    assert r.loop() == 2
    assert g.searches() == 2 and g.ap == 2 and g.rows == []
    assert [k for k, _ in r.events] == ["search", "quest", "search", "quest", "note"]
    assert r.events[-1][1]["reason"] == "任務清單是空的；行動力 2 不夠搜索「羅瑪爾人的要塞」（需要 3）"


def test_loop_keeps_ap_for_a_found_quest(make):
    g, r = make(ap=5)                                 # 搜索後剩 2，搜到的任務要 3：留著等行動力，不再搜索
    assert r.loop() == 0
    assert g.searches() == 1 and g.ap == 2 and len(g.rows) == 1
    assert r.events[-1][1]["reason"] == "行動力 2 不夠：羅瑪爾人的要塞2（需要 3）"


def test_loop_without_search(make):
    g, r = make(search=False, ap=14)
    assert r.loop() == 0
    assert g.clicks == [] and r.events[-1][1]["reason"] == "任務清單是空的；這次執行指定不搜索（--no-search）"


def test_loop_search_setting_off(make):
    settings.put("search", False)                     # 視窗介面取消勾選「自動搜索」
    g, r = make(ap=14)
    assert r.loop() == 0
    assert g.clicks == [] and g.ap == 14
    assert r.events[-1][1]["reason"] == "任務清單是空的；自動搜索已關閉"


def test_loop_search_setting_off_with_quest_waiting(make):
    settings.put("search", False)                     # 有任務在等行動力：原因只講行動力
    g, r = make(ap=2, rows=[{"quest_id": 341, "quest_find": "2026-12-01T00:00:00Z", "name": "羅瑪爾人的要塞2"}])
    assert r.loop() == 0
    assert g.clicks == [] and r.events[-1][1]["reason"] == "行動力 2 不夠：羅瑪爾人的要塞2（需要 3）"


def test_search_setting_turned_off_while_running(make):
    g, r = make(ap=14)                                # 開著：搜索、打完；打完那一刻關掉 → 不再搜索
    run = r.bot.run

    def run_then_untick(limit):
        settings.put("search", False)
        return run(limit)
    r.bot.run = run_then_untick
    assert r.loop() == 1                              # 打完 1 個任務
    assert g.searches() == 1
    assert r.events[-1][1]["reason"].endswith("自動搜索已關閉")


def test_settings_file(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "FILE", tmp_path / "sub" / "settings.json")
    assert settings.get("search") is True             # 沒有檔案：預設開
    assert settings.put("search", False) and settings.get("search") is False
    assert settings.put("search", True) and settings.get("search") is True
    settings.FILE.write_text("{not json", encoding="utf-8")
    assert settings.get("search") is True             # 壞掉的檔：預設
    settings.FILE.write_text('{"search": "no"}', encoding="utf-8")
    assert settings.get("search") is True             # 型別不對：預設
    settings.FILE.write_text('[1]', encoding="utf-8")
    assert settings.get("search") is True


def test_loop_timer_search_stops_after_one(make):
    g, r = make(ap=14, mode="timer")
    assert r.loop() == 0
    assert g.searches() == 1 and g.ap == 11
    assert r.events[-1][1]["reason"] == "1 個還在搜索中；剛才搜索的任務還不能開始，不再搜索"


@pytest.mark.parametrize("real_is_stale", [False, True])
def test_loop_stale_id_after_last_quest(make, real_is_stale):
    """過關後遊戲沒清掉 current_quest_id，清單又剛好空了（「0 / 4」、沒有列）：
    不能當成「接續進行中的任務」（會一直等到任務時限），要當作已結束。"""
    settings.put("search", False)
    g, r = make(ap=9, rows=[{"quest_id": 341, "quest_find": "2026-12-01T00:00:00Z", "name": "羅瑪爾人的要塞2"}])
    if real_is_stale:                                 # 一開始就是這個狀態（例如重開機器人）：靠 is_stale 認出來
        g.rows, g.current = [], 10012
        r.is_stale = types.MethodType(cli.Runner.is_stale, r)
    calls = []

    def run(limit):                                   # 過關，但 current 留著舊的 id
        calls.append(g.current)
        assert len(calls) < 3, "把已結束的任務當成進行中"
        return "clear"
    r.bot.run = run
    assert r.loop() == (0 if real_is_stale else 1)
    assert calls == ([] if real_is_stale else [341])
    assert ("note", {"what": "stale_quest", "quest_id": 10012 if real_is_stale else 341}) in r.events
    assert r.events[-1][1]["reason"] == "任務清單是空的；自動搜索已關閉"


def test_interrupted_quest_dialog_is_confirmed(make):
    """遊戲重開後進任務畫面：「有中斷的任務。繼續這項任務嗎?」按 ok 接著打，不能當成沒清掉的舊 id（2026-12-15 22:12）。"""
    g, r = make(ap=0)
    g.current, g.dialog = 460, "resume"
    assert r.loop() == 1
    assert g.clicks[0] == (RESUME_OK, "resume")
    assert ("note", {"what": "resume_quest", "quest_id": 460}) in r.events
    assert any("有中斷的任務（quest 460）" in m for m in r.logs)
