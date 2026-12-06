# ulbot 安裝 / 更新（Windows 10 以上，64 位元）。在 PowerShell 執行：
#   irm https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.ps1 | iex
# 用 PowerShell 下載的檔案不會被標記為「從網路下載」，所以不會被 SmartScreen 擋；不需要系統管理員權限。
# 可用的環境變數：$env:ULBOT_VERSION = '0.1.1'（指定版本，預設最新）、$env:ULBOT_NO_OPEN = '1'（裝好後不要自動打開）。
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'      # Windows PowerShell 5.1 顯示進度條會讓下載慢很多
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    # 自己讀資料流下載並顯示進度（每 0.25 秒更新一行），不用 Invoke-WebRequest 內建的慢速進度條
    function Save-UlbotDownload([string]$url, [string]$out) {
        $req = [Net.HttpWebRequest]::Create($url)
        $req.UserAgent = 'ulbot-installer'
        $resp = $req.GetResponse()
        try {
            $total = $resp.ContentLength
            $in = $resp.GetResponseStream()
            $fs = [IO.File]::Create($out)
            try {
                $buf = New-Object byte[] 262144
                $done = 0L
                $sw = [Diagnostics.Stopwatch]::StartNew()
                $last = -1000L
                $show = {
                    if ($total -gt 0) {
                        $line = '  {0,3}%（{1:N1} / {2:N1} MB）' -f [int](100 * $done / $total), ($done / 1MB), ($total / 1MB)
                    } else {
                        $line = '  {0:N1} MB' -f ($done / 1MB)
                    }
                    Write-Host -NoNewline "`r$line"
                }
                while (($n = $in.Read($buf, 0, $buf.Length)) -gt 0) {
                    $fs.Write($buf, 0, $n)
                    $done += $n
                    if ($sw.ElapsedMilliseconds - $last -ge 250) { $last = $sw.ElapsedMilliseconds; & $show }
                }
                & $show
                Write-Host ''
                if ($total -gt 0 -and $done -ne $total) { throw "下載不完整（$done / $total bytes）" }
            }
            finally { $fs.Close(); $in.Close() }
        }
        finally { $resp.Close() }
    }

    $repo = 'sjchuang/ul-agent'
    $appId = '{8C1D6E0B-3F4A-4E7B-9C2D-5A1B7E9F0C34}_is1'   # 和 ulbot.iss 的 AppId 相同

    if (-not [Environment]::Is64BitOperatingSystem) { throw 'ulbot 需要 64 位元的 Windows' }

    $version = $env:ULBOT_VERSION
    if (-not $version) {
        $rel = Invoke-RestMethod "https://api.github.com/repos/$repo/releases/latest" -Headers @{ 'User-Agent' = 'ulbot-installer' }
        $version = $rel.tag_name.TrimStart('v')
    }
    $file = "ulbot-$version-windows-x64-setup.exe"
    $base = "https://github.com/$repo/releases/download/v$version"
    $tmp = Join-Path ([IO.Path]::GetTempPath()) ("ulbot-install-" + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Path $tmp | Out-Null
    try {
        Write-Host "下載 ulbot $version ⋯"
        $setup = Join-Path $tmp $file
        Save-UlbotDownload "$base/$file" $setup
        $sums = (Invoke-WebRequest "$base/SHA256SUMS.txt" -UseBasicParsing).Content
        if ($sums -is [byte[]]) { $sums = [Text.Encoding]::UTF8.GetString($sums) }
        $want = ($sums -split "`n" | Where-Object { $_ -match "^([0-9a-f]{64})\s+\*?$([regex]::Escape($file))\s*$" } | ForEach-Object { $Matches[1] }) | Select-Object -First 1
        $got = (Get-FileHash $setup -Algorithm SHA256).Hash.ToLower()
        if (-not $want -or $want -ne $got) { throw "檢查碼不符，檔案可能不完整（$file）" }

        $key = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\$appId"
        $old = (Get-ItemProperty $key -ErrorAction SilentlyContinue).InstallLocation
        if ($old -and (Test-Path (Join-Path $old 'ulbot-cli.exe'))) {    # 更新：先停止背景執行的機器人
            & (Join-Path $old 'ulbot-cli.exe') stop | Out-Null
        }

        Write-Host '安裝中⋯'
        $p = Start-Process $setup -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CLOSEAPPLICATIONS' -Wait -PassThru
        if ($p.ExitCode -ne 0) { throw "安裝程式失敗（exit $($p.ExitCode)）" }

        $dir = (Get-ItemProperty $key -ErrorAction SilentlyContinue).InstallLocation
        if (-not $dir) { $dir = Join-Path $env:LOCALAPPDATA 'Programs\ulbot' }
        $dir = $dir.TrimEnd('\')
        Write-Host "已安裝：$dir（開始功能表有 ulbot）"

        # 終端機的 ulbot 指令：另一個資料夾放 ulbot.cmd（安裝資料夾裡的 ulbot.exe 是視窗版，會搶先被找到），加進使用者 PATH
        $bin = Join-Path $env:LOCALAPPDATA 'ul-agent\bin'
        New-Item -ItemType Directory -Force -Path $bin | Out-Null
        [IO.File]::WriteAllText((Join-Path $bin 'ulbot.cmd'), "@`"$dir\ulbot-cli.exe`" %*`r`n", [Text.Encoding]::ASCII)
        $envKey = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
        $userPath = [string]$envKey.GetValue('Path', '', 'DoNotExpandEnvironmentNames')   # 保留 %USERPROFILE% 之類的寫法
        if (($userPath -split ';') -notcontains $bin) {
            $envKey.SetValue('Path', ((@($userPath.TrimEnd(';')) + $bin | Where-Object { $_ }) -join ';'), 'ExpandString')
            # 通知系統環境變數變了（之後開的終端機才讀得到）：設定再刪除一個使用者變數會廣播這個通知
            [Environment]::SetEnvironmentVariable('ULBOT_PATH_REFRESH', '1', 'User')
            [Environment]::SetEnvironmentVariable('ULBOT_PATH_REFRESH', $null, 'User')
        }
        $envKey.Close()
        if (($env:Path -split ';') -notcontains $bin) { $env:Path = "$env:Path;$bin" }      # 這個視窗也馬上能用
        Write-Host '終端機指令：ulbot status、ulbot start、ulbot stop（ulbot -h 看全部）'
        if ($env:ULBOT_NO_OPEN -ne '1') { Start-Process (Join-Path $dir 'ulbot.exe') }
    }
    finally {
        Remove-Item -Recurse -Force $tmp -ErrorAction SilentlyContinue
    }
}
