"""Batch 20: chara_card.rb 22193-23223（feat 376-396：蔓縛り〜トラップチェイス）。"""
from ..card import ARW, DEF, SPC, SWD
from .. import db as _db
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C
from . import ext_b20  # noqa: F401  (Deck#get_grave_card_count)

# chara_card.rb 557-558
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True

# chara_card.rb (CharaCardEvent) trap constants — same values as b23.py
TRAP_STATUS_TURN = "turn"
TRAP_STATUS_DISTANCE = "distance"
TRAP_STATUS_VISIBILITY = "visibility"
TRAP_STATUS_POW = "pow"
TRAP_STATUS_STATE = "state"
TRAP_STATE_READY = "ready"


def _t(x):
    return x is not None and x is not False


def _check(ev, feat_no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(pc)


def _pow(ev, feat_no):
    return Feat.pow(ev.feats[feat_no])


def _buff_foe(ev, state, power, turn):
    foe = ev.foe
    buffed = ev.set_state(foe.current_chara_card.status[state], power, turn)
    if _t(buffed):
        st = foe.current_chara_card.status[state]
        ev.on_buff_event(False, foe.current_chara_card_no, state, st[0], st[1])


# ------------------ 蔓縛り
@func()
def check_vine_feat(ev):
    _check(ev, C.FEAT_VINE)


@func()
def use_vine_feat(ev):
    if ev.feats_enable.get(C.FEAT_VINE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_VINE)
        ev.feat_vine_distance = ev.owner.distance


@func()
def finish_vine_feat(ev):
    if ev.feats_enable.get(C.FEAT_VINE):
        ev.use_feat_event(ev.feats[C.FEAT_VINE])


@func()
def use_vine_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_VINE):
        _buff_foe(ev, C.STATE_MOVE_DOWN, 1, 5)


@func()
def finish_vine_feat_turn(ev):
    if ev.feats_enable.get(C.FEAT_VINE):
        ev.feat_vine_distance = None
        ev.feats_enable[C.FEAT_VINE] = False


# ------------------ 吸収
@func()
def check_grape_vine_feat(ev):
    _check(ev, C.FEAT_GRAPE_VINE)


@func()
def use_grape_vine_feat(ev):
    if ev.feats_enable.get(C.FEAT_GRAPE_VINE):
        if _t(ev.feat_vine_distance) and ev.feat_vine_distance == ev.owner.distance:
            ev.cc.owner.tmp_power += _pow(ev, C.FEAT_GRAPE_VINE)
        else:
            ev.off_feat_event(C.FEAT_GRAPE_VINE)
            ev.feats_enable[C.FEAT_GRAPE_VINE] = False


@func()
def use_grape_vine_feat_foe(ev):
    if ev.feats_enable.get(C.FEAT_GRAPE_VINE):
        foe = ev.foe
        foe.tmp_power -= _pow(ev, C.FEAT_GRAPE_VINE)
        if foe.tmp_power < 0:
            foe.tmp_power = 0
        foe.point_rewrite_event()
        ev.use_feat_event(ev.feats[C.FEAT_GRAPE_VINE])


@func()
def use_grape_vine_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GRAPE_VINE):
        ev.feats_enable[C.FEAT_GRAPE_VINE] = False


# ------------------ サンダーストラック
@func()
def check_thunder_struck_feat(ev):
    _check(ev, C.FEAT_THUNDER_STRUCK)


@func()
def use_thunder_struck_feat(ev):
    if ev.feats_enable.get(C.FEAT_THUNDER_STRUCK):
        mod = ev.cc.owner.current_hit_point() * 2
        mod_max = _pow(ev, C.FEAT_THUNDER_STRUCK)
        ev.cc.owner.tmp_power += mod_max if mod > mod_max else mod


@func()
def finish_thunder_struck_feat(ev):
    if ev.feats_enable.get(C.FEAT_THUNDER_STRUCK):
        ev.use_feat_event(ev.feats[C.FEAT_THUNDER_STRUCK])
        ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)


@func()
def finish_thunder_struck_feat_end(ev):
    if ev.feats_enable.get(C.FEAT_THUNDER_STRUCK):
        ev.feats_enable[C.FEAT_THUNDER_STRUCK] = False


# ------------------ ウィーヴワールド
@func()
def check_weave_world_feat(ev):
    _check(ev, C.FEAT_WEAVE_WORLD)


@func()
def use_weave_world_feat(ev):
    if ev.feats_enable.get(C.FEAT_WEAVE_WORLD):
        ev.cc.owner.tmp_power += 5


@func()
def finish_weave_world_feat(ev):
    if ev.feats_enable.get(C.FEAT_WEAVE_WORLD):
        ev.feats_enable[C.FEAT_WEAVE_WORLD] = False
        ev.use_feat_event(ev.feats[C.FEAT_WEAVE_WORLD])
        dmg = ev.cc.owner.get_battle_table_point(ARW) + ev.foe.get_type_point_cards_both_faces(SWD)
        ev.duel.second_entrant().damaged_event(
            ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, int(dmg // _pow(ev, C.FEAT_WEAVE_WORLD))))


# ------------------ コレクション
@func()
def check_collection_feat(ev):
    _check(ev, C.FEAT_COLLECTION)


@func()
def use_collection_feat(ev):
    if ev.feats_enable.get(C.FEAT_COLLECTION):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_COLLECTION)


@func()
def use_collection_feat_deal(ev):
    lst = ev.feat_collection_card_list
    if _t(lst):
        duel = ev.duel
        key = str(duel.turn - 1)
        if duel.turn > 1 and _t(lst.get(key)):
            ev.owner.table = []  # owner.battle_table = []
            deal_list = []
            # Ruby: sort_by{ get_value_max }.reverse_each（sort_by 不保證穩定；此處用穩定排序）
            for c in reversed(sorted(lst[key], key=lambda c: c.get_value_max())):
                if (not duel.deck.exist_q(c)) and c not in ev.foe.cards and c not in ev.owner.cards:
                    deal_list.append(c)
                if len(deal_list) > 1:
                    break
            ev.cc.owner.grave_dealed_event(deal_list)
    ev.init_collection()


def _collect_table(ev):
    if not _t(ev.feat_collection_card_list):
        ev.init_collection()
    key = str(ev.duel.turn)
    keep_list = ev.feat_collection_card_list.get(key)
    if keep_list is None:
        keep_list = []
    for c in list(ev.foe.battle_table()):
        keep_list.append(c)
    ev.feat_collection_card_list[key] = keep_list


@func()
def check_table_collection_feat_move(ev):
    _collect_table(ev)


@func()
def check_table_collection_feat_battle(ev):
    _collect_table(ev)


@func()
def finish_collection_feat(ev):
    if ev.feats_enable.get(C.FEAT_COLLECTION) and _t(ev.owner.initiative):
        ev.use_feat_event(ev.feats[C.FEAT_COLLECTION])


@func()
def check_ending_collection_feat(ev):
    if ev.feats_enable.get(C.FEAT_COLLECTION):
        ev.feats_enable[C.FEAT_COLLECTION] = False
    else:
        ev.init_collection()


@func()
def init_collection(ev):
    ev.feat_collection_card_list = {}


# ------------------ Dリストリクション
@func()
def check_restriction_feat(ev):
    _check(ev, C.FEAT_RESTRICTION)


@func()
def use_restriction_feat(ev):
    if ev.feats_enable.get(C.FEAT_RESTRICTION):
        ev.cc.owner.tmp_power += ev.owner.get_type_table_count(DEF)


@func()
def finish_restriction_feat(ev):
    if ev.feats_enable.get(C.FEAT_RESTRICTION):
        ev.use_feat_event(ev.feats[C.FEAT_RESTRICTION])
        ac_type = SWD if ev.owner.distance == 1 else ARW
        num = int(ev.duel.deck.get_grave_card_count() // 15) + 1
        ev.cc.owner.grave_dealed_event(ev.duel.deck.draw_grave_cards(num, ac_type))
        ev.feats_enable[C.FEAT_RESTRICTION] = False


# ------------------ DABS
@func()
def check_dabs_feat(ev):
    _check(ev, C.FEAT_DABS)


@func()
def use_dabs_feat(ev):
    if ev.feats_enable.get(C.FEAT_DABS):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_DABS)


@func()
def finish_dabs_feat(ev):
    if ev.feats_enable.get(C.FEAT_DABS):
        ev.use_feat_event(ev.feats[C.FEAT_DABS])
        num = int(ev.duel.deck.get_grave_card_count() // 15) + 1
        ev.cc.owner.grave_dealed_event(ev.duel.deck.draw_grave_cards(num, DEF))
        ev.feats_enable[C.FEAT_DABS] = False


# ------------------ VIBRATION
@func()
def check_vibration_feat(ev):
    _check(ev, C.FEAT_VIBRATION)


@func()
def use_vibration_feat(ev):
    if ev.feats_enable.get(C.FEAT_VIBRATION):
        ev.cc.owner.tmp_power += ev.duel.deck.get_grave_card_count(4) * _pow(ev, C.FEAT_VIBRATION)


@func()
def finish_vibration_feat(ev):
    if ev.feats_enable.get(C.FEAT_VIBRATION):
        ev.use_feat_event(ev.feats[C.FEAT_VIBRATION])
        ev.feats_enable[C.FEAT_VIBRATION] = False


# ------------------ Trick or Treat
@func()
def check_tot_feat(ev):
    _check(ev, C.FEAT_TOT)


@func()
def use_tot_feat(ev):
    if ev.feats_enable.get(C.FEAT_TOT):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_TOT)


@func()
def finish_tot_feat(ev):
    if ev.feats_enable.get(C.FEAT_TOT):
        ev.use_feat_event(ev.feats[C.FEAT_TOT])


@func()
def use_tot_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_TOT):
        foe = ev.foe
        discard_max = 2
        discarded_count = 0
        target_ac_type = SWD if ev.owner.distance == 1 else ARW
        aca = ev.duel.rng.shuffle(foe.cards)
        for ac in aca:
            if target_ac_type in ac.get_types():
                discarded_count += ev.discard(foe, ac)
            if discarded_count >= discard_max:
                break
        if discarded_count < discard_max:
            foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, _pow(ev, C.FEAT_TOT)))
            _buff_foe(ev, C.STATE_STONE, 1, 3)
        ev.feats_enable[C.FEAT_TOT] = False


# ------------------ ダックアップル
@func()
def check_duck_apple_feat(ev):
    _check(ev, C.FEAT_DUCK_APPLE, POINT_CHECK_MOVE)


@func()
def finish_duck_apple_feat(ev):
    if ev.feats_enable.get(C.FEAT_DUCK_APPLE):
        ev.use_feat_event(ev.feats[C.FEAT_DUCK_APPLE])
        ev.feats_enable[C.FEAT_DUCK_APPLE] = False
        owner = ev.owner
        target_ac_type = SWD
        type_point = 0
        for ac in owner.cards:
            r = ac.get_exist_value_q(target_ac_type)
            if r:
                type_point += r[1]
        dealed_count = 0
        pw = _pow(ev, C.FEAT_DUCK_APPLE)
        max_deal_count = 6
        if pw == 5:
            max_deal_count += 2
        if pw == 7:
            max_deal_count += 4
        while type_point < pw:
            cards = ev.duel.deck.draw_cards_event(1)
            for c in cards:
                r = c.get_exist_value_q(target_ac_type)
                if r:
                    type_point += r[1]
                owner.dealed_event(c)
            owner.special_dealed_event(cards)
            dealed_count += 1
            if dealed_count >= max_deal_count:
                break


# ------------------ ランページ
@func()
def check_rampage_feat(ev):
    _check(ev, C.FEAT_RAMPAGE)


@func()
def use_rampage_feat(ev):
    pass


@func()
def finish_rampage_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAMPAGE):
        ev.use_feat_event(ev.feats[C.FEAT_RAMPAGE])


RAMPAGE_DAMAGE_SET = [
    list(range(-2, 6)),
    list(range(-1, 6)),
    list(range(1, 9)),
]


@func()
def use_rampage_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RAMPAGE):
        additional_damage = ev.duel.rng.sample(RAMPAGE_DAMAGE_SET[_pow(ev, C.FEAT_RAMPAGE)])
        additional_damage_str = str(additional_damage)
        if ev.cc.status[C.STATE_CONTROL][1] > 0:
            additional_damage += 4
            additional_damage_str = additional_damage_str + "+4"
        ev.owner.special_message_event("EX_THIRTEEN_EYES", additional_damage_str)
        ev.duel.tmp_damage += additional_damage
        if ev.duel.tmp_damage < 0:
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_RAMPAGE] = False


# ------------------ スクラッチファイア
@func()
def check_scratch_fire_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SCRATCH_FIRE)
    if ev.owner.get_battle_table_point(SWD) > 0:
        ev.check_feat(C.FEAT_SCRATCH_FIRE)
    else:
        ev.off_feat_event(C.FEAT_SCRATCH_FIRE)
        ev.feats_enable[C.FEAT_SCRATCH_FIRE] = False
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_scratch_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCRATCH_FIRE):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(SWD)


@func()
def finish_scratch_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCRATCH_FIRE):
        ev.use_feat_event(ev.feats[C.FEAT_SCRATCH_FIRE])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


SCRATCH_FIRE_DAMAGE_SET = [
    list(range(0, 3)),
    list(range(0, 4)),
    list(range(1, 5)),
]


@func()
def use_scratch_fire_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SCRATCH_FIRE):
        additional_damage = ev.duel.rng.sample(SCRATCH_FIRE_DAMAGE_SET[_pow(ev, C.FEAT_SCRATCH_FIRE)])
        ev.duel.tmp_damage += additional_damage
        ev.owner.special_message_event("EX_THIRTEEN_EYES", additional_damage)
        ev.feats_enable[C.FEAT_SCRATCH_FIRE] = False


# ------------------ ブルールーイン
@func()
def check_blue_ruin_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BLUE_RUIN)
    if ev.owner.get_battle_table_point(ARW) > 0:
        ev.check_feat(C.FEAT_BLUE_RUIN)
    else:
        ev.off_feat_event(C.FEAT_BLUE_RUIN)
        ev.feats_enable[C.FEAT_BLUE_RUIN] = False
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_blue_ruin_feat(ev):
    pass


@func()
def finish_blue_ruin_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLUE_RUIN):
        ev.feats_enable[C.FEAT_BLUE_RUIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLUE_RUIN])
        foe = ev.foe
        bullets_num = 0
        if ev.cc.owner.table_point_check(ARW) > 0:
            bullets_num = ev.duel.rng.sample(list(range(1, ev.cc.owner.table_point_check(ARW) + 1)))
        target_indexies = []
        for _ in range(bullets_num):
            hps = [i for i in range(len(foe.hit_points)) if foe.hit_points[i] > 0]
            if len(hps) == 0:
                break
            idx = hps[ev.rand(len(hps))]
            if idx not in target_indexies:
                target_indexies.append(idx)
            ev.attribute_party_damage(foe, idx, 1)
        dark_turn = 5 if _pow(ev, C.FEAT_BLUE_RUIN) > 1 else 4
        for i in target_indexies:
            buffed = ev.set_state(foe.chara_cards[i].status[C.STATE_DARK], 1, dark_turn)
            if _t(buffed):
                st = foe.chara_cards[i].status[C.STATE_DARK]
                ev.on_buff_event(False, i, C.STATE_DARK, st[0], st[1])


# ------------------ サードステップ
@func()
def check_third_step_feat(ev):
    _check(ev, C.FEAT_THIRD_STEP)


@func()
def use_third_step_feat(ev):
    pass


@func()
def use_third_step_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_THIRD_STEP):
        reduced_damage = ev.duel.rng.sample(
            list(range(_pow(ev, C.FEAT_THIRD_STEP), ev.cc.owner.table_point_check(DEF) + 1)))
        reduced_damage_str = "" if reduced_damage is None else str(reduced_damage)
        if ev.cc.status[C.STATE_CONTROL][1] > 0:
            reduced_damage += 3
            reduced_damage_str = reduced_damage_str + "+3"
        ev.owner.special_message_event("THIRD_STEP", reduced_damage_str)
        ev.duel.tmp_damage -= reduced_damage
        if ev.duel.tmp_damage < 0:
            ev.duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_THIRD_STEP] = False


@func()
def finish_third_step_feat(ev):
    if ev.feats_enable.get(C.FEAT_THIRD_STEP):
        ev.use_feat_event(ev.feats[C.FEAT_THIRD_STEP])
        ev.cc.owner.move_action(-1)
        ev.cc.foe.move_action(-1)


# ------------------ メタルシールド
@func()
def check_metal_shield_feat(ev):
    _check(ev, C.FEAT_METAL_SHIELD)


@func()
def use_metal_shield_feat(ev):
    if ev.feats_enable.get(C.FEAT_METAL_SHIELD) and not _t(ev.cc.owner.initiative):
        def_pt = _pow(ev, C.FEAT_METAL_SHIELD) if ev.owner.distance in ev.awcs else 1
        ev.cc.owner.tmp_power += def_pt


@func()
def finish_metal_shield_feat(ev):
    ev.metal_shield_checked = False
    if ev.feats_enable.get(C.FEAT_METAL_SHIELD):
        ev.feats_enable[C.FEAT_METAL_SHIELD] = False
        ev.use_feat_event(ev.feats[C.FEAT_METAL_SHIELD])


# ------------------ 滞留する光波
@func()
def check_magnetic_field_feat(ev):
    _check(ev, C.FEAT_MAGNETIC_FIELD)


@func()
def use_magnetic_field_feat(ev):
    if ev.feats_enable.get(C.FEAT_MAGNETIC_FIELD) and not _t(ev.cc.owner.initiative):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_MAGNETIC_FIELD)


@func()
def finish_magnetic_field_feat(ev):
    if ev.feats_enable.get(C.FEAT_MAGNETIC_FIELD):
        ev.use_feat_event(ev.feats[C.FEAT_MAGNETIC_FIELD])
        ev.set_state(ev.foe.current_chara_card.special_status[C.SPECIAL_STATE_MAGNETIC_FIELD], 1, 1)


@func()
def final_magnetic_field_feat(ev):
    if ev.feats_enable.get(C.FEAT_MAGNETIC_FIELD):
        ev.feats_enable[C.FEAT_MAGNETIC_FIELD] = False


# ------------------ 拒絶の余光
@func()
def check_afterglow_feat(ev):
    _check(ev, C.FEAT_AFTERGLOW)


@func()
def use_afterglow_feat(ev):
    pass


@func()
def use_afterglow_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_AFTERGLOW):
        pt = ev.cc.owner.table_point_check(DEF)
        duel = ev.duel
        if duel.tmp_damage >= pt and duel.tmp_damage <= pt + _pow(ev, C.FEAT_AFTERGLOW):
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.foe, duel.tmp_damage))
            duel.tmp_damage = 0
        ev.feats_enable[C.FEAT_AFTERGLOW] = False


@func()
def finish_afterglow_feat(ev):
    if ev.feats_enable.get(C.FEAT_AFTERGLOW):
        ev.use_feat_event(ev.feats[C.FEAT_AFTERGLOW])


# ------------------ 夕暉の番人
@func()
def check_keeper_feat(ev):
    _check(ev, C.FEAT_KEEPER)


@func()
def use_keeper_feat(ev):
    if ev.feats_enable.get(C.FEAT_KEEPER):
        ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_CONST_COUNTER], ev.owner.table_point_check(SPC), 1)
        ev.use_feat_event(ev.feats[C.FEAT_KEEPER])


@func()
def finish_keeper_feat(ev):
    if ev.feats_enable.get(C.FEAT_KEEPER):
        ev.cc.special_status[C.SPECIAL_STATE_CONST_COUNTER][1] = 0
        ev.feats_enable[C.FEAT_KEEPER] = False


# ------------------ ヒーリングショック
@func()
def check_healing_schock_feat(ev):
    _check(ev, C.FEAT_HEALING_SCHOCK)


@func()
def use_healing_schock_feat(ev):
    pass


@func()
def finish_healing_schock_feat(ev):
    if ev.feats_enable.get(C.FEAT_HEALING_SCHOCK):
        ev.feats_enable[C.FEAT_HEALING_SCHOCK] = False
        ev.use_feat_event(ev.feats[C.FEAT_HEALING_SCHOCK])
        se = ev.duel.second_entrant()
        hps = []
        for i in range(len(se.hit_points)):
            if i != se.current_chara_card_no and se.hit_points[i] > 0:
                hps.append([i, se.hit_points[i]])
        if len(hps) > 0:
            for h in hps:
                se.party_healed_event(h[0], _pow(ev, C.FEAT_HEALING_SCHOCK))
        ev.owner.cards_max = ev.owner.cards_max + 1
        ev.owner.damaged_event(99, IS_NOT_HOSTILE_DAMAGE)
        if ev.owner.hit_point() <= 0:
            ev.foe.sealed_event()


# ------------------ クレイモア
@func()
def check_claymore_feat(ev):
    _check(ev, C.FEAT_CLAYMORE, POINT_CHECK_MOVE)


@func()
def finish_claymore_feat(ev):
    if ev.feats_enable.get(C.FEAT_CLAYMORE):
        ev.feats_enable[C.FEAT_CLAYMORE] = False
        ev.use_feat_event(ev.feats[C.FEAT_CLAYMORE])
        trap_status = {TRAP_STATUS_DISTANCE: 2,
                       TRAP_STATUS_POW: _pow(ev, C.FEAT_CLAYMORE),
                       # Revive 版：陷阱 3 回合後消失（原版 1 回合）
                       TRAP_STATUS_TURN: 3 if _db.USE_REVIVE else 1,
                       TRAP_STATUS_STATE: TRAP_STATE_READY,
                       TRAP_STATUS_VISIBILITY: False}
        ev.set_trap(ev.foe, C.FEAT_CLAYMORE, trap_status)


@func()
def claymore_exploded(ev):
    ev.claymore_exploded_flag = True  # Ruby: @claymore_exploded = true（避免與方法名衝突）


# ------------------ トラップチェイス
@func()
def check_trap_chase_feat(ev):
    _check(ev, C.FEAT_TRAP_CHASE)


CHARACTOR_ID_RAUL = 70


@func()
def use_trap_chase_feat_chain(ev):
    if _db.USE_REVIVE:
        # Revive 版：陷阱發動時，給予先前掛到陷阱上的追加效果（2 點傷害、DEF 下降 2 回合）。
        # 由 b23 的 _revive_claymore 呼叫；不棄自己的手牌。回合數含槍彈反擊的延長。
        st = ev.foe.trap.get(str(C.FEAT_CLAYMORE)) or {}
        fid = st.get("revive_chase")
        if fid and ev.cc.charactor_id == CHARACTOR_ID_RAUL:
            foe = ev.foe
            ev.use_feat_event(fid)
            foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, 2))
            _buff_foe(ev, C.STATE_DEF_DOWN, Feat.pow(fid), 2 + (st.get("revive_ext") or {}).get("revive_chase", 0))
        return
    if ev.cc.charactor_id == CHARACTOR_ID_RAUL and C.FEAT_TRAP_CHASE in ev.get_feat_nos():
        owner, foe = ev.owner, ev.foe
        if len(owner.cards) == 0:
            return
        ev.use_feat_event(ev.feats[C.FEAT_TRAP_CHASE])
        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, 2))
        _buff_foe(ev, C.STATE_DEF_DOWN, _pow(ev, C.FEAT_TRAP_CHASE), 2)
        saca = [c for c in owner.cards if SWD in c.get_types()]
        if len(saca) > 0:
            # Ruby sort_by は非安定（同値時の順序は保証されない）
            ac = sorted(saca, key=lambda c: c.get_value_max(SWD))[0]
        else:
            sh = ev.duel.rng.shuffle(owner.cards)
            ac = sh[0] if sh else None
        if ac is not None:
            ev.discard(owner, ac)


def _revive_trap_turn(ev):
    """Revive 版：對手身上已設置的陷阱（地雷）剩餘回合數；沒有陷阱時為 0。"""
    t = ev.foe.trap.get(str(C.FEAT_CLAYMORE))
    if t and t[TRAP_STATUS_TURN] > 0:
        return t[TRAP_STATUS_TURN]
    return 0


@func()
def use_trap_chase_feat(ev):
    if ev.feats_enable.get(C.FEAT_TRAP_CHASE):
        if _db.USE_REVIVE:
            # Revive 版：ATK+陷阱剩餘回合數×2+(2|3)。pow 留給 DEF 下降量(4/5/5)，基礎值 = min(pow-2, 3)
            ev.cc.owner.tmp_power += _revive_trap_turn(ev) * 2 + min(_pow(ev, C.FEAT_TRAP_CHASE) - 2, 3)
            return
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_TRAP_CHASE)


@func()
def finish_trap_chase_feat(ev):
    if ev.feats_enable.get(C.FEAT_TRAP_CHASE):
        ev.use_feat_event(ev.feats[C.FEAT_TRAP_CHASE])
        if _db.USE_REVIVE:
            # Revive 版：記下此時是否已設置陷阱（追加效果在傷害階段結算）；
            # 提出特殊 1 以上且已設置陷阱時，將陷阱移動至當前距離
            foe = ev.foe
            ev.trap_chase_linked = _revive_trap_turn(ev) > 0
            if ev.trap_chase_linked:
                foe.trap[str(C.FEAT_CLAYMORE)]["revive_chase"] = ev.feats[C.FEAT_TRAP_CHASE]   # 掛到陷阱上，發動時才給予
            if ev.trap_chase_linked and ev.cc.owner.table_point_check(SPC) > 0:
                t = foe.trap[str(C.FEAT_CLAYMORE)]
                if t[TRAP_STATUS_DISTANCE] != ev.owner.distance:
                    t[TRAP_STATUS_DISTANCE] = ev.owner.distance
                    foe.trap_update_event(C.FEAT_CLAYMORE, t[TRAP_STATUS_DISTANCE], t[TRAP_STATUS_TURN],
                                          t[TRAP_STATUS_VISIBILITY])


@func()
def use_trap_chase_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_TRAP_CHASE):
        if _db.USE_REVIVE:
            # Revive 版：不再破壞手牌；已設置陷阱時，給予對手 2 點傷害與「DEF-pow」(2 回合)
            # 追加效果（2 點傷害、DEF 下降）已在 finish 時掛到陷阱上，陷阱發動時由 use_trap_chase_feat_chain 給予
            ev.trap_chase_linked = False
            ev.feats_enable[C.FEAT_TRAP_CHASE] = False
            return
        if ev.duel.tmp_damage > 0:
            aca = ev.duel.rng.shuffle(ev.foe.cards)
            for a in range(ev.duel.tmp_damage):
                if a < len(aca) and _t(aca[a]):
                    ev.discard(ev.foe, aca[a])
        ev.feats_enable[C.FEAT_TRAP_CHASE] = False
