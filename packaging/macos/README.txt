ulbot — Unlight: Revive 自動解任務

安裝
  把 ulbot.app 拖到「應用程式」(Applications) 資料夾。

第一次打開
  app 沒有經過 Apple 公證，第一次雙擊會被擋下（「無法驗證⋯⋯」）。請擇一：
  - 按「完成」關掉提示 → 系統設定 → 隱私權與安全性 → 最下方「仍要打開」→ 輸入密碼確認；或
  - 終端機執行一次：xattr -dr com.apple.quarantine /Applications/ulbot.app
  之後就能正常雙擊開啟。（macOS 15 起，右鍵 →「打開」已不能略過這個檢查。）

使用前
  1. Steam 裡 Unlight: Revive 的啟動選項加上：--remote-debugging-port=9222
  2. 進遊戲，停在任務地圖畫面，選好要用的隊伍。
  3. 打開 ulbot，右上角顯示「遊戲：已連線」後按「開始解任務」。

  「只記錄（不操作）」：你自己玩時在背景記下遊戲狀態，不會點擊。
  關掉視窗時若機器人還在執行，會問你要不要一併停止。

紀錄位置
  ~/Library/Application Support/ul-agent/runs/
  （視窗裡的「開啟紀錄資料夾」可直接打開）

終端機
  同樣的指令也可以在終端機用：
  /Applications/ulbot.app/Contents/MacOS/ulbot status
  （start / stop / restart / status / record / log / version / upgrade）
  version 會檢查有沒有新版；upgrade 直接更新到最新版。

需求：macOS 15 以上。arm64 版給 Apple Silicon（M 系列），x86_64 版給 Intel Mac。
