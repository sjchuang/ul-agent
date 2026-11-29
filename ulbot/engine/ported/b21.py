"""Batch 21：chara_card.rb 23224-24314（パニックグレネード ～ 捕縛）。"""
from __future__ import annotations

from ..card import ARW, SPC, SWD
from .. import db as _db
from ..db import Feat
from ..entrant import FIELD_STATUS, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C
from . import ext_b21  # noqa: F401  (Deck#append_joker_card_event)

# constants/constants.rb 261
JOKER_EVENT_NO = 19


def _joker(ac):
    """ActionCard#joker?（action_card.rb 427）：event_no == JOKER_EVENT_NO。
    核心 card.py 的 joker_q 固定回傳 False，故在此依原版判斷。"""
    return ac.event_no == JOKER_EVENT_NO


def _on_buff_foe(ev, state_no):
    foe = ev.foe
    st = foe.current_chara_card.status[state_no]
    ev.on_buff_event(False, foe.current_chara_card_no, state_no, st[0], st[1])


def _set_foe_state(ev, state_no, power, turn):
    buffed = ev.set_state(ev.foe.current_chara_card.status[state_no], power, turn)
    if buffed:
        _on_buff_foe(ev, state_no)


def _draw_and_deal(ev, entrant, n):
    cards = ev.duel.deck.draw_cards_event(n)
    for c in cards:
        entrant.dealed_event(c)
    entrant.special_dealed_event(cards)


# ------------------
# Revive 版ラウル：陷阱（地雷）
# 說明的解讀：技能在「已設置陷阱」時發動，會把追加效果掛到陷阱上（地雷說明：
# 「陷阱發動時…依照必殺技發動能給予的效果」；槍彈反擊：「將陷阱所給予的異常狀態效果回合數延長」），
# 等陷阱發動時才給予。掛載資料存在陷阱 dict 的 revive_* 鍵上（只在 USE_REVIVE 時寫入）。
# 交付點只有核心 open_trap 會呼叫的 use_panic_feat_chain（且核心只在 d == 1 時呼叫），
# 完整交付需要改核心／b23.py。
# ------------------
_TRAP_PANIC = "revive_panic"        # 掛在陷阱上的恐慌榴彈 feat id
_TRAP_SEAL = "revive_seal"          # 掛在陷阱上的槍彈反擊「封印」
_TRAP_EXTEND = "revive_ext"         # 陷阱所給予異常狀態的延長回合數：{效果鍵: 回合}（遊戲畫面每個效果各有延長標記）


def _revive_trap(ev):
    """Revive 版：對手身上已設置（剩餘回合 > 0）的地雷陷阱 dict；沒有則 None。"""
    st = ev.foe.trap.get(str(C.FEAT_CLAYMORE))
    if st and st.get("turn", 0) > 0:
        return st
    return None


def _revive_trap_turn(ev):
    """Revive 版：對手身上已設置的地雷陷阱剩餘回合數（沒有陷阱 = 0）。"""
    st = _revive_trap(ev)
    return st["turn"] if st else 0


def _revive_move_trap(ev, st):
    """Revive 版：提出特殊 1 以上時，將陷阱移動至當前距離。"""
    if ev.cc.owner.table_point_check(SPC) > 0 and st["distance"] != ev.owner.distance:
        st["distance"] = ev.owner.distance
        ev.foe.trap_update_event(C.FEAT_CLAYMORE, st["distance"], st["turn"], st["visibility"])


# ------------------
# パニックグレネード
# ------------------
@func()
def check_panic_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_PANIC)
    ev.check_feat(C.FEAT_PANIC)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_panic_feat_chain(ev):
    if _db.USE_REVIVE:
        # Revive 版：陷阱發動時，給予先前掛到陷阱上的效果（本檔兩個技能的份）。不棄自己的手牌。
        if ev.cc.charactor_id != C.CHARACTOR_ID_RAUL:
            return
        st = ev.foe.trap.get(str(C.FEAT_CLAYMORE)) or {}
        exts = st.get(_TRAP_EXTEND) or {}
        fid = st.get(_TRAP_PANIC)
        if fid:
            # 對手隊伍全體 1（1392）／1～2 點傷害、ATK-4（1392）／ATK-5（2 回合）、中毒（3 回合）
            ev.use_feat_event(fid)
            lv1 = fid == 1392
            dmg = 1 if lv1 else ev.rand(2) + 1
            foe = ev.foe
            hps = [i for i in range(len(foe.chara_cards)) if foe.hit_points[i] > 0]
            if len(hps) > 0:
                ev.attribute_party_damage(foe, hps, dmg, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
            ext = exts.get(_TRAP_PANIC, 0)
            _set_foe_state(ev, C.STATE_ATK_DOWN, 4 if lv1 else 5, 2 + ext)
            _set_foe_state(ev, C.STATE_POISON, 1, 3 + ext)
        if st.get(_TRAP_SEAL):
            _set_foe_state(ev, C.STATE_SEAL, 1, 1 + exts.get(_TRAP_SEAL, 0))
        return
    if ev.cc.charactor_id == C.CHARACTOR_ID_RAUL and C.FEAT_TRAP_CHASE in ev.get_feat_nos():
        if len(ev.owner.cards) == 0 or ev.feats.get(C.FEAT_PANIC) is None:
            return
        ev.use_feat_event(ev.feats[C.FEAT_PANIC])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 3))
        _set_foe_state(ev, C.STATE_ATK_DOWN, Feat.pow(ev.feats[C.FEAT_PANIC]), 2)
        # 手持ちのカードを1枚破棄 数値の低い銃優先
        for _ in range(1):
            aaca = [c for c in ev.owner.cards if ARW in c.get_types()]
            if len(aaca) > 0:
                ac = sorted(aaca, key=lambda c: c.get_value_max(ARW))[0]
            else:
                sh = ev.duel.rng.shuffle(ev.owner.cards)
                ac = sh[0] if sh else None
            if ac is not None:
                ev.discard(ev.owner, ac)


@func()
def use_panic_feat(ev):
    if ev.feats_enable.get(C.FEAT_PANIC):
        if _db.USE_REVIVE:      # Revive 版沒有 ATK 加值
            return
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_PANIC])


@func()
def finish_panic_feat(ev):
    if ev.feats_enable.get(C.FEAT_PANIC):
        ev.use_feat_event(ev.feats[C.FEAT_PANIC])
        if _db.USE_REVIVE:
            # 追加傷害用的剩餘回合數先記下（陷阱移動後可能在傷害階段前就發動而消失）
            st = _revive_trap(ev)
            ev.panic_trap_turn = st["turn"] if st else 0
            if st:
                st[_TRAP_PANIC] = ev.feats[C.FEAT_PANIC]
                _revive_move_trap(ev, st)


@func()
def use_panic_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PANIC):
        if _db.USE_REVIVE:
            # Revive 版：追加「陷阱剩餘回合數×1」的傷害；命中中毒改為掛到陷阱上的效果。
            ev.duel.tmp_damage += getattr(ev, "panic_trap_turn", 0)
            ev.panic_trap_turn = 0
        elif ev.duel.tmp_damage > 0:
            _set_foe_state(ev, C.STATE_POISON, 1, 3)
        ev.feats_enable[C.FEAT_PANIC] = False


# ------------------
# バレットカウンター
# ------------------
@func()
def check_bullet_counter_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BULLET_COUNTER)
    ev.check_feat(C.FEAT_BULLET_COUNTER)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_bullet_counter_feat(ev):
    if ev.feats_enable.get(C.FEAT_BULLET_COUNTER):
        if _db.USE_REVIVE:      # Revive 版：DEF+陷阱剩餘回合數×2+4
            ev.cc.owner.tmp_power += _revive_trap_turn(ev) * 2 + 4
            return
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BULLET_COUNTER])


@func()
def finish_bullet_counter_feat(ev):
    if ev.feats_enable.get(C.FEAT_BULLET_COUNTER):
        ev.use_feat_event(ev.feats[C.FEAT_BULLET_COUNTER])
        ev.feats_enable[C.FEAT_BULLET_COUNTER] = False
        if _db.USE_REVIVE:
            # Revive 版沒有「對中毒對手全體 3 點傷害」。已設置陷阱時：掛上「封印」(1 回合)；
            # 防禦成功時陷阱所給予的異常狀態延長 1 回合；提出特殊 1 以上時把陷阱移到當前距離。
            st = _revive_trap(ev)
            if st:
                st[_TRAP_SEAL] = True
                if ev.duel.tmp_damage <= 0:
                    exts = st.setdefault(_TRAP_EXTEND, {})
                    for k in ("revive_chase", _TRAP_PANIC, _TRAP_SEAL):      # 目前掛在陷阱上的效果各延長 1 回合
                        if st.get(k):
                            exts[k] = exts.get(k, 0) + 1
                _revive_move_trap(ev, st)
            return
        if ev.duel.tmp_damage <= 0:
            foe = ev.foe
            hps = []
            for i, c in enumerate(foe.chara_cards):
                if (c.status[C.STATE_POISON][1] > 0 or c.status[C.STATE_POISON2][1] > 0) and foe.hit_points[i] > 0:
                    hps.append(i)
            if len(hps) > 0:
                ev.attribute_party_damage(foe, hps, 3, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)


# ------------------
# 大菽嵐
# ------------------
@func()
def check_bean_storm_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BEAN_STORM)
    ev.check_feat(C.FEAT_BEAN_STORM)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_bean_storm_feat(ev):
    if ev.feats_enable.get(C.FEAT_BEAN_STORM):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BEAN_STORM])
        if ev.foe.current_chara_card.status[C.STATE_BIND][1] > 0:
            ev.cc.owner.tmp_power += 5


@func()
def finish_bean_storm_feat(ev):
    if ev.feats_enable.get(C.FEAT_BEAN_STORM):
        ev.use_feat_event(ev.feats[C.FEAT_BEAN_STORM])
        ev.feats_enable[C.FEAT_BEAN_STORM] = False


# ------------------
# ジョーカー
# ------------------
@func()
def check_joker_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_JOKER)
    ev.check_feat(C.FEAT_JOKER)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_joker_feat(ev):
    if ev.feats_enable.get(C.FEAT_JOKER):
        ev.duel.deck.append_joker_card_event()
        Feat.pow(ev.feats[C.FEAT_JOKER])
        ev.use_feat_event(ev.feats[C.FEAT_JOKER])
        ev.feats_enable[C.FEAT_JOKER] = False


# ------------------
# ファミリア
# ------------------
@func()
def check_familiar_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FAMILIAR)
    ev.check_feat(C.FEAT_FAMILIAR)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_familiar_feat(ev):
    if ev.feats_enable.get(C.FEAT_FAMILIAR):
        num = sum(1 for ac in ev.cc.owner.cards if _joker(ac))
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FAMILIAR]) + 6 * num


@func()
def finish_familiar_feat(ev):
    if ev.feats_enable.get(C.FEAT_FAMILIAR):
        ev.use_feat_event(ev.feats[C.FEAT_FAMILIAR])
        tmp_card = next((ac for ac in ev.owner.cards if _joker(ac)), None)
        if tmp_card is not None:
            ev.discard(ev.owner, tmp_card)
        ev.feats_enable[C.FEAT_FAMILIAR] = False


# ------------------
# クラウンクラウン
# ------------------
@func()
def check_crown_crown_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CROWN_CROWN)
    ev.check_feat(C.FEAT_CROWN_CROWN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_crown_crown_feat(ev):
    if ev.feats_enable.get(C.FEAT_CROWN_CROWN):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_CROWN_CROWN])


@func()
def finish_crown_crown_feat(ev):
    if ev.feats_enable.get(C.FEAT_CROWN_CROWN):
        ev.use_feat_event(ev.feats[C.FEAT_CROWN_CROWN])


@func()
def use_crown_crown_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CROWN_CROWN):
        num = sum(1 for ac in ev.cc.owner.cards if _joker(ac))
        ev.duel.tmp_damage += num * 2
        tmp_card = next((ac for ac in ev.owner.cards if _joker(ac)), None)
        if tmp_card is not None:
            ev.discard(ev.owner, tmp_card)
        ev.feats_enable[C.FEAT_CROWN_CROWN] = False


# ------------------
# リドルボックス
# ------------------
@func()
def check_riddle_box_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RIDDLE_BOX)
    ev.check_feat(C.FEAT_RIDDLE_BOX)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_riddle_box_feat(ev):
    if ev.feats_enable.get(C.FEAT_RIDDLE_BOX):
        pass


@func()
def finish_riddle_box_feat(ev):
    if ev.feats_enable.get(C.FEAT_RIDDLE_BOX):
        ev.use_feat_event(ev.feats[C.FEAT_RIDDLE_BOX])


@func()
def use_riddle_box_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RIDDLE_BOX):
        pw = Feat.pow(ev.feats[C.FEAT_RIDDLE_BOX])
        for ent in (ev.owner, ev.foe):
            num = sum(1 for ac in ent.cards if _joker(ac))
            # 最大１５枚までしか増えない
            num = (15 - num) if num * pw > 15 else num * (pw - 1)
            if num > 0:
                for _ in range(num):
                    ev.duel.deck.append_joker_card_event(True)
                _draw_and_deal(ev, ent, num)
    ev.feats_enable[C.FEAT_RIDDLE_BOX] = False


# ------------------
# 翻る剣舞
# ------------------
@func()
def check_flutter_sword_dance_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FLUTTER_SWORD_DANCE)
    ev.check_feat(C.FEAT_FLUTTER_SWORD_DANCE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_flutter_sword_dance_feat(ev):
    if ev.feats_enable.get(C.FEAT_FLUTTER_SWORD_DANCE):
        ev.use_feat_event(ev.feats[C.FEAT_FLUTTER_SWORD_DANCE])
        ev.feats_enable[C.FEAT_FLUTTER_SWORD_DANCE] = False
        owner_tmp = ev.owner.tmp_power
        ev.owner.tmp_power = 0 if ev.cc.status[C.STATE_PARALYSIS][1] > 0 else ev.foe.tmp_power
        ev.foe.tmp_power = owner_tmp


# ------------------
# 勇猛の儀
# ------------------
@func()
def check_ritual_of_bravery_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RITUAL_OF_BRAVERY)
    ev.check_feat(C.FEAT_RITUAL_OF_BRAVERY)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_ritual_of_bravery_feat(ev):
    if ev.feats_enable.get(C.FEAT_RITUAL_OF_BRAVERY):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_RITUAL_OF_BRAVERY])
        ev.cc.owner.tmp_power += abs(len(ev.owner.cards) - len(ev.foe.cards)) * 2


@func()
def finish_ritual_of_bravery_feat(ev):
    if ev.feats_enable.get(C.FEAT_RITUAL_OF_BRAVERY):
        ev.use_feat_event(ev.feats[C.FEAT_RITUAL_OF_BRAVERY])
    ev.feats_enable[C.FEAT_RITUAL_OF_BRAVERY] = False


# ------------------
# 狩猟豹の剣
# ------------------
@func()
def check_hunting_cheetah_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HUNTING_CHEETAH)
    ev.check_feat(C.FEAT_HUNTING_CHEETAH)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hunting_cheetah_feat(ev):
    if ev.feats_enable.get(C.FEAT_HUNTING_CHEETAH):
        ev.cc.owner.tmp_power += len(ev.owner.battle_table())


@func()
def finish_hunting_cheetah_feat(ev):
    if ev.feats_enable.get(C.FEAT_HUNTING_CHEETAH):
        ev.use_feat_event(ev.feats[C.FEAT_HUNTING_CHEETAH])


@func()
def use_hunting_cheetah_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HUNTING_CHEETAH):
        fbt = ev.foe.battle_table()
        obt = ev.owner.battle_table()
        foe_size = len(fbt) if fbt is not None else 0
        own_size = len(obt) if obt is not None else 0
        if own_size - foe_size >= 2:
            duel = ev.duel
            rec_damage = duel.tmp_damage
            rec_dice_heads_atk = duel.tmp_dice_heads_atk
            rec_dice_heads_def = duel.tmp_dice_heads_def
            ev.cc.owner.dice_roll_event(duel.battle_result())
            duel.tmp_damage += rec_damage
            duel.tmp_dice_heads_atk += rec_dice_heads_atk
            duel.tmp_dice_heads_def += rec_dice_heads_def
        ev.feats_enable[C.FEAT_HUNTING_CHEETAH] = False


# ------------------
# 探りの一手
# ------------------
@func()
def check_probe_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_PROBE)
    ev.check_feat(C.FEAT_PROBE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_probe_feat_pow(ev):
    if ev.feats_enable.get(C.FEAT_PROBE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_PROBE])


@func()
def use_probe_feat(ev):
    if ev.feats_enable.get(C.FEAT_PROBE):
        ev.use_feat_event(ev.feats[C.FEAT_PROBE])
        ev.feats_enable[C.FEAT_PROBE] = False
        if len(ev.owner.cards) == 0:
            return

        # Ruby の優先順位: (swd*10 + spc > 1) ? spc*9 : 3 + arw
        def key(c):
            if c.get_value_max(SWD) * 10 + c.get_value_max(SPC) > 1:
                return c.get_value_max(SPC) * 9
            return 3 + c.get_value_max(ARW)

        sorted_cards = sorted(ev.owner.cards, key=key)
        for _ in range(3):
            if len(ev.owner.cards) > 0:
                target = sorted_cards.pop(0) if sorted_cards else None
                idx = next((i for i, c in enumerate(ev.owner.cards) if c == target), None)
                if idx is None:
                    raise TypeError("no implicit conversion from nil to integer")
                ev.foe.current_chara_card.steal_deal(ev.owner.cards[idx])


@func()
def finish_probe_feat(ev):
    if ev.feats_enable.get(C.FEAT_PROBE):
        pass


# ------------------
# 仕立
# ------------------
@func()
def check_tailoring_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_TAILORING)
    ev.check_feat(C.FEAT_TAILORING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_tailoring_feat(ev):
    if ev.feats_enable.get(C.FEAT_TAILORING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_TAILORING])


@func()
def finish_tailoring_feat(ev):
    if ev.feats_enable.get(C.FEAT_TAILORING):
        sp = ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS]
        if sp[1] < 3:
            sp[1] += 1
        ev.stuffed_toys_set_event(True, sp[1])
        ev.use_feat_event(ev.feats[C.FEAT_TAILORING])


@func()
def use_tailoring_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_TAILORING):
        if ev.duel.tmp_damage > 0:
            _set_foe_state(ev, C.STATE_POISON, 1, 3)
        ev.feats_enable[C.FEAT_TAILORING] = False


# ------------------
# 裁断
# ------------------
@func()
def check_cut_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CUT)
    ev.check_feat(C.FEAT_CUT)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_cut_feat(ev):
    if ev.feats_enable.get(C.FEAT_CUT):
        multi_num = 3 if ev.cc.status[C.STATE_CONTROL][1] > 0 else 2
        ev.cc.owner.tmp_power += ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] * multi_num


@func()
def finish_cut_feat(ev):
    if ev.feats_enable.get(C.FEAT_CUT):
        if ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] > 1:
            _set_foe_state(ev, C.STATE_BIND, 1, 3)
        ev.feats_enable[C.FEAT_CUT] = False
        ev.use_feat_event(ev.feats[C.FEAT_CUT])


# ------------------
# 縫製
# ------------------
@func()
def check_sewing_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SEWING)
    ev.check_feat(C.FEAT_SEWING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_sewing_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEWING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SEWING]) + \
            ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS][1] * 3


@func()
def finish_sewing_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEWING):
        ev.feats_enable[C.FEAT_SEWING] = False
        ev.use_feat_event(ev.feats[C.FEAT_SEWING])
        sp = ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS]
        if sp[1] == 3:
            ev.duel.second_entrant().healed_event(3)
            _set_foe_state(ev, C.STATE_DOLL, 1, 3)
            sp[1] = 0
        if sp[1] < 3:
            sp[1] += 1
        ev.stuffed_toys_set_event(True, sp[1])


# ------------------
# 破棄
# ------------------
@func()
def check_cancellation_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CANCELLATION)
    ev.check_feat(C.FEAT_CANCELLATION)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_cancellation_feat(ev):
    return None


@func()
def finish_cancellation_feat(ev):
    if ev.feats_enable.get(C.FEAT_CANCELLATION):
        ev.feats_enable[C.FEAT_CANCELLATION] = False
        ev.use_feat_event(ev.feats[C.FEAT_CANCELLATION])
        sp = ev.cc.special_status[C.SPECIAL_STATE_STUFFED_TOYS]
        if sp[1] > 0:
            _set_foe_state(ev, C.STATE_DEF_DOWN, 6, 5)
        if sp[1] > 1:
            _set_foe_state(ev, C.STATE_ATK_DOWN, 6, 5)
        if sp[1] > 2:
            _set_foe_state(ev, C.STATE_MOVE_DOWN, 2, 5)
        multi_num = 3 if ev.cc.status[C.STATE_CONTROL][1] > 0 else 2
        ev.duel.second_entrant().damaged_event(
            ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, sp[1] * multi_num))
        sp[1] = 0
        ev.stuffed_toys_set_event(True, sp[1])


# ------------------
# 整法
# ------------------
@func()
def check_seiho_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SEIHO)
    ev.check_feat(C.FEAT_SEIHO)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_seiho_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEIHO):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SEIHO])


@func()
def finish_seiho_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEIHO):
        ev.use_feat_event(ev.feats[C.FEAT_SEIHO])
        ev.feats_enable[C.FEAT_SEIHO] = False
        for c in ev.owner.cards:
            if 1 <= c.id <= 60:
                if c.u_type == SWD and c.u_value < 4:
                    c.rewrite_u_value(c.u_value + 1)
                if c.b_type == SWD and c.b_value < 4:
                    c.rewrite_b_value(c.b_value + 1)


# ------------------
# 独鈷
# ------------------
@func()
def check_dokko_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DOKKO)
    ev.check_feat(C.FEAT_DOKKO)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_dokko_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOKKO):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DOKKO])


@func()
def finish_dokko_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOKKO):
        ev.use_feat_event(ev.feats[C.FEAT_DOKKO])


@func()
def use_dokko_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DOKKO):
        ev.feats_enable[C.FEAT_DOKKO] = False
        for c in ev.owner.cards:
            if 1 <= c.id <= 60:
                if c.u_type == SWD and c.u_value in (4, 5):
                    c.rewrite_u_value(6)
                if c.b_type == SWD and c.b_value in (4, 5):
                    c.rewrite_b_value(6)


# ------------------
# 如意
# ------------------
@func()
def check_nyoi_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_NYOI)
    ev.check_feat(C.FEAT_NYOI)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_nyoi_feat(ev):
    if ev.feats_enable.get(C.FEAT_NYOI):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_NYOI])


@func()
def finish_nyoi_feat(ev):
    if ev.feats_enable.get(C.FEAT_NYOI):
        ev.use_feat_event(ev.feats[C.FEAT_NYOI])


@func()
def use_nyoi_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_NYOI):
        ev.feats_enable[C.FEAT_NYOI] = False
        for c in ev.owner.cards:
            if 1 <= c.id <= 60:
                if c.u_type == SWD and c.u_value == 6:
                    c.rewrite_u_value(9)
                if c.b_type == SWD and c.b_value == 6:
                    c.rewrite_b_value(9)
        if ev.duel.tmp_damage > 0:
            for c in ev.foe.cards:
                if 1 <= c.id <= 60:
                    if c.u_value > 1:
                        c.rewrite_u_value(c.u_value - 1)
                    if c.b_value > 1:
                        c.rewrite_b_value(c.b_value - 1)


# ------------------
# 金剛
# ------------------
@func()
def check_kongo_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_KONGO)
    ev.check_feat(C.FEAT_KONGO)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_kongo_feat(ev):
    if ev.feats_enable.get(C.FEAT_KONGO):
        if ev.owner.distance == 3:
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_KONGO])


@func()
def finish_kongo_feat(ev):
    if ev.feats_enable.get(C.FEAT_KONGO):
        ev.use_feat_event(ev.feats[C.FEAT_KONGO])


@func()
def use_kongo_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_KONGO):
        if ev.owner.distance == 1:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 8))
        if not ev.instant_kill_guard_q(ev.foe):
            _set_foe_state(ev, C.STATE_STOP, 1, 1)
        ev.feats_enable[C.FEAT_KONGO] = False


# ------------------
# 鯉震
# ------------------
@func()
def check_carp_quake_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CARP_QUAKE)
    ev.check_feat(C.FEAT_CARP_QUAKE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_carp_quake_feat(ev):
    if ev.feats_enable.get(C.FEAT_CARP_QUAKE):
        ev.use_feat_event(ev.feats[C.FEAT_CARP_QUAKE])
        ev.feats_enable[C.FEAT_CARP_QUAKE] = False
        r = ev.rand(Feat.pow(ev.feats[C.FEAT_CARP_QUAKE])) + 1
        _draw_and_deal(ev, ev.foe, r)
        r = ev.rand(Feat.pow(ev.feats[C.FEAT_CARP_QUAKE])) + 1
        _draw_and_deal(ev, ev.owner, r)


# ------------------
# 鯉光
# ------------------
@func()
def check_carp_lightning_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CARP_LIGHTNING)
    ev.check_feat(C.FEAT_CARP_LIGHTNING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_carp_lightning_feat(ev):
    if ev.feats_enable.get(C.FEAT_CARP_LIGHTNING):
        ev.cc.owner.tmp_power += (4 + Feat.pow(ev.feats[C.FEAT_CARP_LIGHTNING]) * 4)


@func()
def finish_carp_lightning_feat(ev):
    if ev.feats_enable.get(C.FEAT_CARP_LIGHTNING):
        ev.use_feat_event(ev.feats[C.FEAT_CARP_LIGHTNING])


@func()
def use_carp_lightning_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_CARP_LIGHTNING):
        ev.feats_enable[C.FEAT_CARP_LIGHTNING] = False
        pw = Feat.pow(ev.feats[C.FEAT_CARP_LIGHTNING])
        max_num = 7
        cnt = 0
        if ev.duel.tmp_damage < 5:
            for c in ev.duel.rng.shuffle(ev.foe.cards):
                if cnt >= max_num:
                    break
                if 1 <= c.id <= 60:
                    rewrite_count = False
                    if c.u_value < 9:
                        tmp = c.u_value + pw
                        c.rewrite_u_value(9 if tmp > 9 else tmp)
                        rewrite_count = True
                    if c.b_value < 9:
                        tmp = c.b_value + pw
                        c.rewrite_b_value(9 if tmp > 9 else tmp)
                        rewrite_count = True
                    if rewrite_count:
                        cnt += 1
        else:
            for c in ev.duel.rng.shuffle(ev.foe.cards):
                if cnt >= max_num:
                    break
                if 1 <= c.id <= 60:
                    rewrite_count = False
                    if c.u_value > 1:
                        tmp = c.u_value - pw
                        c.rewrite_u_value(1 if tmp < 1 else tmp)
                        rewrite_count = True
                    if c.b_value > 1:
                        tmp = c.b_value - pw
                        c.rewrite_b_value(1 if tmp < 1 else tmp)
                        rewrite_count = True
                    if rewrite_count:
                        cnt += 1


# ------------------
# フィールドロック
# ------------------
@func()
def check_field_lock_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_FIELD_LOCK)
    ev.check_feat(C.FEAT_FIELD_LOCK)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_field_lock_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIELD_LOCK):
        ev.owner.set_field_status_event(FIELD_STATUS["AC_LOCK"], 1, 1)
        ev.use_feat_event(ev.feats[C.FEAT_FIELD_LOCK])
        ev.feats_enable[C.FEAT_FIELD_LOCK] = False


# ------------------
# 捕縛
# ------------------
@func()
def check_arrest_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ARREST)
    ev.check_feat(C.FEAT_ARREST)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_arrest_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARREST):
        ev.cc.owner.tmp_power += (Feat.pow(ev.feats[C.FEAT_ARREST]) * ev.owner.distance)


@func()
def finish_arrest_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARREST):
        ev.use_feat_event(ev.feats[C.FEAT_ARREST])


@func()
def use_arrest_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ARREST):
        ev.feats_enable[C.FEAT_ARREST] = False
        duel = ev.duel
        if duel.tmp_damage <= 0 and ev.foe.tmp_power > 0:
            lock_cards_num = duel.tmp_dice_heads_def - duel.tmp_dice_heads_atk
            card_id_list = [c.id for c in ev.foe.cards]
            if lock_cards_num < 1 or len(card_id_list) == 0:
                return
            lock_id_list = duel.rng.shuffle(card_id_list)[:lock_cards_num]
            for id_ in lock_id_list:
                ev.foe.card_lock_event(id_)
