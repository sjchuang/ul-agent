"""角色卡（model/chara_card.rb 的 CharaCard + CharaCardEvent 基礎設施）。

技能、被動、狀態的方法本體分散在 feats/、passives/、states/、helpers/ 底下，
以 @func() 註冊到 events.FUNCS；CharaCardEvent 找不到的屬性會：
  1. 若 FUNCS 有同名函式 → 回傳綁定好的函式（對應 Ruby 的實例方法）
  2. 否則回傳 None（對應 Ruby 未初始化的實例變數 @xxx 為 nil）
CharaCard 找不到的屬性會轉交給 CharaCardEvent（對應 Ruby 的 method_missing）。
"""
from __future__ import annotations

import functools

from . import db
from .card import ARW, SWD
from .db import Feat, PassiveSkill
from .events import FUNCS, RULES, Hookable, event
from .generated import consts as C
from .generated import rules as R

STRICT = False          # True：遇到尚未翻譯的 hook 函式就報錯
MISSING: dict[str, int] = {}  # 非 STRICT 模式下被呼叫但尚未翻譯的函式名稱 → 次數

N_STATE = len(R.CHARA_STATE_EVENT_NO)
N_SPECIAL = len(R.CHARA_SPECIAL_STATE_EVENT_NO)

# chara_card.rb 562-564
PHASE_ATTACK = "攻撃"
PHASE_DEFENSE = "防御"
PHASE_MOVE = "移動"
# chara_card.rb 25580-25585（罠のステータス）
TRAP_STATUS_KIND = "kind"
TRAP_STATUS_TURN = "turn"
TRAP_STATUS_DISTANCE = "distance"
TRAP_STATUS_VISIBILITY = "visibility"
TRAP_STATUS_POW = "pow"
TRAP_STATUS_STATE = "state"


def _t(v):
    """Ruby 的真假值：只有 nil / false 是假。"""
    return v is not None and v is not False


def _sign_to_string(condition_str):
    """Feat.sign_to_string（feat.rb 429）：把條件字串的符號換成漢字（給客戶端顯示用）。"""
    dist_str, ac_str = "", ""
    if ":" in condition_str:
        parts = condition_str.split(":")
        dist_str = parts[0]
        ac_str = parts[1] if len(parts) > 1 else ""
    else:
        ac_str = condition_str
    if dist_str != "":
        dist_str = dist_str.replace("L", "遠").replace("M", "中").replace("S", "近") + ":"
    for a, b in (("S", "近"), ("A", "遠"), ("E", "特"), ("D", "防"), ("M", "移"), ("W", "無")):
        ac_str = ac_str.replace(a, b)
    return dist_str + ac_str


def _missing_stub(name):
    def stub(*_a, **_k):
        if STRICT:
            raise NotImplementedError(f"尚未翻譯：{name}")
        MISSING[name] = MISSING.get(name, 0) + 1
        return None
    return stub


class CharaCard:
    def __init__(self, id_: int):
        r = db.get("CharaCards", id_)
        self.id = id_
        self.name = r.name
        self.level = r.level
        self.hp, self.ap, self.dp = r.hp, r.ap, r.dp
        self.rarity = r.rarity
        self.charactor_id = r.charactor_id
        self.next_id = r.next_id
        self.kind = r.kind
        self.feat_inventory_ids = list(db.feat_inventories().get(id_, []))
        self.passive_ids = list(db.passive_inventories().get(id_, []))
        self.weapon_passive = None
        self.owner = self.foe = self.duel = self.deck = None
        self.status: list[list[int]] = []
        self.special_status: list[list[int]] = []
        self.using = False
        self.index = None
        self.status_update = True
        self.event: CharaCardEvent | None = None

    def __repr__(self):
        return f"<CharaCard {self.id} {self.name} Lv{self.level}>"

    def __getattr__(self, name):
        if name.startswith("__") or name == "event":
            raise AttributeError(name)
        ev = self.__dict__.get("event")
        if ev is None:
            raise AttributeError(name)
        return getattr(ev, name)

    def get_feat_ids(self):
        # Ruby 的 CharaCard 沒有 get_feat_ids，經 method_missing 轉交 CharaCardEvent#get_feat_ids
        # （會反映 @override_feats）。對局外（event 尚未建立）直接回傳技能清單。
        ev = self.__dict__.get("event")
        if ev is not None:
            return ev.get_feat_ids()
        return list(self.feat_inventory_ids)

    get_feat_ids._b19 = True  # 已照原版實作，ext_b19 不需要再替換

    def init_card(self, entrant, foe, duel, index):
        self.owner, self.foe, self.duel, self.deck = entrant, foe, duel, duel.deck
        self.index = index
        self.event = CharaCardEvent(self)
        self.status = [[1, 0, 0] for _ in range(N_STATE)]
        self.special_status = [[1, 0, 0] for _ in range(N_SPECIAL)]
        for table in (R.CHARA_STATE_EVENT_NO, R.CHARA_SPECIAL_STATE_EVENT_NO, R.CHARA_OTHER_EVENT_NO):
            for names in table:
                for g in names:
                    RULES[g].register(self.event)
        self.status_update = True

    def init_event(self):
        self.using = True
        ev = self.event
        for fno in ev.get_feat_nos():
            if fno < len(R.CHARA_FEAT_EVENT_NO):
                for g in R.CHARA_FEAT_EVENT_NO[fno]:
                    RULES[g].register(ev)
        cnt = 0
        for pid in self.passive_ids:
            if cnt >= 4:
                break
            pno = PassiveSkill.passive_skill_no(pid)
            if pno < len(R.CHARA_PASSIVE_SKILL_EVENT_NO) and R.CHARA_PASSIVE_SKILL_EVENT_NO[pno] is not None:
                for g in R.CHARA_PASSIVE_SKILL_EVENT_NO[pno]:
                    RULES[g].register(ev)
                cnt += 1
        for pid in self.weapon_passive or []:
            if cnt >= 4:
                break
            pno = PassiveSkill.passive_skill_no(pid)
            if pno < len(R.CHARA_PASSIVE_SKILL_EVENT_NO) and R.CHARA_PASSIVE_SKILL_EVENT_NO[pno] is not None:
                for g in R.CHARA_PASSIVE_SKILL_EVENT_NO[pno]:
                    RULES[g].register(ev)
                cnt += 1

    IRREMEDIABLE_STATE = [25]  # STATE_CONTROL
    HAS_PILOTS = [20, 27]

    def cure_status(self):
        for i, s in enumerate(self.status):
            if i not in self.IRREMEDIABLE_STATE:
                s[1] = 0
        if self.charactor_id in self.HAS_PILOTS:
            self.event.check_unseal_active_armor_feat()

    def reset_feats(self):
        if self.event:
            self.event.reset_feats_enable()

    def reset_special_status(self):
        for s in self.special_status:
            s[1] = 0

    def remove_event(self):
        self.using = False
        if self.event:
            self.event.init_feats_enable()
            self.event.init_passives_enable()


class CharaCardEvent(Hookable):
    """技能/被動/狀態方法的接收者（Ruby 的 CharaCardEvent，方法裡的 self）。"""

    def __init__(self, cc: CharaCard):
        self.cc = cc
        self.feats: dict[int, int] = {}
        for fid in cc.feat_inventory_ids:
            self.feats[Feat.feat_no(fid)] = fid
        self.passives: dict[int, int] = {}
        for pid in cc.passive_ids:
            self.passives[PassiveSkill.passive_skill_no(pid)] = pid
        wp = cc.owner.weapon_passives.get(cc.index) if cc.owner else None
        for pid in wp or []:
            pno = PassiveSkill.passive_skill_no(pid)
            self.passives.setdefault(pno, pid)
        self.feats_enable: dict[int, bool] = {}
        self.used_feats: dict[int, bool] = {}
        self.passives_enable: dict[int, bool] = {}

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        fn = FUNCS.get(name)
        if fn is not None:
            return functools.partial(fn, self)
        # Ruby：未初始化的 @ivar 為 nil。所有方法都已翻譯並註冊在 FUNCS，查不到的名稱一律視為 ivar。
        # （舊版對 check_/use_/finish_ 開頭的名稱回傳可呼叫的替身，會讓同名前綴的 ivar 變成真值。）
        return None

    # ---- 便利存取 ----
    @property
    def owner(self):
        return self.cc.owner

    @property
    def foe(self):
        return self.cc.foe

    @property
    def duel(self):
        return self.cc.duel

    @property
    def deck(self):
        return self.cc.duel.deck

    def rand(self, n=0):
        return self.cc.duel.rng.rand(n)

    def get_feat_ids(self):
        """現在可用的 feat_id（技能清單順序，反映 @override_feats）。chara_card.rb 21799。"""
        of = self.__dict__.get("override_feats")
        return [of[i]["feat_id"] if (_t(of) and i in of) else fid
                for i, fid in enumerate(self.cc.feat_inventory_ids)]

    def get_feat_nos(self):
        """現在可用的 feat_no（技能清單順序，反映 @override_feats）。chara_card.rb 21808。"""
        of = self.__dict__.get("override_feats")
        return [of[i]["feat_no"] if (_t(of) and i in of) else Feat.feat_no(fid)
                for i, fid in enumerate(self.cc.feat_inventory_ids)]

    get_feat_nos._b19 = True  # 已照原版實作，ext_b19 不需要再替換

    def finalize_event(self):
        self.cc = None

    # ---- feats_enable 管理 ----
    def init_feats_enable(self):
        self.feats_enable = {}

    def init_passives_enable(self):
        self.passives_enable = {}

    def reset_feats_enable(self):
        for k in self.feats_enable:
            self.feats_enable[k] = False

    def reset_passives_enable(self):
        for k in self.passives_enable:
            self.passives_enable[k] = False

    # ---- 技能 ----
    def use_feat(self, id_):
        if not self.used_feats.get(id_):
            if self.cc and self.cc.owner and self.origin_feat_q(id_):
                self.cc.owner.duel_bonus_event(C.DUEL_BONUS_FEAT, len(self.used_feats) + 1)
            self.used_feats[id_] = True
        if self.cc.charactor_id == getattr(C, "GREGOR", -1):
            if not (C.GREGOR_FEAT_BEGIN <= id_ <= C.GREGOR_FEAT_END):
                self.off_feat_event(Feat.feat_no(id_))
                return self.use_feat(C.COFFIN_ID)
        return id_

    def origin_feat_q(self, feat_id):
        return feat_id in self.cc.feat_inventory_ids

    def use_passive(self, id_):
        return id_

    def change_chara_card(self, id_):
        return id_

    def on_feat(self, type_):
        return self.feats.get(type_)

    def off_feat(self, type_):
        return self.feats.get(type_)

    def change_feat(self, chara_index, feat_index, feat_id, feat_no):
        return [chara_index, feat_index, feat_id, feat_no]

    def off_feat_all(self):
        for f_no in list(self.feats.keys()):
            self.off_feat_event(f_no)

    # ---- 汎用事件本體（多數只是通知客戶端，但部分有副作用，照原版實作）----
    def on_passive(self, player, id_):
        return [player, id_]

    def off_passive(self, player, id_):
        return [player, id_]

    def on_rage_against(self, chara_set):
        return chara_set

    def stuffed_toys_set(self, player, num):
        return [player, num]

    def on_buff(self, player, index, id_, value, turn):
        """chara_card.rb 4107：排除不能共存的狀態（毒/猛毒），再做回合數補正（呪印）。"""
        self.check_exclusive_state(player, index, id_, value, turn)
        value, turn = self.state_adjust(player, index, id_, value, turn)
        return [player, index, id_, value, turn]

    on_buff._ported = True  # 已照原版實作，ext_b17 不需要再替換

    def off_buff(self, player, index, id_, value):
        return [player, index, id_, value]

    def update_buff(self, player, id_, value, idx=-1, turn=-1):
        target = self.owner if _t(player) else self.foe
        index = target.current_chara_card_no if idx < 0 else idx
        return [player, id_, value, index, turn]

    def update_cat_state(self, player, index, value):
        return [player, index, value]

    def update_feat_condition(self, player, chara_index, feat_index, condition):
        return [player, chara_index, feat_index, _sign_to_string(condition)]

    def on_transform(self, player, type_=0):  # TRANSFORM_TYPE_STANDARD
        if _t(player):
            self.owner.is_transforming = True
        else:
            self.foe.is_transforming = True
        return [player, type_]

    def off_transform(self, player):
        if _t(player):
            self.owner.is_transforming = False
        else:
            self.foe.is_transforming = False
        return player

    def on_lost_in_the_fog(self, player):
        target = self.owner if _t(player) else self.foe
        target.hiding_was_finished = False
        return [player, 4, self.owner.distance]

    def off_lost_in_the_fog(self, player):
        target = self.owner if _t(player) else self.foe
        target.hiding_was_finished = True
        return [player, self.owner.distance]

    def in_the_fog(self, player, range_):
        if self.__dict__.get("target_range") != range_:
            self.target_range = range_
            return [player, ",".join(str(x) for x in range_)]
        return [player, None]

    in_the_fog._b17 = True  # 已照原版實作，ext_b17 不需要再替換

    def open_trap(self, kind, status):
        """啟動陷阱。chara_card.rb 25706。"""
        owner, foe = self.owner, self.foe
        k = int(kind)
        if k == C.FEAT_BATAFLY_MOV:
            buffed = foe.current_chara_card.set_state(self.cc.status[C.STATE_SEAL], 1, status[TRAP_STATUS_POW])
            if _t(buffed):
                foe.current_chara_card.on_buff_event(False, owner.current_chara_card_no, C.STATE_SEAL,
                                                     self.cc.status[C.STATE_SEAL][0], self.cc.status[C.STATE_SEAL][1])
        elif k == C.FEAT_BATAFLY_ATK:
            owner.damaged_event(self.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, status[TRAP_STATUS_POW]))
        elif k == C.FEAT_BATAFLY_DEF:
            buffed = foe.current_chara_card.set_state(self.cc.status[C.STATE_STONE], 1, 2)
            if _t(buffed):
                foe.current_chara_card.on_buff_event(False, owner.current_chara_card_no, C.STATE_STONE,
                                                     self.cc.status[C.STATE_STONE][0], self.cc.status[C.STATE_STONE][1])
            aca = self.duel.rng.shuffle(owner.cards)
            for a in range(status[TRAP_STATUS_POW]):
                if a < len(aca) and _t(aca[a]):
                    self.discard(owner, aca[a])
        elif k == C.FEAT_BATAFLY_SLD:
            owner.invincible = True
        elif k == C.FEAT_CLAYMORE:
            owner.damaged_event(self.attribute_damage(C.ATTRIBUTE_CONSTANT, owner, status[TRAP_STATUS_POW]))
            swd_num = foe.get_type_cards_count_both_faces(SWD)
            arw_num = foe.get_type_cards_count_both_faces(ARW)
            if swd_num > arw_num:
                d = -1
            elif swd_num < arw_num:
                d = 1
            else:
                d = self.duel.rng.shuffle([-1, 1])[-1]
            owner.move_action(d)
            foe.move_action(d)
            if d == -1:
                foe.current_chara_card.use_trap_chase_feat_chain()
            else:
                foe.current_chara_card.use_panic_feat_chain()
        if not _t(status[TRAP_STATUS_VISIBILITY]):
            self.close_trap(owner, kind)

    def check_feat(self, feat_no):
        """原版 check_feat：條件成立且未被封印就把 feats_enable[feat_no] 設為 True。"""
        cc = self.cc
        if cc.using:
            if self.skip_check_feat(feat_no):
                self.off_feat_event(feat_no)
                self.feats_enable[feat_no] = False
                return
            if self.check_feat_core(self.feats.get(feat_no), cc.owner, bool(self.check_feat_range_free)) \
                    and cc.status[C.STATE_SEAL][1] <= 0 and cc.special_status[C.SPECIAL_STATE_CAT][1] <= 0:
                if not self.feats_enable.get(feat_no):
                    self.feats_enable[feat_no] = True
                    self.on_feat_event(feat_no)
            else:
                cc.owner.reset_feat_on_cards(feat_no)
                if self.feats_enable.get(feat_no):
                    self.feats_enable[feat_no] = False
                    self.off_feat_event(feat_no)
        else:
            cc.owner.reset_feat_on_cards(feat_no)
        if _t(self.check_feat_range_free):
            # 決定有效範圍（原版：range 為空時不通知，也不會改到 @target_range）
            phase = PHASE_ATTACK if _t(self.owner.initiative) else PHASE_DEFENSE
            range_ = self.get_feats_range(self.owner, phase)
            if len(range_) > 0:
                self.in_the_fog_event(True, range_)

    def check_feat_core(self, fid, target, range_free=False):
        if fid is None:
            return False
        easing = self.easing_feat_list
        if easing and fid in easing:
            return FUNCS["eval_easing_condition"](self, fid, target, range_free)
        return Feat.check_feat(fid, target, range_free)

    def check_feat_bg(self, feat_no):
        cc = self.cc
        if cc.using:
            if Feat.check_feat(self.feats.get(feat_no), cc.owner) and cc.status[C.STATE_SEAL][1] <= 0 \
                    and not self.skip_check_feat(feat_no):
                if not self.feats_enable.get(feat_no):
                    self.feats_enable[feat_no] = True
            else:
                cc.owner.reset_feat_on_cards(feat_no)
                if self.feats_enable.get(feat_no):
                    self.feats_enable[feat_no] = False
        else:
            cc.owner.reset_feat_on_cards(feat_no)

    def get_enable_feats(self, phase=None, target=None):
        target = target or self.owner
        if phase is None:
            return {k: v for k, v in self.feats_enable.items() if v is True}
        feats = self.get_feats_list_as_for(target, phase)
        return {k: v for k, v in self.feats_enable.items() if v is True and k in feats}

    def get_feats_list_as_for(self, target, phase):
        """caption 含有 "[phase:" 的技能 feat_no（phase 為 PHASE_ATTACK 等字串，例如 "攻撃"）。"""
        out = []
        for fid in target.current_chara_card.get_feat_ids():
            cap = (db.get("Feats", fid).caption or "")
            if ("[" + str(phase) + ":") in cap:
                out.append(Feat.feat_no(fid))
        return out

    def move_feat_forbidden_q(self, feat_no):
        if self.owner.current_chara_card.status[C.STATE_DOLL][1] > 0:
            return feat_no in self.get_feats_list_as_for(self.owner, PHASE_MOVE)
        return False

    def skip_check_feat(self, feat_no):
        fn = FUNCS.get("skip_check_feat")
        if fn is not None:
            return fn(self, feat_no)
        return self.move_feat_forbidden_q(feat_no)

    # ---- 被動 ----
    def check_passive(self, passive_no):
        return (not self.passives_enable.get(passive_no)) and self.cc.special_status[C.SPECIAL_STATE_CAT][1] <= 0

    def check_and_on_passive(self, passive_no):
        if self.check_passive(passive_no):
            self.passives_enable[passive_no] = True
            self.on_passive_event(True, passive_no)

    def force_on_passive(self, passive_no):
        self.passives_enable[passive_no] = True
        self.on_passive_event(True, passive_no)

    def force_off_passive(self, passive_no):
        self.passives_enable[passive_no] = False
        self.off_passive_event(True, passive_no)

    # ---- 狀態 ----
    def set_state(self, state, power, turn):
        if state:
            r = self.rand(100) + 1
            if state[2] > r:
                return False
            state[0] = min(power, 9)
            state[1] = min(turn, 9)
            return True

    def set_state_raid(self, state, power, turn):
        if state:
            state[0] = min(power, 9)
            state[1] = min(turn, 9)

    def get_hps(self, entrant, except_current=False):
        return [i for i, v in enumerate(entrant.hit_points)
                if v > 0 and not (except_current and entrant.current_chara_card_no == i)]

    def use_end_q(self):
        return (not self.cc.using) if self.cc else None

    def get_active_status(self):
        ret = None
        for i, s in enumerate(self.cc.status):
            if s[1] > 0:
                ret = ret or {}
                ret[i] = s
        return ret

    def steal_deal(self, c):
        AC = 2  # FIELD_STATUS["AC_LOCK"]
        if len(self.foe.cards) > 0 and not (self.owner.field_status[AC][1] > 0 or self.foe.field_status[AC][1] > 0):
            # Ruby：foe.cards.delete(c) 找不到時回傳 nil
            if c in self.foe.cards:
                self.foe.cards[:] = [x for x in self.foe.cards if x != c]
                got = c
            else:
                got = None
            self.cc.owner.steal_dealed_event([got])
            return 1
        return 0

    def discard(self, entrant, c):
        AC = 2
        if len(entrant.cards) > 0 and not (self.owner.field_status[AC][1] > 0 or self.foe.field_status[AC][1] > 0):
            entrant.discard_event(c)
            return 1
        return 0

    def regist_dice_attribute(self):
        out = []
        for key in self.get_enable_feats():
            for a in Feat.dice_attribute(self.feats[key]):
                if a not in out:
                    out.append(a)
        return out

    # ---- 事件方法 ----
    use_feat_event = event("use_feat_event", "use_feat")
    use_passive_event = event("use_passive_event", "use_passive")
    change_chara_card_event = event("change_chara_card_event", "change_chara_card")
    on_feat_event = event("on_feat_event", "on_feat")
    off_feat_event = event("off_feat_event", "off_feat")
    change_feat_event = event("change_feat_event", "change_feat")
    on_passive_event = event("on_passive_event", "on_passive")
    off_passive_event = event("off_passive_event", "off_passive")
    on_buff_event = event("on_buff_event", "on_buff")
    off_buff_event = event("off_buff_event", "off_buff")
    update_buff_event = event("update_buff_event", "update_buff")
    update_feat_condition_event = event("update_feat_condition_event", "update_feat_condition")
    on_transform_event = event("on_transform_event", "on_transform")
    off_transform_event = event("off_transform_event", "off_transform")
    on_lost_in_the_fog_event = event("on_lost_in_the_fog_event", "on_lost_in_the_fog")
    off_lost_in_the_fog_event = event("off_lost_in_the_fog_event", "off_lost_in_the_fog")
    in_the_fog_event = event("in_the_fog_event", "in_the_fog")
    open_trap_event = event("open_trap_event", "open_trap")
    on_rage_against_event = event("on_rage_against_event", "on_rage_against")
    update_cat_state_event = event("update_cat_state_event", "update_cat_state")
    stuffed_toys_set_event = event("stuffed_toys_set_event", "stuffed_toys_set")
