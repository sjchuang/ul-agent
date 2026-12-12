# 技能／被動／狀態翻譯指南（Ruby → Python）

目標：把原版 `reference/Unlight/app/server/src/model/chara_card.rb` 裡 `CharaCardEvent` 的方法本體，
逐一翻譯成 Python，讓新引擎（`ulbot/engine/`）與原版引擎跑同一個局面時**逐筆完全一致**。

hook 規則（哪個函式掛在哪個事件上、before/after、priority、goal）已經從 `chara_card_event.rb`
自動產生在 `ulbot/engine/generated/rules.py`，**你只需要翻譯方法本體**，不要手寫規則。

## 你的工作

1. 讀 `ulbot/engine/porting/batches.json` 中分配給你的批次：`lines`（chara_card.rb 的行號範圍）、
   `methods`（要翻譯的方法）、`skip`（核心已實作，不要翻譯）、以及該範圍涉及的 `feat_nos` / `passive_nos` / `state_nos`。
2. 把範圍內每一個方法翻成 Python，寫在 `ulbot/engine/ported/bNN.py`（NN 為兩位數批次號，例如 `b05.py`）。
   **一個方法都不能漏**，包括只被別的方法呼叫的輔助方法。
3. 寫測試 `tests/test_bNN.py`：範圍內每個 feat_no / passive_no / state 至少一個情境，
   在 Ruby 端確實發動，且 Ruby 與 Python 紀錄完全一致（`assert_match`）。
4. 執行 `python3 -m ulbot.engine.porting.testkit tests/test_bNN.py`，修到全部通過。
5. **只能新增/修改你自己的 `bNN.py`、`tests/test_bNN.py`、`ulbot/engine/ported/ext_bNN.py`**。
   不要改核心檔案（entrant.py、duel.py、chara_card.py、events.py…）和別人的批次檔。

## 範例（精密射撃，chara_card.rb 4284-4317）

```ruby
def check_aiming_feat
  @cc.owner.reset_feat_on_cards(FEAT_AIMING)
  check_feat(FEAT_AIMING)
  @cc.owner.point_check(Entrant::POINT_CHECK_BATTLE)
end
regist_event CheckRemoveAimingFeatEvent   # ← 這些 regist_event 行全部忽略

def use_aiming_feat()
  if @feats_enable[FEAT_AIMING]
    @cc.owner.tmp_power+=Feat.pow(@feats[FEAT_AIMING])
  end
end

def finish_aiming_feat()
  if @feats_enable[FEAT_AIMING]
    @feats_enable[FEAT_AIMING] = false
    use_feat_event(@feats[FEAT_AIMING])
  end
end
```

```python
from ..db import Feat
from ..entrant import POINT_CHECK_BATTLE
from ..events import func
from ..generated import consts as C

@func()
def check_aiming_feat(ev):
    ev.cc.owner.reset_feat_on_cards(C.FEAT_AIMING)
    ev.check_feat(C.FEAT_AIMING)
    ev.cc.owner.point_check(POINT_CHECK_BATTLE)

@func()
def use_aiming_feat(ev):
    if ev.feats_enable.get(C.FEAT_AIMING):
        ev.cc.owner.tmp_power += Feat.pow(ev.feats[C.FEAT_AIMING])

@func()
def finish_aiming_feat(ev):
    if ev.feats_enable.get(C.FEAT_AIMING):
        ev.feats_enable[C.FEAT_AIMING] = False
        ev.use_feat_event(ev.feats[C.FEAT_AIMING])
```

```python
# tests/test_bNN.py
from ulbot.engine.porting.testkit import *

def test_aiming():
    # 艾伯李斯特 Lv1（id 1）vs 鋼鐵之男 1031；中距離，出 槍2(9 正面) + 槍1(7 正面)
    sc = scenario([1], [1031], hand0=[9, 6, 7, 1, 2], hand1=[31, 32, 33, 34, 35],
                  turns=[{"p0": {"dir": 0, "move": [[6, False]], "attack": [[9, True], [7, True]]}}],
                  dice=ALL_HIT)
    assert_match(sc, expect_feat=1)
```

## 翻譯規則

### 方法與接收者
- 每個 Ruby 方法 → 一個以 `@func()` 註冊的頂層函式，第一個參數是 `ev`（Ruby 的 self，一個 CharaCardEvent）。
  有參數的方法照樣加在後面：`def foo(a, b=1)` → `def foo(ev, a, b=1)`。
- 方法名稱完全照抄，只有結尾 `?` 改成 `_q`（`instant_kill_guard?` → `instant_kill_guard_q`）。
  結尾 `!` 改成 `_bang`。
- 在方法內呼叫同一類別的其他方法（Ruby 不寫接收者）→ `ev.xxx(...)`。
  例如 `check_feat(FEAT_X)` → `ev.check_feat(C.FEAT_X)`、`set_state(...)` → `ev.set_state(...)`、
  `owner` / `foe` / `duel` / `deck` → `ev.owner` / `ev.foe` / `ev.duel` / `ev.deck`。
  別批翻譯的方法也是用 `ev.xxx(...)` 呼叫（執行時透過 FUNCS 註冊表找到）。
- `@cc` → `ev.cc`（CharaCard）。`@cc.xxx` 若不是 CharaCard 的屬性，會自動轉交給 `ev`（Ruby method_missing）。
- 實例變數：`@feats_enable` → `ev.feats_enable`（dict，讀取用 `.get(k)`，Ruby 讀不存在的 key 是 nil）、
  `@feats`（feat_no → feat_id）、`@passives`（passive_no → passive_skill_id）、`@passives_enable`、`@used_feats`。
  其他 `@xxx` → `ev.xxx`（未設定時讀到 None，等同 Ruby nil；指定就是 `ev.xxx = ...`）。

### 物件 API
- **Entrant**（owner / foe）：Ruby 的 attr_accessor 在 Python 是屬性，其他方法一律要加括號。
  - 屬性：`cards`（手牌）、`table`、`hit_points`、`hit_points_max`、`distance`、`initiative`、`foe`、`direction`、
    `tmp_power`、`tmp_focus`、`cards_max`、`chara_cards`、`current_chara_card_no`、`current_chara_card`（property）、
    `field_status`、`seconds`、`bp_calc_range_free`、`bp_calc_unenabled`、`invincible`、`const_damage_guard`、
    `is_indomitable`、`indomitable_dice_damage`、`instant_kill_damage`、`transformable`、`is_transforming`、`is_highgate`、
    `magnification_hurt_const_damage`、`magnification_cause_const_damage`、`determined_damage`、`hiding_was_finished`、
    `chara_change_index`、`chara_change_force`、`trap`、`monitoring`、`before_damage`、`damaged_times`、`dead`、
    `event_card_draw_num`、`special_gem_bonus_multi`、`table_cards_lock`、`move_point`（property，等於 tmp_power）、
    `sword_ap` 等八個武器加成（dict：角色 index → 值）。
  - 方法（要加括號）：`current_hit_point()`、`hit_point()`、`current_hit_point_max()`、`total_hit_point()`、
    `cards_lack_num()`、`move_table()`、`battle_table()`、`table_count()`、`attack_point()`、`deffence_point()`、
    `get_direction()`、`move_point_abs()`、`attack_type()`、`dead_q()`、`live_q()`、`current_live_q()`…
  - Ruby 的 `owner.current_hit_point = x` → `owner.set_current_hit_point(x)`。
  - 事件方法（會觸發 hook）名稱照抄：`damaged_event(d)`、`healed_event(d)`、`party_damaged_event(i, d)`、
    `cured_event()`、`dealed_event(c)`、`discard_event(c)`、`special_dealed_event(...)`、`grave_dealed_event(cards)`、
    `point_update_event()`、`duel_bonus_event(t, p)`、`bp_calc_resolve()`、`dp_calc_resolve()` 等，見 `entrant.py` 末端。
  - 如果你需要的 Entrant / MultiDuel / ActionCard 方法不存在，在 `ulbot/engine/ported/ext_bNN.py` 用
    `if not hasattr(Entrant, "name"): Entrant.name = ...` 補上（照原版 Ruby 實作），並在最後回報。
- **MultiDuel**（`ev.duel`）：屬性 `turn`、`initi`、`bp`、`tmp_damage`、`tmp_dice`、`tmp_dice_heads_atk`、
  `tmp_dice_heads_def`、`dice_attributes`、`entrants`、`alpha`、`beta`、`deck`、`event_decks`、`roll_cancel`、`rng`；
  方法 `first_entrant()`、`second_entrant()`、`get_event_deck(e)`、`set_turn(v)` 等，見 `duel.py`。
- **CharaCard**（`ev.cc`、`owner.current_chara_card`、`owner.chara_cards[i]`）：屬性 `id`、`hp`、`ap`、`dp`、`level`、
  `charactor_id`、`kind`、`status`（list，`status[STATE_X] = [power, turn, resistance]`）、`special_status`、`using`、
  `index`、`owner`、`foe`、`duel`、`event`；`get_feat_ids()`、`cure_status()`、`init_event()`、`remove_event()`。
- **ActionCard**：`id`、`u_type`、`u_value`、`b_type`、`b_value`、`event_no`、`up(dir)`、`up_q()`、`battle_point(t)`、
  `move_point()`、`get_exist_value_q(t, v)`、`rewrite_u_value(v)`、`throw()`… 見 `card.py`。
- **Deck**（`ev.duel.deck`）：`draw_cards_event(n)`、`draw_low_cards_event(n, b)`、`draw_grave_cards(n, t)`、`deck_cards`、`used_cards`…

### 常數與類別方法
- `from ..generated import consts as C` → `C.FEAT_X`、`C.PASSIVE_X`、`C.STATE_X`、`C.SPECIAL_STATE_X`、`C.ATTRIBUTE_X`、
  `C.DUEL_BONUS_X`… 若常數不在 consts 裡，去 Ruby 原始碼查出值，在你的檔案裡定義（附註來源）。
- `ActionCard::SWD` 等 → `from ..card import BLNK, SWD, ARW, DEF, MOVE, SPC, EVT, FCS`。
- `Entrant::DIRECTION_FORWARD`、`Entrant::POINT_CHECK_BATTLE` 等 → `from ..entrant import ...`。
- `Feat.pow(id)`、`Feat[id].feat_no` → `from ..db import Feat` 的 `Feat.pow(id)`、`Feat.feat_no(id)`；
  `PassiveSkill.pow(id)`、`Charactor.attribute(cid)` 同樣在 `..db`。其他資料表：`db.get("TableName", id)`。
- `CharaCard[id]` → `from ..chara_card import CharaCard`；`CharaCard(id)`（新實例）。

### 亂數（非常重要）
兩個引擎共用同一個亂數序列，**呼叫順序必須與 Ruby 完全相同**：
- `rand(n)` / `rand` / `rand(a..b)` → `ev.rand(n)` / `ev.rand()` / `ev.rand(range(a, b + 1))`。
- `array.shuffle` → `ev.duel.rng.shuffle(array)`（回傳新 list）；`array.shuffle!` → `array[:] = ev.duel.rng.shuffle(array)`。
- `array.sample` → `ev.duel.rng.sample(array)`；`array.sample(k)` → `ev.duel.rng.sample(array, k)`。
- **絕對不要用 Python 的 random 模組**，也不要多呼叫或少呼叫一次亂數。

### Ruby 語意陷阱
- 真假值：Ruby 只有 `nil` 和 `false` 是假，**0、空陣列、空字串都是真**。`if x` 若 x 可能是 0 或 []，
  要寫成 `if x is not None and x is not False`。
- 整數運算：`a / b`（皆整數）向下取整 → `a // b`；`.to_i`（浮點數）向零截斷 → `int(x)`；
  `.round` 是四捨五入（.5 遠離零）→ 不要用 Python `round`，寫 `int(x + 0.5) if x >= 0 else -int(-x + 0.5)`；
  `.ceil` → `math.ceil`；`.truncate` → `int`。
- `array.delete(x)` 刪除所有相等元素；`array.index{...}` 找不到回傳 nil；`hash.each`、`select` 保持插入順序（Python dict 亦然）。
- 迴圈中修改陣列、`return` 在 block 中的意義（從方法返回）要小心。
- `unless`、`until`、`case/when`（`when a, b` 或 range）、後置 `if`、`&&=`、`||=`（只有 nil/false 才賦值）。
- 同名方法若在 chara_card.rb 定義兩次，後者覆蓋前者（目前只有 finalize_event，不用翻）。

## 測試

- 用 `testkit.scenario(...)` 建情境：第 1 回合 p0 手牌 = `hand0`、p1 手牌 = `hand1`；
  之後每回合補到 5 張，依 `draws` 順序（先補 p0 缺的，再補 p1）。開場距離 2（中距離）。
- 牌只能用該關卡牌庫內的 id 且不可重複；關卡 0 的牌：`python3 -c "from ulbot.engine.porting.testkit import *; print(stage0_cards())"`。
- 找角色：`charas_with_feat(feat_no)`、`charas_with_passive(passive_no)`、`feat_info(feat_no)`（條件、pow、說明）。
- 對手可用 `NOFEAT_FOES`（沒有技能、沒有被動的怪物）。也可以讓對手出牌觸發防禦技等。
- `dice=ALL_HIT` / `ALL_MISS` 或自訂序列控制擲骰（只影響戰鬥擲骰；其他亂數由 seed 決定）。
- `assert_match(sc, expect_feat=feat_id)` 會先確認 Ruby 端技能真的發動（`use_feat` 紀錄），再比對全部紀錄。
  `expect_passive=passive_skill_id`、`expect_status=(side, state_no)` 用法類似。
- 每個 feat_no 至少一個會發動的情境；有「攻擊成功時」「防禦成功時」「HP 低於」等分支的，盡量各測一次。
- 狀態類（state_nos / special_state_nos）：可以直接用 `scenario(..., status0=[[C.STATE_POISON, 1, 3]])`
  （或 status1 / special0 / special1）讓角色開場就帶著狀態 `[state_no, power, turn]`，再用多回合情境測遞減與到期。
- 測試跑原版 Ruby 引擎，每個情境約 3–8 秒；不要一次寫太長的對局（2–4 回合通常足夠）。
- 若某技能在 Ruby 端也無法觸發（例如需要特定活動角色、武器、或依賴尚未翻譯的其他批次），在測試中標註原因並回報，不要硬湊。

## 最後回報
列出：翻譯了哪些方法、哪些 feat/passive/state 測試通過、哪些失敗或無法測試（附原因）、
是否新增了 ext_bNN.py（列出補的方法），以及你發現的核心問題（核心檔案的 bug 請描述，不要自己改）。

## 狀態（2026-11-28 稽核後）
- 24 批、1845 個方法全部翻譯；核心的通知類方法（on_buff / open_trap / 霧 / 變身 / get_feat_ids 等）也已照原版補齊。
- 全部測試以嚴格比對（testkit.assert_match，Ruby 與 Python 紀錄逐筆相同）執行：1100 通過、1 失敗（25 個檔案）。
- 唯一失敗（已標成 xfail）：tests/test_b17.py::test_invited_low_card_ties。Deck.draw_low_cards 在 8 張以上的牌 (u_value, b_value) 相同時，
  本機 Ruby 2.6 的 sort_by 不穩定，挑到的牌 id 與 Python 的穩定排序不同（數值相同）。影響技能 308 / 310。
- 已修的核心問題：dead_q/live_q 改看 total_hit_point、direction_set_q 恆為 True、W*n 條件（owner.table_count()）、
  joker_q、__getattr__ 對未知名稱一律回傳 None、duel 的 move 紀錄順序、harness 的狀態快照 dup。
- 仍無法以差異測試涵蓋：只存在於武器上的被動（testkit 不能裝武器）、需要 6 張以上手牌的分支、
  技能 359（harness 沒有載入 blank?）、Raid 專用分支。
