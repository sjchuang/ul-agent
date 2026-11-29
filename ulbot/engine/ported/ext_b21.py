"""Batch 21 core shims: Deck#get_joker_card / append_joker_card (+ AppendJokerCardEvent).

rule/deck.rb 155-187, model/action_card.rb 328-336 (ActionCard::get_joker_card),
rule/event/deck_event.rb AppendJokerCardEvent (func :append_joker_card, event :finish).
"""
from ..card import ActionCard
from ..db import get
from ..deck import Deck
from ..events import event

# constants/constants.rb 260-261
JOKER_EVENT_CARD = 105
JOKER_EVENT_NO = 19


def _is_joker(c):
    return c is not None and c.event_no == JOKER_EVENT_NO


if not hasattr(Deck, "get_joker_card"):
    def get_joker_card(self):
        if getattr(self, "joker_num", None) is None:
            self.joker_num = 0
        ret = None
        j = get("EventCards", JOKER_EVENT_CARD)
        if self.joker_num < j.max_in_deck:
            ret = ActionCard(j.event_no + self.joker_num, self, self.duel)
        if ret is not None:
            self.cards.append(ret)
            self.joker_num += 1
        else:
            ret = next((c for c in self.used_cards if _is_joker(c)), None)
            if ret is not None:
                self.used_cards = [c for c in self.used_cards if c is not ret]
        return ret

    Deck.get_joker_card = get_joker_card

if not hasattr(Deck, "append_joker_card"):
    def append_joker_card(self, top=False):
        jac = self.get_joker_card()
        if jac is None:
            jac = next((c for c in self.deck_cards if _is_joker(c)), None)
            if jac is not None:
                self.deck_cards = [c for c in self.deck_cards if c is not jac]
        if jac is None:
            # Ruby would insert nil here (only when all 66 jokers are out); skip instead.
            return 1
        if top:
            self.deck_cards.append(jac)
        else:
            i = self.duel.rng.rand(6)
            if len(self.deck_cards) < i:
                i = len(self.deck_cards) - 1
            i = -1 - i
            # Ruby Array#insert with negative index inserts after that element
            pos = i if i >= 0 else len(self.deck_cards) + i + 1
            self.deck_cards.insert(pos, jac)
        return 1

    Deck.append_joker_card = append_joker_card

if not hasattr(Deck, "append_joker_card_event"):
    Deck.append_joker_card_event = event("append_joker_card_event", "append_joker_card")
