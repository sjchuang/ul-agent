ulbot — Unlight: Revive 自動解任務（Windows 版）

安裝
  執行 ulbot-<版本>-windows-x64-setup.exe。安裝到目前使用者（不需要系統管理員權限），
  開始功能表會有 ulbot。
  安裝檔沒有數位簽章，Windows SmartScreen 可能會擋：按「其他資訊」→「仍要執行」。

使用前
  1. Steam 裡 Unlight: Revive 的啟動選項加上：--remote-debugging-port=9222
  2. 進遊戲，停在任務地圖畫面，選好要用的隊伍。
  3. 打開 ulbot，右上角顯示「遊戲：已連線」後按「開始解任務」。

  「只記錄（不操作）」：你自己玩時在背景記下遊戲狀態，不會點擊。
  關掉視窗時若機器人還在執行，會問你要不要一併停止。

紀錄位置
  %LOCALAPPDATA%\ul-agent\runs\
  （視窗裡的「開啟紀錄資料夾」可直接打開）

命令提示字元
  安裝資料夾裡的 ulbot-cli.exe 是指令版：
  "%LOCALAPPDATA%\Programs\ulbot\ulbot-cli.exe" status
  （start / stop / restart / status / record / log / version / upgrade）
  version 會檢查有沒有新版；upgrade 直接更新到最新版。

需求：64 位元 Windows 10 以上。
