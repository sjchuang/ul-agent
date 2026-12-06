"""從視窗升級，視窗不先關掉，而是顯示進度。

費時的步驟都在視窗開著時於背景執行緒做：
  1. 下載新版安裝檔（進度條，可以取消）並核對 SHA256SUMS.txt
  2. macOS：把新版 ulbot.app 先複製到舊版旁邊（<資料夾>/.ulbot-upgrade/ulbot.app）
最後才關掉視窗，交給一個小程序（finish）：停止背景的機器人 → 換掉程式 → 重新打開視窗（和機器人）。
macOS 換程式只是兩次改名，視窗關掉約幾秒；Windows 執行中的 exe 不能覆蓋，由安裝程式（/SILENT，會顯示安裝進度）
在視窗關掉後安裝。結果寫在 cli.UPGRADE_RESULT（ok <版本> / failed: <原因>），新打開的視窗會顯示。

做的事和 install.sh / install.ps1 相同。這個版本找不到對應的安裝檔時丟 Missing，視窗改走原本的 ulbot upgrade
（下載新版的安裝腳本來裝），以後打包方式改了也還能升級。
"""
from __future__ import annotations

import contextlib
import hashlib
import os
import shlex
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Callable

from . import cli
from .paths import WINDOWS

DIR = cli.HOME / "upgrade"                # 下載的安裝檔（裝好後刪掉）
STAGE = ".ulbot-upgrade"                  # macOS：新版先複製到舊版 app 旁邊的這個資料夾
CHUNK = 256 * 1024
OPEN = "/usr/bin/open"                    # macOS：打開 app（測試時換掉）

Progress = Callable[[int, int], None]     # (已完成 bytes, 全部 bytes；不知道時 0)


class Cancelled(Exception):
    """使用者按了取消。"""


class Missing(RuntimeError):
    """這個版本沒有本機對應的安裝檔（打包方式改了）：改用安裝腳本升級。"""


def asset(version: str) -> str:
    if WINDOWS:
        return f"ulbot-{version}-windows-x64-setup.exe"
    r = subprocess.run(["/usr/sbin/sysctl", "-n", "hw.optional.arm64"], capture_output=True, text=True)
    return f"ulbot-{version}-macos-{'arm64' if r.stdout.strip() == '1' else 'x86_64'}.dmg"   # Rosetta 下也看硬體


def _base(version: str) -> str:
    return f"https://github.com/{cli.REPO}/releases/download/v{version}"


def _size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return 0


# ── 下載 ─────────────────────────────────────────────
def download(url: str, out: Path, progress: Progress | None = None, cancel: threading.Event | None = None) -> None:
    """下載到 out（先寫 .part，完整了才改名）。404 丟 Missing，其他失敗丟 RuntimeError，取消丟 Cancelled。"""
    part = out.with_name(out.name + ".part")
    part.unlink(missing_ok=True)
    try:
        if sys.platform == "darwin":
            _download_curl(url, part, progress, cancel)
        else:
            _download_urllib(url, part, progress, cancel)
    except BaseException:
        part.unlink(missing_ok=True)
        raise
    part.replace(out)


def _download_curl(url: str, part: Path, progress: Progress | None, cancel: threading.Event | None) -> None:
    """macOS：app 內的 Python 不一定找得到根憑證，用系統的 curl；進度看檔案長到多大。"""
    total = 0
    if progress:
        r = subprocess.run(["/usr/bin/curl", "-fsSIL", "-m", "30", url], capture_output=True, text=True, timeout=40)
        if r.returncode == 22 and " 404" in r.stderr:
            raise Missing(url)
        for line in r.stdout.splitlines():           # 會轉址好幾次：用最後一個 content-length
            k, _, v = line.partition(":")
            if k.strip().lower() == "content-length" and v.strip().isdigit():
                total = int(v.strip())
    p = subprocess.Popen(["/usr/bin/curl", "-fsSL", "-o", str(part), url],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        while p.poll() is None:
            if cancel and cancel.is_set():
                raise Cancelled()
            if progress:
                progress(_size(part), total)
            time.sleep(0.2)
    finally:
        if p.poll() is None:
            p.terminate()
            p.wait()
    err = p.stderr.read().decode("utf-8", "replace").strip() if p.stderr else ""
    if p.returncode:
        if " 404" in err:
            raise Missing(url)
        raise RuntimeError(f"下載失敗：{err or f'curl 結束碼 {p.returncode}'}")
    if not part.exists():                           # curl 8.x 加 --retry 時 404 也會回傳 0：不能只看結束碼
        raise Missing(url) if " 404" in err else RuntimeError(f"下載失敗：{err or '沒有收到檔案'}")
    if progress:
        progress(_size(part), total or _size(part))


def _download_urllib(url: str, part: Path, progress: Progress | None, cancel: threading.Event | None) -> None:
    import urllib.error
    import urllib.request
    try:
        resp = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "ulbot"}), timeout=30)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise Missing(url) from e
        raise RuntimeError(f"下載失敗：HTTP {e.code}") from e
    except (OSError, ValueError) as e:
        raise RuntimeError(f"下載失敗：{e}") from e
    with resp, open(part, "wb") as f:
        total, done, last = int(resp.headers.get("Content-Length") or 0), 0, 0.0
        while True:
            if cancel and cancel.is_set():
                raise Cancelled()
            try:
                b = resp.read(CHUNK)
            except OSError as e:
                raise RuntimeError(f"下載中斷：{e}") from e
            if not b:
                break
            f.write(b)
            done += len(b)
            if progress and time.monotonic() - last >= 0.2:
                last = time.monotonic()
                progress(done, total)
        if total and done != total:
            raise RuntimeError(f"下載不完整（{done} / {total} bytes）")
        if progress:
            progress(done, total or done)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def fetch(version: str, progress: Progress | None = None, cancel: threading.Event | None = None) -> Path:
    """下載這個版本的安裝檔並核對檢查碼，回傳檔案位置。"""
    DIR.mkdir(parents=True, exist_ok=True)
    name, base = asset(version), _base(version)
    sums = DIR / "SHA256SUMS.txt"
    try:                                            # 先拿檢查碼：還在發佈中就不用白白下載
        download(f"{base}/SHA256SUMS.txt", sums, cancel=cancel)
    except Missing:
        raise RuntimeError(f"{version} 還在發佈中（檢查碼檔還沒產生，通常要等 Windows 版打包完，約 5–10 分鐘），請稍後再試") from None
    want = next((ln.split()[0].lower() for ln in sums.read_text(encoding="utf-8", errors="replace").splitlines()
                 if len(ln.split()) == 2 and ln.split()[1].lstrip("*") == name), None)
    sums.unlink(missing_ok=True)
    if not want:
        raise Missing(name)
    out = DIR / name
    download(f"{base}/{name}", out, progress, cancel)
    if sha256(out) != want:
        out.unlink(missing_ok=True)
        raise RuntimeError(f"檢查碼不符，檔案可能不完整（{name}），請再試一次")
    return out


# ── macOS：先把新版複製到舊版旁邊 ─────────────────────
def app_path() -> Path:
    """執行中的 ulbot.app（…/ulbot.app/Contents/MacOS/ulbot 往上三層）。"""
    app = Path(sys.executable).resolve().parents[2]
    if app.suffix != ".app":
        raise RuntimeError(f"找不到 app 的位置（{sys.executable}）")
    return app


def _tree_size(p: Path) -> int:
    n = 0
    for root, _dirs, files in os.walk(p):
        for f in files:
            with contextlib.suppress(OSError):     # 複製途中檔案可能還在寫
                n += os.lstat(os.path.join(root, f)).st_size
    return n


def stage(dmg: Path, app: Path, progress: Progress | None = None) -> Path:
    """打開 dmg，把裡面的 ulbot.app 複製到 <app 所在資料夾>/.ulbot-upgrade/ulbot.app（同一個磁碟，之後換只要改名）。"""
    d = app.parent / STAGE
    shutil.rmtree(d, ignore_errors=True)            # 上次沒做完留下的
    try:
        d.mkdir()
    except OSError as e:
        raise RuntimeError(f"無法寫入 {app.parent}：{e}") from e
    mnt = DIR / "mnt"
    subprocess.run(["/usr/bin/hdiutil", "detach", "-quiet", "-force", str(mnt)], stdin=subprocess.DEVNULL,
                   capture_output=True, timeout=60)
    mnt.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["/usr/bin/hdiutil", "attach", "-quiet", "-nobrowse", "-readonly", "-noautoopen",
                        "-mountpoint", str(mnt), str(dmg)], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                       timeout=180)
    if r.returncode:
        shutil.rmtree(d, ignore_errors=True)
        raise RuntimeError(f"無法開啟 {dmg.name}：{r.stderr.strip() or r.returncode}")
    dst = d / "ulbot.app"
    try:
        src = mnt / "ulbot.app"
        if not src.is_dir():
            raise Missing(f"{dmg.name} 裡沒有 ulbot.app")
        total = _tree_size(src)
        p = subprocess.Popen(["/usr/bin/ditto", str(src), str(dst)], stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        while p.poll() is None:
            if progress:
                progress(_tree_size(dst), total)
            time.sleep(0.3)
        if p.returncode:
            raise RuntimeError(f"複製新版失敗：{p.stderr.read().decode('utf-8', 'replace').strip() if p.stderr else p.returncode}")
        if progress:
            progress(total, total)
    except BaseException:
        shutil.rmtree(d, ignore_errors=True)
        raise
    finally:
        subprocess.run(["/usr/bin/hdiutil", "detach", "-quiet", "-force", str(mnt)], stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=60)
        with contextlib.suppress(OSError):
            mnt.rmdir()
    return dst


# ── 換掉程式（視窗關掉後由另一個程序做） ─────────────────
def finish(version: str, package: Path, gui_pid: int, mode: str | None, reopen: bool = True) -> None:
    """啟動換程式的小程序，回傳後呼叫端要馬上關掉視窗（小程序會等視窗的程序結束）。

    package：macOS 是 stage() 準備好的 ulbot.app；Windows 是 fetch() 下載的安裝程式。
    mode：背景機器人原本在跑的模式（start / record），裝好後用新版重新開始；None = 沒在跑。
    reopen：裝好（或失敗）後打開視窗。
    """
    cli.HOME.mkdir(parents=True, exist_ok=True)
    cli.UPGRADE_RESULT.unlink(missing_ok=True)
    if WINDOWS:
        _finish_windows(version, package, gui_pid, mode, reopen)
    else:
        _finish_macos(version, package, gui_pid, mode, reopen)


def _finish_macos(version: str, staged: Path, gui_pid: int, mode: str | None, reopen: bool) -> None:
    q = lambda p: shlex.quote(str(p))
    app = app_path()
    old = staged.parent / "ulbot-old.app"
    exe = app / "Contents" / "MacOS" / "ulbot"
    res = q(cli.UPGRADE_RESULT)
    script = f"""
opn() {{ {f'[ -d {q(app)} ] && {OPEN} {q(app)}' if reopen else ':'}; }}
fail() {{ echo "failed: $1" > {res}; opn; exit 1; }}
for _ in $(seq 100); do kill -0 {gui_pid} 2>/dev/null || break; sleep 0.1; done
[ -x {q(staged / "Contents" / "MacOS" / "ulbot")} ] || fail "準備好的新版不見了（{staged}）"
{f'{q(exe)} stop' if mode else ':'}                      # 背景機器人用的是舊版的檔案：換之前先停
mv {q(app)} {q(old)} || fail "無法移走舊版（{app}）"
if ! mv {q(staged)} {q(app)}; then mv {q(old)} {q(app)}; fail "無法放入新版（{app}）"; fi
rm -rf {q(staged.parent)}
/usr/bin/xattr -dr com.apple.quarantine {q(app)} 2>/dev/null
echo "ok {version}" > {res}
opn
{f'{q(exe)} {mode}' if mode else ':'}
"""
    with open(cli.UPGRADE_LOG, "ab") as log:
        subprocess.Popen(["/bin/bash", "-c", script], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         env=cli._clean_env(), start_new_session=True, close_fds=True)


def _finish_windows(version: str, setup: Path, gui_pid: int, mode: str | None, reopen: bool) -> None:
    import base64
    q = lambda x: "'" + str(x).replace("'", "''") + "'"
    d = Path(sys.executable).resolve().parent
    gui, cli_exe = d / "ulbot.exe", d / "ulbot-cli.exe"
    ps = f"""
$ErrorActionPreference = 'Stop'
try {{
    Wait-Process -Id {gui_pid} -Timeout 30 -ErrorAction SilentlyContinue
    {f'& {q(cli_exe)} stop | Out-Null' if mode else ''}
    # /SILENT：不問問題，但會顯示安裝進度的小視窗
    $p = Start-Process {q(setup)} -ArgumentList '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CLOSEAPPLICATIONS' -Wait -PassThru
    if ($p.ExitCode -ne 0) {{ throw "安裝程式失敗（exit $($p.ExitCode)）" }}
    Set-Content -LiteralPath {q(cli.UPGRADE_RESULT)} -Value 'ok {version}' -Encoding UTF8
    {f'Start-Process {q(gui)}' if reopen else ''}
    {f'& {q(cli_exe)} {mode} | Out-Null' if mode else ''}
}} catch {{
    Set-Content -LiteralPath {q(cli.UPGRADE_RESULT)} -Value "failed: $_" -Encoding UTF8
    {f'if (Test-Path {q(gui)}) {{ Start-Process {q(gui)} }}' if reopen else ''}
}} finally {{
    Remove-Item -LiteralPath {q(setup)} -ErrorAction SilentlyContinue
}}
"""
    enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
    env = {k: v for k, v in cli._clean_env().items() if k.upper() != "PSMODULEPATH"}   # 見 cli._upgrade_windows
    with open(cli.UPGRADE_LOG, "ab") as log:
        subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden",
                          "-EncodedCommand", enc], stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                         env=env, close_fds=True,
                         creationflags=subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP)
