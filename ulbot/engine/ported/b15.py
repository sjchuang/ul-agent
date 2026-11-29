"""Batch 15: chara_card.rb 16175-17355.

Feats 260-278: 怒りの一撃(復活) / ヴォリッションディフレクト / 影撃ち(復活) / 嚇灼の尾 / 震歩 /
ドレナージ / やさしい微笑み / 血統汚染 / つめたい視線 / 奸侫の鉄槌 / 不善なる信仰 / 曲悪の安寧 /
オーバードライブ / 見えざる白群の鼬 / 暗黒の渦(復活) / 因果の扉 / アラーネウム / アルウス /
パピリオサルタンス
"""
from __future__ import annotations

from .. import db
from .. import db as _db
from ..card import DEF, SPC, SWD
from ..db import Feat
from ..entrant import (DIRECTION_BACKWARD, DIRECTION_FORWARD, DIRECTION_PEND, POINT_CHECK_BATTLE,
                       POINT_CHECK_MOVE)
from ..events import Rule, func
from ..generated import consts as C
from . import ext_b15  # noqa: F401  (CharaCard.deck_cost)

# Entrant::TABLE_BATTLE (rule/entrant.rb)
TABLE_BATTLE = 2

# trap constants (chara_card.rb; same values as b23)
TRAP_KEEP_TURN = 3
TRAP_STATUS_TURN = "turn"
TRAP_STATUS_DISTANCE = "distance"
TRAP_STATUS_VISIBILITY = "visibility"
TRAP_STATUS_POW = "pow"
TRAP_STATUS_STATE = "state"
TRAP_STATE_WAIT = "wait"
TRAP_STATE_READY = "ready"


def _t(x):
    return x is not None and x is not False


def _check(ev, feat_no, point):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(point)


# ------------------ 怒りの一撃(復活) 260
@func()
def check_anger_r_feat(ev):
    _check(ev, C.FEAT_ANGER_R, POINT_CHECK_BATTLE)


@func()
def use_anger_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_R):
        mod = (ev.cc.hp - ev.cc.owner.current_hit_point()) * 2 + Feat.pow(ev.feats[C.FEAT_ANGER_R])
        mod_max = 99
        ev.cc.owner.tmp_power += mod_max if mod > mod_max else mod


@func()
def finish_anger_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_ANGER_R):
        ev.feats_enable[C.FEAT_ANGER_R] = False
        ev.use_feat_event(ev.feats[C.FEAT_ANGER_R])


# ------------------ ヴォリッションディフレクト 261
@func()
def check_volition_deflect_feat(ev):
    _check(ev, C.FEAT_VOLITION_DEFLECT, POINT_CHECK_BATTLE)


@func()
def use_volition_deflect_feat(ev):
    if ev.feats_enable.get(C.FEAT_VOLITION_DEFLECT):
        ev.owner.const_damage_guard = True
        ev.use_feat_event(ev.feats[C.FEAT_VOLITION_DEFLECT])


@func()
def use_volition_deflect_feat_damage(ev, d):
    rand_num = ev.rand(100)
    if rand_num < 33:
        ev.owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.owner, d))


@func()
def finish_volition_deflect_feat(ev):
    if ev.feats_enable.get(C.FEAT_VOLITION_DEFLECT):
        ev.owner.const_damage_guard = False
        ev.feats_enable[C.FEAT_VOLITION_DEFLECT] = False


# ------------------ 影撃ち(復活) 262
@func()
def check_shadow_shot_r_feat(ev):
    _check(ev, C.FEAT_SHAROW_SHOT_R, POINT_CHECK_BATTLE)


@func()
def use_shadow_shot_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHAROW_SHOT_R):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SHAROW_SHOT_R]) * ev.cc.owner.distance


@func()
def finish_shadow_shot_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHAROW_SHOT_R):
        ev.use_feat_event(ev.feats[C.FEAT_SHAROW_SHOT_R])


@func()
def use_shadow_shot_r_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SHAROW_SHOT_R):
        if ev.duel.tmp_damage > 0:
            fcc = ev.foe.current_chara_card
            buffed = ev.set_state(fcc.status[C.STATE_PARALYSIS], 1, 3)
            if _t(buffed):
                ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_PARALYSIS,
                                 fcc.status[C.STATE_PARALYSIS][0], fcc.status[C.STATE_PARALYSIS][1])
        ev.feats_enable[C.FEAT_SHAROW_SHOT_R] = False


# ------------------ 嚇灼の尾 263
@func()
def check_burning_tail_feat(ev):
    _check(ev, C.FEAT_BURNING_TAIL, POINT_CHECK_BATTLE)


@func()
def use_burning_tail_feat(ev):
    if ev.feats_enable.get(C.FEAT_BURNING_TAIL):
        ev.burning_tail_mode_pow = ev.cc.owner.greater_check_of_type(SWD, 1)


@func()
def finish_burning_tail_feat(ev):
    if ev.feats_enable.get(C.FEAT_BURNING_TAIL):
        ev.use_feat_event(ev.feats[C.FEAT_BURNING_TAIL])
        foe = ev.foe
        if len(foe.battle_table()) > 0:
            ids = []
            feats_nums = []
            feats_index_sums = []
            powers = []
            attack_phase_feats = []

            for fid in foe.current_chara_card.get_feat_ids():
                cap = db.get("Feats", fid).caption or ""
                if "[攻撃:" in cap:
                    attack_phase_feats.append(Feat.feat_no(fid))

            for c in list(foe.battle_table()):
                foe.battle_card_rotate_silence(c.id, not c.up_q())
                for f in attack_phase_feats:
                    foe.reset_feat_on_cards(f)
                    foe.current_chara_card.check_feat_bg(f)
                foe.point_check_silence(POINT_CHECK_BATTLE)
                now_on_feats = foe.current_chara_card.get_enable_feats()

                ids.append(c.id)
                feats_nums.append(len(now_on_feats))

                feats_index_sum_tmp = 0
                for key in now_on_feats:
                    for i, a in enumerate(attack_phase_feats):
                        if a == int(key):
                            feats_index_sum_tmp += i
                feats_index_sums.append(feats_index_sum_tmp)

                powers.append(foe.tmp_power)

                foe.battle_card_rotate_silence(c.id, not c.up_q())

            if _t(ev.burning_tail_mode_pow):
                selection_guideline = [powers, feats_nums, feats_index_sums]
            else:
                selection_guideline = [feats_nums, feats_index_sums, powers]

            selected_cards = ev.get_min_values(selection_guideline[0])
            i = 1
            while len(selected_cards) > 1 and i < 3:
                guideline_tmp = [selection_guideline[i][idx] for idx in selected_cards]
                guideline_tmp = ev.get_min_values(guideline_tmp)
                selected_cards = [selected_cards[j] for j in guideline_tmp]
                i += 1

            selected_card_index = selected_cards[ev.rand(len(selected_cards))]
            for a in foe.battle_table():
                if a.id == ids[selected_card_index]:
                    foe.event_card_rotate_action(a.id, TABLE_BATTLE, 0, not a.up_q())
                    break

            now_on_feats = foe.current_chara_card.get_enable_feats()
            for f in attack_phase_feats:
                if f not in now_on_feats:
                    foe.current_chara_card.off_feat_event(f)

        ev.feats_enable[C.FEAT_BURNING_TAIL] = False


@func()
def get_min_values(ev, a):
    min_val = min(a) if a else None
    return [i for i, c in enumerate(a) if c == min_val]


# ------------------ 震歩 264
@func()
def check_quake_walk_feat(ev):
    _check(ev, C.FEAT_QUAKE_WALK, POINT_CHECK_MOVE)


@func()
def finish_quake_walk_feat(ev):
    if ev.feats_enable.get(C.FEAT_QUAKE_WALK):
        ev.use_feat_event(ev.feats[C.FEAT_QUAKE_WALK])
        ev.feats_enable[C.FEAT_QUAKE_WALK] = False
        d = ev.foe.get_direction()
        if d == DIRECTION_FORWARD or d == DIRECTION_BACKWARD:
            ev.foe.set_direction(DIRECTION_PEND)


# ------------------ ドレナージ 265
@func()
def check_drainage_feat(ev):
    _check(ev, C.FEAT_DRAINAGE, POINT_CHECK_BATTLE)


@func()
def use_drainage_feat(ev):
    if ev.feats_enable.get(C.FEAT_DRAINAGE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DRAINAGE])


@func()
def finish_drainage_feat(ev):
    if ev.feats_enable.get(C.FEAT_DRAINAGE):
        ev.use_feat_event(ev.feats[C.FEAT_DRAINAGE])


@func()
def use_drainage_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DRAINAGE):
        ev.use_feat_event(ev.feats[C.FEAT_DRAINAGE])
        os_ = ev.cc.owner.current_chara_card.status
        if os_ is not None:
            for i in range(len(os_)):
                if os_[i][1] > 0:
                    if i != C.STATE_STATE_DOWN and i != C.STATE_CURSE:
                        fs = ev.foe.current_chara_card.status
                        fs[i][0] = os_[i][0]
                        fs[i][1] = os_[i][1]
                        ev.on_buff_event(False, ev.foe.current_chara_card_no, i, fs[i][0], fs[i][1])
        ev.cc.owner.cured_event()


@func()
def use_drainage_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_DRAINAGE):
        ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), 1, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        ev.feats_enable[C.FEAT_DRAINAGE] = False


# ------------------ やさしい微笑み 266
@func()
def check_smile_feat(ev):
    _check(ev, C.FEAT_SMILE, POINT_CHECK_BATTLE)


@func()
def use_smile_feat(ev):
    if ev.feats_enable.get(C.FEAT_SMILE):
        ev.cc.owner.tmp_power = 0


@func()
def finish_smile_feat(ev):
    if ev.feats_enable.get(C.FEAT_SMILE):
        ev.use_feat_event(ev.feats[C.FEAT_SMILE])


@func()
def use_smile_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SMILE):
        ev.feats_enable[C.FEAT_SMILE] = False
        ev.foe.healed_event(Feat.pow(ev.feats[C.FEAT_SMILE]))


# ------------------ 血統汚染 267
@func()
def check_blutkontamina_feat(ev):
    _check(ev, C.FEAT_BLUTKONTAMINA, POINT_CHECK_BATTLE)


@func()
def use_blutkontamina_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLUTKONTAMINA):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BLUTKONTAMINA])


@func()
def finish_blutkontamina_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLUTKONTAMINA):
        ev.use_feat_event(ev.feats[C.FEAT_BLUTKONTAMINA])


@func()
def use_blutkontamina_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_BLUTKONTAMINA):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            st = foe.current_chara_card.status[C.STATE_DEAD_COUNT]
            if st[1] == 0:
                buffed = ev.set_state(st, 1, 5)
                if _t(buffed):
                    ev.on_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT, st[0], st[1])
            else:
                if st[1] <= 2:
                    ev.off_buff_event(False, foe.current_chara_card_no, C.STATE_DEAD_COUNT, st[0])
                    st[1] = 0
                    foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
                else:
                    st[1] -= 2
                    ev.update_buff_event(False, C.STATE_DEAD_COUNT, st[0])
        ev.feats_enable[C.FEAT_BLUTKONTAMINA] = False


# ------------------ つめたい視線 268
@func()
def check_cold_eyes_feat(ev):
    _check(ev, C.FEAT_COLD_EYES, POINT_CHECK_BATTLE)


@func()
def finish_cold_eyes_feat(ev):
    if ev.feats_enable.get(C.FEAT_COLD_EYES):
        ev.use_feat_event(ev.feats[C.FEAT_COLD_EYES])


@func()
def use_cold_eyes_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_COLD_EYES):
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.foe))
        ev.feats_enable[C.FEAT_COLD_EYES] = False


# ------------------ 奸侫の鉄槌 269
@func()
def check_feat1_feat(ev):
    _check(ev, C.FEAT_FEAT1, POINT_CHECK_BATTLE)


@func()
def use_feat1_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT1):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FEAT1])
        if ev.feats_enable.get(C.FEAT_FEAT4):
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FEAT1])


@func()
def finish_feat1_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT1):
        ev.use_feat_event(ev.feats[C.FEAT_FEAT1])
        reduce_num = 2 if ev.feats_enable.get(C.FEAT_FEAT4) else 1
        foe = ev.foe
        min_turn = 1 if foe.current_chara_card.kind == C.CC_KIND_PROFOUND_BOSS else 0
        for i in range(len(foe.current_chara_card.status)):
            reduce_count = 0
            while foe.current_chara_card.status[i][1] > min_turn and reduce_count < reduce_num:
                foe.current_chara_card.status[i][1] -= 1
                ev.update_buff_event(False, i, foe.current_chara_card.status[i][0])
                if foe.current_chara_card.status[i][1] == 0:
                    ev.off_buff_event(False, foe.current_chara_card_no, i, foe.current_chara_card.status[i][0])
                    if i == C.STATE_DEAD_COUNT or i == C.STATE_CONTROL:
                        foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
                reduce_count += 1


def _bless_up(ev, set_turn_fn):
    s = ev.cc.status[C.STATE_BLESS]
    if s[1] > 0:
        s[1] += ev.rand(3)
        if s[1] > C.BLESS_MAX:
            s[1] = C.BLESS_MAX
    else:
        ev.set_state(s, 1, set_turn_fn())
    ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BLESS, s[0], s[1])


@func()
def use_feat1_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FEAT1):
        if ev.duel.tmp_damage > 0 and ev.feats_enable.get(C.FEAT_FEAT4):
            _bless_up(ev, lambda: 1)
        if ev.feats_enable.get(C.FEAT_FEAT4):
            ev.cool_down_feat4_feat()
        ev.feats_enable[C.FEAT_FEAT1] = False


# ------------------ 不善なる信仰 270
@func()
def check_feat2_feat(ev):
    _check(ev, C.FEAT_FEAT2, POINT_CHECK_BATTLE)


@func()
def use_feat2_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT2):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FEAT2])


@func()
def finish_feat2_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT2):
        ev.use_feat_event(ev.feats[C.FEAT_FEAT2])
        pw = Feat.pow(ev.feats[C.FEAT_FEAT2])
        filtering = [2 if ev.feats_enable.get(C.FEAT_FEAT4) else pw]
        if ev.feats_enable.get(C.FEAT_FEAT4) and pw == 2:
            filtering.append(3)
        if any(ev.duel.tmp_damage % div == 0 for div in filtering):
            ev.duel.tmp_damage = 0


@func()
def use_feat2_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_FEAT2):
        if ev.duel.tmp_damage <= 0 and ev.owner.current_chara_card.deck_cost > 20 \
                and ev.feats_enable.get(C.FEAT_FEAT4):
            _bless_up(ev, lambda: ev.rand(3))
        if ev.feats_enable.get(C.FEAT_FEAT4):
            ev.cool_down_feat4_feat()
        ev.feats_enable[C.FEAT_FEAT2] = False


# ------------------ 曲悪の安寧 271
# Revive 版：Ex曲惡的安寧（911）超載時的「臨界」-1 改成「防禦失敗時」才扣。
# 原版規則表沒有 damage_phase 的 hook，USE_REVIVE 時在 check 內動態掛上（做法同 b08 操偶師）。
_REVIVE_FEAT3_EX_IDS = (911,)
_REVIVE_FEAT3_DAMAGE_RULE = Rule("use_feat3_feat_revive_damage_event", "use_feat3_feat_revive_damage",
                                 "before", "duel", "damage_phase", 0, [[("self", "use_end?")]])


def _feat3_bless_down(ev):
    s = ev.cc.status[C.STATE_BLESS]
    if s[1] > 0:
        s[1] -= 1
        if s[1] == 0:
            ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BLESS, s[0])
        else:
            ev.update_buff_event(True, C.STATE_BLESS, s[0])


@func()
def use_feat3_feat_revive_damage(ev):
    if _db.USE_REVIVE and _t(ev.feat3_revive_pending):
        ev.feat3_revive_pending = False
        if ev.duel.tmp_damage > 0:          # 防禦失敗
            _feat3_bless_down(ev)


@func()
def check_feat3_feat(ev):
    if _db.USE_REVIVE and ev.feats.get(C.FEAT_FEAT3) in _REVIVE_FEAT3_EX_IDS:
        _REVIVE_FEAT3_DAMAGE_RULE.register(ev)
    _check(ev, C.FEAT_FEAT3, POINT_CHECK_BATTLE)


@func()
def use_feat3_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT3):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_FEAT3])


@func()
def finish_feat3_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT3):
        ev.use_feat_event(ev.feats[C.FEAT_FEAT3])
        if ev.feats_enable.get(C.FEAT_FEAT4):
            owner = ev.cc.owner
            for i in range(len(owner.hit_points)):
                if owner.hit_points[i] > 0:
                    owner.party_healed_event(i, 2)
            if _db.USE_REVIVE and ev.feats[C.FEAT_FEAT3] in _REVIVE_FEAT3_EX_IDS:
                ev.feat3_revive_pending = True      # 「臨界」-1 延到 damage_phase，防禦失敗才扣
            else:
                s = ev.cc.status[C.STATE_BLESS]
                if s[1] > 0:
                    s[1] -= 1
                    if s[1] == 0:
                        ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BLESS, s[0])
                    else:
                        ev.update_buff_event(True, C.STATE_BLESS, s[0])
            ev.cool_down_feat4_feat()
        else:
            ev.cc.owner.healed_event(2)
        ev.feats_enable[C.FEAT_FEAT3] = False


# ------------------ オーバードライブ 272
@func()
def check_feat4_feat(ev):
    _check(ev, C.FEAT_FEAT4, POINT_CHECK_MOVE)


@func()
def use_feat4_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT4):
        ev.over_drive = True
        ev.over_drive_five = False
        ev.use_feat_event(ev.feats[C.FEAT_FEAT4])
        ev.on_feat_event(C.FEAT_FEAT4)
        s = ev.cc.status[C.STATE_BLESS]
        if s[1] > 0:
            if s[1] == C.BLESS_MAX:
                ev.over_drive_five = True
                seal = ev.cc.status[C.STATE_SEAL]
                ev.set_state(seal, 1, 1)
                ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_SEAL, seal[0], seal[1])
                return
            else:
                s[1] += Feat.pow(ev.feats[C.FEAT_FEAT4])
                if s[1] > C.BLESS_MAX:
                    s[1] = C.BLESS_MAX
                ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BLESS, s[0], s[1])
        else:
            ev.set_state(s, 1, 1)
            ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BLESS, s[0], s[1])


@func()
def check_bp_feat4_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT4) and ev.cc and ev.cc.index == ev.owner.current_chara_card_no \
            and _t(ev.over_drive_five):
        ev.owner.tmp_power *= 2


@func()
def finish_change_feat4_feat(ev):
    if _t(ev.over_drive):
        ev.feats_enable[C.FEAT_FEAT4] = True
        ev.on_feat_event(C.FEAT_FEAT4)
        ev.over_drive = False


@func()
def finish_feat4_feat(ev):
    if ev.feats_enable.get(C.FEAT_FEAT4):
        ev.cool_down_feat4_feat()
        if _t(ev.over_drive_five):
            ev.owner.cured_event()
        ev.over_drive_five = False
        ev.over_drive = False


@func()
def start_feat4_feat(ev):
    ev.over_drive_five = False
    ev.over_drive = False


@func()
def cool_down_feat4_feat(ev):
    ev.off_feat_event(C.FEAT_FEAT4)
    ev.over_drive = False
    ev.feats_enable[C.FEAT_FEAT4] = False


# ------------------ 見えざる白群の鼬 273
@func()
def check_weasel_feat(ev):
    _check(ev, C.FEAT_WEASEL, POINT_CHECK_BATTLE)


@func()
def use_weasel_feat(ev):
    if ev.feats_enable.get(C.FEAT_WEASEL):
        ev.cc.owner.tmp_power += 2


@func()
def use_weasel_feat_deal(ev):
    lst = ev.feat_weasel_deff_card_list
    if _t(lst):
        key = str(ev.duel.turn - 1)
        if ev.duel.turn > 1 and _t(lst.get(key)):
            ev.owner.table = []  # owner.battle_table = []
            deal_list = []
            for c in lst[key]:
                if not ev.duel.deck.exist_q(c) and c not in ev.foe.cards and c not in ev.owner.cards:
                    deal_list.append(c)
            ev.cc.owner.grave_dealed_event(deal_list)
    ev.init_weasel()


def _weasel_keep_table(ev):
    if not _t(ev.feat_weasel_deff_card_list):
        ev.init_weasel()
    key = str(ev.duel.turn)
    keep_list = ev.feat_weasel_deff_card_list.get(key)
    if keep_list is None:
        keep_list = []
    for c in list(ev.foe.battle_table()):
        if c.u_type == DEF or c.b_type == DEF:
            keep_list.append(c)
    ev.feat_weasel_deff_card_list[key] = keep_list


@func()
def check_table_weasel_feat_move(ev):
    if Feat.pow(ev.feats[C.FEAT_WEASEL]) == 0:
        return
    _weasel_keep_table(ev)


@func()
def check_table_weasel_feat_battle(ev):
    if Feat.pow(ev.feats[C.FEAT_WEASEL]) == 0 and _t(ev.owner.initiative):
        return
    _weasel_keep_table(ev)


@func()
def finish_weasel_feat(ev):
    if ev.feats_enable.get(C.FEAT_WEASEL) and not _t(ev.owner.initiative):
        ev.use_feat_event(ev.feats[C.FEAT_WEASEL])


@func()
def use_weasel_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_WEASEL) and not _t(ev.owner.initiative):
        delete_num = 8
        aca = ev.duel.rng.shuffle(ev.foe.cards)
        key = str(ev.duel.turn)
        keep_list = ev.feat_weasel_deff_card_list.get(key)
        if keep_list is None:
            keep_list = []
        for i in range(delete_num):
            if i < len(aca) and aca[i] is not None:
                result = ev.discard(ev.foe, aca[i])
                if Feat.pow(ev.feats[C.FEAT_WEASEL]) == 0 and (aca[i].u_type == DEF or aca[i].b_type == DEF) \
                        and result == 1:
                    # Ruby keeps aca[i].clone (Sequel model == compares values; same card here)
                    keep_list.append(aca[i])
        ev.feat_weasel_deff_card_list[key] = keep_list


@func()
def check_ending_weasel_feat(ev):
    if ev.feats_enable.get(C.FEAT_WEASEL):
        ev.feats_enable[C.FEAT_WEASEL] = False
    else:
        ev.init_weasel()


@func()
def init_weasel(ev):
    ev.feat_weasel_deff_card_list = {}


# ------------------ 暗黒の渦(復活) 274
@func()
def check_dark_profound_feat(ev):
    _check(ev, C.FEAT_DARK_PROFOUND, POINT_CHECK_BATTLE)


@func()
def use_dark_profound_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_PROFOUND):
        ev.cc.owner.tmp_power += 4
        if ev.cc.using and _t(ev.owner.initiative) and ev.cc.owner.distance == 3:
            ev.cc.owner.tmp_power += 4 * Feat.pow(ev.feats[C.FEAT_DARK_PROFOUND])


@func()
def use_dark_profound_feat_bornus(ev):
    if ev.feats_enable.get(C.FEAT_DARK_PROFOUND) and ev.feats_enable.get(C.FEAT_ABYSS):
        ev.feat_abyss_bornus_damage = 1


@func()
def finish_dark_profound_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_PROFOUND):
        ev.feats_enable[C.FEAT_DARK_PROFOUND] = False
        ev.use_feat_event(ev.feats[C.FEAT_DARK_PROFOUND])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ 因果の扉 275
@func()
def check_karmic_dor_feat(ev):
    _check(ev, C.FEAT_KARMIC_DOR, POINT_CHECK_BATTLE)


@func()
def check_point_karmic_dor_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_DOR):
        ev.karmic_dor_eight_and_more = ev.owner.table_point_check(SPC) >= 8


@func()
def use_karmic_dor_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_DOR):
        ev.use_feat_event(ev.feats[C.FEAT_KARMIC_DOR])
        foe = ev.foe
        if Feat.pow(ev.feats[C.FEAT_KARMIC_DOR]) > 0:
            for a in list(foe.battle_table()):
                foe.event_card_rotate_action(a.id, TABLE_BATTLE, 0, False if a.up_q() else True)
        else:
            for a in list(foe.battle_table()):
                foe.event_card_rotate_action(a.id, TABLE_BATTLE, 0, True if ev.rand(2) == 1 else False)


@func()
def finish_karmic_dor_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_DOR):
        ev.feats_enable[C.FEAT_KARMIC_DOR] = False
        if _t(ev.karmic_dor_eight_and_more):
            tmp_table = list(ev.foe.battle_table())
            ev.foe.table = []
            tmp_table = tmp_table + list(ev.owner.battle_table())
            ev.owner.table = []
            ev.cc.owner.grave_dealed_event(tmp_table)
        ev.karmic_dor_eight_and_more = False


# ------------------ アラーネウム 276
@func()
def check_batafly_mov_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BATAFLY_MOV)
    ev.check_feat(C.FEAT_BATAFLY_MOV)
    owner = ev.owner
    if ev.feats_enable.get(C.FEAT_BATAFLY_MOV):
        owner.table_cards_lock = True
        owner.reset_on_list_by_type_set(C.FEAT_BATAFLY_MOV, "SAD", 3)
        owner.point_update_event()
    else:
        owner.clear_feat_battle_table_on_list(C.FEAT_BATAFLY_MOV)
        owner.table_cards_lock = False
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def determine_distance_batafly_mov_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_MOV):
        ev.use_feat_event(ev.feats[C.FEAT_BATAFLY_MOV])
        d = ev.batafly_feat_type_to_distance(ev.owner.get_max_value_type("SAD", 3))
        trap_status = {TRAP_STATUS_DISTANCE: d,
                       TRAP_STATUS_POW: Feat.pow(ev.feats[C.FEAT_BATAFLY_MOV]),
                       TRAP_STATUS_TURN: TRAP_KEEP_TURN - 1,
                       TRAP_STATUS_STATE: TRAP_STATE_READY,
                       TRAP_STATUS_VISIBILITY: False}
        ev.set_trap(ev.foe, C.FEAT_BATAFLY_MOV, trap_status)


@func()
def finish_batafly_mov_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_MOV):
        ev.feats_enable[C.FEAT_BATAFLY_MOV] = False
        ev.owner.table_cards_lock = False


# ------------------ アルウス 277
def _batafly_atk_min_val(ev):
    min_val = 3
    el = ev.easing_feat_list
    if _t(el) and ev.feats.get(C.FEAT_BATAFLY_ATK) in el:
        min_val = 2
    return min_val


@func()
def check_batafly_atk_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BATAFLY_ATK)
    ev.check_feat(C.FEAT_BATAFLY_ATK)
    owner = ev.owner
    if ev.feats_enable.get(C.FEAT_BATAFLY_ATK):
        owner.table_cards_lock = True
        owner.reset_on_list_by_type_set(C.FEAT_BATAFLY_ATK, "SAD", _batafly_atk_min_val(ev))
        owner.point_update_event()
    else:
        owner.clear_feat_battle_table_on_list(C.FEAT_BATAFLY_ATK)
        owner.table_cards_lock = False
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_batafly_atk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_ATK):
        ev.owner.tmp_power = ev.owner.table_count() * 4
        if ev.owner.tmp_power > 16:
            ev.owner.tmp_power = 16


@func()
def finish_batafly_atk_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_ATK):
        ev.feats_enable[C.FEAT_BATAFLY_ATK] = False
        ev.use_feat_event(ev.feats[C.FEAT_BATAFLY_ATK])
        d = ev.batafly_feat_type_to_distance(ev.owner.get_max_value_type("SAD", _batafly_atk_min_val(ev)))
        trap_status = {TRAP_STATUS_DISTANCE: d,
                       TRAP_STATUS_POW: Feat.pow(ev.feats[C.FEAT_BATAFLY_ATK]),
                       TRAP_STATUS_TURN: TRAP_KEEP_TURN,
                       TRAP_STATUS_STATE: TRAP_STATE_WAIT,
                       TRAP_STATUS_VISIBILITY: False}
        ev.set_trap(ev.foe, C.FEAT_BATAFLY_ATK, trap_status)


# ------------------ パピリオサルタンス 278
@func()
def check_batafly_def_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BATAFLY_DEF)
    ev.check_feat(C.FEAT_BATAFLY_DEF)
    owner = ev.owner
    if ev.feats_enable.get(C.FEAT_BATAFLY_DEF):
        owner.table_cards_lock = True
        owner.reset_on_list_by_type_set(C.FEAT_BATAFLY_DEF, "SAD", 3)
        owner.point_update_event()
    else:
        if not ev.feats_enable.get(C.FEAT_BATAFLY_SLD):
            owner.table_cards_lock = False
        owner.clear_feat_battle_table_on_list(C.FEAT_BATAFLY_DEF)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_batafly_def_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_DEF):
        ev.owner.tmp_power += ev.owner.table_count() * 2 - ev.owner.table_point_check(DEF)


@func()
def finish_batafly_def_feat(ev):
    if ev.feats_enable.get(C.FEAT_BATAFLY_DEF):
        ev.feats_enable[C.FEAT_BATAFLY_DEF] = False
        ev.use_feat_event(ev.feats[C.FEAT_BATAFLY_DEF])
        d = ev.batafly_feat_type_to_distance(ev.owner.get_max_value_type("SAD", 3))
        trap_status = {TRAP_STATUS_DISTANCE: d,
                       TRAP_STATUS_POW: Feat.pow(ev.feats[C.FEAT_BATAFLY_DEF]),
                       TRAP_STATUS_TURN: TRAP_KEEP_TURN,
                       TRAP_STATUS_STATE: TRAP_STATE_WAIT,
                       TRAP_STATUS_VISIBILITY: False}
        from .. import db as _dbr
        if _dbr.USE_REVIVE and ev.feats[C.FEAT_BATAFLY_DEF] == 949:
            # Revive 版 Ex蜂巢：「恐怖」5 回合、破壞對手 3 張手牌（原版 2 回合、4 張）
            trap_status[TRAP_STATUS_POW] = 3
            trap_status["revive_stone_turn"] = 5
        ev.set_trap(ev.foe, C.FEAT_BATAFLY_DEF, trap_status)
