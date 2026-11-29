"""Batch 3 用的暫時補丁：batch 0 的 attribute_damage / instant_kill_guard? 尚未載入時提供最小實作。

只在 FUNCS 裡沒有同名函式時才註冊（ext_ 檔在所有 bNN 之後載入，所以 batch 0 完成後會自動讓位）。
attribute_damage 只實作 ATTRIBUTE_CONSTANT（batch 3 唯一用到的屬性），其餘屬性直接報錯。
"""
from ..db import PassiveSkill
from ..events import FUNCS
from ..generated import consts as C

if "instant_kill_guard_q" not in FUNCS:
    def instant_kill_guard_q(ev, target):
        tcc = target.current_chara_card
        for pid in tcc.passive_ids:
            pno = PassiveSkill.passive_skill_no(pid)
            if pno in (C.PASSIVE_INSTANT_KILL_GUARD, C.PASSIVE_LINKAGE, C.PASSIVE_CREATOR):
                target.instant_kill_damage = PassiveSkill.pow(tcc.event.passives[pno])
                return True
        return False
    FUNCS["instant_kill_guard_q"] = instant_kill_guard_q

if "attribute_damage" not in FUNCS:
    def attribute_damage(ev, attribute, target, d=0):
        ret = 0
        tcc = target.current_chara_card
        if tcc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] > 0 and d > 0:
            if attribute not in (C.ATTRIBUTE_DEATH, C.ATTRIBUTE_DIFF):
                ss = tcc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE]
                ev.set_state(ss, 1, ss[1] - 1)
                if ev.cc.special_status[C.SPECIAL_STATE_SHARPEN_EDGE][1] == 0:
                    tcc.finish_sharpen_edge_feat()
                target.duel_message_event(C.DUEL_MSGDLG_AVOID_DAMAGE, d)
                return ret
        if attribute != C.ATTRIBUTE_CONSTANT:
            raise NotImplementedError("ext_b03 fallback attribute_damage: only ATTRIBUTE_CONSTANT")
        if target.invincible:
            ret = 0
        elif target.is_indomitable:
            dmg = target.hit_point() - 1 if target.hit_point() - d < 1 else d
            ret = 0 if dmg < 0 else dmg
        elif target.const_damage_guard:
            ev.use_volition_deflect_feat_damage(d)
            ret = 0
        elif tcc.special_status[C.SPECIAL_STATE_CONST_COUNTER][1] > 0 and \
                tcc.special_status[C.SPECIAL_STATE_CONST_COUNTER][0] >= d:
            ev.owner.damaged_event(ev.attribute_damage(C.ATTRIBUTE_REFLECTION, ev.owner, d))
            ret = 0
        elif tcc.status[C.STATE_UNDEAD2][1] > 0:
            ret = 0
        else:
            ret = d
        return ret
    FUNCS["attribute_damage"] = attribute_damage
