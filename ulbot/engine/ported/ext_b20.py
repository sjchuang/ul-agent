"""Batch 20 core shims.

Deck#get_grave_card_count(num=1) (rule/deck.rb 150):
    @used_cards.select{ |c| c.get_value_max >= num }.size
"""
from ..deck import Deck

if not hasattr(Deck, "get_grave_card_count"):
    def get_grave_card_count(self, num=1):
        return len([c for c in self.used_cards if c.get_value_max() >= num])

    Deck.get_grave_card_count = get_grave_card_count
