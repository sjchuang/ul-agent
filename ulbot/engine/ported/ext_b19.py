"""Batch 19 core shims（スキル上書き / スキルドレイン用）。

Ruby の CharaCard には get_feat_ids が無く、method_missing で CharaCardEvent#get_feat_ids
（@override_feats を反映したインベントリ順の feat_id）に転送される。Python の core
CharaCard.get_feat_ids は常にインベントリそのものを返すので、上書き中は FUNCS 版に回す。
同様に CharaCardEvent.get_feat_nos（core は feats.keys()）も上書き中は Ruby 版
（インベントリ順・上書き反映）に回す。上書きが無いときは core の挙動のまま。
"""
from ..chara_card import CharaCard, CharaCardEvent
from ..events import FUNCS

if not getattr(CharaCard.get_feat_ids, "_b19", False):
    _orig_ids = CharaCard.get_feat_ids

    def _get_feat_ids(self):
        ev = self.__dict__.get("event")
        if ev is not None and ev.__dict__.get("override_feats") and "get_feat_ids" in FUNCS:
            return FUNCS["get_feat_ids"](ev)
        return _orig_ids(self)

    _get_feat_ids._b19 = True
    CharaCard.get_feat_ids = _get_feat_ids

if not getattr(CharaCardEvent.get_feat_nos, "_b19", False):
    _orig_nos = CharaCardEvent.get_feat_nos

    def _get_feat_nos(self):
        if self.__dict__.get("override_feats"):
            from . import b19
            return b19._get_feat_nos(self)
        return _orig_nos(self)

    _get_feat_nos._b19 = True
    CharaCardEvent.get_feat_nos = _get_feat_nos
