## 安裝（建議）

不需要 Python，也不需要 GitHub 帳號；這樣安裝第一次開啟不會被系統的安全性提示擋下，也不需要系統管理員權限。已經裝過的話，再執行一次就是更新（會先停止執行中的機器人）。

**macOS 15 以上**（Apple Silicon 與 Intel），在「終端機」貼上：

```sh
curl -fsSL https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.sh | bash
```

**Windows 10 以上（64 位元）**，在 PowerShell 貼上：

```powershell
irm https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.ps1 | iex
```

## 手動下載

| 系統 | 檔案 |
|---|---|
| macOS 15 以上，Apple Silicon（M 系列） | `ulbot-{version}-macos-arm64.dmg` |
| macOS 15 以上，Intel | `ulbot-{version}-macos-x86_64.dmg` |
| Windows 10 以上（64 位元） | `ulbot-{version}-windows-x64-setup.exe` |

安裝檔未經簽章：macOS 第一次開啟被擋時到 系統設定 → 隱私權與安全性 →「仍要打開」；Windows SmartScreen 按「其他資訊」→「仍要執行」。

**使用**：Steam 啟動選項加上 `--remote-debugging-port=9222`（或打開 ulbot 按「自動設定」），進遊戲停在任務地圖並選好隊伍，打開 ulbot，按鈕列右邊顯示「● 待命」後按 ▶（開始解任務）。

已經是 0.1.10 以後的版本：按視窗上的升級按鈕（↑ {version}）或「檢查更新」就能更新。0.1.6 以後的版本：在終端機執行 `ulbot upgrade`。更早的版本請再執行一次上面的安裝指令。

## SHA-256

見 `SHA256SUMS.txt`（安裝腳本會自動核對）。

🤖 Generated with [Claude Code](https://claude.com/claude-code)
