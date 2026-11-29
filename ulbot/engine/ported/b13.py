"""Batch 13: chara_card.rb 14029-15044（feat 207-229：ひみつのお薬〜von541）。"""
from ..chara_card import CharaCard
from ..db import Feat
from ..entrant import DIRECTION_CHARA_CHANGE, POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C
from .. import db as _db

# chara_card.rb 557-558
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _buff_stick(ev):
    ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_STICK,
                     ev.cc.status[C.STATE_STICK][0], ev.cc.status[C.STATE_STICK][1])


# ------------------ ひみつのお薬
@func()
def check_secret_medicine_feat(ev):
    _check(ev, C.FEAT_SECRET_MEDICINE)


@func()
def use_secret_medicine_feat(ev):
    pass


@func()
def finish_secret_medicine_feat(ev):
    if ev.feats_enable.get(C.FEAT_SECRET_MEDICINE):
        ev.feats_enable[C.FEAT_SECRET_MEDICINE] = False
        ev.use_feat_event(ev.feats[C.FEAT_SECRET_MEDICINE])
        se = ev.duel.second_entrant()
        hps = []
        for i in range(len(se.hit_points)):
            if i != se.current_chara_card_no and se.hit_points[i] > 0:
                hps.append([i, se.hit_points[i]])
        heal = _pow(ev, C.FEAT_SECRET_MEDICINE)
        # Revive 版 Ex秘密苦藥(719)：回復 10HP（pow 覆寫），成長狀態時額外回復 3HP
        if _db.USE_REVIVE and ev.feats[C.FEAT_SECRET_MEDICINE] == 719 \
                and ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
            heal += 3
        if len(hps) > 0:
            for h in hps:
                se.party_healed_event(h[0], heal)
        if ev.feats_enable.get(C.FEAT_DELICIOUS_MILK):
            ev.owner.cards_max = ev.owner.cards_max + 1
        ev.owner.damaged_event(99, IS_NOT_HOSTILE_DAMAGE)
        if ev.owner.hit_point() <= 0:
            ev.foe.sealed_event()


# ------------------ 氷の門
@func()
def check_ice_gate_feat(ev):
    _check(ev, C.FEAT_ICE_GATE)


@func()
def use_ice_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_ICE_GATE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_ICE_GATE)


@func()
def finish_ice_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_ICE_GATE):
        ev.feats_enable[C.FEAT_ICE_GATE] = False
        ev.use_feat_event(ev.feats[C.FEAT_ICE_GATE])
        if (ev.foe.current_chara_card.level % 2) == 1 and (ev.duel.turn % 2) == 1:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, _pow(ev, C.FEAT_ICE_GATE)))


# ------------------ 炎の門
@func()
def check_fire_gate_feat(ev):
    _check(ev, C.FEAT_FIRE_GATE)


@func()
def use_fire_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_GATE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_FIRE_GATE)


@func()
def finish_fire_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_GATE):
        ev.feats_enable[C.FEAT_FIRE_GATE] = False
        ev.use_feat_event(ev.feats[C.FEAT_FIRE_GATE])
        if (ev.foe.current_chara_card.level % 2) == 0 and (ev.duel.turn % 2) == 0:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, _pow(ev, C.FEAT_FIRE_GATE)))


# ------------------ 崩れる門
@func()
def check_break_gate_feat(ev):
    _check(ev, C.FEAT_BREAK_GATE)


@func()
def use_break_gate_feat(ev):
    pass


@func()
def finish_break_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_BREAK_GATE):
        ev.feats_enable[C.FEAT_BREAK_GATE] = False
        ev.use_feat_event(ev.feats[C.FEAT_BREAK_GATE])
        mp = ev.rand(4) - 2
        ev.cc.owner.move_action(mp)
        ev.cc.foe.move_action(mp)
        if ev.duel.turn % 5 == 0:
            ev.owner.damaged_event(_pow(ev, C.FEAT_BREAK_GATE), IS_NOT_HOSTILE_DAMAGE)


# ------------------ 叫ぶ門
@func()
def check_shout_of_gate_feat(ev):
    _check(ev, C.FEAT_SHOUT_OF_GATE)


@func()
def use_shout_of_gate_feat(ev):
    pass


@func()
def finish_shout_of_gate_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHOUT_OF_GATE):
        ev.use_feat_event(ev.feats[C.FEAT_SHOUT_OF_GATE])


@func()
def use_shout_of_gate_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SHOUT_OF_GATE):
        if ev.duel.tmp_damage <= 0:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), _pow(ev, C.FEAT_SHOUT_OF_GATE),
                                      C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        ev.feats_enable[C.FEAT_SHOUT_OF_GATE] = False


# ------------------ フュリアスアンガー
@func()
def check_ferreous_anger_feat(ev):
    _check(ev, C.FEAT_FERREOUS_ANGER)


@func()
def use_ferreous_anger_feat(ev):
    if ev.feats_enable.get(C.FEAT_FERREOUS_ANGER):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_FERREOUS_ANGER)
        if _db.USE_REVIVE and ev.cc.status[C.STATE_STICK][1] > 0 and ev.cc.status[C.STATE_STICK][0] == 1:
            ev.cc.owner.tmp_power += 4          # Revive 版：「棍術」攻擊狀態時 ATK 再 +4


@func()
def finish_ferreous_anger_feat(ev):
    if ev.feats_enable.get(C.FEAT_FERREOUS_ANGER):
        pass


@func()
def use_ferreous_anger_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FERREOUS_ANGER):
        ev.use_feat_event(ev.feats[C.FEAT_FERREOUS_ANGER])
        if ev.cc.status[C.STATE_STICK][1] > 0:
            if ev.cc.status[C.STATE_STICK][0] == 1:
                ev.foe.cured_event()
            elif _pow(ev, C.FEAT_FERREOUS_ANGER) == (6 if _db.USE_REVIVE else 10) \
                    and ev.cc.status[C.STATE_STICK][0] == 2:    # Revive 版 Ex 的 pow 是 6
                for i, s in enumerate(ev.cc.status):
                    if s[1] > 0 and i != C.STATE_STICK and i not in CharaCard.IRREMEDIABLE_STATE:
                        s[1] = 0
                        ev.off_buff_event(True, ev.owner.current_chara_card_no, i, s[0])
            ev.change_stick_state()
            _buff_stick(ev)
        ev.feats_enable[C.FEAT_FERREOUS_ANGER] = False


# ------------------ ネームオブチャリティ
@func()
def check_name_of_charity_feat(ev):
    _check(ev, C.FEAT_NAME_OF_CHARITY, POINT_CHECK_MOVE)


@func()
def use_name_of_charity_feat(ev):
    if ev.feats_enable.get(C.FEAT_NAME_OF_CHARITY):
        ev.use_feat_event(ev.feats[C.FEAT_NAME_OF_CHARITY])
        fcc = ev.foe.current_chara_card
        if fcc.kind in (C.CC_KIND_MONSTAR, C.CC_KIND_BOSS_MONSTAR, C.CC_KIND_PROFOUND_BOSS,
                        C.CC_KIND_RARE_MONSTER) or fcc.special_status[C.SPECIAL_STATE_CAT][1] > 0:
            buffed = ev.set_state(fcc.status[C.STATE_SEAL], 1, _pow(ev, C.FEAT_NAME_OF_CHARITY))
            if buffed:
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_SEAL,
                                 fcc.status[C.STATE_SEAL][0], fcc.status[C.STATE_SEAL][1])
        if ev.cc.status[C.STATE_STICK][1] > 0:
            ev.change_stick_state()
            _buff_stick(ev)
        else:
            ev.set_state(ev.cc.status[C.STATE_STICK], 1 + ev.rand(2), 1)
            _buff_stick(ev)
        ev.feats_enable[C.FEAT_NAME_OF_CHARITY] = False


# ------------------ グッドウィル
@func()
def check_good_will_feat(ev):
    _check(ev, C.FEAT_GOOD_WILL)


@func()
def use_good_will_feat(ev):
    if ev.feats_enable.get(C.FEAT_GOOD_WILL):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_GOOD_WILL) + 1


@func()
def finish_good_will_feat(ev):
    if ev.feats_enable.get(C.FEAT_GOOD_WILL):
        ev.feats_enable[C.FEAT_GOOD_WILL] = False
        ev.use_feat_event(ev.feats[C.FEAT_GOOD_WILL])
        if ev.cc.status[C.STATE_STICK][1] > 0:
            if ev.cc.status[C.STATE_STICK][0] == 2:
                heal = _pow(ev, C.FEAT_GOOD_WILL)
                if _db.USE_REVIVE and ev.feats[C.FEAT_GOOD_WILL] == 732:
                    heal = 2                    # Revive 版 Ex祝善之意：DEF+4 不變，回復量 3 -> 2
                ev.owner.healed_event(heal)
            ev.change_stick_state()
            _buff_stick(ev)


# ------------------ グレードベンジェンス
@func()
def check_great_vengeance_feat(ev):
    _check(ev, C.FEAT_GREAT_VENGEANCE)


@func()
def use_great_vengeance_feat(ev):
    if ev.feats_enable.get(C.FEAT_GREAT_VENGEANCE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_GREAT_VENGEANCE)
        # Revive 版 Ex極致復仇(735)：「棍術」攻擊狀態時，攻擊力追加「自身隊伍中死亡角色數 x2」
        if _db.USE_REVIVE and ev.feats[C.FEAT_GREAT_VENGEANCE] == 735 \
                and ev.cc.status[C.STATE_STICK][1] > 0 and ev.cc.status[C.STATE_STICK][0] == 1:
            ev.cc.owner.tmp_power += 2 * sum(1 for h in ev.owner.hit_points if h <= 0)


@func()
def finish_great_vengeance_feat(ev):
    if ev.feats_enable.get(C.FEAT_GREAT_VENGEANCE):
        pass


@func()
def use_great_vengeance_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GREAT_VENGEANCE):
        ev.use_feat_event(ev.feats[C.FEAT_GREAT_VENGEANCE])
        ev.great_vengence_const_damage = 0
        if ev.cc.status[C.STATE_STICK][1] > 0:
            if ev.cc.status[C.STATE_STICK][0] == 1:
                if ev.duel.tmp_damage > 0:
                    ev.great_vengence_const_damage = ev.duel.tmp_damage
            ev.change_stick_state()
            _buff_stick(ev)


@func()
def use_great_vengeance_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_GREAT_VENGEANCE):
        d = ev.great_vengence_const_damage
        if d is not None and d is not False and d > 0:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
        ev.feats_enable[C.FEAT_GREAT_VENGEANCE] = False
        ev.great_vengence_const_damage = 0


# ------------------ 無辜の魂
@func()
def check_innocent_soul_feat(ev):
    _check(ev, C.FEAT_INNOCENT_SOUL, POINT_CHECK_MOVE)


@func()
def finish_innocent_soul_feat(ev):
    if ev.feats_enable.get(C.FEAT_INNOCENT_SOUL):
        ev.use_feat_event(ev.feats[C.FEAT_INNOCENT_SOUL])
        ev.feats_enable[C.FEAT_INNOCENT_SOUL] = False
        if _db.USE_REVIVE and ev.feats[C.FEAT_INNOCENT_SOUL] == 738:
            ev.revive_innocent_soul_turn = ev.duel.turn     # Revive 版 Ex無縫天衣：本回合光彩陸離發動時移動力 +1
        cards = ev.duel.deck.draw_cards_event(_pow(ev, C.FEAT_INNOCENT_SOUL))
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)
        p = _pow(ev, C.FEAT_INNOCENT_SOUL)
        d = 3 if p > 4 else p - 1
        ev.owner.damaged_event(d, IS_NOT_HOSTILE_DAMAGE)


# ------------------ 無謬の行い
@func()
def check_infallible_deed_feat(ev):
    _check(ev, C.FEAT_INFALLIBLE_DEED, POINT_CHECK_MOVE)


@func()
def use_infallible_deed_feat(ev):
    if ev.feats_enable.get(C.FEAT_INFALLIBLE_DEED):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_INFALLIBLE_DEED)
        if _db.USE_REVIVE and getattr(ev, "revive_innocent_soul_turn", None) == ev.duel.turn:
            ev.cc.owner.tmp_power += 1          # Revive 版 Ex無縫天衣：光彩陸離發動時，移動力+1


@func()
def finish_infallible_deed_feat(ev):
    if ev.feats_enable.get(C.FEAT_INFALLIBLE_DEED):
        if ev.owner.move_point > ev.foe.move_point:
            ev.foe.set_direction(DIRECTION_CHARA_CHANGE)


@func()
def finish_effect_infallible_deed_feat(ev):
    if ev.feats_enable.get(C.FEAT_INFALLIBLE_DEED):
        ev.use_feat_event(ev.feats[C.FEAT_INFALLIBLE_DEED])


@func()
def finish_chara_change_infallible_deed_feat(ev):
    ev.foe.chara_change_index = None
    ev.foe.chara_change_force = None


@func()
def finish_change_infallible_deed_feat(ev):
    if ev.feats_enable.get(C.FEAT_INFALLIBLE_DEED):
        if ev.owner.move_point > ev.foe.move_point:
            hps = []
            for i in range(len(ev.foe.hit_points)):
                if ev.foe.hit_points[i] > 0:
                    hps.append([i, ev.foe.hit_points[i]])
            # Ruby Array#sort（不穩定 quicksort）；同值時順序可能與 Python 不同
            ev.foe.chara_change_index = sorted(hps, key=lambda a: a[1])[0][0]
            ev.foe.chara_change_force = True
    ev.feats_enable[C.FEAT_INFALLIBLE_DEED] = False


@func()
def finish_turn_infallible_deed_feat(ev):
    if ev.feats_enable.get(C.FEAT_INFALLIBLE_DEED):
        ev.feats_enable[C.FEAT_INFALLIBLE_DEED] = False


# ------------------ 無為の運命
@func()
def check_idle_fate_feat(ev):
    _check(ev, C.FEAT_IDLE_FATE)


@func()
def use_idle_fate_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_FATE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_IDLE_FATE)


@func()
def finish_idle_fate_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_FATE):
        ev.use_feat_event(ev.feats[C.FEAT_IDLE_FATE])


@func()
def use_idle_fate_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_FATE):
        if ev.duel.tmp_damage >= ev.foe.hit_point():
            ev.foe.cards_max = ev.foe.cards_max - 1
        ev.feats_enable[C.FEAT_IDLE_FATE] = False


# ------------------ 無念の裁き
@func()
def check_regrettable_judgment_feat(ev):
    _check(ev, C.FEAT_REGRETTABLE_JUDGMENT)


@func()
def use_regrettable_judgment_feat(ev):
    pass


@func()
def finish_regrettable_judgment_feat(ev):
    if ev.feats_enable.get(C.FEAT_REGRETTABLE_JUDGMENT):
        ev.use_feat_event(ev.feats[C.FEAT_REGRETTABLE_JUDGMENT])


@func()
def use_regrettable_judgment_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_REGRETTABLE_JUDGMENT):
        if ev.duel.tmp_damage >= ev.cc.owner.hit_point():
            fe = ev.duel.first_entrant()
            d = ev.attribute_damage(C.ATTRIBUTE_DEATH, fe)
            fe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_SPECIAL_COUNTER, fe, d))
    ev.feats_enable[C.FEAT_REGRETTABLE_JUDGMENT] = False


# ------------------ 罪業の蠢き
@func()
def check_sin_wriggle_feat(ev):
    _check(ev, C.FEAT_SIN_WRIGGLE)


@func()
def use_sin_wriggle_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIN_WRIGGLE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_SIN_WRIGGLE)


@func()
def finish_sin_wriggle_feat(ev):
    if ev.feats_enable.get(C.FEAT_SIN_WRIGGLE):
        ev.use_feat_event(ev.feats[C.FEAT_SIN_WRIGGLE])


@func()
def use_sin_wriggle_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SIN_WRIGGLE):
        if ev.duel.tmp_damage > 0:
            ev.duel.get_event_deck(ev.foe).replace_event_cards(C.USELESS_EVENT_CARD_ID, ev.duel.tmp_damage)
        ev.feats_enable[C.FEAT_SIN_WRIGGLE] = False


# ------------------ 懶惰の呻き
@func()
def check_idle_groan_feat(ev):
    _check(ev, C.FEAT_IDLE_GROAN)


@func()
def use_idle_groan_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_GROAN):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_IDLE_GROAN)


@func()
def finish_idle_groan_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_GROAN):
        ev.use_feat_event(ev.feats[C.FEAT_IDLE_GROAN])


@func()
def use_idle_groan_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_GROAN):
        power = 7 if _pow(ev, C.FEAT_IDLE_GROAN) == 10 else 5
        fcc = ev.foe.current_chara_card
        st = C.STATE_ATK_DOWN if (ev.duel.deck.size() % 2) == 1 else C.STATE_DEF_DOWN
        buffed = ev.set_state(fcc.status[st], power, 3)
        if buffed:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, st, fcc.status[st][0], fcc.status[st][1])
        ev.feats_enable[C.FEAT_IDLE_GROAN] = False


@func()
def finish_turn_idle_groan_feat(ev):
    if ev.feats_enable.get(C.FEAT_IDLE_GROAN):
        ev.feats_enable[C.FEAT_IDLE_GROAN] = False


# ------------------ 汚濁の囁き
@func()
def check_contamination_sorrow_feat(ev):
    _check(ev, C.FEAT_CONTAMINATION_SORROW, POINT_CHECK_MOVE)


@func()
def finish_contamination_sorrow_feat(ev):
    if ev.feats_enable.get(C.FEAT_CONTAMINATION_SORROW):
        ev.feats_enable[C.FEAT_CONTAMINATION_SORROW] = False
        ev.use_feat_event(ev.feats[C.FEAT_CONTAMINATION_SORROW])
        num = (abs(len(ev.owner.cards) - len(ev.foe.cards)) + 1) // 2
        cards_num_before = len(ev.foe.cards)
        if len(ev.owner.cards) < len(ev.foe.cards):
            for _ in range(num):
                ev.steal_deal(ev.foe.cards[ev.rand(len(ev.foe.cards))])
        elif len(ev.owner.cards) > len(ev.foe.cards):
            for _ in range(num):
                ev.foe.current_chara_card.steal_deal(ev.owner.cards[ev.rand(len(ev.owner.cards))])
        if cards_num_before != len(ev.foe.cards):
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, num))


# ------------------ 蹉跌の犇めき
@func()
def check_failure_groan_feat(ev):
    _check(ev, C.FEAT_FAILURE_GROAN)


@func()
def use_failure_groan_feat(ev):
    pass


@func()
def finish_failure_groan_feat(ev):
    if ev.feats_enable.get(C.FEAT_FAILURE_GROAN):
        ev.feats_enable[C.FEAT_FAILURE_GROAN] = False
        ev.use_feat_event(ev.feats[C.FEAT_FAILURE_GROAN])
        dmg = _pow(ev, C.FEAT_FAILURE_GROAN) - ev.duel.deck.size()
        if dmg > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))


# ------------------ 大聖堂
@func()
def check_cathedral_feat(ev):
    _check(ev, C.FEAT_CATHEDRAL)


@func()
def use_cathedral_feat(ev):
    if ev.feats_enable.get(C.FEAT_CATHEDRAL):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CATHEDRAL)


@func()
def finish_cathedral_feat(ev):
    if ev.feats_enable.get(C.FEAT_CATHEDRAL):
        ev.feats_enable[C.FEAT_CATHEDRAL] = False
        ev.use_feat_event(ev.feats[C.FEAT_CATHEDRAL])
        rec_damage = ev.duel.tmp_damage
        rec_dice_heads_atk = ev.duel.tmp_dice_heads_atk
        ev.foe.dice_roll_event(ev.duel.battle_result())
        if ev.duel.tmp_damage > rec_damage:
            ev.duel.tmp_damage = rec_damage
            ev.duel.tmp_dice_heads_atk = rec_dice_heads_atk


# ------------------ 冬の夢
@func()
def check_winter_dream_feat(ev):
    _check(ev, C.FEAT_WINTER_DREAM)


@func()
def use_winter_dream_feat(ev):
    if ev.feats_enable.get(C.FEAT_WINTER_DREAM):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_WINTER_DREAM)


@func()
def finish_winter_dream_feat(ev):
    if ev.feats_enable.get(C.FEAT_WINTER_DREAM):
        ev.use_feat_event(ev.feats[C.FEAT_WINTER_DREAM])


@func()
def use_winter_dream_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_WINTER_DREAM):
        replace_num = 3 if _pow(ev, C.FEAT_WINTER_DREAM) == 10 else 2
        ev.duel.get_event_deck(ev.owner).replace_event_cards(C.S5A5_EVENT_CARD_ID, replace_num)
        ev.feats_enable[C.FEAT_WINTER_DREAM] = False


# ------------------ 夜はやさし
@func()
def check_tender_night_feat(ev):
    _check(ev, C.FEAT_TENDER_NIGHT, POINT_CHECK_MOVE)


@func()
def finish_tender_night_feat(ev):
    if ev.feats_enable.get(C.FEAT_TENDER_NIGHT):
        ev.use_feat_event(ev.feats[C.FEAT_TENDER_NIGHT])
        ev.feats_enable[C.FEAT_TENDER_NIGHT] = False
        replace_num = 3 if _pow(ev, C.FEAT_TENDER_NIGHT) == 2 else 1
        ev.duel.get_event_deck(ev.owner).replace_event_cards(C.HP5_EVENT_CARD_ID, replace_num)
        ev.owner.healed_event(1)


# ------------------ しあわせの理由
@func()
def check_fortunate_reason_feat(ev):
    _check(ev, C.FEAT_FORTUNATE_REASON, POINT_CHECK_MOVE)


@func()
def finish_fortunate_reason_feat(ev):
    if ev.feats_enable.get(C.FEAT_FORTUNATE_REASON):
        ev.use_feat_event(ev.feats[C.FEAT_FORTUNATE_REASON])
        ev.feats_enable[C.FEAT_FORTUNATE_REASON] = False
        ev.duel.get_event_deck(ev.owner).replace_event_cards(C.CHANCE5_EVENT_CARD_ID, _pow(ev, C.FEAT_FORTUNATE_REASON))
        # Revive 版 Ex幸福的理由(771)：手牌上限 4 張以上時才減 1（張數 3 由 pow 覆寫）
        line = 4 if _db.USE_REVIVE and ev.feats[C.FEAT_FORTUNATE_REASON] == 771 else 2
        if ev.owner.cards_max >= line:
            ev.owner.cards_max = ev.owner.cards_max - 1


# ------------------ RudNum
@func()
def check_rud_num_feat(ev):
    _check(ev, C.FEAT_RUD_NUM)


@func()
def use_rud_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_RUD_NUM):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_RUD_NUM)


@func()
def finish_rud_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_RUD_NUM):
        ev.feats_enable[C.FEAT_RUD_NUM] = False
        ev.use_feat_event(ev.feats[C.FEAT_RUD_NUM])
        ev.cc.owner.move_action(2)
        ev.cc.foe.move_action(2)


# ------------------ von541
@func()
def check_von_num_feat(ev):
    _check(ev, C.FEAT_VON_NUM)


@func()
def use_von_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_VON_NUM):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_VON_NUM)


@func()
def finish_von_num_feat(ev):
    if ev.feats_enable.get(C.FEAT_VON_NUM):
        ev.use_feat_event(ev.feats[C.FEAT_VON_NUM])


@func()
def use_von_num_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_VON_NUM):
        damage_line = 8 if _pow(ev, C.FEAT_VON_NUM) == 6 else 10
        if ev.duel.tmp_damage >= damage_line:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.foe, ev.duel.tmp_damage))
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_VON_NUM] = False
