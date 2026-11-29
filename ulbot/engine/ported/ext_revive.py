"""Revive 版（實際營運中的遊戲）新增、原版 chara_card.rb 沒有的技能（feat id 1732–1753）。

原版沒有對應的 Ruby 原始碼，效果依 data/revive/Feats.json 的說明（caption_tcn）實作，
掛點時機比照效果最接近的既有技能。只有 db.USE_REVIVE 時這些 id 才會出現在 feat_conditions() /
feat_inventories()，原版模式不會有任何角色帶到這裡的 feat_no，所以原版行為不受影響。

對應表 REVIVE_NEW_FEATS 是唯一的來源：porting/revive_conditions.py 讀它產生
generated/feat_conditions_revive.json（條件式走原版 Feat.condition_check_gen），db.py 再從那個檔案讀。

效果與原版相同、直接沿用既有 feat_no 的：
    1744 致命衝撞        → 113 FEAT_COUNTER_RUSH（pow 16，同原版 1605）
    1746/1747 櫻花草      → 266 FEAT_SMILE（pow 2，同原版 895）
    1748/1749 黃花九輪草  → 48  FEAT_RECOVERY（pow 2，同原版 896）
    1750/1751 附生荊      → 55  FEAT_DOUBLE_BODY（pow 0 = 尾數捨去，同原版 897）
    1752/1753 藍鈴花      → 268 FEAT_COLD_EYES（同原版 898）
新實作（feat_no 接在原版最大值 447 之後）：
    448 空靈之網、449 讚嘆外套、450 聖槍射擊、451 開闊眼界、452 致命格擋（Revive 版：多了防禦成功時回復）
"""
from __future__ import annotations

from ..card import ARW, DEF, MOVE, SPC, SWD
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE, POINT_CHECK_MOVE, Entrant
from ..events import RULES, Rule, func
from ..generated import consts as C
from ..generated import rules as R

# ---------------------------------------------------------------------------
# 常數
# ---------------------------------------------------------------------------
FEAT_ETHEREAL_NET = 448          # 空靈之網
FEAT_MARVEL_COAT = 449           # 讚嘆外套
FEAT_HOLY_LANCE_SHOT = 450       # 聖槍射擊
FEAT_BROADEN_HORIZONS = 451      # 開闊眼界
FEAT_DEADLY_BLOCK_HEAL = 452     # 致命格擋（Revive 版 1745）

# feat id → (feat_no, pow, dice_attribute 取自哪個原版技能 id；None = 空字串)
REVIVE_NEW_FEATS: dict[int, tuple[int, int, int | None]] = {
    1732: (FEAT_ETHEREAL_NET, 2, None), 1733: (FEAT_ETHEREAL_NET, 3, None), 1734: (FEAT_ETHEREAL_NET, 3, None),
    1735: (FEAT_MARVEL_COAT, 5, None), 1736: (FEAT_MARVEL_COAT, 5, None), 1737: (FEAT_MARVEL_COAT, 5, None),
    1738: (FEAT_HOLY_LANCE_SHOT, 8, None), 1739: (FEAT_HOLY_LANCE_SHOT, 9, None),
    1740: (FEAT_HOLY_LANCE_SHOT, 9, None),
    1741: (FEAT_BROADEN_HORIZONS, 0, None), 1742: (FEAT_BROADEN_HORIZONS, 0, None),
    1743: (FEAT_BROADEN_HORIZONS, 0, None),
    1744: (C.FEAT_COUNTER_RUSH, 16, 1605),
    1745: (FEAT_DEADLY_BLOCK_HEAL, 0, 404),
    1746: (C.FEAT_SMILE, 2, 895), 1747: (C.FEAT_SMILE, 2, 895),
    1748: (C.FEAT_RECOVERY, 2, 896), 1749: (C.FEAT_RECOVERY, 2, 896),
    1750: (C.FEAT_DOUBLE_BODY, 0, 897), 1751: (C.FEAT_DOUBLE_BODY, 0, 897),
    1752: (C.FEAT_COLD_EYES, 1, 898), 1753: (C.FEAT_COLD_EYES, 1, 898),
}

# 說明上各等級不同、但無法從 pow（= ATK/DEF 加值）看出來的數字
ETHEREAL_NET_TURN = {1732: 2, 1733: 3, 1734: 3}            # 「MOV-1」的回合數
MARVEL_COAT_MAX = {1735: 2, 1736: 3, 1737: 3}              # 最多獲得幾種效果
MARVEL_COAT_CARD_UP = {1735: 2, 1736: 3, 1737: 3}          # 特殊：行動卡數值上升量
BROADEN_HORIZONS_MAX = 3                                   # 最多獲得幾種效果（三個等級相同）
# 超過上限時的取捨：依說明列出的順序（兩個技能的列法不同，視為優先順序）
MARVEL_COAT_ORDER = (SWD, ARW, MOVE, SPC)
BROADEN_HORIZONS_ORDER = (ARW, SWD, DEF, MOVE, SPC)
HOLY_LANCE_ORDER = (SWD, DEF, MOVE, SPC)
# 開闊眼界「解除自身一個異常狀態」的選取順序：先比照惡意贈禮的負面狀態層級（chara_card.rb 20855 BAD_STATUS_REVOVARE），
# 都沒有才從其餘狀態挑（不解除增益與無法解除的狀態）
BAD_STATUS_TIERS = (
    (C.STATE_MOVE_DOWN, C.STATE_BIND),
    (C.STATE_PARALYSIS, C.STATE_ATK_DOWN, C.STATE_DEF_DOWN, C.STATE_POISON, C.STATE_SEAL, C.STATE_DARK),
    (C.STATE_BERSERK, C.STATE_STONE),
)
NOT_CURED = (C.STATE_ATK_UP, C.STATE_DEF_UP, C.STATE_MOVE_UP, C.STATE_REGENE, C.STATE_CONTROL)


# ---------------------------------------------------------------------------
# 條件「W<n>+」：任意種類、數值 n 以上的牌（oracle/gen_conditions.rb 產生的判斷式會呼叫）
# ---------------------------------------------------------------------------
def _face_value(a):
    return a.u_value if a.up_q() else a.b_value


def greater_check_wld_card(self, feat_no, mins):
    """桌上的牌（朝上那面的數值，不分種類）能否各自滿足 mins 的每個門檻（一張牌只能抵一個門檻）。"""
    mins = sorted(mins, reverse=True)
    vals = sorted((_face_value(a) for a in self.table), reverse=True)
    ok = len(vals) >= len(mins) and all(v >= m for v, m in zip(vals, mins))
    low = mins[-1] if mins else 0
    for counter, a in enumerate(self.table):
        if _face_value(a) >= low:
            self._on(feat_no, counter)
    return ok


if not hasattr(Entrant, "greater_check_wld_card"):
    Entrant.greater_check_wld_card = greater_check_wld_card


# ---------------------------------------------------------------------------
# 共用
# ---------------------------------------------------------------------------
def _check(ev, feat_no, point=POINT_CHECK_BATTLE):
    ev.cc.owner.reset_feat_on_cards(feat_no)
    ev.check_feat(feat_no)
    ev.cc.owner.point_check(point)


def _on(ev, feat_no):
    return bool(ev.feats_enable.get(feat_no))


def _table_effects(ev, order, limit):
    """桌上（朝上那面）出現的牌種，依 order 的順序取前 limit 種。"""
    types = ev.owner.get_table_card_types()
    return [t for t in order if t in types][:limit]


def _buff(ev, is_owner, entrant, state_no, power, turn):
    st = entrant.current_chara_card.status[state_no]
    if ev.set_state(st, power, turn):
        ev.on_buff_event(is_owner, entrant.current_chara_card_no, state_no, st[0], st[1])


# ===========================================================================
# 空靈之網（448）：ATK+pow；攻擊成功時對手「MOV-1」(N回合)，對手已是 MOV 降低時再 -0~1
# 掛點比照 毒牙 FEAT_RED_FANG（攻擊成功時給狀態）；疊加寫法比照 必殺架勢 FEAT_MORTAL_STYLE（已有狀態時強度 + 亂數）
# ===========================================================================
@func()
def check_ethereal_net_feat(ev):
    _check(ev, FEAT_ETHEREAL_NET)


@func()
def use_ethereal_net_feat(ev):
    if _on(ev, FEAT_ETHEREAL_NET):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[FEAT_ETHEREAL_NET])


@func()
def finish_ethereal_net_feat(ev):
    if _on(ev, FEAT_ETHEREAL_NET):
        ev.use_feat_event(ev.feats[FEAT_ETHEREAL_NET])


@func()
def use_ethereal_net_feat_damage(ev):
    if _on(ev, FEAT_ETHEREAL_NET):
        if ev.duel.tmp_damage > 0:
            foe = ev.foe
            st = foe.current_chara_card.status[C.STATE_MOVE_DOWN]
            turn = ETHEREAL_NET_TURN.get(ev.feats[FEAT_ETHEREAL_NET], 3)
            if st[1] > 0:
                power = st[0] + ev.rand(2)          # 再 -0~1
                turn = max(turn, st[1])             # 不縮短原本剩餘的回合數
            else:
                power = 1
            _buff(ev, False, foe, C.STATE_MOVE_DOWN, power, turn)
        ev.feats_enable[FEAT_ETHEREAL_NET] = False


# ===========================================================================
# 讚嘆外套（449）：DEF+pow；依丟出的牌種最多 N 種效果
#   劍/槍：DEF + 該種類合計值 ÷2（進位）   移動：攻擊結束時後退 1 格   特殊：回合中自己的行動卡數值 +N
# 掛點：DEF 加值同 黑暗漩渦（dp_calc_resolve）；後退與手牌數值在傷害階段結束後（「攻擊結束時」）；
#       手牌數值在回合結束（finish_turn_phase）還原 —— 被用掉的牌本來就會在丟棄時還原
# ===========================================================================
def _marvel_coat_effects(ev):
    return _table_effects(ev, MARVEL_COAT_ORDER, MARVEL_COAT_MAX.get(ev.feats[FEAT_MARVEL_COAT], 3))


@func()
def check_marvel_coat_feat(ev):
    _check(ev, FEAT_MARVEL_COAT)


@func()
def use_marvel_coat_feat(ev):
    if _on(ev, FEAT_MARVEL_COAT):
        owner = ev.cc.owner
        bonus = Feat.pow(ev.feats[FEAT_MARVEL_COAT])
        for t in _marvel_coat_effects(ev):
            if t in (SWD, ARW):
                bonus += (owner.table_point_check(t) + 1) // 2
        owner.tmp_power += bonus


@func()
def finish_marvel_coat_feat(ev):
    if _on(ev, FEAT_MARVEL_COAT):
        ev.use_feat_event(ev.feats[FEAT_MARVEL_COAT])
        ev.marvel_coat_effects = _marvel_coat_effects(ev)      # 傷害階段結束時桌面已清空，先記下來


@func()
def use_marvel_coat_feat_damage(ev):
    if _on(ev, FEAT_MARVEL_COAT):
        ev.feats_enable[FEAT_MARVEL_COAT] = False
        effects = ev.marvel_coat_effects or []
        ev.marvel_coat_effects = None
        owner = ev.cc.owner
        if SPC in effects:
            up = MARVEL_COAT_CARD_UP.get(ev.feats[FEAT_MARVEL_COAT], 3)
            saved = ev.marvel_coat_cards or []
            for c in owner.cards:
                if not (1 <= c.id <= 60):                       # 只改一般行動卡（同 閃電 / 整法）
                    continue
                before = (c.u_value, c.b_value, c.rewritten)
                if 0 < c.u_value < 9:
                    c.rewrite_u_value(min(9, c.u_value + up))
                if 0 < c.b_value < 9:
                    c.rewrite_b_value(min(9, c.b_value + up))
                if (c.u_value, c.b_value) != before[:2]:
                    saved.append((c, before, (c.u_value, c.b_value)))
            ev.marvel_coat_cards = saved
        if MOVE in effects and owner.hit_point() > 0:
            owner.move_action(1)
            ev.cc.foe.move_action(1)


@func()
def finish_marvel_coat_feat_turn(ev):
    """回合結束：把還留在手上、數值仍是加過的牌還原（這條規則沒有 use_end? 的移除條件，換角後也會執行）。"""
    saved = ev.marvel_coat_cards
    if not saved:
        return
    ev.marvel_coat_cards = None
    hand = ev.owner.cards if ev.owner else []
    for c, before, after in saved:
        if any(c is x for x in hand) and (c.u_value, c.b_value) == after:
            c.u_value, c.b_value, c.rewritten = before


# ===========================================================================
# 聖槍射擊（450）：ATK+pow；對手的 MOV 降低量 ×1 的追加傷害；
#   丟出槍以外的牌時，依牌種把本次戰鬥造成的傷害也給對手隊伍中對應的角色
#   （劍：HP 最低、盾：HP 最高、移動：等級最高、特殊：稀有度最高）
# 掛點：追加傷害比照 撩亂射擊 FEAT_SCRATCH_FIRE（擲骰後加到 tmp_damage）；
#       分給隊伍比照 紅炎 FEAT_HELL_FIRE（傷害階段前記下傷害、傷害階段後給直接傷害）
# ===========================================================================
@func()
def check_holy_lance_shot_feat(ev):
    _check(ev, FEAT_HOLY_LANCE_SHOT)


@func()
def use_holy_lance_shot_feat(ev):
    if _on(ev, FEAT_HOLY_LANCE_SHOT):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[FEAT_HOLY_LANCE_SHOT])


@func()
def finish_holy_lance_shot_feat(ev):
    if _on(ev, FEAT_HOLY_LANCE_SHOT):
        ev.use_feat_event(ev.feats[FEAT_HOLY_LANCE_SHOT])
        ev.holy_lance_shot_types = _table_effects(ev, HOLY_LANCE_ORDER, len(HOLY_LANCE_ORDER))


@func()
def use_holy_lance_shot_feat_add_damage(ev):
    if _on(ev, FEAT_HOLY_LANCE_SHOT):
        st = ev.foe.current_chara_card.status[C.STATE_MOVE_DOWN]
        if st[1] > 0 and st[0] > 0:
            ev.duel.tmp_damage += st[0]


@func()
def use_holy_lance_shot_feat_damage(ev):
    if _on(ev, FEAT_HOLY_LANCE_SHOT):
        ev.holy_lance_shot_damage = ev.duel.tmp_damage if ev.duel.tmp_damage > 0 else 0


@func()
def use_holy_lance_shot_feat_party_damage(ev):
    if _on(ev, FEAT_HOLY_LANCE_SHOT):
        ev.feats_enable[FEAT_HOLY_LANCE_SHOT] = False
        dmg = ev.holy_lance_shot_damage or 0
        types = ev.holy_lance_shot_types or []
        ev.holy_lance_shot_damage = 0
        ev.holy_lance_shot_types = None
        if dmg <= 0 or not types:
            return
        foe = ev.foe
        alive = [i for i, hp in enumerate(foe.hit_points) if hp > 0]
        if not alive:
            return
        key = {
            SWD: lambda i: (foe.hit_points[i], i),
            DEF: lambda i: (-foe.hit_points[i], i),
            MOVE: lambda i: (-foe.chara_cards[i].level, i),
            SPC: lambda i: (-foe.chara_cards[i].rarity, i),
        }
        targets = []
        for t in types:
            idx = min(alive, key=key[t])
            if idx not in targets:                              # 同一個角色對應到多種牌時只受一次
                targets.append(idx)
        for idx in targets:
            if foe.hit_points[idx] > 0:
                ev.attribute_party_damage(foe, idx, dmg, C.ATTRIBUTE_CONSTANT, C.TARGET_TYPE_SINGLE)


# ===========================================================================
# 開闊眼界（451）：依丟出的牌種最多 3 種效果
#   槍：抽 2 張   劍：「ATK+3」「DEF+3」(1回合)   盾：HP+1   移動：移動力+1   特殊：解除自身一個異常狀態
# 掛點：移動力比照 機智 FEAT_WIT（mp_calc_resolve）；其餘比照 回復 / 必殺架勢（determine_move_phase 之後）
# ===========================================================================
@func()
def check_broaden_horizons_feat(ev):
    _check(ev, FEAT_BROADEN_HORIZONS, POINT_CHECK_MOVE)


@func()
def use_broaden_horizons_feat(ev):
    if _on(ev, FEAT_BROADEN_HORIZONS):
        # determine_move 在算完移動力後就會清桌面，所以在這裡決定效果並記下來
        effects = _table_effects(ev, BROADEN_HORIZONS_ORDER, BROADEN_HORIZONS_MAX)
        ev.broaden_horizons_effects = effects
        if MOVE in effects:
            ev.cc.owner.tmp_power += 1


def _cure_one_status(ev):
    rng = ev.duel.rng
    order = []
    for tier in BAD_STATUS_TIERS:
        order.extend(rng.shuffle(list(tier)))
    tiered = {s for tier in BAD_STATUS_TIERS for s in tier}
    order.extend(rng.shuffle([i for i in range(1, len(ev.cc.status)) if i not in tiered and i not in NOT_CURED]))
    for s in order:
        st = ev.cc.status[s]
        if st[1] > 0:
            st[1] = 0
            ev.off_buff_event(True, ev.owner.current_chara_card_no, s, st[0])
            return s
    return None


@func()
def finish_broaden_horizons_feat(ev):
    if _on(ev, FEAT_BROADEN_HORIZONS):
        ev.use_feat_event(ev.feats[FEAT_BROADEN_HORIZONS])
        ev.feats_enable[FEAT_BROADEN_HORIZONS] = False
        effects = ev.broaden_horizons_effects or []
        ev.broaden_horizons_effects = None
        owner = ev.cc.owner
        for t in effects:
            if t == ARW:
                cards = ev.duel.deck.draw_cards_event(2)
                for c in cards:
                    owner.dealed_event(c)
                owner.special_dealed_event(cards)
            elif t == SWD:
                _buff(ev, True, owner, C.STATE_ATK_UP, 3, 1)
                _buff(ev, True, owner, C.STATE_DEF_UP, 3, 1)
            elif t == DEF:
                owner.healed_event(1)
            elif t == SPC:
                _cure_one_status(ev)


# ===========================================================================
# 致命格擋（452，Revive 版 1745）：讓防禦力與對手的攻擊力相同；防禦成功時回復所超過之防禦同值的 HP
# = 原版 致命格擋 FEAT_COUNTER_GUARD（30，pow 0）＋ 血之恩賜 FEAT_BLESSING_BLOOD（15）的回復，掛點與寫法照抄兩者
# ===========================================================================
@func()
def check_deadly_block_heal_feat(ev):
    _check(ev, FEAT_DEADLY_BLOCK_HEAL)


def _deadly_block_power(ev):
    owner = ev.cc.owner
    p = ev.foe.tmp_power + (2 - owner.distance) * Feat.pow(ev.feats[FEAT_DEADLY_BLOCK_HEAL])
    return p if p > 0 else 0


@func()
def use_deadly_block_heal_feat(ev):
    if _on(ev, FEAT_DEADLY_BLOCK_HEAL):
        if not ev.deadly_block_lock:
            ev.cc.owner.tmp_power = _deadly_block_power(ev)
            ev.deadly_block_lock = True
            ev.deadly_block_locked_value = ev.cc.owner.tmp_power
        else:
            ev.cc.owner.tmp_power = ev.deadly_block_locked_value


@func()
def use_deadly_block_heal_feat_dice_attr(ev):
    if _on(ev, FEAT_DEADLY_BLOCK_HEAL):
        ev.cc.owner.tmp_power = _deadly_block_power(ev)
        ev.owner.point_rewrite_event()
    ev.deadly_block_lock = False


@func()
def finish_deadly_block_heal_feat(ev):
    if _on(ev, FEAT_DEADLY_BLOCK_HEAL):
        ev.use_feat_event(ev.feats[FEAT_DEADLY_BLOCK_HEAL])


@func()
def use_deadly_block_heal_feat_damage(ev):
    if _on(ev, FEAT_DEADLY_BLOCK_HEAL):
        duel = ev.duel
        if duel.tmp_damage <= 0 and ev.foe.tmp_power > 0:
            d = duel.tmp_dice_heads_def - duel.tmp_dice_heads_atk
            if d > 0:
                ev.cc.owner.healed_event(d)
        ev.feats_enable[FEAT_DEADLY_BLOCK_HEAL] = False


# ---------------------------------------------------------------------------
# 掛點規則（格式同 generated/rules.py 的 _R：事件名、函式名、before/after、對象、掛的動作、優先度、移除條件）
# ---------------------------------------------------------------------------
_END = [[("self", "use_end?")]]


def _checks(name, phase):
    return [(f"check_{op}_{name}_feat_event", f"check_{name}_feat", "after", "owner", f"{phase}_card_{op}_action", 0, _END)
            for op in ("add", "remove", "rotate")]


_NEW_RULES = {
    FEAT_ETHEREAL_NET: _checks("ethereal_net", "attack") + [
        ("use_ethereal_net_feat_event", "use_ethereal_net_feat", "after", "owner", "bp_calc_resolve", 0, _END),
        ("use_ethereal_net_feat_damage_event", "use_ethereal_net_feat_damage", "before", "duel", "damage_phase", 80, _END),
        ("finish_ethereal_net_feat_event", "finish_ethereal_net_feat", "after", "duel",
         "determine_battle_point_phase", 0, _END),
    ],
    FEAT_MARVEL_COAT: _checks("marvel_coat", "deffence") + [
        ("use_marvel_coat_feat_event", "use_marvel_coat_feat", "after", "owner", "dp_calc_resolve", 0, _END),
        ("use_marvel_coat_feat_damage_event", "use_marvel_coat_feat_damage", "after", "duel", "damage_phase", 0, _END),
        ("finish_marvel_coat_feat_event", "finish_marvel_coat_feat", "after", "duel",
         "determine_battle_point_phase", 0, _END),
        ("finish_marvel_coat_feat_turn_event", "finish_marvel_coat_feat_turn", "before", "duel", "finish_turn_phase", 0, []),
    ],
    FEAT_HOLY_LANCE_SHOT: _checks("holy_lance_shot", "attack") + [
        ("use_holy_lance_shot_feat_event", "use_holy_lance_shot_feat", "after", "owner", "bp_calc_resolve", 0, _END),
        ("use_holy_lance_shot_feat_add_damage_event", "use_holy_lance_shot_feat_add_damage", "after", "duel",
         "battle_result_phase", 40, _END),
        ("use_holy_lance_shot_feat_damage_event", "use_holy_lance_shot_feat_damage", "before", "duel",
         "damage_phase", 100, _END),
        ("use_holy_lance_shot_feat_party_damage_event", "use_holy_lance_shot_feat_party_damage", "after", "duel",
         "damage_phase", 10, _END),
        ("finish_holy_lance_shot_feat_event", "finish_holy_lance_shot_feat", "after", "duel",
         "determine_battle_point_phase", 0, _END),
    ],
    FEAT_BROADEN_HORIZONS: _checks("broaden_horizons", "move") + [
        ("use_broaden_horizons_feat_event", "use_broaden_horizons_feat", "after", "owner", "mp_calc_resolve", 0, _END),
        ("finish_broaden_horizons_feat_event", "finish_broaden_horizons_feat", "after", "duel",
         "determine_move_phase", 0, _END),
    ],
    FEAT_DEADLY_BLOCK_HEAL: _checks("deadly_block_heal", "deffence") + [
        ("use_deadly_block_heal_feat_event", "use_deadly_block_heal_feat", "after", "owner", "dp_calc_resolve", 20, _END),
        ("use_deadly_block_heal_feat_dice_attr_event", "use_deadly_block_heal_feat_dice_attr", "before", "foe",
         "dice_attribute_regist_event", 20, _END),
        ("use_deadly_block_heal_feat_damage_event", "use_deadly_block_heal_feat_damage", "before", "duel",
         "damage_phase", 0, _END),
        ("finish_deadly_block_heal_feat_event", "finish_deadly_block_heal_feat", "after", "duel",
         "determine_battle_point_phase", 60, _END),
    ],
}


def _install():
    for feat_no in sorted(_NEW_RULES):
        rules = _NEW_RULES[feat_no]
        for n, f, k, o, h, p, g in rules:
            if n not in RULES:
                R._R.append((n, f, k, o, h, p, g))
                RULES[n] = Rule(n, f, k, o, h, p, [list(map(tuple, x)) for x in g])
        while len(R.CHARA_FEAT_EVENT_NO) <= feat_no:
            R.CHARA_FEAT_EVENT_NO.append([])
        if not R.CHARA_FEAT_EVENT_NO[feat_no]:
            R.CHARA_FEAT_EVENT_NO[feat_no] = [r[0] for r in rules]


assert len(R.CHARA_FEAT_EVENT_NO) <= FEAT_ETHEREAL_NET or R.CHARA_FEAT_EVENT_NO[FEAT_ETHEREAL_NET][:1] == \
    ["check_add_ethereal_net_feat_event"], "generated/rules.py 的 feat_no 已經用到 448 以後，請調整 ext_revive.py 的編號"
_install()
