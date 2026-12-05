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
     （也可以打開 ulbot 後按「自動設定」：會關閉遊戲和 Steam，加上後重新打開並啟動遊戲）
  2. 進遊戲，停在任務地圖畫面，選好要用的隊伍。
  3. 打開 ulbot，右上角顯示「已連線」後按 ▶（開始解任務）。
     清單裡的任務打完後，行動力夠就會自動搜索還沒完成的地圖（地圖上有進度條的那一張）再繼續打，
     直到行動力不夠為止。
     不想讓它搜索，就取消勾選視窗上的「自動搜索」（執行中改也會生效）。
     沒連上時，視窗會說明原因；遊戲開著卻連不上，就是第 1 步的啟動選項沒有設好。

  按鈕（滑鼠停在上面會出現說明）：
    ▶ / ■   開始解任務 / 停止
    ◉       只記錄：你自己玩時在背景記下遊戲狀態，不會點擊
    ↻       重新啟動：停止後重新開始，進行中的任務會接續打
    資料夾  打開紀錄資料夾
    ↑ x.y.z 有新版時出現在右上角，按下就升級
  關掉視窗時若機器人還在執行，會問你要不要一併停止。

紀錄位置
  ~/Library/Application Support/ul-agent/runs/
  （視窗裡的資料夾按鈕可直接打開）

終端機
  同樣的指令也可以在終端機用：
  /Applications/ulbot.app/Contents/MacOS/ulbot status
  （start / stop / restart / status / record / log / version / upgrade）
  version 會檢查有沒有新版；upgrade 直接更新到最新版。

需求：macOS 15 以上。arm64 版給 Apple Silicon（M 系列），x86_64 版給 Intel Mac。
