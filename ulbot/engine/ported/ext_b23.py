"""Batch 23 core-API extensions (guarded by hasattr).

MultiDuel.init_chara_card (rule/multi_duel.rb 149) — used by transform_of_fire.
CharaCard.finalize_event (model/chara_card.rb 364) — needed by init_chara_card.
"""
import sys


def _remove_all_hooks_of(ev, targets):
    for t in targets:
        hooks = t.__dict__.get("_hooks") if t is not None else None
        if not hooks:
            continue
        for h in hooks.values():
            h["before"][:] = [x for x in h["before"] if x.recv is not ev]
            h["after"][:] = [x for x in h["after"] if x.recv is not ev]
            if h["proxy"] is not None and h["proxy"].recv is ev:
                h["proxy"] = None


def apply():
    """Idempotent; duel.py may still be initializing when ported/ is first imported."""
    cc_mod = sys.modules.get("ulbot.engine.chara_card")
    duel_mod = sys.modules.get("ulbot.engine.duel")
    CharaCard = getattr(cc_mod, "CharaCard", None)
    MultiDuel = getattr(duel_mod, "MultiDuel", None)
    if CharaCard is not None and not hasattr(CharaCard, "finalize_event"):
        CharaCard.finalize_event = _finalize_event
    if MultiDuel is not None and not hasattr(MultiDuel, "init_chara_card"):
        MultiDuel.init_chara_card = _init_chara_card


def _finalize_event(self):
    ev = self.__dict__.get("event")
    if ev is not None:
        # remove_all_event_listener / remove_all_hook
        ev.__dict__.pop("_listeners", None)
        duel = self.duel
        targets = [ev, self.owner, self.foe, duel]
        _remove_all_hooks_of(ev, targets)
        ev.cc = None  # CharaCardEvent#finalize_event
        self.event = None


def _init_chara_card(self, card, target, foe, index):
    self.cards2[0].finalize_event()
    card.init_card(target, foe, self, index)
    self.cards2[0] = card
    card.init_event()


apply()
