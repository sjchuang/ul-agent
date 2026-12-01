# 打包 Windows 版並做成安裝檔：dist\ulbot-<版本>-windows-x64-setup.exe
#   需要：Python 3.10+（x64）、git submodule（reference/Unlight）、Inno Setup 6（ISCC.exe）
#   powershell -ExecutionPolicy Bypass -File packaging\windows\build.ps1
# GitHub Actions（.github/workflows/windows.yml）推 v* 標籤時會自動執行並附到 release。
$ErrorActionPreference = "Stop"
Set-Location (Resolve-Path "$PSScriptRoot\..\..")
$py = if ($env:PYTHON) { $env:PYTHON } else { "python" }

function Check($what) { if ($LASTEXITCODE -ne 0) { throw "$what 失敗（exit $LASTEXITCODE）" } }

if (-not (Test-Path "reference\Unlight\app\server\data\csv\ja\CharaCards.csv")) {
    throw "缺少 reference/Unlight（請先 git submodule update --init）"
}

& $py -m pip install -q -r requirements.txt "pyinstaller>=6.10"; Check "pip install"

$env:ULBOT_VERSION = (Select-String -Path pyproject.toml -Pattern '^version = "(.*)"').Matches[0].Groups[1].Value
$env:ULBOT_COMMIT = (git rev-parse --short HEAD)
$env:ULBOT_DATE = (git log -1 --format=%ad "--date=format:%Y-%m-%d %H:%M")
$env:ULBOT_SUBJECT = (git log -1 --format=%s)

Remove-Item -Recurse -Force build\windows, dist\windows -ErrorAction SilentlyContinue
& $py -m PyInstaller --noconfirm --clean --log-level WARN --workpath build\windows --distpath dist\windows packaging\ulbot.spec
Check "PyInstaller"

# 確認能啟動、資料表與技能批次檔都有載入
$cli = "dist\windows\ulbot\ulbot-cli.exe"
& $cli version; Check "ulbot version"
& $cli _selftest; Check "ulbot _selftest"

$iscc = (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source
if (-not $iscc) { $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $iscc)) { throw "找不到 Inno Setup（ISCC.exe）：choco install innosetup" }
& $iscc /Q "/DAppVersion=$env:ULBOT_VERSION" packaging\windows\ulbot.iss; Check "Inno Setup"

Get-Item "dist\ulbot-$env:ULBOT_VERSION-windows-x64-setup.exe" | ForEach-Object { "完成：$($_.FullName)（$([math]::Round($_.Length / 1MB)) MB）" }
