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

[Releases](https://github.com/sjchuang/ul-agent/releases) 有打包好的安裝檔，不用另外裝 Python：

- macOS 15 以上：Apple Silicon 用 `ulbot-<版本>-macos-arm64.dmg`，Intel 用 `ulbot-<版本>-macos-x86_64.dmg`。
  打開 dmg 把 ulbot.app 拖到「應用程式」。app 未經公證，第一次開啟被擋時到 系統設定 → 隱私權與安全性 →「仍要打開」，
  或在終端機執行 `xattr -dr com.apple.quarantine /Applications/ulbot.app`。
- Windows（64 位元）：`ulbot-<版本>-windows-x64-setup.exe`。SmartScreen 擋下時按「其他資訊」→「仍要執行」（未簽章）。

視窗裡可以開始 / 停止解任務、只記錄，並即時看紀錄。紀錄存在
`~/Library/Application Support/ul-agent/runs/`（macOS）或 `%LOCALAPPDATA%\ul-agent\runs\`（Windows）。

自己打包：
- macOS：`packaging/macos/build_dmg.sh [arm64|x86_64|all]`（需要 submodule 與 `.venv`；Intel 版用 Rosetta），輸出在 `dist/`。
- Windows：推 `v*` 標籤時 GitHub Actions（`.github/workflows/windows.yml`）會自動打包並附到 release；
  本機則在 Windows 上執行 `packaging\windows\build.ps1`（需要 Inno Setup 6）。

## 執行

遊戲（Steam 版）啟動選項加上 `--remote-debugging-port=9222`，進到任務畫面後：

```sh
.venv/bin/python -m ulbot.ui.bot <紀錄目錄> <秒數上限> <隊伍角色卡 id,...> [任務列(0 起)]
```

## 測試

```sh
python3 -m ulbot.engine.porting.testkit tests/test_b05.py
```

目前 1100 過 / 1 失敗（已知的 `test_invited_low_card_ties`）。
