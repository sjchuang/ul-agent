"""Batch 7: chara_card.rb 7627-8764（羅刹の構え〜毒竜燐，feat 72-93/326/330-332）。"""
import math
import types

from ..card import ARW, MOVE, SPC, SWD
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import func
from ..generated import consts as C

# chara_card.rb:558 IS_NOT_HOSTILE_DAMAGE = true
IS_NOT_HOSTILE_DAMAGE = True


def _status(target, st):
    return target.current_chara_card.status[st]


def _debuff_foe(ev, st, power, turn):
    """buffed = set_state(foe.cc.status[st], power, turn); on_buff_event(false, ...) if buffed"""
    foe = ev.foe
    buffed = ev.set_state(_status(foe, st), power, turn)
    if buffed:
        s = _status(foe, st)
        ev.on_buff_event(False, foe.current_chara_card_no, st, s[0], s[1])
    return buffed


def _buff_self(ev, st, power, turn):
    ev.set_state(ev.cc.status[st], power, turn)
    ev.on_buff_event(True, ev.owner.current_chara_card_no, st, ev.cc.status[st][0], ev.cc.status[st][1])


# ------------------ 羅刹の構え
@func()
def check_rakshasa_stance_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RAKSHASA_STANCE)
    ev.check_feat(C.FEAT_RAKSHASA_STANCE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def check_rakshasa_stance_state_change(ev):
    if ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.add_singlton_method_rakshasa_stance_feat()
        ev.on_feat_event(C.FEAT_RAKSHASA_STANCE)


@func()
def use_rakshasa_stance_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.use_feat_event(ev.feats[C.FEAT_RAKSHASA_STANCE])


@func()
def use_rakshasa_stance_feat_result(ev):
    if ev.cc and ev.cc.using and ev.owner.initiative_q() and ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.duel.tmp_damage = ev.duel.tmp_damage * 2


@func()
def on_rakshasa_stance_feat(ev):
    if ev.cc and ev.cc.using and ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.add_singlton_method_rakshasa_stance_feat()


def _rakshasa_greater_check(self, feat_no, type_, point):
    if type_ != SWD:
        return False
    ret = False
    value = 0
    for counter, a in enumerate(self.table):
        v = a.battle_point(type_)
        if v > 0:
            value += v
            self.feat_battle_table_on_list[feat_no] = self.feat_battle_table_on_list.get(feat_no, 0) | (1 << counter)
        if value >= point:
            ret = True
    return ret


def _rakshasa_get_battle_table_point(self, type_):
    ret = 0
    if type_ != SWD:
        return ret
    self.table_on_list = 0
    for counter, a in enumerate(self.table):
        tmp = a.battle_point(type_)
        if tmp > 0:
            self.table_on_list = self.table_on_list | (1 << counter)
            ret += tmp
    self.get_battle_table_focus_point(type_)
    return ret


@func()
def add_singlton_method_rakshasa_stance_feat(ev):
    # Ruby: owner の特異メソッドとして greater_check / get_battle_table_point を定義
    # Python: インスタンス属性（bound method）で同等にする
    owner = ev.owner
    if "greater_check" not in vars(owner):
        owner.greater_check = types.MethodType(_rakshasa_greater_check, owner)
        owner.get_battle_table_point = types.MethodType(_rakshasa_get_battle_table_point, owner)


@func()
def remove_singlton_method_rakshasa_stance_feat(ev):
    owner = ev.owner
    if "greater_check" in vars(owner):
        del owner.greater_check
        del owner.get_battle_table_point


@func()
def off_rakshasa_stance_feat(ev):
    if ev.cc and ev.cc.using and ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.remove_singlton_method_rakshasa_stance_feat()


@func()
def finish_rakshasa_stance_feat(ev):
    if ev.cc and ev.cc.using and ev.feats_enable.get(C.FEAT_RAKSHASA_STANCE):
        ev.remove_singlton_method_rakshasa_stance_feat()
        ev.feats_enable[C.FEAT_RAKSHASA_STANCE] = False


# ------------------ ムーンシャイン
@func()
def check_moon_shine_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MOON_SHINE)
    ev.check_feat(C.FEAT_MOON_SHINE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_moon_shine_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOON_SHINE):
        ev.cc.owner.tmp_power += 4


@func()
def finish_moon_shine_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOON_SHINE):
        ev.use_feat_event(ev.feats[C.FEAT_MOON_SHINE])
        dmg = 0
        aca = []
        for c in ev.duel.rng.shuffle(ev.foe.cards):
            if c.u_type == SPC or c.b_type == SPC:
                aca.append(c)
        for a in range(Feat.pow(ev.feats[C.FEAT_MOON_SHINE])):
            if a < len(aca) and aca[a]:
                dmg += ev.discard(ev.foe, aca[a])
        if dmg > 0:
            ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, dmg))
    ev.feats_enable[C.FEAT_MOON_SHINE] = False


# ------------------ ラプチュア
@func()
def check_rapture_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_RAPTURE)
    ev.check_feat(C.FEAT_RAPTURE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_rapture_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPTURE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_RAPTURE])


@func()
def finish_rapture_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAPTURE):
        ev.use_feat_event(ev.feats[C.FEAT_RAPTURE])


@func()
def use_rapture_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_RAPTURE):
        if ev.duel.tmp_damage <= 0:
            _debuff_foe(ev, C.STATE_PARALYSIS, 1, 2)
        ev.feats_enable[C.FEAT_RAPTURE] = False


# ------------------ ドゥームスデイ
@func()
def check_doomsday_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DOOMSDAY)
    ev.check_feat(C.FEAT_DOOMSDAY)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_doomsday_feat(ev):
    if ev.feats_enable.get(C.FEAT_DOOMSDAY):
        ev.use_feat_event(ev.feats[C.FEAT_DOOMSDAY])
        ev.feats_enable[C.FEAT_DOOMSDAY] = False
        pw = Feat.pow(ev.feats[C.FEAT_DOOMSDAY])
        turn = pw - 10 if pw > 10 else pw
        if pw > 10:
            _debuff_foe(ev, C.STATE_POISON, 1, turn)
        if ev.foe.distance == 1:
            _debuff_foe(ev, C.STATE_STONE, 1, turn)
        elif ev.foe.distance == 2:
            st = C.STATE_PARALYSIS if pw > 10 else C.STATE_POISON
            _debuff_foe(ev, st, 1, turn)
        elif ev.foe.distance == 3:
            _debuff_foe(ev, C.STATE_BERSERK, 1, turn)


# ------------------ hellboundheart
@func()
def check_hell_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HELL)
    ev.check_feat(C.FEAT_HELL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hell_feat(ev):
    pass


@func()
def finish_hell_feat(ev):
    if ev.feats_enable.get(C.FEAT_HELL):
        ev.feats_enable[C.FEAT_HELL] = False
        ev.use_feat_event(ev.feats[C.FEAT_HELL])
        pw = Feat.pow(ev.feats[C.FEAT_HELL])
        d = (ev.cc.owner.get_battle_table_point(SWD) + ev.cc.owner.get_battle_table_point(ARW)) / float(pw)
        d = math.ceil(d) if pw < 5 else int(d)
        ev.duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, d))


# ------------------ スーパーヒロイン
@func()
def check_awaking_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_AWAKING)
    ev.check_feat(C.FEAT_AWAKING)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_awaking_feat(ev):
    if ev.feats_enable.get(C.FEAT_AWAKING):
        ev.use_feat_event(ev.feats[C.FEAT_AWAKING])
        ev.feats_enable[C.FEAT_AWAKING] = False
        pw = Feat.pow(ev.feats[C.FEAT_AWAKING])
        _buff_self(ev, C.STATE_ATK_UP, 6, pw)
        _buff_self(ev, C.STATE_DEF_UP, 4, pw)
        _buff_self(ev, C.STATE_MOVE_UP, 1, pw)


# ------------------ 近距離移動
@func()
def check_moving_one_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MOVING_ONE)
    ev.check_feat(C.FEAT_MOVING_ONE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_moving_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE):
        if ev.cc.level > ev.foe.current_chara_card.level:
            ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_MOVING_ONE])


@func()
def finish_moving_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOVING_ONE):
        ev.use_feat_event(ev.feats[C.FEAT_MOVING_ONE])
        ev.feats_enable[C.FEAT_MOVING_ONE] = False
        ev.cc.owner.move_action(-3)
        ev.cc.foe.move_action(-3)


# ------------------ 下位防御
@func()
def check_arrogant_one_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ARROGANT_ONE)
    ev.check_feat(C.FEAT_ARROGANT_ONE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_arrogant_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROGANT_ONE):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_ARROGANT_ONE])


@func()
def finish_arrogant_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_ARROGANT_ONE):
        ev.use_feat_event(ev.feats[C.FEAT_ARROGANT_ONE])
        ev.feats_enable[C.FEAT_ARROGANT_ONE] = False
        const_damage = 3 if Feat.pow(ev.feats[C.FEAT_ARROGANT_ONE]) > 4 else 1
        if ev.cc.level > ev.foe.current_chara_card.level:
            ev.duel.first_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, const_damage))


# ------------------ 食らうもの
@func()
def check_eating_one_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_EATING_ONE)
    ev.check_feat(C.FEAT_EATING_ONE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_eating_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_EATING_ONE):
        bonus = 0
        pw = Feat.pow(ev.feats[C.FEAT_EATING_ONE])
        if pw == 6:
            if ev.foe.current_chara_card.status[C.STATE_STONE][1] > 0:
                bonus = 2
        ev.cc.owner.tmp_power += ev.cc.owner.table_point_check(MOVE) * (pw + bonus)


@func()
def finish_eating_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_EATING_ONE):
        ev.feats_enable[C.FEAT_EATING_ONE] = False
        ev.use_feat_event(ev.feats[C.FEAT_EATING_ONE])
        ev.cc.owner.move_action(1)
        ev.cc.foe.move_action(1)


# ------------------ 蘇るもの
@func()
def check_reviving_one_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_REVIVING_ONE)
    ev.check_feat(C.FEAT_REVIVING_ONE)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_reviving_one_feat(ev):
    if ev.feats_enable.get(C.FEAT_REVIVING_ONE):
        ev.use_feat_event(ev.feats[C.FEAT_REVIVING_ONE])
        ev.feats_enable[C.FEAT_REVIVING_ONE] = False
        pw = Feat.pow(ev.feats[C.FEAT_REVIVING_ONE])
        _buff_self(ev, C.STATE_REGENE, 1, pw)
        if pw > 3:
            _buff_self(ev, C.STATE_ATK_UP, 4, pw)
            _buff_self(ev, C.STATE_DEF_UP, 4, pw)
            if ev.owner.hit_point() > 0:
                ev.owner.healed_event(1)
        _debuff_foe(ev, C.STATE_STONE, 1, pw)


# ------------------ ホワイトライト
@func()
def check_white_light_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_WHITE_LIGHT)
    ev.check_feat(C.FEAT_WHITE_LIGHT)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_white_light_feat(ev):
    if ev.feats_enable.get(C.FEAT_WHITE_LIGHT):
        ev.use_feat_event(ev.feats[C.FEAT_WHITE_LIGHT])
        ev.feats_enable[C.FEAT_WHITE_LIGHT] = False
        p = Feat.pow(ev.feats[C.FEAT_WHITE_LIGHT])
        if ev.foe.current_chara_card.hp == ev.foe.hit_point():
            p *= 2
        cards = ev.duel.deck.draw_cards_event(p)
        for c in cards:
            ev.cc.owner.dealed_event(c)
        ev.cc.owner.special_dealed_event(cards)


# ------------------ クリスタル・M
@func()
def check_crystal_shield_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_CRYSTAL_SHIELD)
    ev.check_feat(C.FEAT_CRYSTAL_SHIELD)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_crystal_shield_feat(ev):
    if ev.feats_enable.get(C.FEAT_CRYSTAL_SHIELD):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_CRYSTAL_SHIELD])


@func()
def use_after_crystal_shield_feat(ev):
    if ev.feats_enable.get(C.FEAT_CRYSTAL_SHIELD):
        ev.use_feat_event(ev.feats[C.FEAT_CRYSTAL_SHIELD])
        tmp_table = list(ev.owner.battle_table())
        ev.owner.table = []          # Ruby: owner.battle_table = []
        ev.cc.owner.grave_dealed_event(tmp_table)
        ev.feats_enable[C.FEAT_CRYSTAL_SHIELD] = False


@func()
def finish_crystal_shield_feat(ev):
    pass


# ------------------ スノーボーリング
@func()
def check_snow_balling_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SNOW_BALLING)
    ev.check_feat(C.FEAT_SNOW_BALLING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_snow_balling_feat(ev):
    if ev.feats_enable.get(C.FEAT_SNOW_BALLING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_SNOW_BALLING])


@func()
def finish_snow_balling_feat(ev):
    if ev.feats_enable.get(C.FEAT_SNOW_BALLING):
        ev.use_feat_event(ev.feats[C.FEAT_SNOW_BALLING])


@func()
def use_snow_balling_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_SNOW_BALLING):
        if ev.duel.tmp_damage > 0:
            ev.snow_balling_const_actuated = True


@func()
def use_snow_balling_feat_const_damage(ev):
    if ev.feats_enable.get(C.FEAT_SNOW_BALLING):
        if ev.snow_balling_const_actuated:
            ev.attribute_party_damage(ev.foe, ev.get_hps(ev.foe), 2, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_RANDOM)
        ev.feats_enable[C.FEAT_SNOW_BALLING] = False
        ev.snow_balling_const_actuated = False


# ------------------ オビチュアリ
@func()
def check_obituary_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_OBITUARY)
    ev.check_feat(C.FEAT_OBITUARY)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_obituary_feat(ev):
    if ev.feats_enable.get(C.FEAT_OBITUARY):
        n = sum(1 for v in ev.foe.hit_points if v == 0)
        n += sum(1 for i, v in enumerate(ev.owner.hit_points)
                 if i != ev.owner.current_chara_card_no and v == 0)
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_OBITUARY]) * n


@func()
def finish_obituary_feat(ev):
    if ev.feats_enable.get(C.FEAT_OBITUARY):
        ev.use_feat_event(ev.feats[C.FEAT_OBITUARY])


@func()
def use_obituary_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_OBITUARY):
        if ev.duel.tmp_damage > 0:
            ev.duel.get_event_deck(ev.foe).freez_event_cards(1)
        ev.feats_enable[C.FEAT_OBITUARY] = False


# ------------------ ソルベントレイン
@func()
def check_solvent_rain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SOLVENT_RAIN)
    ev.check_feat(C.FEAT_SOLVENT_RAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_solvent_rain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SOLVENT_RAIN):
        p = 10
        cnt = len(ev.cc.owner.battle_table())
        th1, th2 = 10, 15
        if Feat.pow(ev.feats[C.FEAT_SOLVENT_RAIN]) == 7:
            cnt += len(ev.foe.battle_table())
            from .. import db as _db
            if _db.USE_REVIVE:
                th1, th2 = 11, 16               # Revive 版 Ex：雙方合計 11 張以上 +10、16 張以上 +15
        if cnt >= th1:
            p += 10
        if cnt >= th2:
            p += 15
        ev.cc.owner.tmp_power += p


@func()
def finish_solvent_rain_feat(ev):
    if ev.feats_enable.get(C.FEAT_SOLVENT_RAIN):
        ev.feats_enable[C.FEAT_SOLVENT_RAIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_SOLVENT_RAIN])
        if Feat.pow(ev.feats[C.FEAT_SOLVENT_RAIN]) == 7:
            dead_count_turn = 3
            debuff_times = 2
            owner, foe = ev.owner, ev.foe
            hps = [[False, i] for i, v in enumerate(foe.hit_points) if v > 0]
            hps += [[True, i] for i, v in enumerate(owner.hit_points)
                    if i != owner.current_chara_card_no and v > 0]
            own_buff = ev.rand(4) != 0
            if len(hps) == 1 or own_buff:
                hps = [[True, owner.current_chara_card_no]] + ev.duel.rng.shuffle(hps)
            else:
                hps = ev.duel.rng.shuffle(hps)
            for i in range(debuff_times):
                player = hps[i][0]
                target = owner if player else foe
                st = target.chara_cards[hps[i][1]].status[C.STATE_DEAD_COUNT]
                buffed = ev.set_state(st, 1, dead_count_turn)
                if buffed:
                    ev.on_buff_event(player, hps[i][1], C.STATE_DEAD_COUNT, st[0], st[1])


# ------------------ ソルベントレイン(R)
@func()
def check_solvent_rain_r_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_SOLVENT_RAIN_R)
    ev.check_feat(C.FEAT_SOLVENT_RAIN_R)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_solvent_rain_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_SOLVENT_RAIN_R):
        p = 10
        cnt = len(ev.cc.owner.battle_table()) + len(ev.foe.battle_table())
        if cnt >= 10:
            p += 10
        if cnt >= 15:
            p += 15
        ev.cc.owner.tmp_power += p


@func()
def finish_solvent_rain_r_feat(ev):
    if ev.feats_enable.get(C.FEAT_SOLVENT_RAIN_R):
        ev.feats_enable[C.FEAT_SOLVENT_RAIN_R] = False
        ev.use_feat_event(ev.feats[C.FEAT_SOLVENT_RAIN_R])


# ------------------ 知覚の扉
@func()
def check_awaking_door_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_AWAKING_DOOR)
    ev.check_feat(C.FEAT_AWAKING_DOOR)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_awaking_door_feat(ev):
    if ev.feats_enable.get(C.FEAT_AWAKING_DOOR):
        ev.use_feat_event(ev.feats[C.FEAT_AWAKING_DOOR])
        ev.feats_enable[C.FEAT_AWAKING_DOOR] = False
        pw = Feat.pow(ev.feats[C.FEAT_AWAKING_DOOR])
        r = ev.rand(3)
        if r == 0:
            _buff_self(ev, C.STATE_ATK_UP, 5, pw)
        elif r == 1:
            _buff_self(ev, C.STATE_DEF_UP, 5, pw)
        elif r == 2:
            _buff_self(ev, C.STATE_MOVE_UP, 1, pw)
        if ev.owner.hit_point() > 0:
            ev.owner.damaged_event(1, IS_NOT_HOSTILE_DAMAGE)


# ------------------ オーバードウズ
@func()
def check_over_dose_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_OVER_DOSE)
    ev.check_feat(C.FEAT_OVER_DOSE)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_over_dose_feat(ev):
    if ev.feats_enable.get(C.FEAT_OVER_DOSE):
        mod = ev.cc.owner.current_hit_point() * 2
        mod_max = Feat.pow(ev.feats[C.FEAT_OVER_DOSE])
        ev.cc.owner.tmp_power += mod_max if mod > mod_max else mod


@func()
def finish_over_dose_feat(ev):
    if ev.feats_enable.get(C.FEAT_OVER_DOSE):
        ev.feats_enable[C.FEAT_OVER_DOSE] = False
        ev.use_feat_event(ev.feats[C.FEAT_OVER_DOSE])


# ------------------ レイザーズエッジ
def _razors_f_no(ev):
    f = ev.feats.get(C.FEAT_RAZORS_EDGE)
    return C.FEAT_RAZORS_EDGE if (f is not None and f is not False) else C.FEAT_EX_RAZORS_EDGE


@func()
def check_razors_edge_feat(ev):
    f_no = _razors_f_no(ev)
    ev.cc.owner.reset_feat_on_cards(f_no)
    ev.check_feat(f_no)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_razors_edge_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAZORS_EDGE) or ev.feats_enable.get(C.FEAT_EX_RAZORS_EDGE):
        ev.foe.tmp_power = ev.foe.tmp_power // 2


@func()
def use_razors_edge_feat_dice_attr(ev):
    if ev.feats_enable.get(C.FEAT_RAZORS_EDGE) or ev.feats_enable.get(C.FEAT_EX_RAZORS_EDGE):
        ev.foe.point_check_silence(POINT_CHECK_BATTLE)
        ev.foe.point_rewrite_event()


@func()
def finish_razors_edge_feat(ev):
    if ev.feats_enable.get(C.FEAT_RAZORS_EDGE) or ev.feats_enable.get(C.FEAT_EX_RAZORS_EDGE):
        f_no = _razors_f_no(ev)
        ev.use_feat_event(ev.feats.get(f_no))
        ev.feats_enable[f_no] = False
        if ev.feats_enable.get(C.FEAT_OVER_DOSE) or ev.feats_enable.get(C.FEAT_THUNDER_STRUCK):
            ev.owner.healed_event(Feat.pow(ev.feats.get(f_no)))


# ------------------ ヘルズベル
@func()
def check_hells_bell_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_HELLS_BELL)
    ev.check_feat(C.FEAT_HELLS_BELL)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_hells_bell_feat(ev):
    pass


@func()
def finish_hells_bell_feat(ev):
    if ev.feats_enable.get(C.FEAT_HELLS_BELL):
        ev.feats_enable[C.FEAT_HELLS_BELL] = False
        ev.use_feat_event(ev.feats[C.FEAT_HELLS_BELL])
        pw = Feat.pow(ev.feats[C.FEAT_HELLS_BELL])
        hps_f = [i for i, v in enumerate(ev.foe.hit_points) if v > 0]
        if len(hps_f) > 0:
            ev.attribute_party_damage(ev.foe, hps_f, pw, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL)
        hps_o = [i for i, v in enumerate(ev.owner.hit_points) if v > 0 and i != ev.owner.current_chara_card_no]
        if len(hps_o) > 0:
            ev.attribute_party_damage(ev.owner, hps_o, pw, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_ALL, 1,
                                      IS_NOT_HOSTILE_DAMAGE)
        if ev.feats_enable.get(C.FEAT_OVER_DOSE) or ev.feats_enable.get(C.FEAT_THUNDER_STRUCK):
            ev.owner.healed_event(pw)


# ------------------ ドレインシード
@func()
def check_drain_seed_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DRAIN_SEED)
    ev.check_feat(C.FEAT_DRAIN_SEED)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_drain_seed_feat(ev):
    if ev.feats_enable.get(C.FEAT_DRAIN_SEED):
        ev.use_feat_event(ev.feats[C.FEAT_DRAIN_SEED])
        ev.feats_enable[C.FEAT_DRAIN_SEED] = False
        pw = Feat.pow(ev.feats[C.FEAT_DRAIN_SEED])
        _buff_self(ev, C.STATE_REGENE, 1, pw)
        _debuff_foe(ev, C.STATE_POISON, 1, pw)


# ------------------ 攻撃吸収
@func()
def check_atk_drain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ATK_DRAIN)
    ev.check_feat(C.FEAT_ATK_DRAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_atk_drain_feat(ev):
    pass


@func()
def finish_atk_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_ATK_DRAIN):
        ev.feats_enable[C.FEAT_ATK_DRAIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_ATK_DRAIN])
        _debuff_foe(ev, C.STATE_ATK_DOWN, Feat.pow(ev.feats[C.FEAT_ATK_DRAIN]), 3)


# ------------------ 防御吸収
@func()
def check_def_drain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_DEF_DRAIN)
    ev.check_feat(C.FEAT_DEF_DRAIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_def_drain_feat(ev):
    pass


@func()
def finish_def_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_DEF_DRAIN):
        ev.feats_enable[C.FEAT_DEF_DRAIN] = False
        ev.use_feat_event(ev.feats[C.FEAT_DEF_DRAIN])
        _debuff_foe(ev, C.STATE_DEF_DOWN, Feat.pow(ev.feats[C.FEAT_DEF_DRAIN]), 3)


# ------------------ 混沌の翼
@func()
def check_mov_drain_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_MOV_DRAIN)
    ev.check_feat(C.FEAT_MOV_DRAIN)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def finish_mov_drain_feat(ev):
    if ev.feats_enable.get(C.FEAT_MOV_DRAIN):
        ev.use_feat_event(ev.feats[C.FEAT_MOV_DRAIN])
        ev.feats_enable[C.FEAT_MOV_DRAIN] = False
        _debuff_foe(ev, C.STATE_MOVE_DOWN, Feat.pow(ev.feats[C.FEAT_MOV_DRAIN]), 3)


# ------------------ 毒竜燐
@func()
def check_poison_skin_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_POISON_SKIN)
    ev.check_feat(C.FEAT_POISON_SKIN)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)


@func()
def use_poison_skin_feat(ev):
    if ev.feats_enable.get(C.FEAT_POISON_SKIN):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_POISON_SKIN])


@func()
def finish_poison_skin_feat(ev):
    if ev.feats_enable.get(C.FEAT_POISON_SKIN):
        ev.use_feat_event(ev.feats[C.FEAT_POISON_SKIN])


@func()
def use_poison_skin_feat_damage(ev):
    if ev.feats_enable.get(C.FEAT_POISON_SKIN):
        if ev.duel.tmp_damage <= 0:
            _debuff_foe(ev, C.STATE_POISON, 1, 3)
        ev.feats_enable[C.FEAT_POISON_SKIN] = False
