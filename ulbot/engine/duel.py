"""3v3 對戰（rule/multi_duel.rb + multi_duel_event.rb 的流程）。

階段順序與 guard 照抄 ThreeToThreeDuel；玩家的操作由 controller 在各「等待提出」階段呼叫：
  controller.on_move(duel, i)       移動階段：呼叫 set_direction_action / move_card_add_action / init_done_action
  controller.on_attack(duel, i)     攻擊階段（先攻方）
  controller.on_defend(duel, i)     防禦階段（後攻方）
  controller.on_change(duel, i)     換角階段（change_need 的一方）
"""
from __future__ import annotations

from . import ported  # noqa: F401  載入所有翻譯好的方法
from .chara_card import CharaCard
from .deck import Deck, EventDeck, event_cards_to_action_cards
from .db import table
from .entrant import Entrant
from .events import Hookable, event
from .generated import consts as C
from .rng import Rng

RULE_1VS1, RULE_3VS3 = 0, 1
SLOT_MAX_EVENT = 6
BATTLE_TIMEOUT_TURN = 18
DEFAULT_DISTANCE = 2


def filler_event_card_ids() -> list[int]:
    ids = [r.id for r in sorted(table("EventCards").values(), key=lambda r: r.id) if r.filler == 1]
    return ids or [1]


class MultiDuel(Hookable):
    def __init__(self, cards1: list[int], cards2: list[int], *, stage=0, seed=0, dice=None,
                 events1: list[int] | None = None, events2: list[int] | None = None,
                 weapons1=None, weapons2=None, hp1_set=(0, 0, 0), hp2_set=(0, 0, 0),
                 timeout_turn=BATTLE_TIMEOUT_TURN, hp_up=0, ap_up=0, dp_up=0, deck_ids=None):
        self.rng = Rng(seed, dice)
        self.turn = 0
        self.initi = [0, 1]
        self.bp = [0, 0]
        self.tmp_damage = 0
        self.tmp_dice = []
        self.tmp_dice_heads_atk = 0
        self.tmp_dice_heads_def = 0
        self.dice_attributes = []
        self.roll_cancel = False
        self.result = []
        self.first_attack_bonus_done = False
        self.battle_timeout_turn = timeout_turn
        self.state = None
        self.log: list[dict] = []

        c1 = [CharaCard(i) for i in cards1]
        c2 = [CharaCard(i) for i in cards2]
        ev1 = list(events1 or [])
        ev2 = list(events2 or [])
        fillers = filler_event_card_ids()
        while len(ev1) < SLOT_MAX_EVENT * len(c1):
            ev1.append(fillers[self.rng.rand(len(fillers))])
        while len(ev2) < SLOT_MAX_EVENT * len(c2):
            ev2.append(fillers[self.rng.rand(len(fillers))])
        w1 = weapons1 or [[] for _ in c1]
        w2 = weapons2 or [[] for _ in c2]
        self.cards1, self.cards2 = c1, c2
        self.alpha = Entrant(self, c1, w1, [None] * len(c1), ev1, DEFAULT_DISTANCE, list(hp1_set))
        self.beta = Entrant(self, c2, w2, [None] * len(c2), ev2, DEFAULT_DISTANCE, list(hp2_set),
                            hp_up, ap_up, dp_up)
        self.alpha.set_foe(self.beta)
        self.beta.set_foe(self.alpha)
        self.deck = Deck(self, stage, deck_ids)
        for i, c in enumerate(c1):
            c.init_card(self.alpha, self.beta, self, i)
        c1[0].init_event()
        for i, c in enumerate(c2):
            c.init_card(self.beta, self.alpha, self, i)
        c2[0].init_event()
        self.entrants = [self.alpha, self.beta]
        a1, a2 = event_cards_to_action_cards(self, ev1, ev2)
        self.event_decks = [EventDeck(self, a1, True), EventDeck(self, a2, False)]
        for side, e in enumerate(self.entrants):
            for cc in e.chara_cards:
                cc.event.add_finish_listener("use_feat_event", self._log_feat(side, cc, "use_feat", "feat_id"))
                cc.event.add_finish_listener("use_passive_event", self._log_feat(side, cc, "use_passive", "passive_id"))

    def _log_feat(self, side, cc, tag, key):
        duel = self

        def fn(_obj, ret):
            duel.log.append({"turn": duel.turn, "event": tag, "side": side, "index": cc.index, key: ret})
        return fn

    # ---- 便利 ----
    def first_entrant(self):
        return self.entrants[self.initi[0]]

    def second_entrant(self):
        return self.entrants[self.initi[1]]

    def get_event_deck(self, entrant):
        return self.event_decks[0] if self.entrants[0] is entrant else self.event_decks[1]

    def rand(self, n=0):
        return self.rng.rand(n)

    # ================= 階段本體 =================
    def start_turn(self):
        self.first_entrant().sealed_event()
        self.second_entrant().sealed_event()
        if self.turn == 0:
            self.alpha.update_weapon_event()
            self.beta.update_weapon_event()
        self.turn += 1
        return self.turn

    def refill_card(self):
        ret = [self.deck.draw_cards_event(a.cards_lack_num()) for a in self.entrants]
        res = [list(ret[0]), list(ret[1])]
        while ret[0] or ret[1]:
            if ret[0]:
                self.alpha.dealed_event(ret[0].pop(0))
            if ret[1]:
                self.beta.dealed_event(ret[1].pop(0))
        for e in self.entrants:
            e.move_phase_init_event()
        return res

    def refill_event_card(self):
        ret = [self.event_decks[i].draw_cards_event(self.entrants[i].event_card_draw_num) for i in (0, 1)]
        res = [list(ret[0]), list(ret[1])]
        while ret[0] or ret[1]:
            if ret[0]:
                self.alpha.dealed_event(ret[0].pop(0))
            if ret[1]:
                self.beta.dealed_event(ret[1].pop(0))
        return res

    def move_card_drop(self):
        return None

    def determine_move(self):
        ret = []
        for e in self.entrants:
            ret.append(list(e.move_table()))
            e.mp_calc_resolve()
        for e in self.entrants:
            e.alter_mp_event()
        for e in self.entrants:
            e.mp_evaluation_event()
        a, b = self.alpha, self.beta
        if b.seconds and not a.seconds:
            self.set_initiative(True)
        elif a.seconds and not b.seconds:
            self.set_initiative(False)
        elif abs(a.move_point) > abs(b.move_point):
            self.set_initiative(True)
        elif abs(a.move_point) < abs(b.move_point):
            self.set_initiative(False)
        else:
            self.set_initiative(self.rng.rand(2) == 1)
        a_point = a.get_direction() * abs(a.move_point)
        b_point = b.get_direction() * abs(b.move_point)
        det = a_point + b_point
        for e in self.entrants:
            e.move_action(det)
            e.move_phase_init_event()
        return ret

    def finish_move(self):
        return None

    def chara_change(self):
        return None

    def determine_chara_change(self):
        for e in self.entrants:
            e.change_phase_init()
            e.battle_phase_init_event()
            e.move_phase_init_event()

    def battle_card_drop(self):
        return [list(self.entrants[0].battle_table()), list(self.entrants[1].battle_table())]

    def determine_battle_point(self):
        self.state = "result"
        ret = [list(self.entrants[0].battle_table()), list(self.entrants[1].battle_table())]
        self.bp = [0, 0]
        self.entrants[self.initi[0]].bp_calc_resolve()
        self.entrants[self.initi[1]].dp_calc_resolve()
        self.dice_attributes = self.entrants[self.initi[0]].dice_attribute_regist_event()
        self.bp[self.initi[0]] = self.entrants[self.initi[0]].tmp_power
        self.bp[self.initi[1]] = self.entrants[self.initi[1]].tmp_power
        return ret

    def battle_result(self):
        ret = []
        d = [0, 0]
        for i in self.initi:
            res = [self.rng.dice_roll() for _ in range(max(self.bp[i], 0))]
            d[i] += sum(1 for x in res if x > 3)
            ret.append(res)
        self.tmp_damage = d[self.initi[0]] - d[self.initi[1]]
        self.tmp_dice = ret
        self.tmp_dice_heads_atk = d[self.initi[0]]
        self.tmp_dice_heads_def = d[self.initi[1]]
        if self.roll_cancel:
            ret[1] = []
            self.roll_cancel = False
        return ret

    def damage(self):
        ent1 = self.entrants[self.initi[1]]
        striked = ent1.current_hit_point_max() == ent1.current_hit_point() and \
            ent1.current_hit_point_max() <= self.tmp_damage
        if self.tmp_damage > 0:
            ent1.damaged_event(self.tmp_damage)
        if not self.first_attack_bonus_done and self.tmp_damage > 0:
            self.entrants[self.initi[0]].duel_bonus_event(C.DUEL_BONUS_FIRST_ATTACK, 1)
            self.first_attack_bonus_done = True
        if striked:
            self.entrants[self.initi[0]].duel_bonus_event(C.DUEL_BONUS_STRIKE_KILL,
                                                          int(ent1.current_hit_point_max() / 2))
        self.tmp_damage = 0
        self.entrants[self.initi[0]].battle_phase_init_event()
        self.entrants[self.initi[1]].battle_phase_init_event()

    def change_initiative(self):
        self.first_entrant().initiative = False
        self.second_entrant().initiative = True
        self.initi = [self.initi[1], self.initi[0]]
        return self.initi

    def dead_chara_change(self):
        return None

    def determine_dead_chara_change(self):
        for e in self.entrants:
            e.change_phase_init()
            e.battle_phase_init_event()
            e.move_phase_init_event()

    def finish_turn(self):
        return self.turn

    def set_initiative(self, alpha: bool):
        if alpha:
            self.initi = [0, 1]
            self.alpha.initiative, self.beta.initiative = True, False
        else:
            self.initi = [1, 0]
            self.alpha.initiative, self.beta.initiative = False, True
        self.alpha.seconds = False
        self.beta.seconds = False
        self.alpha.set_initiative_event()
        self.beta.set_initiative_event()

    def timeout_q(self):
        return self.turn >= self.battle_timeout_turn

    def set_turn(self, v):
        self.turn = min(v, C.BATTLE_TIMEOUT_TURN)
        for e in self.entrants:
            e.set_turn_event(self.turn)

    # ================= 事件方法 =================
    start_turn_phase = event("start_turn_phase", "start_turn")
    refill_card_phase = event("refill_card_phase", "refill_card")
    refill_event_card_phase = event("refill_event_card_phase", "refill_event_card")
    move_card_drop_phase = event("move_card_drop_phase", "move_card_drop")
    determine_move_phase = event("determine_move_phase", "determine_move")
    finish_move_phase = event("finish_move_phase", "finish_move")
    chara_change_phase = event("chara_change_phase", "chara_change")
    determine_chara_change_phase = event("determine_chara_change_phase", "determine_chara_change")
    attack_card_drop_phase = event("attack_card_drop_phase", "battle_card_drop")
    deffence_card_drop_phase = event("deffence_card_drop_phase", "battle_card_drop")
    determine_battle_point_phase = event("determine_battle_point_phase", "determine_battle_point")
    battle_result_phase = event("battle_result_phase", "battle_result")
    damage_phase = event("damage_phase", "damage")
    change_initiative_phase = event("change_initiative_phase", "change_initiative")
    dead_chara_change_phase = event("dead_chara_change_phase", "dead_chara_change")
    determine_dead_chara_change_phase = event("determine_dead_chara_change_phase", "determine_dead_chara_change")
    finish_turn_phase = event("finish_turn_phase", "finish_turn")

    # ================= 流程（ThreeToThreeDuel）=================
    def _both(self, pred):
        return all(getattr(e, pred)() for e in self.entrants)

    def game_over(self):
        return self.alpha.dead_q() or self.beta.dead_q() or self.timeout_q()

    def play_turn(self, controller):
        """跑一回合；回傳 False 表示對局已結束。"""
        if self.alpha.dead_q() or self.beta.dead_q() or self.timeout_q():
            return False
        a, b = self.alpha, self.beta
        self.start_turn_phase()
        if self._both("live_q"):
            self.refill_card_phase()
        if self._both("live_q"):
            self.refill_event_card_phase()
        if self._both("current_live_q"):
            self.move_card_drop_phase()
            for i in (0, 1):
                if self.entrants[i].current_live_q() and not self.entrants[i].init_done_q():
                    controller.on_move(self, i)
        if self._both("live_q"):
            self.determine_move_phase()
            # 與 Ruby harness 相同：在 determine_move_phase 的 after hook 都跑完後才記錄 move
            self.log.append({"turn": self.turn, "event": "move", "distance": self.alpha.distance,
                             "initi": list(self.initi)})
        if self._both("live_q"):
            self.finish_move_phase()
        if self._both("current_live_q") and (a.change_need_q() or b.change_need_q()):
            self.chara_change_phase()
            for i in (0, 1):
                if self.entrants[i].change_need_q() and not self.entrants[i].change_done_q():
                    controller.on_change(self, i)
        if self._both("current_live_q"):
            self.determine_chara_change_phase()
        for k in range(2):
            if not self._both("current_live_q"):
                break
            self.attack_card_drop_phase()
            fe = self.first_entrant()
            if self._both("current_live_q") and not fe.attack_done_q() and self._both("change_done_q"):
                controller.on_attack(self, self.initi[0])
            if not self._both("current_live_q"):
                break
            self.deffence_card_drop_phase()
            se = self.second_entrant()
            if self._both("current_live_q") and not se.deffence_done_q() and self._both("change_done_q"):
                controller.on_defend(self, self.initi[1])
            if not self._both("current_live_q"):
                break
            self.determine_battle_point_phase()
            self.log.append({"turn": self.turn, "event": "battle_point", "bp": list(self.bp),
                             "initi": list(self.initi)})
            if not self._both("current_live_q"):
                break
            self.battle_result_phase()
            self.log.append({"turn": self.turn, "event": "dice", "atk_hits": self.tmp_dice_heads_atk,
                             "def_hits": self.tmp_dice_heads_def, "damage": self.tmp_damage})
            if not self._both("current_live_q"):
                break
            self.damage_phase()
            if k == 0 and self._both("current_live_q"):
                self.change_initiative_phase()
        if self._both("live_q") and (a.change_need_q() or b.change_need_q()):
            self.dead_chara_change_phase()
            for i in (0, 1):
                if self.entrants[i].change_need_q() and not self.entrants[i].change_done_q():
                    controller.on_change(self, i)
        if self._both("live_q"):
            self.determine_dead_chara_change_phase()
        if self._both("live_q"):
            self.finish_turn_phase()
            self.log.append(self.snapshot("turn_end"))
        return not self.game_over()

    def run(self, controller, max_turns=None):
        while self.play_turn(controller):
            if max_turns and self.turn >= max_turns:
                break
        self.log.append(self.snapshot("game_end"))
        return self.log

    def snapshot(self, tag):
        return {"turn": self.turn, "event": tag, "distance": self.alpha.distance,
                "sides": [{"hp": list(e.hit_points), "cur": e.current_chara_card_no,
                           "hand": [c.id for c in e.cards],
                           "status": [[k, list(s)] for k, s in enumerate(e.current_chara_card.status)
                                      if s and s[1] > 0]} for e in self.entrants]}
