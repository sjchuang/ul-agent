"""Batch 11: chara_card.rb 11767-12898.

Feats: 白鴉(162) / 深紅の月(163, EX 327) / 黒い太陽(164) / ジラソーレ(165) / ビオレッタ(166) /
ディジタリス(167) / ロスマリーノ(168) / 八葉(169) / 鉄石の構え(170) / 絶塵剣(171) / 夢幻(172) /
絶望の叫び(173) / 暗黒神の歌(174) / 守護霊の魂(175) / 殺戮器官(176) / 愚者の手(177) / 時の種子(178) /
運命の鉄門(179) / ザ・ギャザラー(180) / ザ・ジャッジ(181) / ザ・ドリーム(182) /
ジ・ワン・アボヴ・オール(183) / アンチセプティック・F(184) / シルバーマシン(185)
"""
from __future__ import annotations

from .. import db as _db
from ..card import SPC
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE
from ..events import Hook, func
from ..generated import consts as C

# chara_card.rb 557-564
IS_HOSTILE_DAMAGE = False
IS_NOT_HOSTILE_DAMAGE = True


def _t(v):
    """Ruby truthiness."""
    return v is not None and v is not False


def _fe(ev, no):
    return _t(ev.feats_enable.get(no))


def _pw(ev, no):
    return Feat.pow(ev.feats[no])


def _check(ev, no, pc):
    ev.cc.owner.reset_feat_on_cards(no)
    ev.check_feat(no)
    ev.cc.owner.point_check(pc)


def _rv(ev, no, *ids):
    """Revive 模式且該 feat_no 目前掛的是指定的技能 id。"""
    return _db.USE_REVIVE and ev.feats.get(no) in ids


_MONSTER_KINDS = (C.CC_KIND_MONSTAR, C.CC_KIND_BOSS_MONSTAR, C.CC_KIND_PROFOUND_BOSS, C.CC_KIND_RARE_MONSTER)


def _min_by_hp(pairs):
    # Ruby: pairs.sort{ |a,b| a[1] <=> b[1] }[0]
    return sorted(pairs, key=lambda p: p[1])[0]


# ------------------ 白鴉 ------------------
@func()
def check_white_crow_feat(ev):
    _check(ev, C.FEAT_WHITE_CROW, POINT_CHECK_MOVE)


@func()
def finish_white_crow_feat(ev):
    if _fe(ev, C.FEAT_WHITE_CROW):
        ev.feats_enable[C.FEAT_WHITE_CROW] = False
        ev.use_feat_event(ev.feats[C.FEAT_WHITE_CROW])
        point = 0
        for i, c in enumerate(ev.cc.status):
            if c[1] > 0 and i != C.STATE_CONTROL:
                point += 1
        for i, c in enumerate(ev.foe.current_chara_card.status):
            if c[1] > 0 and i != C.STATE_CONTROL:
                point += 1
        ev.owner.cured_event()
        ev.foe.cured_event()
        ev.cc.owner.healed_event(point * _pw(ev, C.FEAT_WHITE_CROW))


# ------------------ 深紅の月 ------------------
def _red_moon_no(ev):
    return C.FEAT_RED_MOON if _t(ev.feats.get(C.FEAT_RED_MOON)) else C.FEAT_EX_RED_MOON


def _red_moon_enabled(ev):
    return _fe(ev, C.FEAT_RED_MOON) or _fe(ev, C.FEAT_EX_RED_MOON)


@func()
def check_red_moon_feat(ev):
    _check(ev, _red_moon_no(ev), POINT_CHECK_BATTLE)


@func()
def use_red_moon_feat(ev):
    if _red_moon_enabled(ev):
        if not _t(ev.lock):
            f_id = ev.feats[_red_moon_no(ev)]
            ev.cc.owner.tmp_power += ev.foe.tmp_power + Feat.pow(f_id)
            ev.lock = True
            ev.locked_value = ev.foe.tmp_power + Feat.pow(f_id)
        else:
            ev.cc.owner.tmp_power += ev.locked_value


@func()
def use_red_moon_feat_dice_attr(ev):
    if _red_moon_enabled(ev):
        f_id = ev.feats[_red_moon_no(ev)]
        owner = ev.owner
        ev.cc.owner.tmp_power = owner.battle_point_calc(owner.attack_type(), owner.attack_point()) \
            + ev.foe.tmp_power + Feat.pow(f_id)
        ev.lock = False
        owner.point_rewrite_event()


@func()
def finish_red_moon_feat(ev):
    if _red_moon_enabled(ev):
        ev.use_feat_event(ev.feats[_red_moon_no(ev)])


@func()
def use_red_moon_feat_damage(ev):
    if _red_moon_enabled(ev):
        if ev.duel.tmp_damage > 1:
            ev.cc.owner.healed_event(ev.duel.tmp_damage // 2)
        ev.feats_enable[_red_moon_no(ev)] = False


# ------------------ 黒い太陽 ------------------
@func()
def check_black_sun_feat(ev):
    _check(ev, C.FEAT_BLACK_SUN, POINT_CHECK_BATTLE)


@func()
def use_black_sun_feat(ev):
    pass


@func()
def finish_black_sun_feat(ev):
    if _fe(ev, C.FEAT_BLACK_SUN):
        ev.feats_enable[C.FEAT_BLACK_SUN] = False
        ev.use_feat_event(ev.feats[C.FEAT_BLACK_SUN])
        owner = ev.owner
        duel = ev.duel
        if _rv(ev, C.FEAT_BLACK_SUN, 571):
            # Revive 版 Ex：雙方受特殊同值傷害；自身 HP 8 以上時對手再 +2；自身 HP 不會低於 4
            sp = ev.cc.owner.get_battle_table_point(SPC)
            guard_hp = 4
            bonus = 2 if owner.hit_point() >= 8 else 0
            if owner.hit_point() > guard_hp:
                duel.first_entrant().damaged_event(min(sp, owner.hit_point() - guard_hp), IS_NOT_HOSTILE_DAMAGE)
            duel.second_entrant().damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, sp + bonus))
            return
        if _pw(ev, C.FEAT_BLACK_SUN) == 4:
            guard_hp = 8
            if owner.hit_point() > guard_hp:
                sp_dmg = ev.cc.owner.get_battle_table_point(SPC) + 4
                dmg_max = owner.hit_point() - guard_hp
                dmg = dmg_max if dmg_max < sp_dmg else sp_dmg
                duel.first_entrant().damaged_event(dmg, IS_NOT_HOSTILE_DAMAGE)
        else:
            if ev.cc.owner.get_battle_table_point(SPC) >= owner.hit_point():
                duel.first_entrant().damaged_event(owner.hit_point() - 1, IS_NOT_HOSTILE_DAMAGE)
            else:
                duel.first_entrant().damaged_event(ev.cc.owner.get_battle_table_point(SPC), IS_NOT_HOSTILE_DAMAGE)
        duel.second_entrant().damaged_event(ev.attribute_damage(
            C.ATTRIBUTE_CONSTANT, ev.foe,
            ev.cc.owner.get_battle_table_point(SPC) + _pw(ev, C.FEAT_BLACK_SUN)))


# ------------------ ジラソーレ ------------------
@func()
def check_girasole_feat(ev):
    _check(ev, C.FEAT_GIRASOLE, POINT_CHECK_BATTLE)


@func()
def use_girasole_feat(ev):
    if _fe(ev, C.FEAT_GIRASOLE):
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_GIRASOLE)


@func()
def finish_girasole_feat(ev):
    if _fe(ev, C.FEAT_GIRASOLE):
        ev.use_feat_event(ev.feats[C.FEAT_GIRASOLE])


@func()
def use_girasole_feat_damage(ev):
    if _fe(ev, C.FEAT_GIRASOLE):
        if ev.duel.tmp_damage > 0:
            ev.girasole_damage = ev.duel.tmp_damage
            # (Ruby builds an unused hps list here)
            ev.duel.tmp_damage = 0


@func()
def use_girasole_feat_const_damage(ev):
    if _fe(ev, C.FEAT_GIRASOLE):
        if _t(ev.passives_enable.get(C.PASSIVE_ROCK_CRUSHER)):
            ev.passives_enable[C.PASSIVE_ROCK_CRUSHER] = False
        if _t(ev.passives_enable.get(C.PASSIVE_DAMAGE_MULTIPLIER)):
            ev.passives_enable[C.PASSIVE_DAMAGE_MULTIPLIER] = False
        if _t(ev.girasole_damage) and ev.girasole_damage > 0:
            se = ev.duel.second_entrant()
            hps = [i for i, h in enumerate(se.hit_points) if i != se.current_chara_card_no and h > 0]
            if len(hps) > 0:
                ev.attribute_party_damage(ev.foe, hps, ev.girasole_damage, C.ATTRIBUTE_CONSTANT,
                                          C.TARGET_TYPE_RANDOM)
            else:
                se.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, ev.girasole_damage))
        ev.feats_enable[C.FEAT_GIRASOLE] = False
        ev.girasole_damage = 0


# ------------------ ビオレッタ ------------------
@func()
def check_violetta_feat(ev):
    _check(ev, C.FEAT_VIOLETTA, POINT_CHECK_MOVE)


@func()
def finish_violetta_feat(ev):
    if _fe(ev, C.FEAT_VIOLETTA):
        ev.use_feat_event(ev.feats[C.FEAT_VIOLETTA])
        ev.feats_enable[C.FEAT_VIOLETTA] = False
        buffs = [[C.STATE_POISON, 1, 2], [C.STATE_PARALYSIS, 1, 2], [C.STATE_ATK_DOWN, 5, 2],
                 [C.STATE_DEF_DOWN, 5, 2], [C.STATE_SEAL, 1, 1], [C.STATE_STONE, 1, 2],
                 [C.STATE_BIND, 1, 2], [C.STATE_DEAD_COUNT, 1, 5]]
        pw = _pw(ev, C.FEAT_VIOLETTA)
        if pw > 2 and ev.foe.current_chara_card.status[C.STATE_DEAD_COUNT][1] > 0:
            buffs.pop()
        sbuffs = ev.duel.rng.shuffle(buffs)
        for _ in range(pw):
            st = sbuffs.pop()
            fcc = ev.foe.current_chara_card
            buffed = ev.set_state(fcc.status[st[0]], st[1], st[2])
            if _t(buffed):
                fcc = ev.foe.current_chara_card
                ev.on_buff_event(False, ev.foe.current_chara_card_no, st[0],
                                 fcc.status[st[0]][0], fcc.status[st[0]][1])


# ------------------ ディジタリス ------------------
@func()
def check_digitale_feat(ev):
    _check(ev, C.FEAT_DIGITALE, POINT_CHECK_BATTLE)


@func()
def use_digitale_feat(ev):
    if _fe(ev, C.FEAT_DIGITALE):
        pw = _pw(ev, C.FEAT_DIGITALE)
        ev.cc.owner.tmp_power += 7 if pw == 9 else pw


@func()
def finish_digitale_feat(ev):
    if _fe(ev, C.FEAT_DIGITALE):
        ev.use_feat_event(ev.feats[C.FEAT_DIGITALE])


@func()
def use_digitale_feat_damage(ev):
    if _fe(ev, C.FEAT_DIGITALE):
        for i in range(len(ev.foe.current_chara_card.status)):
            if i == C.STATE_TARGET:
                continue
            fcc = ev.foe.current_chara_card
            if fcc.status[i][1] > 0:
                add_num = 3 if _pw(ev, C.FEAT_DIGITALE) == 9 else 2
                if _db.USE_REVIVE and fcc.kind not in _MONSTER_KINDS:
                    add_num -= 1                # Revive 版：延長 1（Ex 2）回合，對手是怪物卡時才再 +1
                if i == C.STATE_BLESS and (add_num + fcc.status[i][1]) > C.BLESS_MAX:
                    add_num = C.BLESS_MAX - fcc.status[i][1]
                buffed = ev.set_state(fcc.status[i], fcc.status[i][0], fcc.status[i][1] + add_num)
                fcc = ev.foe.current_chara_card
                if _t(fcc.status_update):
                    if _t(buffed):
                        ev.update_buff_event(False, i, fcc.status[i][0], ev.foe.current_chara_card_no, add_num)
                else:
                    if _t(buffed):
                        ev.on_buff_event(False, ev.foe.current_chara_card_no, i,
                                         fcc.status[i][0], fcc.status[i][1])
        ev.feats_enable[C.FEAT_DIGITALE] = False


# ------------------ ロスマリーノ ------------------
@func()
def check_rosmarino_feat(ev):
    _check(ev, C.FEAT_ROSMARINO, POINT_CHECK_BATTLE)


@func()
def use_rosmarino_feat(ev):
    pass


@func()
def finish_rosmarino_feat(ev):
    if _fe(ev, C.FEAT_ROSMARINO):
        ev.feats_enable[C.FEAT_ROSMARINO] = False
        ev.use_feat_event(ev.feats[C.FEAT_ROSMARINO])
        fe, se = ev.duel.first_entrant(), ev.duel.second_entrant()
        if _rv(ev, C.FEAT_ROSMARINO, 583):
            # Revive 版 Ex：與對戰隊伍中 HP 最高的角色互換（同值時優先場上角色）
            owner, foe = ev.owner, ev.foe
            alive = [i for i, h in enumerate(foe.hit_points) if h > 0]
            if alive:
                cur = foe.current_chara_card_no
                idx = max(alive, key=lambda i: (foe.hit_points[i], i == cur, -i))
                if idx != cur:
                    d = abs(owner.hit_point() - foe.hit_points[idx])
                    if owner.hit_point() > foe.hit_points[idx]:
                        owner.damaged_event(d, IS_NOT_HOSTILE_DAMAGE)
                        foe.party_healed_event(idx, d)
                    elif d > 0:
                        foe.party_damaged_event(idx, d)
                        owner.healed_event(d)
                    return
        dmg = abs(fe.hit_point() - se.hit_point())
        if fe.hit_point() > se.hit_point():
            fe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_HP_EXCHANGE, fe, dmg), IS_NOT_HOSTILE_DAMAGE)
            se.healed_event(dmg)
        else:
            se.damaged_event(ev.attribute_damage(C.ATTRIBUTE_HP_EXCHANGE, se, dmg))
            fe.healed_event(dmg)


# ------------------ 八葉 ------------------
@func()
def check_hachiyou_feat(ev):
    _check(ev, C.FEAT_HACHIYOU, POINT_CHECK_MOVE)


@func()
def finish_hachiyou_feat(ev):
    if _fe(ev, C.FEAT_HACHIYOU):
        ev.use_feat_event(ev.feats[C.FEAT_HACHIYOU])
        ev.feats_enable[C.FEAT_HACHIYOU] = False
        mhp = sum(ev.owner.hit_points_max)
        pw = _pw(ev, C.FEAT_HACHIYOU)
        if pw != 4:
            mhp_criteria = [20, 27, 34, 40]
        else:
            mhp_criteria = [1, 20, 27, 34, 40]
        st = ev.cc.status
        updated_state = []
        if mhp >= mhp_criteria[0]:
            ev.set_state(st[C.STATE_ATK_UP], pw, pw)
            updated_state.append(C.STATE_ATK_UP)
        if mhp >= mhp_criteria[1]:
            ev.set_state(st[C.STATE_DEF_UP], pw, pw)
            updated_state.append(C.STATE_DEF_UP)
        if mhp >= mhp_criteria[2]:
            ev.set_state(st[C.STATE_REGENE], 1, pw)
            updated_state.append(C.STATE_REGENE)
        if mhp >= mhp_criteria[3]:
            ev.set_state(st[C.STATE_ATK_UP], pw + 2, pw)
            ev.set_state(st[C.STATE_DEF_UP], pw + 1, pw)
        if pw == 4 and mhp >= mhp_criteria[4]:
            ev.set_state(st[C.STATE_MOVE_UP], 1, pw)
            updated_state.append(C.STATE_MOVE_UP)
        for s in sorted(updated_state):
            ev.on_buff_event(True, ev.owner.current_chara_card_no, s, ev.cc.status[s][0], ev.cc.status[s][1])


# ------------------ 鉄石の構え ------------------
@func()
def check_stone_care_feat(ev):
    _check(ev, C.FEAT_STONE_CARE, POINT_CHECK_BATTLE)


@func()
def use_stone_care_feat(ev):
    if _fe(ev, C.FEAT_STONE_CARE):
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_STONE_CARE)


@func()
def finish_stone_care_feat(ev):
    if _fe(ev, C.FEAT_STONE_CARE):
        ev.feats_enable[C.FEAT_STONE_CARE] = False
        ev.use_feat_event(ev.feats[C.FEAT_STONE_CARE])
        se = ev.duel.second_entrant()
        hps = [[i, h] for i, h in enumerate(se.hit_points) if i != se.current_chara_card_no and h > 0]
        if len(hps) > 0:
            se.party_healed_event(_min_by_hp(hps)[0], 3)


# ------------------ 絶塵剣 ------------------
@func()
def check_dust_sword_feat(ev):
    _check(ev, C.FEAT_DUST_SWORD, POINT_CHECK_BATTLE)


@func()
def use_dust_sword_feat(ev):
    if _fe(ev, C.FEAT_DUST_SWORD):
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_DUST_SWORD)


@func()
def finish_dust_sword_feat(ev):
    if _fe(ev, C.FEAT_DUST_SWORD):
        ev.use_feat_event(ev.feats[C.FEAT_DUST_SWORD])


@func()
def use_dust_sword_feat_damage(ev):
    if _fe(ev, C.FEAT_DUST_SWORD):
        if ev.duel.tmp_damage > 1:
            for i in range(len(ev.duel.first_entrant().hit_points)):
                if i != ev.cc.owner.current_chara_card_no and ev.cc.owner.hit_points[i] > 0:
                    ev.cc.owner.party_healed_event(i, ev.duel.tmp_damage // 2)
        ev.feats_enable[C.FEAT_DUST_SWORD] = False


# ------------------ 夢幻 ------------------
@func()
def check_illusion_feat(ev):
    _check(ev, C.FEAT_ILLUSION, POINT_CHECK_BATTLE)


@func()
def use_illusion_feat(ev):
    if _fe(ev, C.FEAT_ILLUSION):
        mhp = sum(ev.owner.hit_points_max)
        ev.cc.owner.tmp_power += mhp + _pw(ev, C.FEAT_ILLUSION)


@func()
def finish_illusion_feat(ev):
    if _fe(ev, C.FEAT_ILLUSION):
        ev.use_feat_event(ev.feats[C.FEAT_ILLUSION])


@func()
def use_illusion_feat_damage(ev):
    if _fe(ev, C.FEAT_ILLUSION):
        fe = ev.duel.first_entrant()
        hps = [i for i, h in enumerate(fe.hit_points) if h > 0]
        if len(hps) > 0:
            ev.attribute_party_damage(ev.owner, hps, 99, C.ATTRIBUTE_DEATH, C.TARGET_TYPE_HP_MIN, 1,
                                      IS_HOSTILE_DAMAGE)
        ev.feats_enable[C.FEAT_ILLUSION] = False


# ------------------ 絶望の叫び ------------------
@func()
def check_despair_shout_feat(ev):
    _check(ev, C.FEAT_DESPAIR_SHOUT, POINT_CHECK_MOVE)


@func()
def finish_despair_shout_feat(ev):
    if _fe(ev, C.FEAT_DESPAIR_SHOUT):
        ev.use_feat_event(ev.feats[C.FEAT_DESPAIR_SHOUT])
        ev.feats_enable[C.FEAT_DESPAIR_SHOUT] = False
        pw = _pw(ev, C.FEAT_DESPAIR_SHOUT)
        for sno in (C.STATE_ATK_DOWN, C.STATE_DEF_DOWN):
            fcc = ev.foe.current_chara_card
            if fcc.status[sno][1] > 0:
                buffed = ev.set_state(fcc.status[sno], fcc.status[sno][0] + pw, 3)
            else:
                buffed = ev.set_state(fcc.status[sno], pw, 3)
            if _t(buffed):
                fcc = ev.foe.current_chara_card
                ev.on_buff_event(False, ev.foe.current_chara_card_no, sno, fcc.status[sno][0], fcc.status[sno][1])


# ------------------ 暗黒神の歌 ------------------
@func()
def check_darkness_song_feat(ev):
    _check(ev, C.FEAT_DARKNESS_SONG, POINT_CHECK_BATTLE)


@func()
def use_darkness_song_feat(ev):
    if _fe(ev, C.FEAT_DARKNESS_SONG):
        ev.foe.tmp_power = ev.foe.tmp_power // _pw(ev, C.FEAT_DARKNESS_SONG)


@func()
def finish_darkness_song_feat(ev):
    if _fe(ev, C.FEAT_DARKNESS_SONG):
        ev.feats_enable[C.FEAT_DARKNESS_SONG] = False
        ev.use_feat_event(ev.feats[C.FEAT_DARKNESS_SONG])


# ------------------ 守護霊の魂 ------------------
@func()
def check_guard_spirit_feat(ev):
    _check(ev, C.FEAT_GUARD_SPIRIT, POINT_CHECK_MOVE)


@func()
def finish_guard_spirit_feat(ev):
    if _fe(ev, C.FEAT_GUARD_SPIRIT):
        ev.use_feat_event(ev.feats[C.FEAT_GUARD_SPIRIT])
        ev.feats_enable[C.FEAT_GUARD_SPIRIT] = False
        st = ev.cc.status[C.STATE_DEF_UP]
        pw = _pw(ev, C.FEAT_GUARD_SPIRIT)
        if st[1] > 0:
            ev.set_state(st, st[0] + pw, 3)
        else:
            ev.set_state(st, pw, 3)
        st = ev.cc.status[C.STATE_DEF_UP]
        ev.on_buff_event(True, ev.owner.current_chara_card_no, C.STATE_DEF_UP, st[0], st[1])


# ------------------ 殺戮器官 ------------------
@func()
def check_slaughter_organ_feat(ev):
    _check(ev, C.FEAT_SLAUGHTER_ORGAN, POINT_CHECK_MOVE)


@func()
def use_slaughter_organ_feat(ev):
    if _fe(ev, C.FEAT_SLAUGHTER_ORGAN):
        ev.cc.owner.tmp_power += ev.cc.owner.tmp_power


@func()
def finish_slaughter_organ_feat(ev):
    if _fe(ev, C.FEAT_SLAUGHTER_ORGAN):
        ev.use_feat_event(ev.feats[C.FEAT_SLAUGHTER_ORGAN])
        ev.on_transform_sequence(True)


@func()
def finish_turn_slaughter_organ_feat(ev):
    if _fe(ev, C.FEAT_SLAUGHTER_ORGAN):
        ev.feats_enable[C.FEAT_SLAUGHTER_ORGAN] = False
        ev.off_transform_sequence(True)


# ------------------ 愚者の手 ------------------
@func()
def check_fools_hand_feat(ev):
    _check(ev, C.FEAT_FOOLS_HAND, POINT_CHECK_BATTLE)


@func()
def use_fools_hand_feat(ev):
    if _fe(ev, C.FEAT_FOOLS_HAND):
        ev.cc.owner.tmp_power += sum(1 for h in ev.foe.hit_points if h > 0) * _pw(ev, C.FEAT_FOOLS_HAND)


@func()
def finish_fools_hand_feat(ev):
    if _fe(ev, C.FEAT_FOOLS_HAND):
        ev.use_feat_event(ev.feats[C.FEAT_FOOLS_HAND])


@func()
def use_fools_hand_feat_damage(ev):
    if _fe(ev, C.FEAT_FOOLS_HAND):
        if _fe(ev, C.FEAT_SLAUGHTER_ORGAN):
            ev.owner.damaged_event(sum(1 for h in ev.foe.hit_points if h > 0), IS_NOT_HOSTILE_DAMAGE)
        ev.feats_enable[C.FEAT_FOOLS_HAND] = False


# ------------------ 時の種子 ------------------
@func()
def check_time_seed_feat(ev):
    _check(ev, C.FEAT_TIME_SEED, POINT_CHECK_BATTLE)


@func()
def use_time_seed_feat(ev):
    pass


@func()
def finish_time_seed_feat(ev):
    if _fe(ev, C.FEAT_TIME_SEED):
        ev.feats_enable[C.FEAT_TIME_SEED] = False
        ev.use_feat_event(ev.feats[C.FEAT_TIME_SEED])
        h = int(ev.duel.turn * 0.5)
        pw = _pw(ev, C.FEAT_TIME_SEED)
        if h > pw:
            h = pw
        if _fe(ev, C.FEAT_SLAUGHTER_ORGAN):
            h = int(h * 0.5)
        if ev.owner.hit_point() > 0:
            ev.duel.second_entrant().healed_event(h)


# ------------------ 運命の鉄門 ------------------
@func()
def check_irongate_of_fate_feat(ev):
    _check(ev, C.FEAT_IRONGATE_OF_FATE, POINT_CHECK_BATTLE)


@func()
def use_irongate_of_fate_feat(ev):
    pass


@func()
def finish_irongate_of_fate_feat(ev):
    if _fe(ev, C.FEAT_IRONGATE_OF_FATE):
        ev.use_feat_event(ev.feats[C.FEAT_IRONGATE_OF_FATE])


@func()
def use_irongate_of_fate_feat_damage(ev):
    if _fe(ev, C.FEAT_IRONGATE_OF_FATE):
        owner, foe = ev.owner, ev.foe
        rv_ex = _rv(ev, C.FEAT_IRONGATE_OF_FATE, 631)
        if rv_ex:
            # Revive 版 Ex：HP+2；殺戮狀態時吸收對手 HP 2（不會使對手 HP 歸 0）；之後才即死判定
            if owner.hit_point() > 0:
                owner.healed_event(2)
            if _fe(ev, C.FEAT_SLAUGHTER_ORGAN) and foe.hit_point() > 1:
                d = min(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, foe, min(2, foe.hit_point() - 1)),
                        foe.hit_point() - 1)
                if d > 0:
                    foe.damaged_event(d)
                    if owner.hit_point() > 0:
                        owner.healed_event(d)
        hps_f = [[i, h] for i, h in enumerate(owner.hit_points) if owner.current_chara_card_no != i and h > 0]
        hps_s = [[i, h] for i, h in enumerate(foe.hit_points) if h > 0]
        if len(hps_f) > 0 and _min_by_hp(hps_f)[1] <= _min_by_hp(hps_s)[1]:
            ev.attribute_party_damage(owner, _min_by_hp(hps_f)[0], 99, C.ATTRIBUTE_DEATH, C.TARGET_TYPE_SINGLE,
                                      1, IS_NOT_HOSTILE_DAMAGE)
        else:
            if len(hps_s) > 0:
                foe.party_damaged_event(_min_by_hp(hps_s)[0], ev.attribute_damage(C.ATTRIBUTE_DEATH, foe))
        if not rv_ex and _fe(ev, C.FEAT_SLAUGHTER_ORGAN) and owner.hit_point() > 0:
            owner.healed_event(_pw(ev, C.FEAT_IRONGATE_OF_FATE))
        ev.feats_enable[C.FEAT_IRONGATE_OF_FATE] = False


# ------------------ ザ・ギャザラー ------------------
@func()
def check_gatherer_feat(ev):
    _check(ev, C.FEAT_GATHERER, POINT_CHECK_MOVE)


@func()
def use_gatherer_feat(ev):
    if _fe(ev, C.FEAT_GATHERER):
        ev.use_feat_event(ev.feats[C.FEAT_GATHERER])
        pw = _pw(ev, C.FEAT_GATHERER)
        if ev.owner.hit_point() > 0:
            ev.owner.healed_event(pw)
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, pw))


@func()
def use_next_gatherer_feat(ev):
    if _fe(ev, C.FEAT_GATHERER):
        ev.gatherer_tmp_table = list(ev.owner.battle_table())
        ev.owner.table = []  # owner.battle_table = []


@func()
def finish_gatherer_feat(ev):
    if _fe(ev, C.FEAT_GATHERER):
        if _t(ev.gatherer_tmp_table):
            ev.cc.owner.grave_dealed_event(ev.gatherer_tmp_table)
        ev.gatherer_tmp_table = None
        ev.feats_enable[C.FEAT_GATHERER] = False


@func()
def finish_dead_gatherer_feat(ev):
    if _fe(ev, C.FEAT_GATHERER):
        if _t(ev.gatherer_tmp_table):
            for c in ev.gatherer_tmp_table:
                c.throw()
        ev.gatherer_tmp_table = None
        ev.feats_enable[C.FEAT_GATHERER] = False


# ------------------ ザ・ジャッジ ------------------
@func()
def check_judge_feat(ev):
    _check(ev, C.FEAT_JUDGE, POINT_CHECK_BATTLE)


@func()
def use_judge_feat(ev):
    if _fe(ev, C.FEAT_JUDGE):
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_JUDGE)


@func()
def finish_judge_feat(ev):
    if _fe(ev, C.FEAT_JUDGE):
        ev.use_feat_event(ev.feats[C.FEAT_JUDGE])
        if ev.foe.tmp_power >= 10:
            ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_COUNTER, ev.foe, int(ev.foe.tmp_power * 0.1)))
        ev.feats_enable[C.FEAT_JUDGE] = False


@func()
def use_judge_feat_damage(ev):
    pass


# ------------------ ザ・ドリーム ------------------
@func()
def check_dream_feat(ev):
    _check(ev, C.FEAT_DREAM, POINT_CHECK_BATTLE)


@func()
def use_dream_feat(ev):
    if _fe(ev, C.FEAT_DREAM):
        n = len(ev.foe.battle_table())
        if _rv(ev, C.FEAT_DREAM, 638):
            n = max(n - 1, 0)                   # Revive 版（僅 638）：ATK+(對手所出牌數-1)×3
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_DREAM) * n


@func()
def finish_dream_feat(ev):
    if _fe(ev, C.FEAT_DREAM):
        ev.use_feat_event(ev.feats[C.FEAT_DREAM])


@func()
def use_dream_feat_damage(ev):
    if _fe(ev, C.FEAT_DREAM):
        ev.foe.damaged_event(ev.attribute_damage(C.ATTRIBUTE_CONSTANT, ev.foe, len(ev.foe.cards)))
        ev.feats_enable[C.FEAT_DREAM] = False


# ------------------ ジ・ワン・アボヴ・オール ------------------
@func()
def check_one_above_all_feat(ev):
    _check(ev, C.FEAT_ONE_ABOVE_ALL, POINT_CHECK_MOVE)
    if _rv(ev, C.FEAT_ONE_ABOVE_ALL, 643):
        # Revive 版 Ex 要回收對手丟出的移動牌：對手的牌在 determine_move_phase 內就被 move_phase_init 丟掉，
        # 所以在對手 move_phase_init_event 之前掛一個只做記錄的 hook（add_hook 會去重複；原版模式不會掛）
        ev.foe.add_hook("move_phase_init_event", "before", Hook(ev, "rv_one_above_all_keep_foe_table", 0))


@func()
def rv_one_above_all_keep_foe_table(ev):
    """Revive 專用：對手的移動牌被丟棄前先記下來（只記錄，不改任何狀態）。"""
    if _fe(ev, C.FEAT_ONE_ABOVE_ALL) and _rv(ev, C.FEAT_ONE_ABOVE_ALL, 643):
        ev.rv_one_above_all_foe_table = list(ev.foe.table)


@func()
def use_one_above_all_feat(ev):
    if _fe(ev, C.FEAT_ONE_ABOVE_ALL):
        ev.use_feat_event(ev.feats[C.FEAT_ONE_ABOVE_ALL])
        for _ in range(99):
            if len(ev.foe.cards) > 0:
                ev.steal_deal(ev.foe.cards[len(ev.foe.cards) - 1])
        if _rv(ev, C.FEAT_ONE_ABOVE_ALL, 643):
            self_dmg = 5                        # Revive 版 Ex：自己受到 5 傷害
        elif _db.USE_REVIVE:
            self_dmg = (ev.owner.current_hit_point_max() + 1) // 2   # Revive 版：最大 HP 一半，尾數進位
        else:
            self_dmg = int(ev.owner.current_hit_point_max() * 0.5)
        ev.owner.damaged_event(self_dmg, IS_NOT_HOSTILE_DAMAGE)
        if _rv(ev, C.FEAT_ONE_ABOVE_ALL, 643):
            # Revive 版 Ex：回收對手丟出的牌中數字最大的一張。「數字最大」比照 Ex叫化盛宴（b12）
            # 用 get_value_max（兩面取大）、同值取後出的那張；這個判定方式是推定的，說明沒寫。
            thrown = ev.rv_one_above_all_foe_table or []
            ev.rv_one_above_all_foe_table = None
            if thrown:
                keep = sorted(thrown, key=lambda c: c.get_value_max())[-1]
                deck = keep.deck
                if keep in deck.used_cards:
                    deck.use_grave_card(keep)
                elif keep in deck.deck_cards:   # 中途牌庫重洗過
                    deck.use_card(keep)
                ev.cc.owner.grave_dealed_event([keep])
        ev.feats_enable[C.FEAT_ONE_ABOVE_ALL] = False


# ------------------ アンチセプティック・F ------------------
@func()
def check_antiseptic_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_ANTISEPTIC)
    if ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC][1] < 1:
        ev.check_feat(C.FEAT_ANTISEPTIC)
    ev.cc.owner.point_check(POINT_CHECK_MOVE)


@func()
def use_antiseptic_feat(ev):
    if _fe(ev, C.FEAT_ANTISEPTIC) and _pw(ev, C.FEAT_ANTISEPTIC) > 0:
        ev.antiseptic_sp_count = ev.owner.get_battle_table_point(SPC)


@func()
def finish_antiseptic_feat(ev):
    if _fe(ev, C.FEAT_ANTISEPTIC):
        if _pw(ev, C.FEAT_ANTISEPTIC) > 0:
            if ev.antiseptic_sp_count >= 2:
                ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC], 1, 3)
        else:
            ev.set_state(ev.cc.special_status[C.SPECIAL_STATE_ANTISEPTIC], 1, 1)


@func()
def finish_turn_antiseptic_feat(ev):
    if _fe(ev, C.FEAT_ANTISEPTIC):
        ev.use_feat_event(ev.feats[C.FEAT_ANTISEPTIC])
        ev.owner.cured_event()
        for i in range(len(ev.cc.owner.hit_points)):
            if ev.cc.owner.hit_points[i] > 0:
                ev.cc.owner.party_healed_event(i, 1)


# ------------------ シルバーマシン ------------------
@func()
def check_silver_machine_feat(ev):
    _check(ev, C.FEAT_SILVER_MACHINE, POINT_CHECK_BATTLE)


@func()
def use_silver_machine_feat(ev):
    if _fe(ev, C.FEAT_SILVER_MACHINE):
        ev.cc.owner.tmp_power += _pw(ev, C.FEAT_SILVER_MACHINE)


@func()
def finish_silver_machine_feat(ev):
    pass


@func()
def finish_turn_silver_machine_feat(ev):
    if _fe(ev, C.FEAT_SILVER_MACHINE):
        ev.use_feat_event(ev.feats[C.FEAT_SILVER_MACHINE])
        foe = ev.foe
        for i in range(len(foe.hit_points)):
            dmg = ev.rand(3)
            if foe.current_chara_card_no == i and foe.hit_points[i] <= dmg:
                dmg = foe.hit_points[i] - 1
            if dmg > 0:
                ev.attribute_party_damage(foe, i, dmg)
        ev.feats_enable[C.FEAT_SILVER_MACHINE] = False
