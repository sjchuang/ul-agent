# ul-agent

Unlight: Revive 的任務自動對戰機器人。核心是原版開源伺服器（Ruby）對戰引擎的 Python 移植，
用它當沙盒模擬每一手牌的結果來決定出牌。

## 結構

- `ulbot/engine/`：對戰引擎的 Python 移植（`ported/bNN.py` 為技能實作，`ext_revive.py` 為 Revive 版新增技能）。
  `db.USE_REVIVE` 開啟時改用營運中遊戲的資料與平衡（`data/revive/`）。
- `ulbot/ui/`：實際操作遊戲的部分。透過 Chrome DevTools Protocol 讀取遊戲狀態、截圖與點擊（不移動滑鼠）。
  `bot.py` 主流程、`gamestate.py` 讀遊戲內部資料、`sim.py` 沙盒、`brain.py` / `movebrain.py` 決策、`questdata.py` 地圖選路。
- `oracle/`：呼叫原版 Ruby 引擎，供 Ruby / Python 逐筆對照測試。
- `tests/`：對照測試（每個 `ported/bNN.py` 一份）。
- `data/revive/`：從遊戲用戶端傾印的資料表（遊戲更新後需重新傾印）。
- `docs/`：設計與實測紀錄，`docs/ui.md` 最完整。

## 安裝

```sh
git clone --recurse-submodules https://github.com/sjchuang/ul-agent.git
cd ul-agent
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

`reference/Unlight` 是原版開源專案（open-unlight/Unlight）的 submodule，引擎執行時會讀它的資料表；
對照測試另外需要 Ruby。

沒有放進版本庫的東西：`reference/fonts/`（遊戲字型，名稱比對的備援才用到）、
`reference/live_frames/` 與 `reference/Recordings/`（截圖與錄影）、`runs/`（每次執行的紀錄）。

### 安裝版（macOS / Windows）

不需要 Python，也不需要 GitHub 帳號。

macOS 15 以上（Apple Silicon 與 Intel），在「終端機」貼上：

```sh
curl -fsSL https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.sh | bash
```

Windows 10 以上（64 位元），在 PowerShell 貼上：

```powershell
irm https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.ps1 | iex
```

腳本會下載最新版、核對 SHA-256、安裝並打開 ulbot；這樣裝的不會在第一次開啟時被系統的安全性提示擋下，
也不需要系統管理員權限。再執行一次就是更新。

裝好後終端機會有 `ulbot` 指令（`ulbot status`、`ulbot start`、`ulbot stop`⋯）。
`ulbot version` 會順便檢查有沒有新版；`ulbot upgrade` 直接更新到最新版
（背景執行中的機器人會先停止，裝好後自動重新開始）。

也可以從 [Releases](https://github.com/sjchuang/ul-agent/releases) 手動下載（`.dmg` / `-setup.exe`，未簽章）：
macOS 第一次開啟被擋時到 系統設定 → 隱私權與安全性 →「仍要打開」；Windows SmartScreen 按「其他資訊」→「仍要執行」。

視窗裡可以開始 / 停止解任務、只記錄，並即時看紀錄；自動搜索、排程、紀錄資料夾、檢查更新都收在設定（齒輪）裡（按鈕是圖示，滑鼠停一下會出現說明）；
清單裡的任務打完後，行動力夠就自動搜索還沒完成的地圖再繼續打（設定裡的「自動搜索」可以取消勾選，執行中改也會生效；`ulbot start --no-search` 是只有這次不搜索）；
任務地圖的路線可以在設定的「任務選路」選「最多資源」（走能拿最多寶箱、寶石、EXP 的路，預設）或「最少打鬥」；
沒連上遊戲時會說明原因與要去哪裡設定；打開視窗時若有新版，狀態左邊會出現升級按鈕。紀錄存在
`~/Library/Application Support/ul-agent/runs/`（macOS）或 `%LOCALAPPDATA%\ul-agent\runs\`（Windows）。

排程：視窗的設定（齒輪）按鈕裡可以設定在每天的固定時間、或每隔幾小時自動解任務——時間到會自己從 Steam 開遊戲、走到任務畫面再開始；
遊戲是排程開的，解完會先回大廳、把跳出來的獎勵視窗（成就獎勵、補償道具）按 OK 收下，再關掉。ulbot 視窗要開著才會執行（設定的「登入時自動開啟 ulbot」可以讓它在重開機登入後自己打開）；執行中電腦不會因為閒置而睡眠；開不了遊戲或斷線時會自己重開遊戲再試。指令列的 `ulbot start --launch` 是同一件事（只做一次）。

自己按開始（或 `ulbot start`）也一樣不用先開遊戲：每次開始都會先看遊戲停在哪個畫面——沒開就從 Steam 啟動，停在標題、大廳或牌組 / 商店等畫面就自己走到任務畫面，任務的對戰打到一半就接著打。自己按開始的，解完不會關遊戲。

發布：改 `pyproject.toml` 的版本、寫 `packaging/release/v<版本>.md`（更新內容），提交後推 `v<版本>` 標籤。
GitHub Actions（`.github/workflows/windows.yml`）會打包 Windows 與 macOS 兩種架構，全部成功後才公開 release（連同 `SHA256SUMS.txt`，安裝腳本靠它核對）。

自己打包：
- macOS：`packaging/macos/build_dmg.sh [arm64|x86_64|all]`（需要 submodule 與 `.venv`；Intel 版用 Rosetta），輸出在 `dist/`。
- Windows：`packaging\windows\build.ps1`（需要 submodule 與 Inno Setup 6）。

## 執行

遊戲（Steam 版）啟動選項加上 `--remote-debugging-port=9222`（或執行 `ulbot setup-steam`、在視窗按「自動設定」：
關閉遊戲與 Steam、加上選項並備份原設定檔、再重新打開並啟動遊戲），進到任務畫面後：

```sh
.venv/bin/python -m ulbot.ui.bot <紀錄目錄> <秒數上限> <隊伍角色卡 id,...> [任務列(0 起)]
```

## 測試

```sh
python3 -m ulbot.engine.porting.testkit tests/test_b05.py
```

目前 1100 過 / 1 失敗（已知的 `test_invited_low_card_ties`）。
