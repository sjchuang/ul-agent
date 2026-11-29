"""行動卡（對應 model/action_card.rb 的 ActionCard + ActionCardEvent）。

每場對局都建立自己的卡片實例（原版是共用的 Sequel 快取物件，數值被改寫後丟棄時會 refresh）。
"""
from __future__ import annotations

from .db import get
from .events import Hookable, event

BLNK, SWD, ARW, DEF, MOVE, SPC, EVT, FCS = range(8)

# action_card_event.rb 的 ACTION_EVENT_NO：event_no → (註冊用事件名, 參數)
ACTION_EVENT_NO = [
    None,
    ("occur_chance_event", 1), ("occur_chance_event", 2), ("occur_chance_event", 3),
    ("occur_chance_event", 4), ("occur_chance_event", 5),
    ("occur_heal_event", 1), ("occur_heal_event", 2), ("occur_heal_event", 3),
    ("occur_cure_event", None), ("occur_quick_event", None),
    ("occur_curse_event", 1), ("occur_curse_event", 2), ("occur_curse_event", 3),
    ("occur_curse_event", 4), ("occur_curse_event", 5),
    ("occur_chalice_event", 1), ("occur_poison_event", 1), None, ("occur_damage_event", 2),
]
TYPE_NAME = {BLNK: "無", SWD: "劍", ARW: "槍", DEF: "盾", MOVE: "移", SPC: "特", EVT: "事", FCS: "專"}


class ActionCard(Hookable):
    def __init__(self, id_: int, deck=None, duel=None):
        r = get("ActionCards", id_)
        self.id = id_
        self.u_type, self.u_value = r.u_type, r.u_value
        self.b_type, self.b_value = r.b_type, r.b_value
        self.event_no = r.event_no or 0
        self._orig = (self.u_value, self.b_value)
        self.rewritten = False
        self.deck = deck
        self.duel = duel
        self.owner = None
        self._dir = None
        self.regist_action_card_event()

    def __repr__(self):
        up = self.up_q()
        a = f"{TYPE_NAME[self.u_type]}{self.u_value}"
        b = f"{TYPE_NAME[self.b_type]}{self.b_value}"
        return f"<{self.id}:{a}/{b}{'' if up else ' 反'}>"

    # ---- 數值 ----
    def get_type_value(self, type_, u):
        if u:
            return self.u_value if self.u_type == type_ else 0
        return self.b_value if self.b_type == type_ else 0

    def move_point(self):
        return self.get_type_value(MOVE, self.up_q())

    def battle_point(self, type_):
        return self.get_type_value(type_, self.up_q())

    def swd_point(self):
        return self.get_type_value(SWD, self.up_q())

    def def_point(self):
        return self.get_type_value(DEF, self.up_q())

    def arw_point(self):
        return self.get_type_value(ARW, self.up_q())

    def spc_point(self):
        return self.get_type_value(SPC, self.up_q())

    def get_exist_value_q(self, type_, value=None):
        ret = None
        if self.u_type == type_:
            ret = [True, self.u_value]
        elif self.b_type == type_:
            ret = [False, self.b_value]
        if ret and value is not None and ret[1] != value:
            ret = None
        return ret

    def get_exist_wld_card_value_q(self, value):
        ret = None
        if self.u_value == value:
            ret = [True, value]
        elif self.b_value == value:
            ret = [False, value]
        return ret

    def check_exist_wld_card_value_q(self, value):
        return self.u_value == value if self.up_q() else self.b_value == value

    def get_value_max(self, type_=None):
        if type_ is not None:
            uv = self.u_value if self.u_type == type_ else 0
            bv = self.b_value if self.b_type == type_ else 0
            return max(uv, bv)
        return max(self.u_value, self.b_value)

    def current_type(self):
        return self.u_type if self.up_q() else self.b_type

    def get_types(self):
        ret = [self.u_type]
        if self.b_type != self.u_type:
            ret.append(self.b_type)
        return ret

    # ---- 朝向 ----
    def up(self, a):
        if a is not None:
            self._dir = bool(a)

    def up_q(self):
        if self._dir is None:
            self._dir = True
        return self._dir

    # ---- 數值改寫 ----
    def rewrite_u_value(self, v):
        self.u_value = v
        self.rewritten = True

    def rewrite_b_value(self, v):
        self.b_value = v
        self.rewritten = True

    def refresh_values(self):
        if self.rewritten:
            self.u_value, self.b_value = self._orig
            self.rewritten = False

    def joker_q(self):
        return self.event_no == 19             # Ruby action_card.rb: event_no == JOKER_EVENT_NO

    # ---- 丟棄 ----
    def throw(self):
        self.deck.throw_card(self)

    # ---- 事件（ActionCardEvent）----
    def regist_action_card_event(self):
        e = ACTION_EVENT_NO[self.event_no] if self.event_no < len(ACTION_EVENT_NO) else None
        if e:
            # occur_xxx 都是 after droped_event 的 hook
            self._occur = e
            self.add_finish_listener("droped_event", ActionCard._occur_dispatch)

    @staticmethod
    def _occur_dispatch(card, _ret):
        name, v = card._occur
        if name == "occur_chance_event":
            card.chance_event(v)
        elif name == "occur_heal_event":
            card.heal_event(v)
        elif name == "occur_damage_event":
            card.damage_event(v)
        elif name == "occur_cure_event":
            card.cure_event()
        elif name == "occur_curse_event":
            card.curse_event(v)
        elif name == "occur_chalice_event":
            card.chalice_event()
            card.chance_event(v)
        elif name == "occur_poison_event":
            card.poison_event()
            card.curse_event(v)

    def dealed(self, owner):
        self.owner = owner
        return owner

    def throwed(self):
        self.refresh_values()

    def droped(self):
        return None

    def chance(self, v):
        d = self.duel or self.owner.duel
        ret = [self.owner.dealed_event(c) for c in d.deck.draw_cards_event(v)]
        self.owner.use_action_card_event(self)
        return ret

    def curse(self, v):
        foe = self.owner.foe
        aca = foe.duel.rng.shuffle(foe.cards)
        for a in range(v):
            if a < len(aca) and aca[a]:
                foe.current_chara_card.discard(foe, aca[a])
        self.owner.use_action_card_event(self)
        return v

    def heal(self, v):
        ret = None
        if self.owner.current_hit_point() < self.owner.current_hit_point_max():
            ret = self.owner.healed_event(v)
        self.owner.use_action_card_event(self)
        return ret

    def damage(self, v):
        if self.owner.current_chara_card.charactor_id in (71, 2171):
            return 0
        ret = self.owner.damaged_event(v)
        self.owner.use_action_card_event(self)
        return ret

    def cure(self):
        ret = self.owner.cured_event()
        self.owner.use_action_card_event(self)
        return ret

    def chalice(self):
        return self.owner.cured_event()

    def poison(self):
        return self.owner.foe.cured_event()

    dealed_event = event("dealed_event", "dealed")
    throwed_event = event("throwed_event", "throwed")
    droped_event = event("droped_event", "droped")
    chance_event = event("chance_event", "chance")
    curse_event = event("curse_event", "curse")
    heal_event = event("heal_event", "heal")
    damage_event = event("damage_event", "damage")
    cure_event = event("cure_event", "cure")
    chalice_event = event("chalice_event", "chalice")
    poison_event = event("poison_event", "poison")
