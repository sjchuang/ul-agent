"""Batch 17 core shims（霧隠れ用）。

core の CharaCardEvent.on_lost_in_the_fog / off_lost_in_the_fog / in_the_fog は引数をそのまま返すだけだが、
原版（chara_card.rb 25905-25930）は副作用を持つ:
  - on_lost_in_the_fog(player):  target.hiding_was_finished = false; [player, 4, owner.distance]
  - off_lost_in_the_fog(player): target.hiding_was_finished = true;  [player, owner.distance]
  - in_the_fog(player, range):   @target_range を更新（recheck_battle_point が参照）
一度だけ差し替える（マーカーで保護）。
"""
from ..chara_card import CharaCardEvent

if not getattr(CharaCardEvent.in_the_fog, "_b17", False):
    def on_lost_in_the_fog(self, player, *_a):
        target = self.owner if (player is not None and player is not False) else self.foe
        target.hiding_was_finished = False
        return [player, 4, self.owner.distance]

    def off_lost_in_the_fog(self, player, *_a):
        target = self.owner if (player is not None and player is not False) else self.foe
        target.hiding_was_finished = True
        return [player, self.owner.distance]

    def in_the_fog(self, player, range_=None, *_a):
        if self.__dict__.get("target_range") != range_:
            self.target_range = range_
            return [player, ",".join(str(x) for x in (range_ or []))]
        return [player, None]

    for _f in (on_lost_in_the_fog, off_lost_in_the_fog, in_the_fog):
        _f._b17 = True
        setattr(CharaCardEvent, _f.__name__, _f)

# core の CharaCardEvent.on_buff は引数をそのまま返すだけだが、原版（chara_card.rb 4107-4111）は
# check_exclusive_state（毒/猛毒の排他）と state_adjust（PASSIVE_CURSE_SIGN のターン延長）を呼ぶ。
# どちらも b03 で翻訳済みなので FUNCS 経由で呼ぶ。呪剣(復活) の「毒→猛毒」化で必要。
if not getattr(CharaCardEvent.on_buff, "_ported", False):
    def on_buff(self, player, index, id_, value, turn):
        self.check_exclusive_state(player, index, id_, value, turn)
        value, turn = self.state_adjust(player, index, id_, value, turn)
        return [player, index, id_, value, turn]

    on_buff._ported = True
    CharaCardEvent.on_buff = on_buff
