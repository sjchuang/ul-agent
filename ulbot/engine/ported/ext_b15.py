"""Batch 15 core-API extensions (guarded by hasattr).

CharaCard.deck_cost: Ruby CharaCard is a Sequel model with column `deck_cost` (default 1,
chara_card.rb:38). Python CharaCard does not copy it from the db row.
"""
from .. import db
from ..chara_card import CharaCard

if "deck_cost" not in vars(CharaCard):
    def _deck_cost(self):
        r = db.get("CharaCards", self.id)
        v = getattr(r, "deck_cost", None) if r is not None else None
        return 1 if v is None else v

    CharaCard.deck_cost = property(_deck_cost)
