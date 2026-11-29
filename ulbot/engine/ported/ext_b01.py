"""Batch 1 補充的核心 API（照原版 Ruby 實作，皆以 hasattr 保護）。"""
from ..chara_card import CharaCard
from ..generated import consts as C

# model/chara_card.rb 204-207
if not hasattr(CharaCard, "unlight_charactor_id"):
    def _unlight_charactor_id(self):
        if self.kind == C.CC_KIND_REBORN_CHARA and self.charactor_id > C.CHARACTOR_ID_OFFSET_REBORN:
            return self.charactor_id - C.CHARACTOR_ID_OFFSET_REBORN
        return self.charactor_id
    CharaCard.unlight_charactor_id = property(_unlight_charactor_id)
