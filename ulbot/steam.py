"""自動設定 Steam 啟動選項（--remote-debugging-port=9222），讓 ulbot 連得上遊戲。

Steam 的啟動選項存在 <Steam>/userdata/<帳號>/config/localconfig.vdf 的
UserLocalConfigStore/Software/Valve/Steam/apps/<APP_ID>/LaunchOptions。
Steam 執行中時設定放在記憶體，結束時整份寫回檔案（會蓋掉執行中的修改），所以流程是：
關閉遊戲 → 結束 Steam → 改檔（先備份）→ 透過 steam:// 重新打開 Steam 並啟動遊戲。

檔案只改 LaunchOptions 那一行（或插入那一行 / 那個 app 的區塊），其餘內容逐字保留。
原本的其他啟動選項保留；原本帶別的連接埠就換成 9222。
"""
from __future__ import annotations

import os
import re
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

APP_ID = "3247080"                                   # UNLIGHT:Revive
ID64_BASE = 76561197960265728                        # SteamID64 - 這個 = userdata 底下的帳號編號
APPS_PATH = ("UserLocalConfigStore", "Software", "Valve", "Steam", "apps")
WINDOWS = sys.platform == "win32"
PORT_RE = re.compile(r"--remote-debugging-port(?:[= ]\d*)?")


class SteamError(Exception):
    """設定不了：訊息直接給使用者看。"""


# ── 找檔案 ──────────────────────────────────────────────
def root() -> Path | None:
    """Steam 的資料夾。"""
    if WINDOWS:
        cands = []
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as k:
                cands.append(Path(winreg.QueryValueEx(k, "SteamPath")[0]))
        except OSError:
            pass
        cands += [Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam",
                  Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Steam"]
    else:
        cands = [Path.home() / "Library" / "Application Support" / "Steam", Path.home() / ".local" / "share" / "Steam"]
    for p in cands:
        if (p / "userdata").is_dir():
            return p
    return None


def _recent_account(r: Path) -> str | None:
    """loginusers.vdf 裡最近登入（MostRecent 1；沒有就取 timestamp 最大）的帳號編號。"""
    try:
        s = (r / "config" / "loginusers.vdf").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    best, key = None, None
    for m in re.finditer(r'"(\d{17})"\s*\{(.*?)\}', s, re.S):
        body = m.group(2)
        recent = bool(re.search(r'"mostrecent"\s+"1"', body, re.I))
        ts = re.search(r'"timestamp"\s+"(\d+)"', body, re.I)
        k = (recent, int(ts.group(1)) if ts else 0)
        if key is None or k > key:
            best, key = str(int(m.group(1)) - ID64_BASE), k
    return best


def config_files() -> list[Path]:
    """要改的 localconfig.vdf：最近登入的帳號；認不出來就是所有帳號。"""
    r = root()
    if r is None:
        return []
    files = sorted((r / "userdata").glob("*/config/localconfig.vdf"))
    acct = _recent_account(r)
    mine = [f for f in files if f.parent.parent.name == acct]
    return mine or files


# ── 讀寫 VDF（只動要改的那一段，其餘逐字保留）────────────
_TOKEN = re.compile(r'"((?:[^"\\]|\\.)*)"|([{}])|(//[^\n]*)|\s+', re.S)


def _tokens(s: str):
    """(字串值或 None, 括號或 None, 開始, 結束)。註解與空白略過。"""
    i, n = 0, len(s)
    while i < n:
        m = _TOKEN.match(s, i)
        if not m:
            raise SteamError(f"看不懂 Steam 設定檔（第 {s.count(chr(10), 0, i) + 1} 行）")
        if m.group(1) is not None:
            yield m.group(1), None, m.start(), m.end()
        elif m.group(2):
            yield None, m.group(2), m.start(), m.end()
        i = m.end()


def _index(s: str) -> dict:
    """{小寫路徑: (開括號位置, 閉括號位置)} 與 {小寫路徑: (值的開始, 值的結束)}（不含引號）。"""
    blocks, values = {}, {}
    path: list[str] = []
    opens: list[int] = []
    pending = None
    for q, b, st, en in _tokens(s):
        if b == "{":
            if pending is None:
                raise SteamError("看不懂 Steam 設定檔（區塊沒有名稱）")
            path.append(pending[0].lower())
            opens.append(st)
            pending = None
        elif b == "}":
            if not path:
                raise SteamError("看不懂 Steam 設定檔（括號不成對）")
            blocks.setdefault(tuple(path), (opens.pop(), st))
            path.pop()
        elif pending is None:
            pending = (q, st, en)
        else:
            values.setdefault(tuple(path) + (pending[0].lower(),), (st + 1, en - 1))
            pending = None
    if path:
        raise SteamError("看不懂 Steam 設定檔（括號不成對）")
    return {"blocks": blocks, "values": values}


def _unescape(v: str) -> str:
    return re.sub(r"\\(.)", lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), v)


def _escape(v: str) -> str:
    return v.replace("\\", "\\\\").replace('"', '\\"')


def _indent(s: str, pos: int) -> str:
    """pos 所在那一行開頭的空白。"""
    start = s.rfind("\n", 0, pos) + 1
    return re.match(r"[ \t]*", s[start:]).group(0)


def get_option(s: str) -> str | None:
    """這個遊戲目前的啟動選項；None = 沒有設定過。"""
    idx = _index(s)
    v = idx["values"].get(tuple(k.lower() for k in APPS_PATH) + (APP_ID, "launchoptions"))
    return _unescape(s[v[0]:v[1]]) if v else None


def merge(old: str | None, opt: str) -> str:
    """在原本的啟動選項加上 opt；原本帶的 --remote-debugging-port（不論哪個埠）換掉。"""
    rest = PORT_RE.sub(" ", old or "")
    rest = re.sub(r"[ \t]{2,}", " ", rest).strip()
    return f"{rest} {opt}" if rest else opt


def set_option(s: str, opt: str) -> tuple[str, str | None, str]:
    """回傳 (新的檔案內容, 原本的選項, 新的選項)。已經正確就原樣回傳。"""
    old = get_option(s)
    new = merge(old, opt)
    if old == new:
        return s, old, new
    idx = _index(s)
    apps = tuple(k.lower() for k in APPS_PATH)
    v = idx["values"].get(apps + (APP_ID, "launchoptions"))
    if v:                                                         # 改那個值
        return s[:v[0]] + _escape(new) + s[v[1]:], old, new
    nl = "\r\n" if "\r\n" in s else "\n"
    app = idx["blocks"].get(apps + (APP_ID,))
    if app:                                                       # 在遊戲的區塊開頭插入一行
        ind = _indent(s, app[0]) + "\t"
        at = s.index("\n", app[0]) + 1 if "\n" in s[app[0]:app[1]] else app[0] + 1
        line = f'{ind}"LaunchOptions"\t\t"{_escape(new)}"{nl}'
        return s[:at] + line + s[at:], old, new
    blk = idx["blocks"].get(apps)
    if not blk:
        raise SteamError("Steam 設定檔裡找不到遊戲清單（apps）：請先從 Steam 啟動過一次遊戲")
    ind = _indent(s, blk[0]) + "\t"
    close_line = s.rfind("\n", 0, blk[1]) + 1                     # apps 的閉括號那一行的開頭
    body = (f'{ind}"{APP_ID}"{nl}{ind}{{{nl}{ind}\t"LaunchOptions"\t\t"{_escape(new)}"{nl}{ind}}}{nl}')
    return s[:close_line] + body + s[close_line:], old, new


def option_state() -> str:
    """set = 設定檔已有正確的選項；missing = 沒有（或連接埠不對）；unknown = 找不到 / 讀不了設定檔。"""
    from .cli import PORT_OPTION
    files = config_files()
    if not files:
        return "unknown"
    try:
        got = [get_option(f.read_text(encoding="utf-8")) for f in files]
    except (OSError, UnicodeDecodeError, SteamError):
        return "unknown"
    return "set" if all(merge(g, PORT_OPTION) == g for g in got) else "missing"


_cache: dict = {}


def option_state_cached() -> str:
    """同 option_state，但檔案沒變就不重讀（視窗每兩秒問一次）。"""
    files = config_files()
    key = tuple((str(f), f.stat().st_mtime_ns) for f in files if f.exists())
    if _cache.get("key") != key:
        _cache.update(key=key, val=option_state())
    return _cache["val"]


def write_option(f: Path, opt: str, log=print) -> bool:
    """把 opt 寫進 f（先備份）。回傳有沒有改動。"""
    s = f.read_text(encoding="utf-8")
    new, old, val = set_option(s, opt)
    if new == s:
        log(f"啟動選項已經是「{val}」")
        return False
    bak = f.with_name(f"{f.name}.ulbot-{datetime.now():%Y%m%d-%H%M%S}.bak")
    shutil.copy2(f, bak)
    tmp = f.with_name(f.name + ".ulbot-tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as fh:
        fh.write(new)
    os.replace(tmp, f)
    if get_option(f.read_text(encoding="utf-8")) != val:
        shutil.copy2(bak, f)
        raise SteamError("寫入後讀回來的啟動選項不對，已還原")
    log(f"啟動選項：「{old or '（空白）'}」→「{val}」（原檔備份：{bak.name}）")
    return True


# ── 程序 ────────────────────────────────────────────────
def _ps() -> list[tuple[int, str]]:
    out = subprocess.run(["/bin/ps", "-axo", "pid=,command="], capture_output=True, timeout=5,
                         stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
    rows = []
    for line in out.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if pid.isdigit():
            rows.append((int(pid), cmd))
    return rows


def _win_names() -> list[str]:
    from .cli import _windows_process_names
    return _windows_process_names()


def steam_running() -> bool:
    if WINDOWS:
        return "steam.exe" in _win_names()
    return any(re.search(r"/steam_osx(\s|$)", c) for _, c in _ps())


def _game_pids() -> list[int]:
    return [p for p, c in _ps() if re.search(r"unlight[^/]*\.app/Contents/MacOS/", c, re.I)
            and "Helper" not in c and "--type=" not in c]


def _wait(cond, timeout: float, step: float = 0.5) -> bool:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        time.sleep(step)
    return cond()


def close_game(log=print) -> None:
    from .cli import _game_process
    if _game_process() is None:
        return
    log("關閉遊戲⋯")
    if WINDOWS:
        names = [n for n in _win_names() if "unlight" in n]
        taskkill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
        for force in (False, True):
            for n in names:
                subprocess.run([taskkill, *(["/F"] if force else []), "/IM", n], capture_output=True,
                               stdin=subprocess.DEVNULL, creationflags=0x08000000)
            if _wait(lambda: _game_process() is None, 10 if not force else 10):
                return
    else:
        for sig in (signal.SIGTERM, signal.SIGKILL):
            for pid in _game_pids():
                try:
                    os.kill(pid, sig)
                except OSError:
                    pass
            if _wait(lambda: _game_process() is None, 15 if sig == signal.SIGTERM else 5):
                return
    raise SteamError("關不掉遊戲：請自己關閉遊戲後再試一次")


def quit_steam(log=print) -> None:
    if not steam_running():
        return
    log("結束 Steam⋯")
    if WINDOWS:
        r = root()
        exe = r / "steam.exe" if r else None
        if not exe or not exe.exists():
            raise SteamError("找不到 steam.exe：請自己結束 Steam（右下角圖示 → 結束）後再試一次")
        subprocess.Popen([str(exe), "-shutdown"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, creationflags=0x08000000)
    else:
        subprocess.run(["/usr/bin/osascript", "-e", 'tell application id "com.valvesoftware.steam" to quit'],
                       capture_output=True, timeout=30, stdin=subprocess.DEVNULL)
    if not _wait(lambda: not steam_running(), 60, 1.0):
        raise SteamError("Steam 一分鐘內沒有結束：請自己結束 Steam 後再試一次")
    time.sleep(2)                                              # 等它把設定檔寫完


def launch_game(log=print) -> None:
    log("重新打開 Steam 並啟動遊戲⋯")
    url = f"steam://rungameid/{APP_ID}"
    if WINDOWS:
        os.startfile(url)  # noqa: S606
    else:
        subprocess.Popen(["/usr/bin/open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)


def setup(log=print, wait_s: float = 180) -> bool:
    """整個流程：關遊戲 → 結束 Steam → 設定 → 重新啟動。成功連上遊戲回傳 True。失敗丟 SteamError。"""
    from .cli import PORT_OPTION, _running, game_state
    if _running():
        raise SteamError("機器人正在執行：請先停止再設定")
    files = config_files()
    if not files:
        raise SteamError("找不到 Steam 的設定檔（userdata/…/localconfig.vdf）：請手動設定")
    for f in files:                                            # 先確認看得懂，看不懂就什麼都不關
        set_option(f.read_text(encoding="utf-8"), PORT_OPTION)
    close_game(log)
    quit_steam(log)
    for f in config_files():                                   # Steam 結束時重寫過：重新讀
        write_option(f, PORT_OPTION, log)
    launch_game(log)
    log("等遊戲啟動（Steam 登入可能要一點時間）⋯")
    if _wait(lambda: game_state() == "ok", wait_s, 2.0):
        log("✓ 已連上遊戲")
        return True
    log(f"{int(wait_s)} 秒內還沒連上遊戲：遊戲開好後視窗會自動顯示已連線；一直連不上的話請手動檢查啟動選項")
    return False
