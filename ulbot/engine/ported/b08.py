"""Batch 8: chara_card.rb 8765-9766（咆哮〜眩彩，feat_no 94-116）。"""
from ..card import DEF, SPC
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from .. import db as _db
from ..events import Rule, func
from ..generated import consts as C

# chara_card.rb:549 THIRTEEN_EYES=[FEAT_THIRTEEN_EYES,FEAT_EX_THIRTEEN_EYES,FEAT_THIRTEEN_EYES_R]
THIRTEEN_EYES = [C.FEAT_THIRTEEN_EYES, C.FEAT_EX_THIRTEEN_EYES, C.FEAT_THIRTEEN_EYES_R]
# chara_card.rb:562
PHASE_ATTACK = "攻撃"


def _pow(ev, no):
    return Feat.pow(ev.feats[no])


def _check(ev, no, pc=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(no)
    ev.check_feat(no)
    ev.cc.owner.point_check(pc)


def _buff_self(ev, state):
    ev.on_buff_event(True, ev.owner.current_chara_card_no, state,
                     ev.cc.status[state][0], ev.cc.status[state][1])


# ------------------ 咆哮
@func()
def check_roar_feat(ev):
    _check(ev, C.FEAT_ROAR)


@func()
def use_roar_feat(ev):
    if ev.feats_enable.get(C.FEAT_ROAR):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_ROAR)


@func()
def finish_roar_feat(ev):
    if ev.feats_enable.get(C.FEAT_ROAR):
        ev.feats_enable[C.FEAT_ROAR] = False
        ev.use_feat_event(ev.feats[C.FEAT_ROAR])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ 火炎のブレス
@func()
def check_fire_breath_feat(ev):
    _check(ev, C.FEAT_FIRE_BREATH)


@func()
def use_fire_breath_feat(ev):
    pass


@func()
def finish_fire_breath_feat(ev):
    if ev.feats_enable.get(C.FEAT_FIRE_BREATH):
        ev.feats_enable[C.FEAT_FIRE_BREATH] = False
        ev.use_feat_event(ev.feats[C.FEAT_FIRE_BREATH])
        hps = [i for i, v in enumerate(ev.foe.hit_points) if v > 0]
        ev.attribute_party_damage(ev.foe, hps, _pow(ev, C.FEAT_FIRE_BREATH), C.ATTRIBUTE_CONSTANT,
                                  C.TARGET_TYPE_ALL)


# ------------------ ワールウインド
@func()
def check_whirl_wind_feat(ev):
    _check(ev, C.FEAT_WHIRL_WIND)


@func()
def use_whirl_wind_feat(ev):
    if ev.feats_enable.get(C.FEAT_WHIRL_WIND):
        ev.cc.owner.tmp_power += ev.owner.distance * _pow(ev, C.FEAT_WHIRL_WIND)


@func()
def finish_whirl_wind_feat(ev):
    if ev.feats_enable.get(C.FEAT_WHIRL_WIND):
        ev.feats_enable[C.FEAT_WHIRL_WIND] = False
        ev.use_feat_event(ev.feats[C.FEAT_WHIRL_WIND])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ アクティブアーマ
@func()
def check_active_armor_feat(ev):
    _check(ev, C.FEAT_ACTIVE_ARMOR)


@func()
def use_active_armor_feat(ev):
    if ev.feats_enable.get(C.FEAT_ACTIVE_ARMOR):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(DEF) * _pow(ev, C.FEAT_ACTIVE_ARMOR)


@func()
def use_active_armor_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_ACTIVE_ARMOR):
        ev.use_feat_event(ev.feats[C.FEAT_ACTIVE_ARMOR])
        ev.set_state(ev.cc.status[C.STATE_PARALYSIS], 1, 1)
        _buff_self(ev, C.STATE_PARALYSIS)
        ev.feats_enable[C.FEAT_ACTIVE_ARMOR] = False


@func()
def set_active_armor_feat_sealing_state(ev):
    chara_id = ev.cc.owner.current_chara_card.charactor_id  # noqa: F841（原版未使用）
    sealing = ev.cc.status[C.STATE_SEAL][1] > 0
    if ev.active_armor_feat_state_initialized:
        if sealing != bool(ev.active_armor_feat_state_sealing):
            ev.active_armor_feat_state_sealing = sealing
            ev.active_armor_feat_state_changed = True
    else:
        ev.active_armor_feat_state_sealing = sealing
        ev.active_armor_feat_state_changed = False
        ev.active_armor_feat_state_initialized = True


@func()
def check_seal_active_armor_feat(ev):
    ev.set_active_armor_feat_sealing_state()
    if ev.cc.status[C.STATE_SEAL][1] > 0 and ev.cc.owner.hit_point() > 0 and ev.active_armor_feat_state_changed:
        ev.on_transform_sequence(True)
        ev.active_armor_feat_state_changed = False


@func()
def check_unseal_active_armor_feat(ev):
    ev.set_active_armor_feat_sealing_state()
    if ev.cc.status[C.STATE_SEAL][1] == 0 and ev.cc.owner.hit_point() > 0 and ev.active_armor_feat_state_changed:
        ev.off_transform_sequence(True)
        ev.active_armor_feat_state_changed = False


# ------------------ マシンガン
@func()
def check_scolor_attack_feat(ev):
    _check(ev, C.FEAT_SCOLOR_ATTACK)


@func()
def use_scolor_attack_feat(ev):
    pass


@func()
def finish_scolor_attack_feat(ev):
    if ev.feats_enable.get(C.FEAT_SCOLOR_ATTACK):
        ev.use_feat_event(ev.feats[C.FEAT_SCOLOR_ATTACK])


@func()
def use_scolor_attack_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SCOLOR_ATTACK):
        if ev.duel.tmp_damage > 0:
            ev.duel.tmp_damage += ev.duel.tmp_damage * ev.rand(_pow(ev, C.FEAT_SCOLOR_ATTACK))
        ev.feats_enable[C.FEAT_SCOLOR_ATTACK] = False


# ------------------ ヒートシーカー
@func()
def check_heat_seeker_feat(ev):
    _check(ev, C.FEAT_HEAT_SEEKER)


@func()
def use_heat_seeker_feat(ev):
    if ev.feats_enable.get(C.FEAT_HEAT_SEEKER):
        if _pow(ev, C.FEAT_HEAT_SEEKER) != 9:
            ev.cc.owner.tmp_power = 0


@func()
def finish_heat_seeker_feat(ev):
    if ev.feats_enable.get(C.FEAT_HEAT_SEEKER):
        ev.use_feat_event(ev.feats[C.FEAT_HEAT_SEEKER])


@func()
def use_heat_seeker_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HEAT_SEEKER):
        p = _pow(ev, C.FEAT_HEAT_SEEKER)
        if p == 9 and ev.cc.status[C.STATE_PARALYSIS][1] > 0:
            ev.set_state(ev.cc.status[C.STATE_PARALYSIS], 1, 0)
            ev.off_buff_event(True, ev.owner.current_chara_card_no, C.STATE_PARALYSIS,
                              ev.cc.status[C.STATE_PARALYSIS][0])
        buff_turn = 5 if p == 9 else 3
        ev.set_state(ev.cc.status[C.STATE_ATK_UP], p, buff_turn)
        _buff_self(ev, C.STATE_ATK_UP)
        ev.feats_enable[C.FEAT_HEAT_SEEKER] = False


# ------------------ パージ
@func()
def check_purge_feat(ev):
    _check(ev, C.FEAT_PURGE, POINT_CHECK_MOVE)


@func()
def finish_purge_feat(ev):
    if ev.feats_enable.get(C.FEAT_PURGE):
        ev.use_feat_event(ev.feats[C.FEAT_PURGE])
        ev.feats_enable[C.FEAT_PURGE] = False
        if _pow(ev, C.FEAT_PURGE) == 9 and ev.owner.distance == 1:
            d = ev.owner.hit_point()
            if d > 5:
                d = 5
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))
        ev.owner.healed_event(_pow(ev, C.FEAT_PURGE))
        turn, mov = 9, 1
        if _db.USE_REVIVE:                      # Revive 版：封印／MOV UP 只有 3 回合，Ex 版 MOV+2
            turn = 3
            mov = 2 if _pow(ev, C.FEAT_PURGE) == 9 else 1
        ev.set_state(ev.cc.status[C.STATE_MOVE_UP], mov, turn)
        _buff_self(ev, C.STATE_MOVE_UP)
        ev.set_state(ev.cc.status[C.STATE_SEAL], 1, turn)
        _buff_self(ev, C.STATE_SEAL)


# ------------------ ハイハンド
@func()
def check_high_hand_feat(ev):
    _check(ev, C.FEAT_HIGH_HAND)


@func()
def use_high_hand_feat(ev):
    if ev.feats_enable.get(C.FEAT_HIGH_HAND):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_HIGH_HAND) * len(ev.cc.foe.battle_table())


@func()
def use_high_hand_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HIGH_HAND):
        ev.use_feat_event(ev.feats[C.FEAT_HIGH_HAND])
        ev.feats_enable[C.FEAT_HIGH_HAND] = False


# ------------------ ジャックポット
@func()
def check_jack_pot_feat(ev):
    _check(ev, C.FEAT_JACK_POT)


@func()
def use_jack_pot_feat(ev):
    pass


@func()
def use_after_jack_pot_feat(ev):
    if ev.feats_enable.get(C.FEAT_JACK_POT):
        ev.use_feat_event(ev.feats[C.FEAT_JACK_POT])
        pw = _pow(ev, C.FEAT_JACK_POT)
        multi_num = 2 if pw > 2 else pw
        p = len(ev.owner.battle_table()) * multi_num
        if pw > 2:
            p += 2
        cards = ev.duel.deck.draw_cards_event(p)
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)
        ev.feats_enable[C.FEAT_JACK_POT] = False


@func()
def finish_jack_pot_feat(ev):
    pass


# ------------------ ローボール
@func()
def check_low_ball_feat(ev):
    _check(ev, C.FEAT_LOW_BALL)


@func()
def use_low_ball_feat(ev):
    pass


@func()
def finish_low_ball_feat(ev):
    if ev.feats_enable.get(C.FEAT_LOW_BALL):
        ev.use_feat_event(ev.feats[C.FEAT_LOW_BALL])


@func()
def use_low_ball_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LOW_BALL):
        ev.duel.tmp_damage += _pow(ev, C.FEAT_LOW_BALL)
        ev.feats_enable[C.FEAT_LOW_BALL] = False


# ------------------ ギャンブル
@func()
def check_gamble_feat(ev):
    _check(ev, C.FEAT_GAMBLE)


@func()
def use_gamble_feat(ev):
    pass


@func()
def finish_gamble_feat(ev):
    if ev.feats_enable.get(C.FEAT_GAMBLE):
        ev.use_feat_event(ev.feats[C.FEAT_GAMBLE])


@func()
def use_gamble_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_GAMBLE):
        if ev.duel.tmp_damage == 1 or (_pow(ev, C.FEAT_GAMBLE) == 0 and ev.duel.tmp_damage == 2):
            ev.duel.tmp_damage = ev.attribute_damage(C.ATTRIBUTE_DEATH, ev.foe)
        ev.feats_enable[C.FEAT_GAMBLE] = False


# ------------------ バードケージ
@func()
def check_bird_cage_feat(ev):
    _check(ev, C.FEAT_BIRD_CAGE, POINT_CHECK_MOVE)


@func()
def finish_bird_cage_feat(ev):
    if ev.feats_enable.get(C.FEAT_BIRD_CAGE):
        ev.use_feat_event(ev.feats[C.FEAT_BIRD_CAGE])
        ev.feats_enable[C.FEAT_BIRD_CAGE] = False
        st = ev.foe.current_chara_card.status
        buffed = ev.set_state(st[C.STATE_BIND], 1, _pow(ev, C.FEAT_BIRD_CAGE))
        if buffed is not None and buffed is not False:
            ev.on_buff_event(False, ev.foe.current_chara_card_no, C.STATE_BIND, st[C.STATE_BIND][0],
                             st[C.STATE_BIND][1])


# ------------------ ハンギング
@func()
def check_hanging_feat(ev):
    _check(ev, C.FEAT_HANGING)


@func()
def use_hanging_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANGING):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_HANGING)


@func()
def finish_hanging_feat(ev):
    if ev.feats_enable.get(C.FEAT_HANGING):
        ev.use_feat_event(ev.feats[C.FEAT_HANGING])
        ev.feats_enable[C.FEAT_HANGING] = False
        d = ev.foe.current_chara_card.status[C.STATE_BIND][1]
        if d > 0 and _pow(ev, C.FEAT_HANGING) > 5:
            d += 1
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ------------------ ブラストオフ
@func()
def check_blast_off_feat(ev):
    _check(ev, C.FEAT_BLAST_OFF)


@func()
def use_blast_off_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLAST_OFF):
        p = _pow(ev, C.FEAT_BLAST_OFF)
        ev.cc.owner.tmp_power += 7 if p > 7 else p


@func()
def ex_blast_off_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLAST_OFF) and _pow(ev, C.FEAT_BLAST_OFF) > 7:
        ev.cc.owner.move_action(-1)
        ev.cc.foe.move_action(-1)


@func()
def finish_blast_off_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLAST_OFF):
        ev.feats_enable[C.FEAT_BLAST_OFF] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLAST_OFF])
        ev.cc.owner.move_action(2)
        ev.cc.foe.move_action(2)


# ------------------ パペットマスター
# Revive 版：操偶師／Ex操偶師 多了 DEF+2。原版規則表沒有 dp_calc_resolve 的 hook，USE_REVIVE 時在 check 內動態掛上。
_REVIVE_PUPPET_MASTER_DEF_IDS = (388, 390)
_REVIVE_PUPPET_MASTER_DEF_RULE = Rule("use_puppet_master_feat_revive_def_event", "use_puppet_master_feat_revive_def",
                                      "after", "owner", "dp_calc_resolve", 0, [[("self", "use_end?")]])


@func()
def use_puppet_master_feat_revive_def(ev):
    if _db.USE_REVIVE and ev.feats_enable.get(C.FEAT_PUPPET_MASTER) \
            and ev.feats.get(C.FEAT_PUPPET_MASTER) in _REVIVE_PUPPET_MASTER_DEF_IDS:
        ev.cc.owner.tmp_power += 2


@func()
def check_puppet_master_feat(ev):
    if _db.USE_REVIVE and ev.feats.get(C.FEAT_PUPPET_MASTER) in _REVIVE_PUPPET_MASTER_DEF_IDS:
        _REVIVE_PUPPET_MASTER_DEF_RULE.register(ev)
    _check(ev, C.FEAT_PUPPET_MASTER)


@func()
def use_puppet_master_feat(ev):
    if ev.feats_enable.get(C.FEAT_PUPPET_MASTER):
        ev.use_feat_event(ev.feats[C.FEAT_PUPPET_MASTER])
        tmp_table = list(ev.foe.battle_table())
        ev.foe.table = []  # foe.battle_table = []
        ev.cc.owner.grave_dealed_event(tmp_table)
        for _ in range(len(ev.foe.cards)):
            if len(ev.foe.cards) > 0:
                ev.steal_deal(ev.foe.cards[ev.rand(len(ev.foe.cards))])
        ev.feats_enable[C.FEAT_PUPPET_MASTER] = False


@func()
def finish_puppet_master_feat(ev):
    pass


# ------------------ C.T.L
@func()
def check_ctl_feat(ev):
    _check(ev, C.FEAT_CTL)


@func()
def use_ctl_feat(ev):
    if ev.feats_enable.get(C.FEAT_CTL):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CTL)
        for c in ev.foe.cards:
            if c.u_type == SPC or c.b_type == SPC:
                ev.cc.owner.tmp_power += _pow(ev, C.FEAT_CTL)
                break


@func()
def finish_ctl_feat(ev):
    if ev.feats_enable.get(C.FEAT_CTL):
        ev.use_feat_event(ev.feats[C.FEAT_CTL])
    ev.feats_enable[C.FEAT_CTL] = False


# ------------------ B.P.A
@func()
def check_bpa_feat(ev):
    _check(ev, C.FEAT_BPA)


@func()
def use_bpa_feat(ev):
    if ev.feats_enable.get(C.FEAT_BPA):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_BPA)


@func()
def finish_bpa_feat(ev):
    if ev.feats_enable.get(C.FEAT_BPA):
        ev.use_feat_event(ev.feats[C.FEAT_BPA])
        dmg = 0
        bt = ev.foe.battle_table()
        if bt is not None:
            dmg = len(bt)
        if _pow(ev, C.FEAT_BPA) == 5 and dmg > 0:
            dmg += 1
        if dmg > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
    ev.feats_enable[C.FEAT_BPA] = False


# ------------------ L.A.R
@func()
def check_lar_feat(ev):
    _check(ev, C.FEAT_LAR)


@func()
def use_lar_feat(ev):
    pass


@func()
def finish_lar_feat(ev):
    if ev.feats_enable.get(C.FEAT_LAR):
        heal_pt = 2 if (_pow(ev, C.FEAT_LAR) > 1 and ev.cc.status[C.STATE_CHAOS][1] > 0) else 1
        ev.cc.owner.healed_event(heal_pt)
        ev.use_feat_event(ev.feats[C.FEAT_LAR])


@func()
def use_lar_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_LAR):
        if ev.duel.tmp_damage > 0:
            ev.cc.owner.healed_event(_pow(ev, C.FEAT_LAR))
        ev.feats_enable[C.FEAT_LAR] = False


# ------------------ S.S.S
@func()
def check_sss_feat(ev):
    _check(ev, C.FEAT_SSS, POINT_CHECK_MOVE)


@func()
def finish_sss_feat(ev):
    if ev.feats_enable.get(C.FEAT_SSS):
        ev.use_feat_event(ev.feats[C.FEAT_SSS])
        ev.feats_enable[C.FEAT_SSS] = False
        p = _pow(ev, C.FEAT_SSS)
        revive_ex = _db.USE_REVIVE and p == 5   # Revive 版 ExS.S.S：混沌 3 回合＋抽 5 張
        ev.set_state(ev.cc.status[C.STATE_CHAOS], 1, 3 if revive_ex else p)
        _buff_self(ev, C.STATE_CHAOS)
        if revive_ex:
            cards = ev.duel.deck.draw_cards_event(5)
            for c in cards:
                ev.cc.owner.dealed_event(c)
            ev.cc.owner.special_dealed_event(cards)


# ------------------ カウンターラッシュ
@func()
def check_counter_rush_feat(ev):
    _check(ev, C.FEAT_COUNTER_RUSH)


@func()
def use_counter_rush_feat(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_RUSH):
        ev.cc.owner.tmp_power = ev.foe.tmp_power + _pow(ev, C.FEAT_COUNTER_RUSH)


@func()
def finish_counter_rush_feat(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_RUSH):
        ev.feats_enable[C.FEAT_COUNTER_RUSH] = False
        ev.use_feat_event(ev.feats[C.FEAT_COUNTER_RUSH])


# ------------------ 劫火
@func()
def check_disaster_flame_feat(ev):
    _check(ev, C.FEAT_DISASTER_FLAME)


@func()
def use_disaster_flame_feat(ev):
    if ev.feats_enable.get(C.FEAT_DISASTER_FLAME):
        ev.cc.owner.tmp_power += 3


@func()
def finish_disaster_flame_feat(ev):
    if ev.feats_enable.get(C.FEAT_DISASTER_FLAME):
        ev.use_feat_event(ev.feats[C.FEAT_DISASTER_FLAME])
        aca = list(ev.duel.rng.shuffle(ev.foe.cards))
        for a in range(_pow(ev, C.FEAT_DISASTER_FLAME)):
            if a < len(aca) and aca[a] is not None:
                ev.discard(ev.foe, aca[a])
    ev.feats_enable[C.FEAT_DISASTER_FLAME] = False


# ------------------ 煉獄
@func()
def check_hell_fire_feat(ev):
    _check(ev, C.FEAT_HELL_FIRE)


@func()
def use_hell_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_HELL_FIRE):
        ev.cc.owner.tmp_power += _pow(ev, C.FEAT_HELL_FIRE)


@func()
def finish_hell_fire_feat(ev):
    if ev.feats_enable.get(C.FEAT_HELL_FIRE):
        ev.use_feat_event(ev.feats[C.FEAT_HELL_FIRE])


@func()
def use_hell_fire_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_HELL_FIRE):
        if ev.duel.tmp_damage > 0:
            se = ev.duel.second_entrant()
            hps = [i for i in range(len(se.hit_points)) if se.hit_points[i] > 0]
            ev.hell_fire_feat_target_index = hps[ev.rand(len(hps))]
            p = _pow(ev, C.FEAT_HELL_FIRE)
            if p == 15 or (_db.USE_REVIVE and p == 13):   # 13 = Revive 版 Ex煉獄（尾數進位）
                ev.hell_fire_feat_const_damage = (ev.duel.tmp_damage + 1) // 2
            else:
                ev.hell_fire_feat_const_damage = ev.duel.tmp_damage // 2


@func()
def use_hell_fire_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_HELL_FIRE):
        ev.feats_enable[C.FEAT_HELL_FIRE] = False
        d = ev.hell_fire_feat_const_damage
        if d is not None and d is not False and d > 0:
            se = ev.duel.second_entrant()
            hps = [i for i in range(len(ev.foe.hit_points)) if se.hit_points[i] > 0]
            ev.attribute_party_damage(ev.foe, hps, d, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
        ev.hell_fire_feat_const_damage = 0
        if _pow(ev, C.FEAT_HELL_FIRE) == 14:
            ev.owner.cured_event()
            ev.set_state(ev.cc.status[C.STATE_ATK_UP], 6, 2)
            _buff_self(ev, C.STATE_ATK_UP)


# ------------------ 眩彩
@func()
def check_blindness_feat(ev):
    _check(ev, C.FEAT_BLINDNESS)


@func()
def use_blindness_feat1(ev):
    if ev.feats_enable.get(C.FEAT_BLINDNESS):
        ev.owner.tmp_power += _pow(ev, C.FEAT_BLINDNESS)


@func()
def use_blindness_feat2(ev):
    if ev.feats_enable.get(C.FEAT_BLINDNESS):
        keys = ev.foe.current_chara_card.get_enable_feats(PHASE_ATTACK).keys()
        if not any(k in THIRTEEN_EYES for k in keys):
            hands_limit = 2 if _pow(ev, C.FEAT_BLINDNESS) > 5 else 0
            if _db.USE_REVIVE and hands_limit == 2:
                hands_limit = 1                 # Revive 版 Ex眩彩：手牌 1 張以下才減半
            if len(ev.foe.cards) <= hands_limit:
                ev.foe.tmp_power = ev.foe.tmp_power // 2
            ev.foe.point_rewrite_event()


@func()
def finish_blindness_feat(ev):
    if ev.feats_enable.get(C.FEAT_BLINDNESS):
        ev.feats_enable[C.FEAT_BLINDNESS] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLINDNESS])
