"""對戰參加者（rule/entrant.rb 的逐方法移植）。

命名規則：Ruby 的 foo? → foo_q()；attr_accessor 直接是屬性；
current_hit_point 等無參數方法在 Ruby 可不加括號呼叫，Python 一律要加括號。
"""
from __future__ import annotations

from .card import ARW, DEF, FCS, MOVE, SPC, SWD
from .events import Hookable, event

DEFAULT_CARD_NUM = 5
DISTANCE_MAX = 3
POINT_CHECK_MOVE = 1
POINT_CHECK_BATTLE = 0
EVENT_CARD_DRAW_NUM = 1

DIRECTION_PEND = 2
DIRECTION_FORWARD = -1
DIRECTION_STAY = 0
DIRECTION_BACKWARD = 1
DIRECTION_CHARA_CHANGE = 3

FIELD_STATUS = {"BLANK": 0, "FOG": 1, "AC_LOCK": 2}

# MultiDuel 的 RULE 常數
MOVE_RULE_EVENT_CARD_NO = [11, 12, 13, 14, 15, 17]
BATTLE_RULE_EVENT_CARD_NO = [18]


class Entrant(Hookable):
    def __init__(self, duel, ccs, wcs, qcs, ecs, dist, d_set, hp_up=0, ap_up=0, dp_up=0, ai="none"):
        self.duel = duel
        self.chara_cards = ccs
        self.cards_max = DEFAULT_CARD_NUM
        self.cards = []
        self.event_cards = ecs
        self.weapon_cards = wcs
        self.equip_cards = qcs
        self.event_card_draw_num = EVENT_CARD_DRAW_NUM
        self.hit_points = []
        self.hit_points_max = []
        self.trap = {}
        self.table_cards_lock = False
        self.sword_ap, self.sword_dice_bonus, self.sword_dp, self.sword_deffence_dice_bonus = {}, {}, {}, {}
        self.arrow_ap, self.arrow_dice_bonus, self.arrow_dp, self.arrow_deffence_dice_bonus = {}, {}, {}, {}
        self.magnification_hurt_const_damage = 1
        self.magnification_cause_const_damage = 1
        self.determined_damage = 0
        self.weapon_passives = {}
        self.special_gem_bonus_multi = 1
        self.default_weapon_bonus = {}
        for s, cc in enumerate(self.chara_cards):
            if cc:
                cc.hp += hp_up
                cc.ap += ap_up
                cc.dp += dp_up
                self.hit_points.append(cc.hp - (d_set[s] if s < len(d_set) and d_set[s] else 0))
                self.hit_points_max.append(cc.hp)
                if s < len(self.weapon_cards) and self.weapon_cards[s] is not None:
                    w = self.weapon_cards[s]
                    self.sword_ap[s] = sum(x.sword_ap for x in w)
                    self.sword_dice_bonus[s] = sum(x.sword_dice_bonus for x in w)
                    self.sword_dp[s] = sum(x.sword_dp for x in w)
                    self.sword_deffence_dice_bonus[s] = sum(x.sword_deffence_dice_bonus for x in w)
                    self.arrow_ap[s] = sum(x.arrow_ap for x in w)
                    self.arrow_dice_bonus[s] = sum(x.arrow_dice_bonus for x in w)
                    self.arrow_dp[s] = sum(x.arrow_dp for x in w)
                    self.arrow_deffence_dice_bonus[s] = sum(x.arrow_deffence_dice_bonus for x in w)
                    for x in w:
                        self.weapon_passives[s] = x.passive_ids
                    cc.weapon_passive = self.weapon_passives.get(s)
                self.default_weapon_bonus[s] = self.weapon_bonus(s)
        self.field_status = [[1, 0] for _ in FIELD_STATUS]
        self.current_chara_card_no = 0
        self.direction = DIRECTION_STAY
        self.move_point_ = 0
        self.start_ok_ = False
        self.init_done_ = False
        self.move_done_ = False
        self.distance = dist
        self.dead = False
        self.table = []
        self.attack_done_ = False
        self.deffence_done_ = False
        self.change_done_ = True
        self.change_need_ = False
        self.tmp_power = 0
        self.tmp_focus = 0
        self.instant_kill_damage = 0
        self.is_indomitable = False
        self.is_transforming = False
        self.is_highgate = False
        self.indomitable_dice_damage = 0
        self.const_damage_guard = False
        self.invincible = False
        self.initiative = False
        self.transformable = False
        self.exit = False
        self.bp_calc_unenabled = False
        self.bp_calc_range_free = False
        self.seconds = False
        self.hiding_was_finished = False
        self.before_damage = 0
        self.damaged_times = 0
        self.locked_cards_id = []
        self.monitoring = False
        self.table_on_list = 0
        self.feat_battle_table_on_list = {}
        self.result_exp = 0
        self.result_gems = 0
        self.reward_bonus = 0
        self.chara_change_index = None
        self.chara_change_force = None
        self.foe = None
        self._before_on_cards = None
        self._before_point = None

    def set_foe(self, f):
        self.foe = f

    def cards_lack_num(self):
        return max(self.cards_max - len(self.cards), 0)

    @property
    def current_chara_card(self):
        return self.chara_cards[self.current_chara_card_no]

    def current_hit_point(self):
        return self.hit_points[self.current_chara_card_no]

    def hit_point(self):
        return self.current_hit_point()

    def set_current_hit_point(self, p):
        self.hit_points[self.current_chara_card_no] = p

    def current_hit_point_max(self):
        return self.hit_points_max[self.current_chara_card_no]

    # ---- 武器 ----
    def weapon_bonus(self, i):
        if i < len(self.weapon_cards) and self.weapon_cards[i] is not None:
            return [[self.sword_ap.get(i, 0), self.sword_dice_bonus.get(i, 0), self.sword_dp.get(i, 0),
                     self.sword_deffence_dice_bonus.get(i, 0), self.arrow_ap.get(i, 0),
                     self.arrow_dice_bonus.get(i, 0), self.arrow_dp.get(i, 0),
                     self.arrow_deffence_dice_bonus.get(i, 0), self.weapon_passives_str(i)]]
        return [[0, 0, 0, 0, 0, 0, 0, 0, self.weapon_passives_str(i)]]

    def add_current_weapon_bonus(self, b):
        wb = b[0]
        n = self.current_chara_card_no
        for k, d in enumerate([self.sword_ap, self.sword_dice_bonus, self.sword_dp, self.sword_deffence_dice_bonus,
                               self.arrow_ap, self.arrow_dice_bonus, self.arrow_dp, self.arrow_deffence_dice_bonus]):
            d[n] = d.get(n, 0) + self.adjust_weapon_status(d.get(n, 0), wb[k])

    def adjust_weapon_status(self, a, b):
        pt = a + b
        if pt > 9:
            return 0
        if pt < -9:
            return -9 - a
        return b

    def reset_current_weapon_bonus(self):
        n = self.current_chara_card_no
        for d in [self.sword_ap, self.sword_dice_bonus, self.sword_dp, self.sword_deffence_dice_bonus,
                  self.arrow_ap, self.arrow_dice_bonus, self.arrow_dp, self.arrow_deffence_dice_bonus]:
            d[n] = 0
        while len(self.weapon_cards) <= n:
            self.weapon_cards.append(None)
        self.weapon_cards[n] = None

    def reset_current_default_weapon_bonus(self):
        self.default_weapon_bonus[self.current_chara_card_no][0][0:8] = [0] * 8

    def set_current_default_weapon_bonus(self):
        n = self.current_chara_card_no
        v = self.default_weapon_bonus[n][0]
        for k, d in enumerate([self.sword_ap, self.sword_dice_bonus, self.sword_dp, self.sword_deffence_dice_bonus,
                               self.arrow_ap, self.arrow_dice_bonus, self.arrow_dp, self.arrow_deffence_dice_bonus]):
            d[n] = v[k]

    def has_weapon_status(self):
        n = self.current_chara_card_no
        if self.has_weapon():
            return any(d.get(n, 0) != 0 for d in (self.sword_ap, self.sword_dp, self.arrow_ap, self.arrow_dp))
        return False

    def has_weapon(self):
        n = self.current_chara_card_no
        return n < len(self.weapon_cards) and bool(self.weapon_cards[n])

    def set_dummy_weapon(self):
        n = self.current_chara_card_no
        while len(self.weapon_cards) <= n:
            self.weapon_cards.append(None)
        if not self.weapon_cards[n]:
            self.weapon_cards[n] = ["dummy_weapon"]

    def current_weapon_bonus(self):
        return self.weapon_bonus(self.current_chara_card_no)

    def current_default_weapon_bonus(self):
        return self.default_weapon_bonus.get(self.current_chara_card_no)

    def current_weapon_bonus_at(self, p):
        return self.current_weapon_bonus()[0][p]

    def weapon_bonuses(self):
        return [self.weapon_bonus(i) for i in range(len(self.weapon_cards))]

    def weapon_passives_str(self, i):
        wp = self.weapon_passives.get(i)
        return "|".join(str(x) for x in wp) if wp else ""

    def current_weapon_passive(self):
        return self.weapon_passives.get(self.current_chara_card_no)

    # ---- HP ----
    def total_hit_point(self):
        return sum(self.hit_points)

    def damage_set(self):
        return [m - (1 if h < 1 else h) for m, h in zip(self.hit_points_max, self.hit_points)]

    def remain_hp_set(self):
        return [0 if h < 1 else h for h in self.hit_points]

    def change_current_chara_card(self, cc_id):
        from .chara_card import CharaCard
        n = self.current_chara_card_no
        self.chara_cards[n] = CharaCard(cc_id)
        self.hit_points[n] = self.chara_cards[n].hp
        self.hit_points_max[n] = self.chara_cards[n].hp

    # ================================ 參加者的行動 ================================
    def set_direction(self, d):
        if self.current_chara_card.forbidden_direction_q(d):
            self.direction = DIRECTION_PEND
        else:
            self.direction = d
        return self.direction

    def move_card_add(self, cards, dirs, index=0):
        if not self.card_is_enabled_q(cards[0]):
            return False
        if self._ac(cards[0]).event_no in MOVE_RULE_EVENT_CARD_NO:
            return 0
        if self.direction_set_q():
            if self.card_replace(cards, self.cards, self.table):
                for i, c in enumerate(cards):
                    self.move_card_rotate(c, dirs[i])
                self.move_card_add_succes_event(index, cards[0])
                for c in list(self.table):
                    if c.id in cards:
                        c.droped_event()
                self.point_check(POINT_CHECK_MOVE)
            else:
                self.move_card_add_succes_event(-1, 0)
        else:
            self.move_card_add_succes_event(-1, 0)
        return index

    def move_card_remove(self, cards, index=0):
        if self.card_replace(cards, self.table, self.cards):
            self.point_check(POINT_CHECK_MOVE)
            return [index, cards[0]]
        return [-1, 0]

    def battle_card_add(self, cards, dirs, index=0):
        if not self.card_is_enabled_q(cards[0]):
            return False
        if self._ac(cards[0]).event_no in BATTLE_RULE_EVENT_CARD_NO:
            return 0
        if self.card_replace(cards, self.cards, self.table):
            for i, c in enumerate(cards):
                self.battle_card_rotate(c, dirs[i])
            self.battle_card_add_succes_event(index, cards[0])
            for c in list(self.table):
                if c.id in cards:
                    c.droped_event()
            self.point_check(POINT_CHECK_BATTLE)
        else:
            self.battle_card_add_succes_event(-1, 0)
        return index

    def battle_card_remove(self, cards, index=0):
        if self.card_replace(cards, self.table, self.cards):
            self.point_check(POINT_CHECK_BATTLE)
            return [index, cards[0]]
        return [-1, 0]

    def battle_card_rotate(self, id_, d):
        for c in self.table:
            if c.id == id_:
                c.up(d)
                self.point_check(POINT_CHECK_BATTLE)

    def battle_card_rotate_silence(self, id_, d):
        for c in self.table:
            if c.id == id_:
                c.up(d)

    def move_card_rotate(self, id_, d):
        for c in self.table:
            if c.id == id_:
                c.up(d)
                self.point_check(POINT_CHECK_MOVE)

    def card_rotate(self, id_, table, index, d):
        if not self.card_is_enabled_q(id_):
            return False
        if table == 0:  # TABLE_HAND
            for c in self.cards:
                if c.id == id_:
                    c.up(d)
        elif table == 1:  # TABLE_MOVE
            self.move_card_rotate_action(id_, d)
        elif table == 2:  # TABLE_BATTLE
            if self.initiative_q():
                self.attack_card_rotate_action(id_, d)
            else:
                self.deffence_card_rotate_action(id_, d)
        return [table, index, id_, d]

    def card_is_enabled_q(self, id_):
        return id_ not in self.locked_cards_id

    def get_locked_cards_id(self):
        return self.locked_cards_id

    def card_lock(self, id_):
        if id_ not in self.locked_cards_id:
            self.locked_cards_id.append(id_)
        return id_

    def clear_card_locks(self):
        ret = len(self.locked_cards_id) > 0
        self.locked_cards_id = []
        return ret

    def add_table(self, cards, table):
        self.card_replace(cards, self.cards, table)
        for c in list(table):
            if c.id in cards:
                c.droped_event()
        return table

    def move(self, i):
        if self.current_chara_card.is_magnetic_q() or self.foe.current_chara_card.is_magnetic_q():
            i = 0
        if self.direction == DIRECTION_CHARA_CHANGE and len([v for v in self.hit_points if v > 0]) > 1:
            self.change_done_ = False
            self.change_need_ = True
        elif self.direction == DIRECTION_STAY:
            self.healed_event(1)
        mp = abs(i) if abs(i) < DISTANCE_MAX else DISTANCE_MAX
        mp *= (i > 0) - (i < 0)
        old = self.distance
        self.distance += mp
        if self.distance <= 0:
            self.distance = 1
        elif self.distance > DISTANCE_MAX:
            self.distance = DISTANCE_MAX
        self.move_done_action()
        self.move_point_ = old - self.distance
        ret = 0
        if (self.field_status[FIELD_STATUS["FOG"]][1] == 0 and self.foe.field_status[FIELD_STATUS["FOG"]][1] == 0) \
                or self.hiding_was_finished or self.foe.hiding_was_finished:
            ret = self.distance
        elif self.current_chara_card.hiding_q():
            self.hide_move_action(self.distance)
        return ret

    def hide_move(self, i):
        return i

    def chara_change(self, i=None):
        if self.transformable:
            self.chara_change_force = True
        if self.chara_change_index is not None and i == self.current_chara_card_no:
            i = self.chara_change_index
        if self.chara_change_force:
            i = self.chara_change_index
        if i is None:
            i = next((k for k, v in enumerate(self.hit_points) if v > 0), None)
        if (not self.change_done_) and i is not None and i < len(self.chara_cards) and self.chara_cards[i] \
                and self.hit_points[i] > 0:
            if i != self.current_chara_card_no or self.transformable:
                self.current_chara_card.remove_event()
                self.current_chara_card_no = i
                self.current_chara_card.init_event()
            self.change_done()
        self.chara_change_index = None
        self.chara_change_force = None
        self.is_transforming = False
        self.table_cards_lock = False
        self.monitoring = False
        return [self.current_chara_card_no, self.current_chara_card.id, self.current_weapon_bonus()]

    def start_ok(self):
        self.start_ok_ = True

    def init_done(self):
        self.init_done_ = True
        self.feat_battle_table_on_list = {}

    def move_done(self):
        self.move_done_ = True
        self.feat_battle_table_on_list = {}

    def attack_done(self):
        self.attack_done_ = True
        self.feat_battle_table_on_list = {}

    def deffence_done(self):
        self.deffence_done_ = True
        self.feat_battle_table_on_list = {}

    def change_done(self):
        self.change_done_ = True
        self.feat_battle_table_on_list = {}

    def finish_move_phase(self):
        return None

    # ================================ 參加者的事件 ================================
    def move_card_add_succes(self, index, id_):
        return [index, id_]

    def battle_card_add_succes(self, index, id_):
        return [index, id_]

    def damaged(self, d, is_not_hostile=False, set_log=True):
        val = d
        n = self.current_chara_card_no
        if self.hit_points[n] > 0:
            if self.monitoring and is_not_hostile:
                self.foe.damaged_event(d)
            if (self.hit_points[n] - val) < 1:
                val = self.hit_points[n]
                self.init_done_action()
                self.hit_points[n] = 0
                if any(v > 0 for v in self.hit_points):
                    self.change_done_ = False
                    self.change_need_ = True
                    self.cards_max = self.cards_max + 1
                else:
                    self.dead = True
            else:
                self.hit_points[n] -= val
        else:
            val = 0
        if not is_not_hostile:
            self.determine_damage_event(val)
            if val > 0:
                self.before_damage = val
                self.damaged_times += 1
        return [val, is_not_hostile, set_log]

    def determine_damage(self, d):
        self.determined_damage = d
        return d

    def revive(self, idx, rhp):
        if self.hit_points[idx] < 1:
            self.hit_points[idx] = rhp
        return [idx, rhp]

    def constraint(self, flag):
        return flag

    def set_damage_log(self, d):
        return d

    def party_damaged(self, idx, d, is_not_hostile=False, set_log=True):
        val = 0
        if self.hit_points[idx] > 0:
            if (self.hit_points[idx] - d) < 1:
                val = self.hit_points[idx]
                self.hit_points[idx] = 0
                alive = any(v > 0 for v in self.hit_points)
                if idx == self.current_chara_card_no and alive:
                    self.change_done_ = False
                    self.change_need_ = True
                    self.cards_max = self.cards_max + 1
                elif alive:
                    self.cards_max = self.cards_max + 1
                else:
                    self.dead = True
            else:
                val = d
                self.hit_points[idx] -= d
        if not is_not_hostile:
            self.determine_damage_event(val)
            if val > 0:
                self.before_damage = val
                self.damaged_times += 1
        return [idx, val, is_not_hostile, set_log]

    def healed(self, d, set_log=True):
        n = self.current_chara_card_no
        if self.is_dark_q(n):
            return [0, set_log]
        ret = d
        if self.hit_points[n] > 0 or self.transformable:
            if self.hit_points[n] + d > self.current_hit_point_max():
                ret = self.current_hit_point_max() - self.hit_points[n]
                self.hit_points[n] = self.current_hit_point_max()
            else:
                self.hit_points[n] += d
        else:
            ret = 0
        return [ret, set_log]

    def is_dark_q(self, idx):
        return self.chara_cards[idx].is_dark_q()

    def hit_point_changed(self, pt, set_log=True):
        set_hp = min(pt, self.current_hit_point_max())
        self.hit_points[self.current_chara_card_no] = set_hp
        return [set_hp, set_log]

    def party_healed(self, idx, d, set_log=True):
        if self.is_dark_q(idx):
            return [idx, 0, set_log]
        val = 0
        if self.hit_points[idx] > 0:
            if self.hit_points[idx] + d > self.hit_points_max[idx]:
                val = self.hit_points_max[idx] - self.hit_points[idx]
                self.hit_points[idx] = self.hit_points_max[idx]
            else:
                val = d
                self.hit_points[idx] += d
        return [idx, val, set_log]

    def cured(self):
        return self.current_chara_card.cure_status()

    def sealed(self):
        self.current_chara_card.reset_feats()
        return self.current_chara_card.off_feat_all()

    def dealed(self, card):
        self.cards.append(card)
        if card:
            card.dealed_event(self)
        return card

    def use_action_card(self, ac):
        bi = next((k for k, a in enumerate(self.table) if a.id == ac.id), None)
        if bi is not None:
            del self.table[bi]
        mi = next((k for k, a in enumerate(self.table) if a.id == ac.id), None)
        if mi is not None:
            del self.table[mi]
        if mi is not None or bi is not None:
            ac.throw()
        return ac.id

    def discard(self, ac):
        i = next((k for k, a in enumerate(self.cards) if a.id == ac.id), None)
        if i is not None:
            del self.cards[i]
            ac.throw()
            return ac.id
        return 0

    def discard_table(self, ac):
        i = next((k for k, a in enumerate(self.table) if a.id == ac.id), None)
        if i is not None:
            del self.table[i]
            ac.throw()
            return ac.id
        return 0

    def point_update(self):
        return self.tmp_power

    def point_rewrite(self):
        return self.tmp_power

    def special_dealed(self, cards):
        return cards

    def grave_dealed(self, cards):
        for c in cards:
            self.dealed_event(c)
        return cards

    def update_weapon(self):
        return None

    def special_event_card_dealed(self, cards):
        return cards

    def update_card_value(self, card, reset=False):
        return [card.id, card.u_value, card.b_value, reset]

    def dice_roll(self, dice):
        return dice

    def battle_phase_init(self):
        for c in list(self.table):
            c.throw()
        self.table.clear()
        self.attack_done_ = False
        self.deffence_done_ = False
        self.bp_calc_unenabled = False

    def cards_max_update(self):
        return self.cards_max

    def duel_bonus(self, type_, pow_):
        self.reward_bonus += pow_
        return [type_, pow_]

    def special_message(self, mess, arg=None):
        return [mess, arg]

    def duel_message(self, mess, arg=None):
        return [mess, arg]

    def attribute_regist_message(self, mess):
        return mess

    def set_turn(self, turn):
        return turn

    def alter_mp(self):
        return None

    def mp_evaluation(self):
        return None

    def set_initiative(self):
        return None

    def update_trap(self, *a):
        return a

    def used_cards(self, *a):
        return a

    # ================================ 計算 ================================
    def attack_point(self):
        return self.current_chara_card.ap

    def deffence_point(self):
        return self.current_chara_card.dp

    def bp_calc(self):
        if self.bp_calc_range_free:
            sap = self.battle_point_calc(SWD, self.attack_point())
            aap = self.battle_point_calc(ARW, self.attack_point())
            self.tmp_power = aap if aap > sap else sap
        else:
            self.tmp_power = self.battle_point_calc(self.attack_type(), self.attack_point())

    def dp_calc(self):
        self.tmp_power = self.battle_point_calc(DEF, self.deffence_point())

    def mp_calc(self):
        self.tmp_power = self.get_move_table_point()

    # ================================ 判定 ================================
    def start_ok_q(self):
        return self.start_ok_

    def direction_set_q(self):
        return True                            # Ruby rule/entrant.rb:1102 永遠回傳 true

    def init_done_q(self):
        return self.init_done_

    def move_done_q(self):
        return self.move_done_

    def deffence_done_q(self):
        return self.deffence_done_

    def attack_done_q(self):
        return self.attack_done_

    def change_done_q(self):
        return self.change_done_

    def not_change_done_q(self):
        return not self.change_done_

    def change_need_q(self):
        return self.change_need_

    def dead_q(self):
        return self.total_hit_point() < 1      # Ruby: dead? = total_hit_point < 1（復活後會變回 false）

    def live_q(self):
        return self.total_hit_point() > 0

    def current_dead_q(self):
        return self.hit_points[self.current_chara_card_no] <= 0

    def current_live_q(self):
        return self.hit_points[self.current_chara_card_no] > 0

    def initiative_q(self):
        return self.initiative

    def not_initiative_q(self):
        return not self.initiative

    def get_direction(self):
        return {DIRECTION_PEND: 0, DIRECTION_FORWARD: -1, DIRECTION_STAY: 0,
                DIRECTION_BACKWARD: 1, DIRECTION_CHARA_CHANGE: 0}.get(self.direction, 0)

    def point_check(self, type_=POINT_CHECK_BATTLE, update_skip=False):
        self.table_on_list = 0
        if type_ == POINT_CHECK_BATTLE:
            if self.initiative_q():
                self.bp_calc_resolve()
            else:
                self.dp_calc_resolve()
        else:
            self.mp_calc()
        if self._before_on_cards != self.current_on_card_value() or self._before_point != self.tmp_power:
            if not update_skip:
                self.point_update_event()
        if not update_skip:
            self._before_on_cards = self.current_on_card_value()
        self._before_point = self.tmp_power

    def point_check_silence(self, type_=POINT_CHECK_BATTLE):
        self.table_on_list = 0
        if type_ == POINT_CHECK_BATTLE:
            if self.initiative_q():
                self.bp_calc_resolve()
            else:
                self.dp_calc_resolve()
        else:
            self.mp_calc()
        self._before_on_cards = self.current_on_card_value()
        self._before_point = self.tmp_power

    def move_point_abs(self):
        return abs(self.move_point_)

    @property
    def move_point(self):
        return self.tmp_power

    @move_point.setter
    def move_point(self, p):
        self.tmp_power = p

    def move_point_appearance(self, mp):
        return 0 if self.field_status[FIELD_STATUS["FOG"]][1] > 0 else mp

    def distance_appearance(self):
        if self.field_status[FIELD_STATUS["FOG"]][1] > 0 or self.foe.field_status[FIELD_STATUS["FOG"]][1] > 0:
            return 4
        return self.distance

    def battle_point_calc(self, type_, point):
        ret = 0
        if not self.bp_calc_unenabled:
            ret += self.get_battle_table_point(type_)
        n = self.current_chara_card_no
        if ret > 0 or type_ == DEF:
            ret += point
            if not self.ignore_weapon_status():
                if self.distance == 1:
                    ret += (self.sword_ap.get(n, 0) if type_ != DEF else self.sword_dp.get(n, 0)) or 0
                else:
                    ret += (self.arrow_ap.get(n, 0) if type_ != DEF else self.arrow_dp.get(n, 0)) or 0
            if ret < 0:
                ret = 0
        elif ret < 1 and type_ != DEF:
            ret = 0
        return ret

    def get_effective_weapon_status(self):
        if self.ignore_weapon_status():
            return 0
        n = self.current_chara_card_no
        if self.distance == 1:
            return self.sword_ap.get(n, 0) if self.initiative else self.sword_dp.get(n, 0)
        return self.arrow_ap.get(n, 0) if self.initiative else self.arrow_dp.get(n, 0)

    def ignore_weapon_status(self):
        return self.bp_calc_range_free or self.foe.bp_calc_range_free

    def bp_calc_unenabled_q(self):
        return self.bp_calc_unenabled

    def move_phase_init(self):
        for c in list(self.table):
            c.throw()
        self.table.clear()
        self.init_done_ = False
        self.move_done_ = False
        self.direction = DIRECTION_PEND

    def change_phase_init(self):
        self.change_done_ = True
        self.change_need_ = False

    def get_move_table_point(self):
        ret = 0
        self.table_on_list = 0
        for counter, a in enumerate(self.table):
            tmp = a.move_point()
            if tmp != 0:
                self.table_on_list |= (1 << counter)
                ret += tmp
        self.get_move_table_focus_point()
        return ret

    def get_move_table_focus_point(self):
        self.tmp_focus = self.get_table_max_value(FCS)
        if self.tmp_focus == 0:
            return self.tmp_focus
        for counter, a in enumerate(self.table):
            if a.u_type == FCS and a.u_value == self.tmp_focus:
                self.table_on_list |= (1 << counter)
                break

    def get_battle_table_point(self, type_):
        ret = 0
        self.table_on_list = 0
        for counter, a in enumerate(self.table):
            tmp = a.battle_point(type_)
            if tmp > 0:
                self.table_on_list |= (1 << counter)
                ret += tmp
        self.get_battle_table_focus_point(type_)
        return ret

    def get_table_card_types(self):
        ret = []
        for a in self.table:
            t = a.u_type if a.up_q() else a.b_type
            if t not in ret:
                ret.append(t)
        return ret

    def get_battle_table_focus_point(self, type_):
        self.tmp_focus = 0

    def get_type_table_count(self, type_):
        return sum(1 for a in self.table if a.battle_point(type_) != 0)

    def get_type_table_count_both_faces(self, type_):
        return sum(1 for a in self.table if a.u_type == type_ or a.b_type == type_)

    def get_type_point_table_count(self, type_, point, equal=False):
        ret = 0
        for a in self.table:
            t, v = (a.u_type, a.u_value) if a.up_q() else (a.b_type, a.b_value)
            if (type_ == 0 or t == type_) and (v == point if equal else v >= point):
                ret += 1
        return ret

    def get_type_point_below_table_count(self, type_, point):
        ret = 0
        for a in self.table:
            t, v = (a.u_type, a.u_value) if a.up_q() else (a.b_type, a.b_value)
            if (type_ is None or t == type_) and v <= point:
                ret += 1
        return ret

    def get_equal_type_point_table_count(self, type_, point):
        return 0

    def get_type_cards_count_both_faces(self, type_):
        return sum(1 for a in self.cards if a.u_type == type_ or a.b_type == type_)

    def get_type_point_cards_both_faces(self, type_):
        ret = 0
        for a in self.cards:
            if a.u_type == type_:
                ret += a.u_value
            elif a.b_type == type_:
                ret += a.b_value
        return ret

    def get_same_number_both_sides_table_count(self, num):
        ret = [0, 0, 0]
        for a in self.table:
            if a.u_value == num and a.b_value == num:
                ret[0] += 1
                if (a.up_q() and a.u_type == MOVE) or (not a.up_q() and a.b_type == MOVE):
                    ret[1] += 1
                if (a.up_q() and a.u_type == SPC) or (not a.up_q() and a.b_type == SPC):
                    ret[2] += 1
        return ret

    def get_table_max_value(self, type_):
        ret = 0
        for a in self.table:
            if ret < a.battle_point(type_):
                ret = a.battle_point(type_)
        return ret

    def get_table_max_value_same_arrow_sword(self, type_a, type_b):
        swords = []
        for a in self.table:
            if a.battle_point(type_a) not in swords:
                swords.append(a.battle_point(type_a))
        ret = 0
        for a in self.table:
            if a.battle_point(type_b) in swords and ret < a.battle_point(type_b):
                ret = a.battle_point(type_b)
        return ret

    def _on(self, feat_no, counter):
        self.feat_battle_table_on_list[feat_no] = self.feat_battle_table_on_list.get(feat_no, 0) | (1 << counter)

    def search_check(self, feat_no, type_, point, n=1):
        ret = False
        num = 0
        for counter, a in enumerate(self.table):
            if a.battle_point(type_) == point:
                self._on(feat_no, counter)
                num += 1
            if num >= n:
                ret = True
        return ret

    def get_card_points_set(self, type_):
        ret = [False] * 9
        for a in self.table:
            ret[a.battle_point(type_) - 1] = True
        return ret

    def search_check_wld_card(self, feat_no, point, n=1):
        ret = False
        num = 0
        for counter, a in enumerate(self.table):
            if a.check_exist_wld_card_value_q(point):
                self._on(feat_no, counter)
                num += 1
            if num >= n:
                ret = True
        return ret

    def greater_check(self, feat_no, type_, point):
        ret = False
        value = 0
        for counter, a in enumerate(self.table):
            v = a.battle_point(type_)
            if v > 0:
                value += v
                self._on(feat_no, counter)
            if value >= point:
                ret = True
        return ret

    def below_check(self, feat_no, type_, point):
        ret = True
        value = 0
        tmp = 0
        for counter, a in enumerate(self.table):
            v = a.battle_point(type_)
            if v > 0:
                if value + v > point:
                    ret = False
                value += v
                tmp |= (1 << counter)
        cur = self.feat_battle_table_on_list.get(feat_no, 0) | tmp
        if not ret:
            cur ^= tmp
        self.feat_battle_table_on_list[feat_no] = cur
        return ret

    def greater_check_of_type(self, type_, point):
        value = 0
        for a in self.table:
            v = a.battle_point(type_)
            if v > 0:
                value += v
            if value >= point:
                return True
        return False

    def greater_check_type_set(self, feat_no, type_signs, point):
        return len(self.get_max_value_type(type_signs, point)) != 0

    def reset_on_list_by_type_set(self, feat_no, type_signs, point, min_=False):
        mt = self.get_max_value_type(type_signs, point, min_)
        if not mt:
            return
        self.table_on_list = 0
        for t in mt:
            self.on_card_by_type(feat_no, t)

    def get_max_value_type(self, type_signs, base_line, min_=False):
        sign_all = ["S", "A", "E", "D", "M"]
        type_all = [SWD, ARW, SPC, DEF, MOVE]
        value_list, type_list = [], []
        total = 0
        for c in type_signs:
            t = type_all[sign_all.index(c)]
            v = self.table_point_check(t)
            value_list.append(v)
            type_list.append(t)
            total += v
        if total < base_line:
            return []
        if not min_:
            rv = max(value_list)
        else:
            rv = base_line
            while rv <= max(value_list):
                if rv in value_list:
                    break
                rv += 1
        if rv == 0:
            return []
        return [type_list[i] for i, v in enumerate(value_list) if v == rv]

    def get_feat_battle_table_on_list(self):
        return self.feat_battle_table_on_list

    def clear_feat_battle_table_on_list(self, feat_no):
        self.feat_battle_table_on_list[feat_no] = 0

    def table_count(self):
        return len(self.table)

    def table_point_check(self, type_):
        return sum(v for v in (a.battle_point(type_) for a in self.table) if v > 0)

    def on_card_by_type(self, feat_no, type_):
        for counter, a in enumerate(self.table):
            if a.battle_point(type_) > 0:
                self._on(feat_no, counter)

    def current_on_card_value(self):
        ret = self.table_on_list
        for v in self.feat_battle_table_on_list.values():
            ret |= v
        return ret

    def reset_feat_on_cards(self, feat_id):
        self.feat_battle_table_on_list[feat_id] = 0

    def search_move_table(self, point):
        return any(a.move_point() == point for a in self.table)

    def attack_type(self):
        return SWD if self.distance == 1 else ARW

    def move_table(self):
        return self.table

    def battle_table(self):
        return self.table

    def card_replace(self, cards, from_, dst):
        """把 id 在 cards 裡的牌從 from_ 移到 dst（原版：reject! 並 push 到 dst，最後 uniq!）。"""
        ret = False
        for a in cards:
            moved = [b for b in from_ if b.id == a]
            if moved:
                for b in moved:
                    from_.remove(b)
                    dst.append(b)
                ret = True
            else:
                ret = False
        seen, uniq = set(), []
        for b in dst:
            if id(b) not in seen:
                seen.add(id(b))
                uniq.append(b)
        dst[:] = uniq
        return ret

    def _ac(self, id_):
        for c in self.cards:
            if c.id == id_:
                return c
        for c in self.table:
            if c.id == id_:
                return c
        from .card import ActionCard
        return ActionCard(id_)

    def trap_action(self, kind, distance):
        return [kind, distance]

    def trap_update(self, kind, distance, turn, visible):
        return [kind, distance, turn, visible]

    def dice_attribute_regist(self):
        return self.current_chara_card.regist_dice_attribute()

    def set_field_status(self, kind, pow_, turn):
        self.field_status[kind] = [pow_, turn]
        return [kind, pow_, turn]

    # ---------------- 事件方法（名稱與原版相同）----------------
    set_direction_action = event("set_direction_action", "set_direction")
    move_card_add_action = event("move_card_add_action", "move_card_add")
    move_card_remove_action = event("move_card_remove_action", "move_card_remove")
    move_card_rotate_action = event("move_card_rotate_action", "move_card_rotate")
    attack_card_add_action = event("attack_card_add_action", "battle_card_add")
    attack_card_remove_action = event("attack_card_remove_action", "battle_card_remove")
    attack_card_rotate_action = event("attack_card_rotate_action", "battle_card_rotate")
    deffence_card_add_action = event("deffence_card_add_action", "battle_card_add")
    deffence_card_remove_action = event("deffence_card_remove_action", "battle_card_remove")
    deffence_card_rotate_action = event("deffence_card_rotate_action", "battle_card_rotate")
    card_rotate_action = event("card_rotate_action", "card_rotate")
    event_card_rotate_action = event("event_card_rotate_action", "card_rotate")
    add_table_action = event("add_table_action", "add_table")
    chara_change_action = event("chara_change_action", "chara_change")
    init_done_action = event("init_done_action", "init_done")
    move_done_action = event("move_done_action", "move_done")
    finish_move_phase_action = event("finish_move_phase_action", "finish_move_phase")
    attack_done_action = event("attack_done_action", "attack_done")
    deffence_done_action = event("deffence_done_action", "deffence_done")
    change_done_action = event("change_done_action", "change_done")
    move_action = event("move_action", "move")
    hide_move_action = event("hide_move_action", "hide_move")
    move_card_add_succes_event = event("move_card_add_succes_event", "move_card_add_succes")
    battle_card_add_succes_event = event("battle_card_add_succes_event", "battle_card_add_succes")
    damaged_event = event("damaged_event", "damaged")
    determine_damage_event = event("determine_damage_event", "determine_damage")
    revive_event = event("revive_event", "revive")
    constraint_event = event("constraint_event", "constraint")
    set_damage_log_event = event("set_damage_log_event", "set_damage_log")
    party_damaged_event = event("party_damaged_event", "party_damaged")
    healed_event = event("healed_event", "healed")
    hit_point_changed_event = event("hit_point_changed_event", "hit_point_changed")
    party_healed_event = event("party_healed_event", "party_healed")
    cured_event = event("cured_event", "cured")
    sealed_event = event("sealed_event", "sealed")
    dealed_event = event("dealed_event", "dealed")
    use_action_card_event = event("use_action_card_event", "use_action_card")
    discard_event = event("discard_event", "discard")
    discard_table_event = event("discard_table_event", "discard_table")
    point_update_event = event("point_update_event", "point_update")
    point_rewrite_event = event("point_rewrite_event", "point_rewrite")
    special_dealed_event = event("special_dealed_event", "special_dealed")
    grave_dealed_event = event("grave_dealed_event", "grave_dealed")
    steal_dealed_event = event("steal_dealed_event", "grave_dealed")
    special_event_card_dealed_event = event("special_event_card_dealed_event", "special_event_card_dealed")
    update_card_value_event = event("update_card_value_event", "update_card_value")
    dice_roll_event = event("dice_roll_event", "dice_roll")
    update_weapon_event = event("update_weapon_event", "update_weapon")
    battle_phase_init_event = event("battle_phase_init_event", "battle_phase_init")
    move_phase_init_event = event("move_phase_init_event", "move_phase_init")
    cards_max_update_event = event("cards_max_update_event", "cards_max_update")
    duel_bonus_event = event("duel_bonus_event", "duel_bonus")
    special_message_event = event("special_message_event", "special_message")
    duel_message_event = event("duel_message_event", "duel_message")
    attribute_regist_message_event = event("attribute_regist_message_event", "attribute_regist_message")
    set_turn_event = event("set_turn_event", "set_turn")
    alter_mp_event = event("alter_mp_event", "alter_mp")
    mp_evaluation_event = event("mp_evaluation_event", "mp_evaluation")
    set_initiative_event = event("set_initiative_event", "set_initiative")
    card_lock_event = event("card_lock_event", "card_lock")
    clear_card_locks_event = event("clear_card_locks_event", "clear_card_locks")
    bp_calc_resolve = event("bp_calc_resolve", "bp_calc")
    dp_calc_resolve = event("dp_calc_resolve", "dp_calc")
    mp_calc_resolve = event("mp_calc_resolve", "mp_calc")
    trap_action_event = event("trap_action_event", "trap_action")
    trap_update_event = event("trap_update_event", "trap_update")
    update_trap_event = event("update_trap_event", "update_trap")
    used_cards_event = event("used_cards_event", "used_cards")
    dice_attribute_regist_event = event("dice_attribute_regist_event", "dice_attribute_regist")
    set_field_status_event = event("set_field_status_event", "set_field_status")
