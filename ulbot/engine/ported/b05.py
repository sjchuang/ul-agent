"""Batch 5: chara_card.rb 5577-6569（技 27-53, 324：地雷〜レッツナイフ）。"""
from ..card import ARW, SPC
from .. import db as _db
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# chara_card.rb: IS_NOT_HOSTILE_DAMAGE = true
IS_NOT_HOSTILE_DAMAGE = True


# ------------------ 地雷
@func()
def check_land_mine_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LAND_MINE)
    ev.check_feat(C.FEAT_LAND_MINE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_land_mine_feat(ev):
    if ev.feats_enable.get(C.FEAT_LAND_MINE):
        ev.feats_enable[C.FEAT_LAND_MINE] = False
        ev.use_feat_event(ev.feats[C.FEAT_LAND_MINE])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, Feat.pow(ev.feats[C.FEAT_LAND_MINE])))


# ------------------ デスペラード
@func()
def check_desperado_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DESPERADO)
    ev.check_feat(C.FEAT_DESPERADO)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_desperado_feat(ev):
    if ev.feats_enable.get(C.FEAT_DESPERADO):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DESPERADO])


@func()
def finish_desperado_feat(ev):
    if ev.feats_enable.get(C.FEAT_DESPERADO):
        ev.feats_enable[C.FEAT_DESPERADO] = False
        ev.use_feat_event(ev.feats[C.FEAT_DESPERADO])


# ------------------ リジェクトソード
@func()
def check_reject_sword_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_REJECT_SWORD)
    ev.check_feat(C.FEAT_REJECT_SWORD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_reject_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_REJECT_SWORD):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_REJECT_SWORD])


@func()
def finish_reject_sword_feat(ev):
    if ev.feats_enable.get(C.FEAT_REJECT_SWORD):
        ev.feats_enable[C.FEAT_REJECT_SWORD] = False
        ev.use_feat_event(ev.feats[C.FEAT_REJECT_SWORD])


# ------------------ カウンターガード
def _cg_no(ev):
    f = ev.feats.get(C.FEAT_COUNTER_GUARD)
    return C.FEAT_COUNTER_GUARD if (f is not None and f is not False) else C.FEAT_EX_COUNTER_GUARD


@func()
def check_counter_guard_feat(ev):
    f_no = _cg_no(ev)
    ev.cc.owner.reset_feat_on_cards(f_no)
    ev.check_feat(f_no)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_counter_guard_feat(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_GUARD) or ev.feats_enable.get(C.FEAT_EX_COUNTER_GUARD):
        if not ev.lock:
            f_id = ev.feats.get(_cg_no(ev))
            ev.cc.owner.tmp_power = ev.foe.tmp_power + (2 - ev.cc.owner.distance) * Feat.pow(f_id)
            if ev.cc.owner.tmp_power < 0:
                ev.cc.owner.tmp_power = 0
            ev.lock = True
            ev.locked_value = ev.cc.owner.tmp_power
        else:
            ev.cc.owner.tmp_power = ev.locked_value


@func()
def use_counter_guard_feat_dice_attr(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_GUARD) or ev.feats_enable.get(C.FEAT_EX_COUNTER_GUARD):
        f_id = ev.feats.get(_cg_no(ev))
        ev.cc.owner.tmp_power = ev.foe.tmp_power + (2 - ev.cc.owner.distance) * Feat.pow(f_id)
        if ev.cc.owner.tmp_power < 0:
            ev.cc.owner.tmp_power = 0
        ev.owner.point_rewrite_event()
    ev.lock = False


@func()
def finish_counter_guard_feat(ev):
    if ev.feats_enable.get(C.FEAT_COUNTER_GUARD) or ev.feats_enable.get(C.FEAT_EX_COUNTER_GUARD):
        f_no = _cg_no(ev)
        ev.feats_enable[f_no] = False
        ev.use_feat_event(ev.feats.get(f_no))


# ------------------ ペインフリー
@func()
def check_pain_flee_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_PAIN_FLEE)
    ev.check_feat(C.FEAT_PAIN_FLEE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_pain_flee_feat(ev):
    if ev.feats_enable.get(C.FEAT_PAIN_FLEE):
        ev.use_feat_event(ev.feats[C.FEAT_PAIN_FLEE])
        ev.feats_enable[C.FEAT_PAIN_FLEE] = False
        pw = Feat.pow(ev.feats[C.FEAT_PAIN_FLEE])
        atk_pt = 7 if pw > 3 else 4
        st = ev.cc.status
        ev.set_state(st[C.STATE_BERSERK], 1, pw)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_BERSERK, st[C.STATE_BERSERK][0], st[C.STATE_BERSERK][1])
        ev.set_state(st[C.STATE_ATK_UP], atk_pt, pw)
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_ATK_UP, st[C.STATE_ATK_UP][0], st[C.STATE_ATK_UP][1])


# ------------------ 光の移し身
@func()
def check_body_of_light_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BODY_OF_LIGHT)
    ev.check_feat(C.FEAT_BODY_OF_LIGHT)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_body_of_light_feat(ev):
    pass


@func()
def finish_body_of_light_feat(ev):
    if ev.feats_enable.get(C.FEAT_BODY_OF_LIGHT):
        ev.use_feat_event(ev.feats[C.FEAT_BODY_OF_LIGHT])
        if _db.USE_REVIVE:
            # Revive：「將受到的傷害減少 2 點」（原版是固定為 2）
            ev.duel.tmp_damage = max(0, ev.duel.tmp_damage - Feat.pow(ev.feats[C.FEAT_BODY_OF_LIGHT]))
        else:
            ev.duel.tmp_damage = Feat.pow(ev.feats[C.FEAT_BODY_OF_LIGHT])
        ev.feats_enable[C.FEAT_BODY_OF_LIGHT] = False


# ------------------ 封印の鎖 / 呪縛の鎖
def _foe_buff(ev, state_no, power, turn):
    fcc = ev.foe.current_chara_card
    buffed = ev.set_state(fcc.status[state_no], power, turn)
    if buffed:
        ev.on_buff_event(False, ev.foe.current_chara_card_no, state_no, fcc.status[state_no][0], fcc.status[state_no][1])
    return buffed


@func()
def check_seal_chain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SEAL_CHAIN)
    ev.check_feat(C.FEAT_SEAL_CHAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_seal_chain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEAL_CHAIN):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SEAL_CHAIN])


@func()
def finish_seal_chain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SEAL_CHAIN):
        ev.use_feat_event(ev.feats[C.FEAT_SEAL_CHAIN])


@func()
def use_seal_chain_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SEAL_CHAIN):
        if ev.duel.tmp_damage > 0:
            _foe_buff(ev, C.STATE_SEAL, 1, 2)
        ev.feats_enable[C.FEAT_SEAL_CHAIN] = False


# ------------------ 降魔の光
@func()
def check_purification_light_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_PURIFICATION_LIGHT)
    ev.check_feat(C.FEAT_PURIFICATION_LIGHT)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_purification_light_feat(ev):
    if ev.feats_enable.get(C.FEAT_PURIFICATION_LIGHT):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_PURIFICATION_LIGHT])


@func()
def finish_purification_light_feat(ev):
    if ev.feats_enable.get(C.FEAT_PURIFICATION_LIGHT):
        ev.use_feat_event(ev.feats[C.FEAT_PURIFICATION_LIGHT])


@func()
def use_purification_light_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_PURIFICATION_LIGHT):
        if ev.duel.tmp_damage > 0 and not ev.instant_kill_guard_q(ev.foe):
            _foe_buff(ev, C.STATE_STOP, 1, 1)
        ev.feats_enable[C.FEAT_PURIFICATION_LIGHT] = False


# ------------------ 知略
@func()
def check_craftiness_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CRAFTINESS)
    ev.check_feat(C.FEAT_CRAFTINESS)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_craftiness_feat(ev):
    if ev.feats_enable.get(C.FEAT_CRAFTINESS):
        ev.use_feat_event(ev.feats[C.FEAT_CRAFTINESS])
        ev.feats_enable[C.FEAT_CRAFTINESS] = False
        cards = ev.duel.deck.draw_cards_event(Feat.pow(ev.feats[C.FEAT_CRAFTINESS]))
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)


# ------------------ ランドボム（未使用）
@func()
def check_land_bomb_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LAND_BOMB)
    ev.check_feat(C.FEAT_LAND_BOMB)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_land_bomb_feat(ev):
    if ev.feats_enable.get(C.FEAT_LAND_BOMB):
        ev.feats_enable[C.FEAT_LAND_BOMB] = False
        ev.use_feat_event(ev.feats[C.FEAT_LAND_BOMB])
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, 3))


# ------------------ リジェクトブレイド（未使用）
@func()
def check_reject_blade_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_REJECT_BLADE)
    ev.check_feat(C.FEAT_REJECT_BLADE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_reject_blade_feat(ev):
    if ev.feats_enable.get(C.FEAT_REJECT_BLADE):
        ev.cc.owner.tmp_power += 5


@func()
def finish_reject_blade_feat(ev):
    if ev.feats_enable.get(C.FEAT_REJECT_BLADE):
        ev.feats_enable[C.FEAT_REJECT_BLADE] = False
        ev.use_feat_event(ev.feats[C.FEAT_REJECT_BLADE])


# ------------------ 呪縛の鎖（未使用）
@func()
def check_spell_chain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SPELL_CHAIN)
    ev.check_feat(C.FEAT_SPELL_CHAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_spell_chain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SPELL_CHAIN):
        ev.cc.owner.tmp_power += 3


@func()
def finish_spell_chain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SPELL_CHAIN):
        ev.use_feat_event(ev.feats[C.FEAT_SPELL_CHAIN])


@func()
def use_spell_chain_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SPELL_CHAIN):
        if ev.duel.tmp_damage > 0:
            _foe_buff(ev, C.STATE_SEAL, 1, 2)
        ev.feats_enable[C.FEAT_SPELL_CHAIN] = False


# ------------------ 不屈の心
@func()
def check_indomitable_mind_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_INDOMITABLE_MIND)
    ev.check_feat(C.FEAT_INDOMITABLE_MIND)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_indomitable_mind_feat(ev):
    if ev.feats_enable.get(C.FEAT_INDOMITABLE_MIND) and Feat.pow(ev.feats[C.FEAT_INDOMITABLE_MIND]) > 1:
        ev.owner.is_indomitable = True


@func()
def use_indomitable_mind_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_INDOMITABLE_MIND):
        ev.use_feat_event(ev.feats[C.FEAT_INDOMITABLE_MIND])
        if ev.cc.owner.hit_point() - ev.duel.tmp_damage < 1:
            ev.duel.tmp_damage = ev.cc.owner.hit_point() - 1
            if ev.duel.tmp_damage < 0:
                ev.duel.tmp_damage = 0
        ev.owner.table = []  # owner.battle_table = []


@func()
def finish_indomitable_mind_feat(ev):
    if ev.feats_enable.get(C.FEAT_INDOMITABLE_MIND):
        if Feat.pow(ev.feats[C.FEAT_INDOMITABLE_MIND]) > 1:
            ev.owner.is_indomitable = False
        ev.feats_enable[C.FEAT_INDOMITABLE_MIND] = False
        ev.off_feat_event(C.FEAT_INDOMITABLE_MIND)


# ------------------ 精神力吸収
@func()
def check_drain_soul_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DRAIN_SOUL)
    ev.check_feat(C.FEAT_DRAIN_SOUL)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_drain_soul_feat(ev):
    if ev.feats_enable.get(C.FEAT_DRAIN_SOUL):
        ev.use_feat_event(ev.feats[C.FEAT_DRAIN_SOUL])
        foe = ev.foe
        if _db.USE_REVIVE and ev.feats[C.FEAT_DRAIN_SOUL] == 36:
            # Revive Ex精神力吸收：奪取對手手牌中「數值最大的 2 張」特殊卡（原版是隨機最多 3 張）
            def _spc_val(c):
                return max((c.u_value if c.u_type == SPC else -1), (c.b_value if c.b_type == SPC else -1))
            spcs = [c for c in foe.cards if c.u_type == SPC or c.b_type == SPC]
            spcs.sort(key=_spc_val, reverse=True)
            for c in spcs[:2]:
                ev.steal_deal(c)
        elif len(foe.cards) > 0:
            # foe.cards.dup.sort_by{rand}
            src = list(foe.cards)
            keys = [ev.rand() for _ in src]
            order = sorted(range(len(src)), key=lambda i: keys[i])
            tmp_count = 0
            for i in order:
                c = src[i]
                if c.u_type == SPC or c.b_type == SPC:
                    ev.steal_deal(c)
                    tmp_count += 1
                if tmp_count >= 3:
                    break
        ev.feats_enable[C.FEAT_DRAIN_SOUL] = False


# ------------------ バックスタブ
@func()
def check_back_stab_feat(ev):
    if ev.foe.current_chara_card.status[C.STATE_PARALYSIS][1] > 0:
        ev.cc.owner.reset_feat_on_cards(C.FEAT_BACK_STAB)
        ev.check_feat(C.FEAT_BACK_STAB)
        ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_back_stab_feat(ev):
    if ev.feats_enable.get(C.FEAT_BACK_STAB):
        if ev.foe.current_chara_card.status[C.STATE_PARALYSIS][1] > 0:
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_BACK_STAB])


@func()
def finish_back_stab_feat(ev):
    if ev.feats_enable.get(C.FEAT_BACK_STAB):
        ev.feats_enable[C.FEAT_BACK_STAB] = False
        ev.use_feat_event(ev.feats[C.FEAT_BACK_STAB])


# ------------------ 見切り
@func()
def check_enlightened_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ENLIGHTENED)
    ev.check_feat(C.FEAT_ENLIGHTENED)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_enlightened_feat(ev):
    if ev.feats_enable.get(C.FEAT_ENLIGHTENED):
        ev.use_feat_event(ev.feats[C.FEAT_ENLIGHTENED])
        _foe_buff(ev, C.STATE_SEAL, 1, Feat.pow(ev.feats[C.FEAT_ENLIGHTENED]))
        ev.feats_enable[C.FEAT_ENLIGHTENED] = False


# ------------------ 暗黒の渦
@func()
def check_dark_whirlpool_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DARK_WHIRLPOOL)
    ev.check_feat(C.FEAT_DARK_WHIRLPOOL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_dark_whirlpool_feat(ev):
    if ev.feats_enable.get(C.FEAT_DARK_WHIRLPOOL):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_DARK_WHIRLPOOL])


@func()
def use_dark_whirlpool_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DARK_WHIRLPOOL):
        ev.use_feat_event(ev.feats[C.FEAT_DARK_WHIRLPOOL])
        ev.feats_enable[C.FEAT_DARK_WHIRLPOOL] = False
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ 因果の幻
@func()
def check_karmic_phantom_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_KARMIC_PHANTOM)
    ev.check_feat(C.FEAT_KARMIC_PHANTOM)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_karmic_phantom_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_PHANTOM):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_KARMIC_PHANTOM])


@func()
def finish_karmic_phantom_feat(ev):
    if ev.feats_enable.get(C.FEAT_KARMIC_PHANTOM):
        ev.feats_enable[C.FEAT_KARMIC_PHANTOM] = False
        ev.use_feat_event(ev.feats[C.FEAT_KARMIC_PHANTOM])
        duel = ev.duel
        rec_damage = duel.tmp_damage
        rec_dice_heads_atk = duel.tmp_dice_heads_atk
        rec_dice_heads_def = duel.tmp_dice_heads_def
        ev.cc.owner.dice_roll_event(duel.battle_result())
        if duel.tmp_damage < rec_damage:
            duel.tmp_damage = rec_damage
            duel.tmp_dice_heads_atk = rec_dice_heads_atk
            duel.tmp_dice_heads_def = rec_dice_heads_def
        if duel.tmp_damage < rec_damage:
            duel.tmp_damage = rec_damage


# ------------------ 治癒の波動
@func()
def check_recovery_wave_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RECOVERY_WAVE)
    ev.check_feat(C.FEAT_RECOVERY_WAVE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_recovery_wave_feat(ev):
    if ev.feats_enable.get(C.FEAT_RECOVERY_WAVE):
        ev.use_feat_event(ev.feats[C.FEAT_RECOVERY_WAVE])
        ev.feats_enable[C.FEAT_RECOVERY_WAVE] = False
        owner = ev.cc.owner
        for i in range(len(owner.hit_points)):
            if owner.hit_points[i] > 0:
                owner.party_healed_event(i, Feat.pow(ev.feats[C.FEAT_RECOVERY_WAVE]))


# ------------------ 自爆
@func()
def check_self_destruction_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SELF_DESTRUCTION)
    ev.check_feat(C.FEAT_SELF_DESTRUCTION)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def finish_self_destruction_feat(ev):
    if ev.feats_enable.get(C.FEAT_SELF_DESTRUCTION):
        ev.feats_enable[C.FEAT_SELF_DESTRUCTION] = False
        ev.use_feat_event(ev.feats[C.FEAT_SELF_DESTRUCTION])
        pw = Feat.pow(ev.feats[C.FEAT_SELF_DESTRUCTION])
        ev.duel.second_entrant().damaged_event(
            ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.cc.owner.hit_point() * pw))
        ev.duel.first_entrant().damaged_event(ev.cc.owner.hit_point() * pw, IS_NOT_HOSTILE_DAMAGE)


# ------------------ 防護射撃
@func()
def check_deffence_shooting_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DEFFENCE_SHOOTING)
    ev.check_feat(C.FEAT_DEFFENCE_SHOOTING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_deffence_shooting_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEFFENCE_SHOOTING):
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(ARW) + Feat.pow(ev.feats[C.FEAT_DEFFENCE_SHOOTING])


@func()
def use_deffence_shooting_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_DEFFENCE_SHOOTING):
        ev.use_feat_event(ev.feats[C.FEAT_DEFFENCE_SHOOTING])
        ev.feats_enable[C.FEAT_DEFFENCE_SHOOTING] = False


# ------------------ 再生
@func()
def check_recovery_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RECOVERY)
    ev.check_feat(C.FEAT_RECOVERY)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_recovery_feat(ev):
    if ev.feats_enable.get(C.FEAT_RECOVERY):
        ev.use_feat_event(ev.feats[C.FEAT_RECOVERY])
        ev.feats_enable[C.FEAT_RECOVERY] = False
        ev.cc.owner.healed_event(Feat.pow(ev.feats[C.FEAT_RECOVERY]))


# ------------------ 幻影
@func()
def check_shadow_attack_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SHADOW_ATTACK)
    ev.check_feat(C.FEAT_SHADOW_ATTACK)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_shadow_attack_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_ATTACK):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SHADOW_ATTACK])


@func()
def finish_shadow_attack_feat(ev):
    if ev.feats_enable.get(C.FEAT_SHADOW_ATTACK):
        ev.feats_enable[C.FEAT_SHADOW_ATTACK] = False
        ev.use_feat_event(ev.feats[C.FEAT_SHADOW_ATTACK])
        point = ev.rand(3) - 2
        ev.cc.owner.move_action(point)
        ev.cc.foe.move_action(point)


# ------------------ スーサイダルテンデンシー
@func()
def check_suicidal_tendencies_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SUICIDAL_TENDENCIES)
    ev.check_feat(C.FEAT_SUICIDAL_TENDENCIES)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_suicidal_tendencies_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUICIDAL_TENDENCIES):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SUICIDAL_TENDENCIES]) * ev.cc.owner.get_battle_table_point(SPC)


@func()
def finish_suicidal_tendencies_feat(ev):
    if ev.feats_enable.get(C.FEAT_SUICIDAL_TENDENCIES):
        ev.feats_enable[C.FEAT_SUICIDAL_TENDENCIES] = False
        ev.use_feat_event(ev.feats[C.FEAT_SUICIDAL_TENDENCIES])
        ev.owner.damaged_event(int(ev.cc.owner.get_battle_table_point(SPC)), IS_NOT_HOSTILE_DAMAGE)
        if ev.owner.hit_point() <= 0:
            ev.foe.sealed_event()


# ------------------ ミスフィット
@func()
def check_misfit_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MISFIT)
    ev.check_feat(C.FEAT_MISFIT)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_misfit_feat(ev):
    pass


@func()
def finish_misfit_feat(ev):
    pass


@func()
def use_misfit_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_MISFIT):
        st = ev.cc.status
        if ev.duel.tmp_damage >= ev.cc.owner.hit_point() and not (st[C.STATE_UNDEAD][1] > 0):
            ev.duel.tmp_damage = 0
            pw = Feat.pow(ev.feats[C.FEAT_MISFIT])
            n = ev.owner.current_chara_card_no
            ev.set_state(st[C.STATE_ATK_UP], 7, pw)
            ev.on_buff_event(True, n, C.STATE_ATK_UP, st[C.STATE_ATK_UP][0], st[C.STATE_ATK_UP][1])
            ev.set_state(st[C.STATE_UNDEAD], 1, pw)
            ev.on_buff_event(True, n, C.STATE_UNDEAD, st[C.STATE_UNDEAD][0], st[C.STATE_UNDEAD][1])
            ev.set_state(st[C.STATE_DEAD_COUNT], 1, pw)
            ev.on_buff_event(True, n, C.STATE_DEAD_COUNT, st[C.STATE_DEAD_COUNT][0], st[C.STATE_DEAD_COUNT][1])
        ev.use_feat_event(ev.feats[C.FEAT_MISFIT])
        ev.feats_enable[C.FEAT_MISFIT] = False


# ------------------ ビッグブラッグ
@func()
def check_big_bragg_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_BIG_BRAGG)
    ev.check_feat(C.FEAT_BIG_BRAGG)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_big_bragg_feat(ev):
    if ev.feats_enable.get(C.FEAT_BIG_BRAGG):
        ev.use_feat_event(ev.feats[C.FEAT_BIG_BRAGG])
        ev.feats_enable[C.FEAT_BIG_BRAGG] = False
        _foe_buff(ev, C.STATE_DEF_DOWN, Feat.pow(ev.feats[C.FEAT_BIG_BRAGG]), 3)


# ------------------ レッツナイフ
@func()
def check_lets_knife_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_LETS_KNIFE)
    ev.check_feat(C.FEAT_LETS_KNIFE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_lets_knife_feat(ev):
    if ev.feats_enable.get(C.FEAT_LETS_KNIFE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_LETS_KNIFE]) * len(ev.cc.owner.table)


@func()
def finish_lets_knife_feat(ev):
    if ev.feats_enable.get(C.FEAT_LETS_KNIFE):
        ev.feats_enable[C.FEAT_LETS_KNIFE] = False
        ev.use_feat_event(ev.feats[C.FEAT_LETS_KNIFE])
