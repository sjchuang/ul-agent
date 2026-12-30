"""出牌：手牌超過一頁（9 張）時要翻頁（假的手牌，行為照遊戲 MainA 的 card_page_update / card_page_slide）。

實例：2026-12-19～24 有 6 次「核對不一致」是點了畫面外（x=802、862、1222）的牌，牌沒有出去。
"""
import pytest

from ulbot.ui import bot as BOT


class Hand:
    """手牌：第 i 張的中心在 202 + 60*i - 540*(頁-1)；補位、頁數變少時自動翻回來。"""

    def __init__(self, cards, arrows=True):
        self.cards, self.table, self.page, self.arrows = [dict(c) for c in cards], [], 1, arrows
        self.clicks = []

    def max(self):
        return max(1, -(-len(self.cards) // 9))

    def x(self, i):
        return 202 + 60 * i - 540 * (self.page - 1)

    def read(self):
        a = lambda on, x: {"x": x, "y": 578} if on and self.arrows else None
        return {"hand": [{**c, "x": self.x(i) - 27, "y": 512} for i, c in enumerate(self.cards)], "my_table": list(self.table),
                "mine": [{"x": self.x(i), "y": 512, "r": False} for i in range(len(self.cards))],
                "page": {"now": self.page, "max": self.max(), "sliding": False,
                         "prev": a(self.page > 1, 526), "next": a(self.page < self.max(), 614)}}

    def move(self, *_a):
        pass

    def click(self, x, y, hover=0):
        assert 0 <= x < 760, f"點到畫面外：{x}"
        self.clicks.append((x, y))
        if y == 578:
            self.page += 1 if x == 614 else -1
            assert 1 <= self.page <= self.max()
            return
        i = next(i for i in range(len(self.cards)) if self.x(i) == x)
        c = self.cards[i]
        if y == 511:
            c["up"], c["down"] = c["down"], c["up"]
        else:
            self.table.append(self.cards.pop(i))
            self.page = min(self.page, self.max())


def cards(n):
    return [{"up": ("SWD", i + 1), "down": ("DEF", i + 1), "event": None} for i in range(n)]


@pytest.fixture
def make(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(BOT.time, "time", lambda: now[0])
    monkeypatch.setattr(BOT.time, "sleep", lambda s: now.__setitem__(0, now[0] + s))

    def _make(hand):
        b = object.__new__(BOT.Bot)
        b.g = b.gs = hand
        b.logs, b.notes = [], []
        b.log = b.logs.append
        b.jr = type("J", (), {"write": lambda _s, kind, **k: b.notes.append(k)})()
        return b
    return _make


def test_card_on_the_second_page(make):
    cs = cards(18)
    h = Hand(cs)
    b = make(h)
    assert b.play(cs[17], False) and h.table[0]["up"] == ("SWD", 18)
    assert b.play(cs[12], True) and h.table[1]["up"] == ("DEF", 13)          # 同一頁，翻面
    assert b.play(cs[0], False) and h.table[2]["up"] == ("SWD", 1)           # 翻回第一頁
    assert b.notes == []


def test_no_paging_when_the_card_is_visible(make):
    cs = cards(12)
    h = Hand(cs)
    assert make(h).play(cs[9], False)                 # 第 10 張在第一頁的邊緣，看得到
    assert h.clicks == [(742, 482)]


def test_twin_on_the_visible_page_first(make):
    cs = cards(12)
    cs[11] = dict(cs[2])
    h = Hand(cs)
    assert make(h).play(cs[11], False) and h.clicks == [(322, 482)]


def test_gives_up_without_clicking_outside(make):
    cs = cards(12)
    h = Hand(cs, arrows=False)
    b = make(h)
    assert b.play(cs[11], False) is False
    assert h.clicks == [] and b.notes[0]["what"] == "page_failed"
