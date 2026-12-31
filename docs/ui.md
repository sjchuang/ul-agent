# 介面層（Steam 版，macOS）

- 視窗：App「UNLIGHT Revive」，含標題列 760x712，遊戲畫面 760x680（= 基準座標，不必縮放）。
- 權限：Antigravity IDE 需有「螢幕錄製」與「輔助使用」（點擊）。
- 模組：
  - `ulbot/ui/capture.py`：找視窗、擷取、基準座標 → 螢幕座標的點擊。
  - `ulbot/ui/record.py`：邊玩邊存畫面（reference/live_frames/）。
  - `ulbot/ui/layout.py`：固定座標、階段判斷（階段列顏色）、是否在對戰、手牌讀取（色條 → 種類，數字樣板 → 數值）。
  - `ulbot/ui/digits.py` + `templates/digits.npz`：白色數字樣板辨識；`label_digits.py` 收集分群後標註。

## 已驗證（reference/live_frames，240 張）
- 階段：Draw 白、Move 洋紅、Defense 藍、Attack 紅；第 3/4 格哪格亮代表本回合先攻或先守。
- 手牌：上下兩色條決定兩面種類（紅=劍、綠=槍、藍=盾、紫=移動、黃=特殊、暗紅灰底=事件卡），數字約 95% 的讀值可以對應到真實牌庫，其餘多半是動畫途中的畫面 → 實際使用時需連續兩幀一致。
- 數字：牌庫張數、回合、雙方 HP（"9/9"）、後備 HP、作用方的攻防總值（白字）可讀；非作用方的黑字攻防總值不讀（可由引擎狀態計算）。

## 規則更正
- 防守方看得到攻擊牌：攻擊方確定後，牌會先蓋著，接著在防守方選牌期間翻開（CPU 也一樣）。

## 待辦
- 出牌、翻面、確定的操作方式與座標。
- 畫面分類：地圖、讀取、VS、對戰、換角視窗、結算、寶箱、QUEST CLEAR、升級。
- 讀取敵方翻開的出牌（上方中央，同樣的卡面）、距離文字、技能亮起狀態。

## 操作方式（使用者確認 2026-11-28）
- 出牌：單擊手牌 → 牌移到桌上。收回：單擊桌上的牌。
- 翻面：滑鼠移到牌的中間，會出現旋轉按鈕，點它。
- 確定：右下 OK 圓鈕。移動階段先選方向（← 前進、椅子 停留、↻ 換角、→ 後退）再按 OK。

## 控制後端：CDP（預設）
- 遊戲是 Electron 外殼載入 playunlight.online 的網頁。Steam 啟動選項加 `--remote-debugging-port=9222` 後，
  `ulbot/ui/cdp.py` 的 `Game` 透過 Chrome DevTools Protocol 截圖（Page.captureScreenshot）與點擊（Input.dispatchMouseEvent）。
- 不移動系統游標、遊戲在背景或被遮住也能運作（已驗證 2026-11-28）。頁面座標 = 760x680 基準座標。
- `capture.py`（Quartz）保留作為備案：會移動真實游標、需要前景。

## 實戰驗證（2026-11-28，妖魔之泉2 全程通關）
- 開始任務：點任務清單項目 (580, 51+16*n) → START (38, 88)。地圖節點直接點。
- 出牌點牌的上半部 (x+27, 482)；點中間 (x+27, 511) 是翻面（hover 後出現旋轉鈕）。出牌後手牌往左補位，每次出牌前要重讀。
- 當前階段不能用的牌會變暗 → 種類用色相判斷。受傷的後備 HP 是黃字。
- 事件卡（下色條灰色）：白 = DRAW 抽牌、紅 = ATK+ 劍、綠 = ATK+ 槍、紫 = MOV+、藍 = DEF+。補血 / 解除異常的外觀未知。
- 換角：按 ↻ 再按 OK，等雙方移動結算後才出現 CHARACTER CHANGE 視窗，用樣板 change_ok 找候選的 OK（兩人時 (285,389)、(477,389)）。
- 陣亡角色下一戰以 1 HP 出場。
- 結算 OK (668, 621)；寶箱 OK (380, 480)；QUEST CLEAR OK (380, 392)（後兩者同一樣板 treasure_ok）。
- 程式：perception.py（讀狀態）、brain.py（過渡決策：技能條件窮舉）、bot.py（主迴圈）。地圖選路尚未自動化。

## 地圖選路（ulbot/ui/questmap.py）
- 3 欄格狀節點（x = 127/222/318；圖示中心 y = 120 + 72*列），START 在第 -1 列。點不相鄰的節點沒有反應。
- 節點：樣板 map_monster / map_chest；通道顏色 BGR(134,149,160)，獎勵對話框會蓋住通道（視為可通行）。
- 小人造型依隊長而異：在 START 時存樣板 map_avatar，之後比對位置。
- plan()：從目前位置往下建圖，動態規劃選成本最低的路（寶箱 -0.5、怪物 1、有獎勵的怪物 0.4）。
- bot.py 在任務地圖穩定 3 秒後自動點下一個節點；`bot <log> <秒> <隊伍> <任務列>` 可從世界地圖開始任務。
- 彈窗只按確定認得的（獲得寶箱標題 / QUEST CLEAR 字樣 / 結算畫面）。其他確認視窗不碰（搜索任務見「自動搜索」）。

## 決策（brain.py）
- 棄牌：每張牌的邊際價值 = 拿掉後手牌價值的下降（技能條件需要的牌高、重複的牌趨近 0）；丟到 5 張以下可多抽牌另計。
- 已知問題：紅寶箱對話框的獎勵偵測偏低；補血 / 解除異常事件卡尚未辨識；敵方技能未納入。

## 角色辨識（names.py）與引擎精算（sim.py）— 2026-11-28
- 遊戲字型（SourceHanSerif，取自 app.asar → reference/fonts/）把候選名稱畫出來與畫面比對：
  我方 = 名稱 + 技能列 + 卡片 ATK/DEF 數字選等級版本；敵方 = 左上名稱 + 最大 HP。
- 事件卡 = 兩面相同的 ActionCard（劍N: 61,97,133,169,187,205,223,241；槍N: 259…；盾N: 457…；移N: 601…；特N: 709…；抽牌: 835,871,889,907,925）。
- sim.simulate_phase：用 ulbot/engine 建沙盒對局，直接跑一個攻防階段（含雙方技能 / 被動），每次約 3ms。
  brain.choose_battle 先用估值分組挑出最多 18 組候選，再用引擎以 HP 變化期望值重排。
- 限制：跨回合狀態（異常狀態、陷阱、詛咒層數）畫面上還讀不到，沙盒以無狀態開始；移動階段仍是估算。
- 工作流程（技能翻譯）在 IDE 重啟時中斷過，已用 resumeFromRunId 接續。

## 移動階段（movebrain.py，依使用者指定的思考順序，2026-11-28）
1. 先打抽牌卡、重讀手牌。
2. 對每個活著的角色算「這手牌在各距離的價值」= 我方攻擊的預期收益（引擎模擬）− 對手威脅 + 防守緩解。
   後備明顯較好（差 1.0 以上；滿血且不打算移動時停留回不了血，只要後備在這個距離比較好就換）→ 按 ↻；換角視窗出現時距離已確定（遠距離看視窗左側露出的綠色弧線，近/中看戰鬥紀錄），
   依實際距離重算，原角色較好就按視窗右上的 X 不換。
3. 不換 → 選分數最高的目標距離，出移動牌與移動技能需要的牌。
4. 出牌後等 4 秒數對手蓋牌張數（count_backs），預估最後距離；到不了目標就收回（點桌上的牌），改選停留回血或換角。
- 對手移動習慣：每回合結算後由實際距離反推位移，存到 ulbot/ui/foe_moves.json（2026-11-30 起只記錄、不用於預測，見下方機率模型）。
- 視窗的 X = 不換角：從遊戲程式確認，X 送出的是 change_ready(目前角色)，且只有目前角色還活著時才有 X。

## 直接讀遊戲資料（ulbot/ui/gamestate.py）— 2026-11-29
- 遊戲是 Phaser 網頁（iframe: playunlight.online），CDP 連到 iframe 的 target，用 Runtime.evaluate 讀全域 `game`。只讀不寫。
- `game.scene.getScene('MainA')`：
  - `chara1..3` / `_chara1..3`（我方 / 敵方）：card_id、hp、hp_max、main（是否在場）、state `[{type, turn}]`、weapon、skill。
  - `player_card` / `opponent_card`：牌的容器。card_type（action / event / back）、card_rotated（True = 第二面朝上）、
    card_image.card_base_alpha / beta 的 frame（swd gun shi mov spe）與 card_value_alpha / beta 的數字；
    事件卡的 frame 是 `event_<EventCards id>`。y > 440 是手牌，否則在桌上。陣列裡可能有 null。
  - `turn_text.text` 才是回合數（`turn` 欄位不更新）；距離看 BackA 的 `distance_text` frame（short / middle / long），`distance` 欄位是 0 起算。
- `game.cache.json.get('State')`：75 種狀態名稱（poison、mahi、atkB1..9、stun、curse…）。`get('EventCards')`：事件卡效果（兩面的種類數值、draw、heal、holy、break）。
- 狀態 → 引擎：gamestate.STATE_MAP；atkB3 = 攻擊 +3（turn = 剩餘回合）；聖痕 / 詛咒 / 能力降低 / 臨界的 turn 欄位是層數；棍術 sticka / stickd = 強度 1 / 2。
- bot.read() = 畫面（階段列、OK 鈕是否亮）+ 遊戲資料（其餘）。角色辨識（names.py）、數字與牌面辨識降為備援。
- sim.STATES：每次決策前由 bot 設定，沙盒在攻防階段開始前把狀態套到角色卡上。
- 功能牌（移動階段先處理）：DRAW、BREAK（詛咒術）一律打；HEAL 受傷且沒有「斷絕」時打；CURE（聖水）身上有負面狀態時打，對手（含後備）沒有會上異常狀態的技能時也直接打掉、不佔手牌；未知事件卡（聚焦、病毒）不打。
- 尚未帶入沙盒：武器加成（weapon 欄位讀得到）、陷阱。

## Revive 版資料 ≠ 原版開源資料（2026-11-29 發現）
- 實際營運中的遊戲調整過平衡。和 reference/Unlight 的原版資料比：941 張角色卡中 104 張數值不同、283 張技能組合不同；
  1156 個技能中 160 個發動條件不同、至少 31 個 ATK/DEF 加值不同；部分技能的效果邏輯也改了（看說明文字才知道）。
  例：Ex無上之怒 原版「劍2+槍2、ATK+10」→ Revive「劍3+槍3、ATK+6，棍術攻擊狀態再 +4」。
- 遊戲內建資料存在 data/revive/*.json（Feats、CharaCards、PassiveSkills、WeaponCards、EventCards、State、Quests、QuestLands、QuestMaps），
  從 `game.cache.json.get(<名稱>)` 讀出。遊戲改版後要重抓。
- 引擎：`db.use_revive()` 套用 Revive 的角色數值、技能組合、被動組合、技能條件與 pow（generated/feat_conditions_revive.json，
  由 `python3 -m ulbot.engine.porting.revive_conditions` 產生）。預設關閉，Ruby 對照測試一律用原版資料；sim.py 匯入時開啟。
- 效果邏輯的差異只能逐一對照說明修改（以 `db.USE_REVIVE` 判斷），目前只改了無上之怒（b13）。其餘靠下面的核對機制在實戰中找出來。
- 決策端 brain.chara() 改由 data/revive 組角色（條件、pow、說明都用遊戲的），docs/chara_feats_tcn.csv 只剩備援。

## 沙盒核對（bot.check_sim）
- 攻防階段出完牌、按 OK 前，把畫面上的攻防合計（AttackPhaseA.player_attack / DefensePhaseA.player_defense、opponent_attack）
  和沙盒算的 bp 比對，記錄「核對：… 畫面 X / 沙盒 Y」，不一致加上「!! 不一致」。`grep 核對 runs/*/stdout.txt` 可彙整。
- 沙盒已帶入：異常狀態（sim.STATES）、武器攻防加成（sim.WEAPONS；distance 0 近 / 1 遠 / 2 全距離）。未帶入：陷阱、武器被動。
- 防守時對手的攻擊合計直接讀畫面上的數字（含技能與狀態），不再用估的。
- 2026-12-05：對手攻擊常比畫面少 2～4。原因是 sim.card_id 對資料表沒有的面值組合（ARW2/DEF1、SWD4/ARW4 等，怪物牌組有）
  回傳 None，那張牌被丟掉；以及怪物牌組裡兩張一樣的牌在資料表只有一個 id，重複的 id 讓同一局裡另一張牌的翻面錯亂。
  改成補一張只有面值的牌（sim._synth，id 從 9,000,000 起；資料表重新載入後在 _deal 補回）。歷史紀錄的防守核對
  552 筆裡對手攻擊相符從 536 → 547（tests/test_sim.py）。
- 2026-12-06：白疆兎（1014）的毒胞子（feat 127，ATK+3）遊戲資料寫 S1（一張劍 1），實戰上近距離只要出劍就發動
  （沒有劍 1 的 7 次裡 6 次發動；有劍 1 的 4 次全發動）。條件改成 S1+，寫在 `revive_conditions.OBSERVED`
  （實戰證明和遊戲資料不同的條件，優先於資料；改完要重跑 revive_conditions）。tests/test_sim.py 用 9 筆紀錄核對，
  只剩 20261204-161242（劍 2、5、2，畫面 13）沒發動，原因不明。
- 2026-12-08：防守核對 23 筆「對手攻擊 畫面 > 沙盒」全部是我方用了改對手攻擊的防守技能（386 時間追獵 19/19 差 1、
  63 因果之輪 9/10），沒用技能時 0/129。這類技能在 determine_battle_point 才生效，畫面上的對手攻擊是生效前的值。
  sim 另外回傳 `bp_shown`（deffence_done 之後、determine_battle_point 之前的 tmp_power），核對對手攻擊改比這個值
  （log 會加「我方技能結算時改成 Y」，game.jsonl check 多一欄 shown）。歷史紀錄重跑：用了技能的 86 次防守全部對得上，
  沒用技能的 572 次 bp_shown 和 bp 完全一樣（核對結果不變）。我方那一側照舊比結算後的值（實戰全部對得上）。
- 同時發現沙盒的對戰一律從第 1 回合開始：時間追獵（對手攻擊 −回合數，引擎讀 duel.turn）第 2 回合以後少算
  （實戰 5 次第 2 回合使用都只扣 1）。`sim.TURN` 由 bot.set_states 從遊戲帶入，start_turn_phase 後設定 d.turn。
  其他看回合數的技能和被動也一起變準。測試：tests/test_sim.py 的 time_hunt 兩個、tests/test_reconnect.py 的 check 測試。

## 地圖選路改用遊戲資料（ulbot/ui/questdata.py）— 2026-11-29
- Quests.json：quest_land_id_<列>_<欄>（0 = 沒有節點）、next_<列>_<欄> = 下一列相連的欄位（位元 4 / 2 / 1 = 第 0 / 1 / 2 欄）。
- QuestLands.json：monster_no > 0 有怪物、treasure_no > 0 有寶箱。只有寶箱的節點（不用打）舊的圖示辨識認不出來，曾因此卡在起點。
- Quest 場景：quest.current_quest_id、quest_cleared = [{land_row, land_column}]（走過的格子，最後一個是目前位置；current_land_id 一直是 null）。
- bot.walk_map 先用 walk_map_data()（資料）；資料讀不到才退回圖示辨識（questmap.py）。

## 技能效果重審與新技能（2026-11-29）

- 整批重審：`ulbot/engine/porting/revive_audit/`。`build.py` 產生工作清單（原版與 Revive 說明不同的技能，依 ported 檔分組），
  `result.json` 是逐項結果，`pow_bNN.json` 是各檔的 pow 覆寫（Revive 模式下 `db.feat_conditions()` 自動套用）。
- 所有 Revive 專屬邏輯都在 `db.USE_REVIVE` 判斷下；原版對照測試維持 1100 過 / 1 失敗（已知的 `test_invited_low_card_ties`）。
- 原版沒有的 22 個技能（id 1732–1753）在 `ulbot/engine/ported/ext_revive.py`（新 feat_no 448–452，其餘對應到既有 feat_no）。
  沒有原版程式可對照，全依遊戲說明實作，解讀未經實機驗證。
- 陷阱類（Revive 版拉烏爾）：地雷 3 回合、爆炸不再隨機移動，由 `b23._revive_claymore` 結算——傷害、
  陷阱追擊／恐慌榴彈／槍彈反擊掛在陷阱 dict `revive_*` 鍵上的追加效果、設置方手牌數值改成 (8 或 9 − 數值) 到回合結束。
  「若已設置陷阱則追加效果」一律解讀為掛到陷阱上、爆炸時才給予。Ex蜂巢：恐怖 5 回合、棄 3 張。
  場上的陷阱由 `gamestate.read()["traps"]` 讀取（陷阱圖示在 BackA 場景：`cc052_sk01..04`、`_cc052_sk04`、
  `cc070_sk01_player/opponent`；x = 472 + 104 × 距離(0 起) 為對手側、288 − 104 × 距離 為我方側），經 `sim.TRAPS` 帶進沙盒。
  林奈烏斯的陷阱已實機驗證（runs/t4）；拉烏爾的地雷只依用戶端程式推定，尚未實機驗證。
- 測試用：`ULBOT_PREFER=<角色卡 id>` 強制換該角色上場。
- 尚未解決：Ex烈風與 Ex你是在看哪裡! 的移動力增減、
  Ex亞細亞的曙光的手牌效果、Ex夢幻陣亡時的狀態分配。遊戲更新後要重新傾印 `data/revive/` 並重跑 `revive_conditions.py`。
- 沙盒的重複牌問題（2026-11-29 修正）：`sim.card_id()` 對面值相同的牌都回傳同一個 ActionCard id，
  同一局出現重複 id 時引擎會把它們當成同一張牌，點數被重複或漏算（差 1～5）。`simulate_phase` 現在用
  `_distinct()` 把重複的換成另一張面值相同的牌。runs/t1–t4 的 7 次不一致中，6 次用記錄的牌離線重算後都與畫面相同。

## 執行時鎖定使用者輸入

- `bot.py` 執行期間預設鎖定：`Input.setIgnoreInputEvents` 擋住使用者對遊戲的滑鼠、鍵盤、滾輪，
  機器人自己移動 / 點擊時才短暫放行（每次約 0.1～0.4 秒）。畫面外圍有流動的漸層框和「ulbot 控制中」標籤。
- 漸層框在每次截圖前隱藏（截圖約慢 0.04 秒），不影響畫面辨識。
- 結束時（含 Ctrl+C、kill、當掉）自動恢復：CDP 連線關閉時 Chromium 重設忽略狀態；漸層框 45 秒沒心跳自己移除。
- `ULBOT_NOLOCK=1` 不鎖定；`.venv/bin/python -m ulbot.ui.cdp lock 30` 可單獨試用 30 秒。

## ulbot 指令（2026-11-29）

`pip install -e .` 後（已連結到 ~/.local/bin/ulbot）：

- `ulbot start [-f] [--no-search]`：依任務清單順序逐一開打；清單沒有可以開的任務時自動搜索（見「自動搜索」），
  直到沒有可解的任務、行動力也不夠搜索。預設在背景執行。
- `ulbot stop`：停止（解除輸入鎖定）。`ulbot status`：狀態與最近紀錄。
- `ulbot record [-f]`：只記錄不操作，使用者自己玩時記下每次畫面變化的完整狀態。
- `ulbot log [資料夾] [--list] [--events 種類,...]`：分析紀錄。
- 每次執行寫 `runs/<時間>/log.txt`（給人看）與 `game.jsonl`（結構化事件：session、quest、map、state、decision、action、check、note）。
  截圖存成 JPEG（`Bot.save`，品質 85）；每次 start / record 開始時刪掉 7 天前那幾次執行的截圖（`prune_shots`，見「紀錄資料夾的大小」）。
- 收回移動牌改點牌的上緣（y=350）並確認桌上牌數減少；原本點中間會按到旋轉鈕，造成牌一直翻面。
- 路線偏好（2026-11-29，使用者指定）：EXP > 藍寶箱 > 紅寶箱 > 綠寶箱 > 寶石，依序比較；同樣獎勵時少打一場優先，
  High & Low 小遊戲格避開。獎勵種類由 QuestLands.treasure_no 的萬位判斷（見 `questdata.py` 開頭）。
  只有改到讀遊戲資料的選路；截圖辨識的備援仍是舊規則。
- 2026-12-18 起改成設定「任務選路」（settings `route`，設定視窗「一般」頁，下一步選路就生效）：
  - `resources` 最多資源（預設）：拿最多獎勵格（寶箱、寶石、EXP 各算 1，`questdata.reward_value`）；一樣多時才依
    EXP > 藍 > 紅 > 綠 > 寶石（每格加 0.04 / 0.03 / 0.02 / 0.01 / 0），再一樣就少打一場（每場 0.001）。
    以前的字典序會為了一格 EXP 放棄三個寶箱。
  - `fewest` 最少打鬥：每場戰鬥成本 10（大於 5 格獎勵），一樣少時拿最多獎勵。
  - 寶箱內容：treasure_no 萬位就是遊戲的 ItemType（用戶端 `ItemType`）：1 角色卡（紅）、2 武器 / 事件卡（綠）、
    3 頭像道具（藍）、4 頭像配件（紅）、5 寶石、6 EXP（ItemType OWN_CARD；有怪物時畫 Exp 小圖示）、7 High & Low、8 表情、9 小遊戲倍率。
  - 測試：`tests/test_route.py`。
- 移動鈕：遊戲的 MovePhaseA 中左邊箭頭是 `select_back`、右邊是 `select_front`。2026-11-29 之前的版本把兩者弄反，
  「前進」實際都是後退；對手移動紀錄改存 `foe_moves_v2.json`（舊檔是在弄反時反推的，不再使用）。
- 留牌價值（`brain.keep_values`）：主要看牌面大小 × 種類；同種類由大到小先佔一個階段的點數額度（攻防 9、移動 3），
  超出的重複小牌打折；技能條件只算 35%。防守時拿來擋的盾牌再打折（FUTURE_DEF）。
- 移動點數不足要停留時，只收回移動牌，技能的條件牌留在桌上；換角才全部收回。
- `.venv/bin/python -m ulbot.replay [--exact]`：用 game.jsonl 重播戰鬥決策，比較改規則前後選的牌。
- `ulbot version`：套件版本、git commit；執行中的程序啟動時的版本；檢查 GitHub 上有沒有新版（不更新）。
- `ulbot upgrade`：有新版就下載安裝（macOS 換成執行該版的 install.sh，Windows 開新的 PowerShell 視窗等 ulbot-cli 結束後執行 install.ps1）；背景執行中的機器人先停止、裝好後以同模式重開；`--force` 即使已是最新版也重新安裝。從原始碼執行時只提示 git pull。
- 視窗：打開時在背景檢查一次新版，有的話狀態左邊出現升級按鈕（↑ x.y.z）。也可以按「檢查更新」（2026-12-05 取代原本的重新啟動鈕）：已是最新版就打勾並顯示訊息；有新版就出現升級按鈕並直接問要不要升級；查不到顯示原因；從原始碼執行時只提示 git pull。按下確認後的流程見下一項；下次打開時在紀錄框上方顯示結果（`upgrade-result.txt`）。
- 從視窗升級（2026-12-06，`ulbot/upgrade.py`）：視窗不先關，在按鈕列下方顯示目前步驟、進度條與取消鈕。
  1. 下載：先拿 SHA256SUMS.txt（還沒有 = 還在發佈中，直接說明），再下載這台電腦用的安裝檔（macOS 用系統 curl，看檔案大小算進度；Windows 用 urllib），核對檢查碼。可以取消，失敗原因留在視窗裡，可以再按一次。
  2. macOS：打開 dmg，把 ulbot.app 用 ditto 複製到舊版旁邊的 `.ulbot-upgrade/ulbot.app`（同一個磁碟），之後換版本只要改名。這一步不能取消。
  3. 交給換程式的小程序（macOS bash、Windows 隱藏的 PowerShell）後關掉視窗：等視窗的程序結束 → 停止背景機器人 →
     macOS 兩次改名換掉 app（失敗就改回來），Windows 執行安裝程式 `/SILENT`（只顯示安裝進度的小視窗）→ 寫結果、打開視窗、以原本的模式重新開始機器人。
  - 實測（macOS、0.1.16）：下載 51 MB 約 1 分鐘，複製新版約 5 秒；視窗只在換 app 時關掉幾秒。
  - 這個版本找不到對應的安裝檔（打包方式改了）時改走 `ulbot upgrade --gui-pid`（執行新版的安裝腳本，視窗先關）。
  - `ulbot upgrade --in-app`（隱藏）：同樣的流程但不開視窗，Windows CI 用它實際下載並安裝最新版。
  - macOS 的 curl 8.x 加 `--retry` 時 404 會回傳 0：下載不加 `--retry`，也檢查檔案真的有寫出來。
- 視窗的按鈕只放圖示（`ulbot/icons.py`：macOS 用 Canvas 向量畫，Windows 用 Pillow 畫成反鋸齒圖片），說明放在滑鼠停留的提示；用系統預設游標。主視窗的按鈕：開始 / 停止、只記錄、設定、升級（有新版才出現）。重新啟動只留在指令（`ulbot restart`）。
- 按鈕按了沒反應、拖一下視窗才好（2026-12-06 修）：macOS app 用的 Tk 8.6.12 在滑鼠進入視窗邊緣的調整大小區時設 `TKWindow.mouseInResizeArea`，設著時所有左鍵按下都丟掉，要收到「離開」事件才清；離開事件漏掉就一直卡住（Tk 8.6.13 拿掉了這個做法）。`app._unstick_clicks` 用 PyObjC 在滑鼠位於視窗內部（離邊緣 10 點以上）時把它清掉：視窗內的 `<Motion>` 和每秒的 tick 都會檢查。根本解法是改用附 Tk ≥ 8.6.13 的 Python 打包。
- 視窗版面（2026-12-05 改小，預設 440x300）：一列按鈕（開始 / 只記錄 / 設定）+ 狀態（待命 / 解任務中 / 記錄中 / 未連線，細節在提示），下面是紀錄。連不上遊戲時才在紀錄框上方多一行說明；版本在標題列。
- 設定視窗（`App._build_settings`，2026-12-15 改成左側分頁）：視窗開啟時就建好、藏著，關閉只是藏起來。左邊分頁 `NavItem`，右邊那一頁的內容，每一頁一樣大（量最大的那一頁）。
  - 一般：自動搜索（`Switch`）。
  - 排程：啟用（`Switch`）、頻率「每隔 N 小時 / 每天 HH:MM, …」（`Radio`；點進哪一格就選哪一種）、隊伍（`Stepper`：目前選的 / Deck1–9）。沒有「儲存」按鈕，每改一項（含每打一個字）就驗證並存；填錯時框變紅、下面寫原因，排程維持上一次正確的設定。細節說明放在 ⓘ 的滑鼠提示。
  - 紀錄：打開紀錄資料夾（原本在主視窗右上角）、這次 / 上一次的紀錄名稱、資料夾路徑。
  - 關於：版本、檢查更新與結果。
  - 開始升級（確認之後）時設定視窗收起來：下載進度、取消都在主視窗。
  - 介面檢查的 `press` 會先切到按鈕所在的分頁（沒顯示的分頁收不到點擊）。最小寬度依那一列的內容算（`App._fit`）。
- 設定：`ulbot/settings.py`，存在 `HOME/settings.json`。`search`（預設開）= 視窗的「自動搜索」；`Runner.search_off` 每次要搜索前重新讀，所以執行中改也會生效。`--no-search` 只管那一次執行，不改設定。
- 沒連上遊戲時（`cli.game_state()`）：遊戲沒開（closed）、啟動中（starting）、開著但沒帶啟動選項（noport）、帶了別的連接埠（port:N）、Windows 上看不到啟動選項（unknown）。後三種會說明到 Steam 的哪裡設定，並出現複製啟動選項的按鈕。macOS 從 `ps` 的指令列判斷，Windows 用 `tasklist` 只看遊戲程式有沒有開。`ulbot start` 連不上時印同樣的說明。
- 自動設定啟動選項（`ulbot/steam.py`，`ulbot setup-steam [-y]`，視窗的「自動設定」按鈕，2026-12-05）：
  - 設定存在 `<Steam>/userdata/<帳號>/config/localconfig.vdf` 的 `UserLocalConfigStore/Software/Valve/Steam/apps/3247080/LaunchOptions`
    （app id 3247080）。帳號 = `config/loginusers.vdf` 裡 MostRecent（沒有就 timestamp 最大）的 SteamID64 − 76561197960265728；認不出來就改所有帳號。
    Steam 資料夾：macOS `~/Library/Application Support/Steam`，Windows 登錄檔 `HKCU\Software\Valve\Steam\SteamPath`。
  - Steam 執行中時設定在記憶體，結束時整份寫回（蓋掉執行中的修改），所以流程是：確認設定檔看得懂（看不懂就什麼都不關）→
    關閉遊戲（macOS SIGTERM，Windows taskkill；關不掉才強制）→ 結束 Steam（macOS AppleScript quit，Windows `steam.exe -shutdown`）→
    重新讀檔並改 LaunchOptions（先備份成 `localconfig.vdf.ulbot-<時間>.bak`，寫完讀回確認）→ `steam://rungameid/3247080` → 等連上（最多 3 分鐘）。
  - 只改那一個值（沒有就插入一行 / 遊戲區塊），其餘逐字保留（檔案裡有大量跳脫引號的 JSON，不用整檔重寫的 VDF 套件）。
    原本的其他選項保留（含 `%command%`），原本的 `--remote-debugging-port` 不論哪個埠都換成 9222。機器人執行中不設定。
  - 視窗什麼時候顯示：遊戲開著但沒開放連線（noport / port:N）；Windows 的 unknown 且設定檔還沒有；遊戲沒開且設定檔還沒有。
  - 測試：`tests/test_steam.py`（假的 Steam 資料夾）；`packaging/windows/test_gui.py` 檢查按鈕何時出現、按下先確認。
    實機（macOS，2026-12-05）：關遊戲 0.6 秒、結束 Steam 7.4 秒；拿掉選項後 `ulbot setup-steam -y` 6 秒內寫入、重開並連上，
    遊戲帶著 9222 啟動；Steam 啟動後自己重寫設定檔時保留了這個選項。Windows 尚未實測。
- `packaging/windows/test_gui.py`：不需要遊戲的視窗檢查（CI 會跑，並把 Windows 上的截圖存成 artifact `gui-screenshot`）。
- `ulbot restart`：停止後以同模式重開（套用更新）。
- 移動規劃（2026-11-29）：對手在移動階段先出牌，決策時就讀桌上的蓋牌數，用 `predict_distance` 估計對手位移，
  每個選項以「我方 + 對手」之後的最後距離評估，並出足以抵銷的移動點數；出牌後對手又多蓋牌時先補移動牌，補不到才收回。
- HP 分攤：目前角色 HP 在一半以下、後備比較健康時，換角加分 `hp_preserve`（2.5 × HP 比例差）。
- 移動技能（2026-11-29）：不再固定加 2 分。`chara_value(..., move_plays=...)` 把移動牌與技能條件牌放進引擎的移動階段
  （`simulate_phase(my_move_plays=...)`），技能效果（棍術、封印）反映在攻擊結果；對手被封印時威脅不計技能。
- 停留回血 `stay_heal`：0.35 + 0.9 × 已損失 HP 比例。
- 選路依隊伍 HP（`questdata.monster_cost`，只在「最多資源」）：50% 以上照獎勵；30–50% 每場戰鬥成本 0.5（沒獎勵的戰鬥能避就避）；
  30% 以下 1.5（寧可少拿一格也不打）。（2026-12-18 前是 5 / 50，配合舊的字典序權重。）
- 移動階段觀察對手加牌改為連續 3 次不變就停（最多 3.2 秒），出牌後等待縮短。
- 對手威脅改用引擎精算（2026-11-30）：原本 `foe_threat` 假設對手只多 4 點，康拉德（DEF 9）對所有怪的威脅幾乎都是 0；
  實際對手丟出 8–10 點。現在 `chara_value` 用 `foe_attack`：從牌庫抽樣對手手牌（`foemodel`），依 CPU 規則丟出攻擊牌，
  我方用攻擊後剩下的牌防守，以引擎算預期受傷與被打倒的機率。價值 = 我方攻擊收益 − (1 − 0.5 × 擊倒率) × (受傷 + 6 × 倒下率)。
- 牌庫分布（`ulbot/ui/deck_cards.json`）：Revive 版牌庫和原版 STAGE_DECK 對不上，改用實戰紀錄裡我方新抽到的牌統計；
  `.venv/bin/python -m ulbot.ui.foemodel` 重新產生。對手移動階段手上 7 張 = 6 張行動牌 + 1 張事件牌。
- 對手移動改為機率模型（2026-11-30，取代 `predict_distance` / 偏好距離 / 移動紀錄平均）：抽樣對手手牌套 CPU 的移動規則
  （有移動牌就出；劍點數多前進，否則後退），只留出牌張數 = 實際蓋牌數的樣本。上回合對手用某類牌攻擊時，留到這回合的
  2 張牌（LEFTOVER，用紀錄擬合）不含該類 → 對手傾向換方向。決策時對手還沒蓋牌：63% 不動、其餘當作 1 張。
  每個選項（停留，或往前 / 往後出 1、2… 張移動牌）依各最後距離的機率加權，威脅只用會走到那個距離的手牌。
  所有紀錄 89 次對手移動：最可能距離命中 58%（舊方法 38%）。`foe_moves_v2.json` 仍會記錄，但不再用於預測。
- `ulbot.replay --move`：重播移動階段決策（印出各選項的距離機率、預期受傷、倒下率）。

## 精算取樣與等待時間（2026-12-05，分析當天 23 次執行 / 127 場戰鬥後）
- 擲骰改用分層取樣（`sim._Duel`）：原本每個候選各自亂數擲 20 次，擊倒機率可以差到 0.2 以上（實例：預估 0.95、實際 0.74），
  而且在候選裡挑最高分會偏向高估（預估擊倒率 0.85–0.97 的 44 次實際只有 0.66）。現在把攻方 / 守方成功數的分佈各切成等分，
  每次取樣取一格（第二個座標用黃金比例錯開），只指定第一次擲骰，技能的重擲照常亂數。
  34 次的誤差（期望傷害 RMS 0.04）比純亂數 200 次（0.09）還小；每個攻防決策約 0.2 秒。
  `brain.EXACT_SAMPLES = 34`；移動階段對手攻擊的 12 組手牌 × 3 次合成一組分層（`strata`）。
  用當天紀錄重播：344 個攻防決策有 45 個（13%）出牌不同，多數是攻擊多出一兩張。
- 仍有的落差：發動技能的攻擊，預估擊倒率 0.60–0.85 的實際約 0.4（取樣修正後仍在）。攻擊時沒有模擬對手之後出的防禦牌，
  也可能是個別技能的效果算得太樂觀；要查得先把每個階段結算後雙方的最終點數記下來。
- 出牌不再固定等待：實測牌離開手牌約在放開滑鼠後 0.1 秒、動畫約 0.11 秒（相鄰兩格最多隔 0.05 秒），偶爾回應要 1.2 秒。
  `play()` 點下去後每 0.03 秒看一次，牌離開手牌就繼續，再等所有牌的位置連續 0.15 秒不變（`_settle`）才找下一張；
  找牌直接讀遊戲資料（`_hand`），不必每張截圖。翻面的等待（0.35 + 0.5 秒）沒有動。
- 結算 / 彈窗按 OK 後等按鈕從畫面消失就繼續（上限仍是原本的 2.0 / 1.5 秒）；沒有對戰畫面時每 0.5 秒看一次（原本 1 秒）；
  任務地圖連續出現 `MAP_STABLE_S`（2.4 秒）才選路；移動階段觀察對手加牌改成每 0.25 秒一次、連續 3 次不變就停。
- 時間分配（當天 322 分鐘）：約 74% 是遊戲自己的動畫（擲骰結算 34 秒、進場 24 秒、階段之間 16 秒），機器人能省的只有幾個百分點。

## 自動搜索（2026-12-05）

`ulbot start` 在清單沒有可以開的任務時，行動力夠就搜索還沒完成的地圖（`cli.Runner.try_search`）。視窗的「自動搜索」取消勾選（設定 `search`）或 `--no-search`（只有這次）關閉。

- 資料都從 Quest 場景讀（`cli._QUEST_JS`）：
  - 行動力 `player_ap.ap`；清單數量 / 上限 `quest_list_count` / `quest_list_max`（目前上限 4）。
  - 地圖 `quest_map`：`{map_id, progress, is_clear}`。搜索目標 = `is_clear == 0` 的地圖（只看區域 0–4 的一般地圖，
    有好幾張取編號最大的）。搜索花費、所在區域、進度上限來自遊戲快取的 `QuestMaps`（`ap`、`region`、`difficulty`）。
    2026-12-05：地圖 15「羅瑪爾人的要塞」20 / 40，搜索一次 3 點；搜到的任務開始時另外再扣 3 點（頭目任務 4 點）。
  - 地圖名稱的位置：`map_image[].label`（用 `image.frame.name` = `map_<id>` 對應地圖）。只顯示 `region_now` 這個區域的地圖。
- 操作：地圖不在目前的區域 → 按左下 MAP（`btn_map_select`）→ 選區域（`select_btn[區域]`，等淡入完成）。
  按地圖名稱 → 搜索視窗（`search_ok` 出現）→ 確認 `search_params.map_id` 與視窗上的行動力和預期相同才按 OK，
  不同就按關閉。之後等「取得任務」通知（`quest_found_ok_btn`）按 OK，或錯誤視窗（`error_ok_btn`）按 OK。
- 搜索時間（`search_params.search_time`，0–10，0 分 = 馬上找到；遊戲會記住上次的設定）一定要是 0 分才按 OK：
  不是 0 就點滑桿最左端（紅色量條 `search_guage` 的起點，滑桿是 rexUI slider、`input: "click"`），
  讀回確認變成 0；試 3 次還調不回去就關閉視窗、不搜索（2026-12-12）。
  實機：點量條起點右邊 100 → 5（2 小時）、右邊 190 → 10（3 天），點起點 → 0（0 分）。
  萬一按了之後任務還是以「搜索中」進清單，這次執行就不再搜索。
- 不搜索的情況：清單裡有找到的任務在等行動力（行動力留給它）、上次搜到的任務還沒開始、清單滿了、
  行動力不夠、畫面上有別的視窗。原因會寫在「沒有可解的任務了：…」那一行。
- 紀錄：log.txt 的「搜索任務：…」「搜索結果：…」；game.jsonl 的 `search` 事件。
- 測試：`tests/test_search.py`（假的任務畫面，不連遊戲）。實機（2026-12-05）：切區域 1 → 2 各約 1.3 秒；
  搜索一次找到「瞭望塔的樓梯3」，行動力 22 → 19。搜到的任務 `quest_find` 比本機時間早約 1 分鐘，馬上可以開始。


## 斷線處理（2026-12-06）

起因：2026-12-05 23:09，遊戲先顯示「サーバーから切断されました。再接続中です。」，20 秒後變成「錯誤 無法跟服務器通信, 請重新連線」。
機器人認不得這個視窗、輸入又鎖著，只能每 10 秒截一張圖；之後遊戲重新整理，機器人和遊戲頁面的連線斷了，丟出 WebSocketConnectionClosedException 結束。

- 「錯誤」視窗（`Bot.server_error`）：用標題「錯誤」的樣板（`templates/error_title.png`，兩種訊息標題相同）辨識，
  對戰 / 地圖迴圈（`Bot.run`）和任務清單迴圈（`Runner.loop`）每次截圖都先看。看到就記 `!! 遊戲和伺服器斷線`（game.jsonl `note: server_error`，
  存一張 `*_server_error.jpg`）並等它消失；超過 15 秒（`ERROR_UNLOCK_S`）就解除輸入鎖定讓使用者按重新連線，消失後鎖回來。等的時候不算 STALE。
  樣板在 6300 張歷史截圖裡：斷線的 3 張 1.0，其他最高 0.71（門檻 0.85）。
- 連線中斷（`cli.Runner.run` / `reconnect`）：`cdp.LOST`（WebSocketException、ConnectionError、TimeoutError、URLError）往上丟到 `Runner.run`，
  每 3 秒試著重連（`Game.connect` / `GameState.connect`），等遊戲回到任務畫面（`quest_state()` 讀得到）才接上、重新鎖定，再跑 `loop`
  （進行中的任務會「接續」）。等的時候輸入沒鎖（連線斷掉 Chromium 就解除了）。遊戲關掉超過 60 秒（`GAME_GONE_S`）或 10 分鐘（`RECONNECT_S`）沒回來就停止。
  `Bot.run` 和 `Bot.read` 裡原本吞掉所有例外的地方會把 LOST 往上丟。完成的任務數跨重連累計（`Runner.done`）。
- 排程執行（2026-12-30；`ULBOT_LAUNCH=1`，沒有人在旁邊）：「錯誤」視窗 180 秒（`ERROR_RESTART_S`）沒消失就丟 `Disconnected`，
  `Runner.relaunch` 關掉遊戲重開、走回任務畫面接著打，一次執行最多 2 次（`MAX_RESTARTS`）；連線中斷 10 分鐘回不來也一樣
  （遊戲已經被關掉則照舊停止，可能是使用者自己關的）。重開過的遊戲算 ulbot 開的，解完會關。
  起因：2026-12-23 04:44 遇到「錯誤」視窗後沒人按，空等 4.5 小時。自己按開始的執行不會重開遊戲。
- 測試：`tests/test_reconnect.py`（假的遊戲：視窗短暫出現不解鎖、超過 15 秒解鎖再鎖回、等待中遊戲重新整理丟 LOST、重連等到任務畫面、遊戲關閉 / 逾時放棄、loop 中斷後接著跑）。
  實機只驗證了連線關閉時丟出 LOST、`connect()` 能重新接上（沒有真的讓遊戲斷線）。

## 紀錄資料夾的大小（2026-12-08）

- 原本沒有清理：12/01–12/08 共 113 次執行 5.9 GB，幾乎都是截圖（PNG 每張約 0.73–0.86 MB，文字紀錄全部只有 24 MB），每天約 1 GB；
  其中 `nonbattle` 佔 57%，對戰階段（move / attack / defense / change）約 40%。
- 截圖改存 JPEG 品質 85：每張約 0.11 MB（PNG 的 1/6）。程式從畫面讀的只有對戰階段、OK 鈕、距離、是不是任務地圖、結算 OK 鈕，
  在 1544 張歷史截圖上 JPEG 和 PNG 讀出來完全一樣；手牌數字的像素辨識在 JPEG 上會錯（例如 SPC1 讀成 SPC0），
  但執行時牌和數字都讀遊戲資料（`G.overlay` 蓋掉），而且記在 game.jsonl，不需要從截圖重讀。
  無損 WebP 只小 44%、每張要編碼 0.24 秒（在對戰迴圈裡），所以不用。
- `cli.prune_shots`：每次 `_run` 開始（start 和 record）刪掉資料夾名稱的開始時間在 7 天（`SHOT_KEEP_DAYS`）前的 `*.png` / `*.jpg`，
  log.txt、game.jsonl、stdout.txt 一直留著；刪了就在 log 記一行。測試：`tests/test_core_stubs.py::test_prune_shots_keeps_text_and_recent`。

## QUEST FAILED 視窗（2026-12-08）

- 全滅時任務清單上會跳「QUEST FAILED ! 任務失敗了・・・！」視窗，不按 OK 會擋住之後的點擊。
  12/08 10:53 那次：`Bot.run` 以「沒有看到 QUEST CLEAR」結束，接著自動搜索點地圖名稱沒反應，整次執行就停了。
- 新增樣板 `templates/quest_failed.png`（標題字），和 QUEST CLEAR 一樣在 (200, 290, 560, 380) 找，OK 鈕沿用 `treasure_ok`。
  在 8757 張歷史截圖上：那一張 1.0，其他最高 0.23（門檻 0.8）。看到就按 OK，記 `quest end result=failed`，`Runner.loop` 當作任務已結束。
- 測試：`tests/test_reconnect.py::test_quest_failed_popup_is_dismissed`。

## 結算的抽卡小遊戲（2026-12-31）

- 對戰的 Bonus 夠多時（結算資料 `bonusgame: true`），按了結算 OK 會進入 `Bonus` 場景：「下一個卡片」是猜骰子高低，
  猜錯拿不到卡片；「得到卡片」領走目前的卡片。領完再顯示一次結算 OK。
  12/31 20:25 停在這個畫面：`Bot.run` 不認得，90 秒後回傳 stale，`Runner.loop` 又接續同一個任務，一直重複。
- `GameState.bonus_button` 讀場景裡可以按的鈕（只讀），`Bot.take_bonus` 一律按「得到卡片」；已經猜錯的按「放棄」，不用道具。
- 開始時停在結算或抽卡畫面（`Result` 在跑、`MainA` 已結束）也算任務進行中，直接接著打（`launch._NAV_JS` 的 duel）。
- 接續同一個任務連續 3 次（`MAX_STUCK`）都是 stale 就停止，不再無限重複。
- 測試：`tests/test_reconnect.py`（`test_bonus_game_*`、`test_loop_stops_when_stuck`）。

## 排程與自動開遊戲（2026-12-12）

視窗的設定（齒輪）按鈕 → 設定視窗的「排程」：啟用、「每隔 N 小時」或「每天 HH:MM, …」。時間到就執行 `ulbot start --launch`。

2026-12-14 起**每次**開始解任務（視窗的開始按鈕、`ulbot start`、排程、升級後重新開始）都先跑 `launch.open_game`：
自己判斷遊戲停在哪個畫面、走到任務畫面；`--launch`（排程）只剩「遊戲是這次開的，解完關掉」的意思。
視窗的開始按鈕在遊戲沒開（Steam 設定檔已有啟動選項）、啟動中時也可以按；只記錄仍然要先連上遊戲。

- 計時在視窗裡（`app.App._sched_tick` 每秒問 `schedule.Planner.due`）：視窗關著不會執行。設定存 settings.json 的
  `sched_on` / `sched_mode`（every、times）/ `sched_every`（分鐘）/ `sched_times`。
  - 每隔：從上一次執行結束（自己按開始的也算）、或啟用排程 / 打開視窗的時候起算；電腦睡過頭，醒來就跑。
  - 每天：晚了超過 30 分鐘（`schedule.LATE_S`）不補跑，等下一個時間。
  - 到點時機器人還在跑（或正在升級）就跳過那一次。設定按鈕的提示、設定視窗裡都顯示下一次的時間。
- 背景程序裡的 `launch.open_game`（`cli._run`）：
  遊戲沒開就 `steam.launch_game`，等連得上（最多 240 秒），再走到任務畫面（`launch.goto_quest`，最多 180 秒）：
  - 標題畫面 = 場景 `Unlight`，按 `title`（整張圖）→ `PreBoot` → `Boot` → `Lobby`。
  - 大廳一進去會連續跳出「Information」視窗（成就獎勵 `check_achievement`、補償 `get_compensation`）：
    找場景裡材質是 `lobby_info_btn`、可以按的物件按下去，直到沒有；視窗的底板是 depth 200 的互動 Zone，
    還有這種東西擋著時不按 QUEST（30 秒都是不認得的視窗就放棄）。
  - 連續 3 次沒有視窗才按 `btn_quest`（左上角原點，160×160）→ 場景 `Quest`。
  - 遊戲本來就開著：從目前畫面接著走。
    - 大廳進得去的畫面（`launch.BACK`：Edit、Compo、Shop、Lot、Item、Library、Option、Match、Raid、Friend）右上角都有同一個
      `btn_back`（原點 1,0、48×32，中心 736,16）：按它回大廳再按 QUEST。2026-12-14 實機逐一進出確認 Compo / Friend 以外的八個；
      從商店畫面開始 → 「商店畫面 → 返回大廳」→「大廳 → QUEST」→ 任務畫面。
    - 任務的對戰打到一半（`Quest` 不在前景、`MainA` 在跑、`quest.current_quest_id` 有值）：直接交給 Runner 接著打
      （2026-12-15 實機：對戰中停止再開始 →「任務 460 的對戰進行中：接著打」→ 接續出牌）。
    - 遊戲重開後進任務畫面會跳出「確認：有中斷的任務。繼續這項任務嗎?」（ok / cancel；通用確認視窗，depth 100，
      文字和 `btn_gene` 按鈕直接掛在場景上、沒有屬性名）。`_QUEST_JS` 的 `resume` 找寫著「中斷」的文字和 ok 底下的按鈕
      （335,376），`Runner.loop` 按 ok 接著打。0.1.22 沒認得它：把進行中的任務當成沒清掉的舊 id、點地圖又被視窗擋住，
      就以「沒有可解的任務」結束（2026-12-15 22:12）。實機確認按 ok 後接續 quest 460。
      測試：`tests/test_search.py::test_interrupted_quest_dialog_is_confirmed`。
    - 其他不認得的畫面（對人對戰、劇情…）20 秒就放棄、不動它。
  - 實機：關著的遊戲 → 任務畫面約 15 秒（Steam 已開、2 個 Information 視窗）。
- 隊伍：排程設定的「隊伍 Deck」（`sched_deck`，0 = 遊戲裡目前選的）→ `ulbot start --deck N` → `Runner.select_deck`：
  任務畫面左下的箭頭 `deck_next`（46,644；`deck_prev` 在 16,644）每按一次 `deck_now` 加 1、到 `deck_max` 繞回 1，
  按到 `deck_now == N` 為止並讀回確認，再用新隊伍的角色卡更新 `bot.party`。沒有這一組、這一組是空的、
  箭頭按了沒反應 → 不開始解任務（log 寫原因）。有任務進行中時隊伍不能換（箭頭是隱藏的）：照原本的接著打。
- 遊戲是這次開的、而且解任務正常跑完 → 先回大廳收獎勵（`launch.collect_gifts`，2026-12-16）→ `steam.close_game`；
  自己按停止、或遊戲本來就開著 → 留著。
  - 收獎勵：任務畫面右上角也是 `btn_back`（736,16；`launch.BACK` 加了 `Quest`）→ 大廳。大廳 `init` 會重新抓
    `achievement_update`（成就獎勵）和 `comp_check`（補償），`create` 時逐一跳出 Information 視窗（補償道具要按了 OK 才會
    `comp_get` 真的領到）：和開遊戲時一樣按 `lobby_info_btn`，連續 6 次（3 秒）都沒有視窗才算收完，最多 90 秒。
    要自己選卡片的成就獎勵（下拉選單、OK 選了才出現）不認得：擋 30 秒就放棄，照樣關遊戲。
  - 點擊借用 Runner 還鎖著輸入的連線（`launch.Page(runner.bot.g)`），收完才解除鎖定、關遊戲。log：
    「回大廳收獎勵：任務畫面 → 返回大廳」「大廳：獎勵 / Information 視窗 → OK（第 N 個）」「大廳：收下 N 個獎勵視窗」或「大廳：沒有新的獎勵」。
  開不了 / 走不到任務畫面：log.txt 寫「!! 沒有開始解任務：原因（停在哪個場景）」，截圖存 `launch_failed_1.jpg`。
  - 自己按開始的：遊戲留著。排程的（`launch.open_or_restart`）：關掉重開再試一次，還是不行就關掉遊戲並寫 `runs/ulbot.retry`，
    視窗看到就 15 分鐘後補試（`schedule.RETRY_MIN`），連續最多 3 次。使用者正在別的畫面、啟動選項沒設好（`LaunchError.retry` 是 False）不重開。
- 執行中不讓電腦閒置睡眠（`ulbot/awake.py`：macOS `caffeinate -i -w <pid>`、Windows `SetThreadExecutionState`）；闔上螢幕照樣會睡，
  兩次執行之間也不擋。
- 登入時自動開啟 ulbot（`ulbot/autostart.py`，設定視窗「排程」頁的開關）：macOS 寫 `~/Library/LaunchAgents/`、Windows 寫 HKCU 的 Run；
  以系統裡的項目為準，不存 settings.json。只有安裝版能用。
- Steam 啟動選項沒設好（遊戲開了但連不上）會在 30 秒後以同樣的說明結束，不會自動改設定。
- 測試：`tests/test_schedule.py`（假時鐘、假遊戲）、`packaging/windows/test_gui.py` 的排程步驟。Windows 沒有實機測過。

## 手牌翻頁（2026-12-30）

手牌每頁 9 張（第 10 張在畫面邊緣也點得到），`MainA` 的 `card_page_now` / `card_page_max`、按鈕 `card_page_prev`（528,578）/
`card_page_next`（612,578），翻頁是整排牌左右移 540（0.15 秒）；牌變少時遊戲會自己翻回來。
0.1.26 以前不會翻頁，直接點畫面外（x=802 以上），牌沒有出去：12-19～24 有 6 次「核對不一致」是這樣來的（例如預計攻擊 43、實際 19）。
現在 `Bot._show_card` 先翻到那張牌所在的頁再點；戰鬥階段由左到右出牌，讓後面的牌補位，少翻頁。翻不到就記 `note: page_failed`，不點。
測試：`tests/test_play.py`。
