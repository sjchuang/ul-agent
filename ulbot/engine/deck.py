"""牌庫（rule/deck.rb、rule/event_deck.rb）。"""
from __future__ import annotations

from .card import ActionCard
from .db import get
from .events import Hookable, event
from .generated import consts as C


class Deck(Hookable):
    def __init__(self, duel, stage: int = 0, ids: list[int] | None = None):
        self.duel = duel
        self.stage = stage
        self.using_cards: list[ActionCard] = []
        self.used_cards: list[ActionCard] = []
        ids = ids if ids is not None else C.STAGE_DECK[stage] if isinstance(getattr(C, "STAGE_DECK", None), list) \
            else _stage_deck(stage)
        self.cards = [ActionCard(i, self, duel) for i in ids if get("ActionCards", i)]
        self.deck_cards = duel.rng.shuffle(self.cards)

    def deck_init(self):
        self.used_cards = self.duel.rng.shuffle(self.used_cards)
        self.deck_cards = list(self.used_cards)
        self.used_cards = []
        return len(self.deck_cards)

    def draw_cards(self, num):
        ret = []
        while len(ret) != num:
            if len(self.deck_cards) < 1:
                if self.deck_init_event() == 0:
                    break
            c = self.deck_cards[-1]
            ret.append(c)
            self.use_card(c)
        return ret

    def draw_low_cards(self, num, borderline=0):
        ret = []
        while len(ret) != num:
            if len(self.deck_cards) < 1:
                if self.deck_init_event() == 0:
                    break
            c = None
            if borderline > 0:
                cand = [ac for ac in self.duel.rng.shuffle(self.deck_cards)
                        if ac.event_no == 0 and ac.u_value <= borderline and ac.b_value <= borderline]
                c = cand[0] if cand else None
            else:
                c = sorted(self.deck_cards, key=lambda ac: (ac.u_value, ac.b_value))[0]
            if c is None:
                break
            ret.append(c)
            self.use_card(c)
        return ret

    def draw_grave_cards(self, num=1, type_=0):
        ret = []
        while len(ret) < num:
            card_list = self.used_cards if type_ == 0 else [c for c in self.used_cards if type_ in c.get_types()]
            if not card_list:
                break
            c = self.duel.rng.shuffle(card_list)[-1]
            ret.append(c)
            self.use_grave_card(c)
        return ret

    def use_card(self, card):
        if card in self.deck_cards:
            self.deck_cards.remove(card)
            self.using_cards.append(card)

    def use_grave_card(self, card):
        if card in self.used_cards:
            self.used_cards.remove(card)
            self.using_cards.append(card)

    def exist_q(self, card):
        return card in self.deck_cards

    def throw_card(self, card):
        if card in self.using_cards:
            self.using_cards.remove(card)
            self.used_cards.append(card)
            card.throwed_event()

    def empty_q(self):
        return len(self.deck_cards) == 0

    def get_card(self, id_):
        return self.cards[id_ - 1]

    def size(self):
        return len(self.deck_cards)

    deck_init_event = event("deck_init_event", "deck_init")
    draw_cards_event = event("draw_cards_event", "draw_cards")
    draw_low_cards_event = event("draw_low_cards_event", "draw_low_cards")


def _stage_deck(stage: int) -> list[int]:
    from ..data import stage_decks
    return stage_decks()[stage]


class EventDeck(Deck):
    """每人自己的事件牌庫：開場洗牌、不重洗、丟掉的牌直接消失。"""

    def __init__(self, duel, cards: list[ActionCard], direction: bool):
        self.duel = duel
        self.dir = direction
        self.using_cards = []
        self.used_cards = []
        self.c_num: dict[int, int] = {}
        self.special_event_cards: dict[int, ActionCard] = {}
        self.cards = cards
        for c in cards:
            c.deck = self
            c.duel = duel
        self.deck_cards = duel.rng.shuffle(self.cards)

    def draw_cards(self, num):
        ret = []
        while len(ret) != num:
            if len(self.deck_cards) < 1:
                break
            c = self.deck_cards.pop()
            if c is None:
                break
            ret.append(c)
            self.use_card(c)
        return ret

    def use_card(self, card):
        if card is not None:
            self.using_cards.append(card)

    def throw_card(self, card):
        if card is not None:
            card.throwed_event()

    def deck_init(self):
        return 0

    def replace_event_cards(self, id_, n, insert=False):
        ec = get("EventCards", id_)
        c_max = ec.max_in_deck - self.c_num.get(ec.event_no, 0)
        c_size = min(c_max, n)
        new_cards = []
        for _ in range(c_size):
            ac_id = ec.event_no + self.c_num.get(ec.event_no, 0)
            if not self.dir:
                ac_id += ec.max_in_deck
            ac = ActionCard(ac_id, self, self.duel)
            self.special_event_cards[ac_id] = ac
            new_cards.append(ac)
            self.c_num[ec.event_no] = self.c_num.get(ec.event_no, 0) + 1
        for _ in range(c_size):
            c = new_cards.pop()
            if not insert and self.deck_cards:
                self.use_card(self.deck_cards.pop(0))
            self.deck_cards.append(c)
        return c_size

    def freez_event_cards(self, n):
        for _ in range(n):
            self.deck_cards.append(None)


def event_cards_to_action_cards(duel, ec_ids1: list[int], ec_ids2: list[int]):
    """ActionCard::event_cards_to_action_cards：兩邊共用 c_num（後手接續編號）。"""
    c_num: dict[int, int] = {}

    def check_max(ids):
        cnt: dict[int, int] = {}
        out = []
        for i in ids:
            e = get("EventCards", i)
            cnt[e.event_no] = cnt.get(e.event_no, 0) + 1
            if e.max_in_deck >= cnt[e.event_no]:
                out.append(i)
        return out

    def conv(ids):
        ret = []
        for i in ids:
            e = get("EventCards", i)
            k = c_num.get(e.event_no, 0)
            ret.append(ActionCard(e.event_no + k, None, duel))
            c_num[e.event_no] = k + 1
        return ret

    return conv(check_max(ec_ids1)), conv(check_max(ec_ids2))
