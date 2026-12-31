"""ulbot 指令。

    ulbot start        在背景開始解任務：依任務清單順序逐一開打；清單沒有可以開的任務時，行動力夠就搜索
                       還沒完成的地圖（地圖畫面上有進度條的那一張），直到沒有可解的任務、行動力也不夠搜索為止
                       ulbot start --no-search 這次不自動搜索；視窗介面的「自動搜索」勾選項目是同一件事的長期設定
                       （存在 settings.json，執行中改也會生效）
                       每次開始都先看遊戲停在哪個畫面：沒開就從 Steam 啟動，標題 / 大廳 / 牌組、商店等畫面就自己走到任務畫面
                       ulbot start --launch 遊戲是這次開的話，解完把它關掉（視窗介面的排程用的就是這個）
                       ulbot start --deck N 先把任務畫面左下的隊伍換成 Deck N 再開始（換不了就不開始）
    ulbot start -f     同上，但在前景執行（直接看到紀錄，Ctrl+C 停止）
    ulbot stop         停止目前的解任務（會解除輸入鎖定）
    ulbot restart      停止後用目前的程式重新開始（原本是 record 就重開 record；進行中的任務會接續打）
    ulbot status       是否正在執行、紀錄檔位置與最後幾行
    ulbot record       只記錄不操作：你自己玩的時候在背景記下每次畫面變化的完整遊戲狀態（-f 前景）
    ulbot setup-steam  自動在 Steam 啟動選項加上 --remote-debugging-port=9222：關閉遊戲、結束 Steam、改設定（先備份）、
                       重新打開 Steam 並啟動遊戲（-y 不詢問）
    ulbot version      版本（套件版本、git commit、是否有未提交的修改；執行中的程序是用哪個版本啟動的），並檢查有沒有新版
    ulbot upgrade      有新版就下載安裝（背景執行中的機器人會先停止，裝好後自動重新開始）
                       ulbot upgrade --force 即使已是最新版也重新安裝
    ulbot log          分析紀錄：最近一次（或指定的）執行的任務、決策、核對、錯誤摘要
                       ulbot log --list 列出所有紀錄；ulbot log <資料夾> --events state,check 輸出原始事件

每次執行（start / record）都會在 runs/<時間>/ 寫：log.txt（給人看）、game.jsonl（結構化事件，給分析用）。

前提：遊戲的 Steam 啟動選項有 --remote-debugging-port=9222，並已選好要用的隊伍（遊戲沒開、不在任務畫面都會自己處理）。
只會按它認得的按鈕：任務清單的列（依遊戲資料確認有這個任務）、任務詳情的開始鈕（確認出現後才按）、
搜索完成的通知（依遊戲資料確認是這個視窗）；搜索時按地圖名稱、搜索視窗的 OK（確認地圖與行動力和預期相同才按）。
其他視窗一律不碰。
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from . import awake, settings
from .paths import FROZEN, HOME, ROOT, RUNS, WINDOWS, self_cmd

PIDFILE = RUNS / "ulbot.pid"
SHOT_KEEP_DAYS = 7       # 紀錄資料夾的截圖保留幾天（log.txt、game.jsonl 一直留著）
STOPFILE = RUNS / "ulbot.stop"     # Windows 沒有 SIGTERM：ulbot stop 寫這個檔，背景程序看到就自己結束
QUEST_LIMIT = 2400          # 單一任務最多幾秒，超過就整個停下（避免卡住時一直耗下去）
RECONNECT_S = 600           # 和遊戲的連線斷了：最多等這麼久讓遊戲回到任務畫面
RETRYFILE = RUNS / "ulbot.retry"   # 排程執行因為開不了遊戲 / 斷線而沒跑完：寫這個檔，視窗（app.py）看到就提早再排一次
MAX_RESTARTS = 2            # 排程執行：一次執行最多因為斷線重開遊戲幾次
MAX_STUCK = 3               # 接續同一個任務連續幾次都沒有動靜（Bot.run 回傳 stale）就停止：停在不認得的畫面，再試也一樣
GAME_GONE_S = 60            # 等重新連線時，遊戲關掉超過這麼久就停止

_QUEST_JS = r"""(() => {
  const q = game.scene.getScene('Quest');
  if (!q || !q.quest) return 'null';
  const vis = o => !!(o && o.scene && o.visible && o.active);
  const pos = o => vis(o) ? {x: Math.round(o.x), y: Math.round(o.y), inp: !!(o.input && o.input.enabled)} : null;
  // 物件的中心點（原點不一定在中央）；a = 透明度（淡入中的按鈕還不能按）
  const ctr = o => vis(o) ? {x: Math.round(o.x + (0.5 - o.originX) * o.displayWidth),
                             y: Math.round(o.y + (0.5 - o.originY) * o.displayHeight),
                             inp: !!(o.input && o.input.enabled), a: o.alpha} : null;
  const num = o => vis(o) && o.text !== '' && !isNaN(Number(o.text)) ? Number(o.text) : null;
  const deck = (q.deck || []).find(d => d.deck_id === q.deck_now) || null;
  const table = q.cache.json.get('QuestMaps') || [];
  const maps = (q.quest_map || []).map(m => {
    const t = table.find(x => x.id === m.map_id) || {};
    return {id: m.map_id, progress: m.progress, clear: !!m.is_clear, region: t.region, ap: t.ap, goal: t.difficulty,
            name: t['name_' + (typeof lang === 'string' ? lang : 'tcn')] || t.name_tcn || null};
  });
  const labels = (q.map_image || []).map(m => {
    const f = m.image && m.image.frame ? /^map_(\d+)$/.exec(String(m.image.frame.name)) : null;
    const c = ctr(m.label);
    return f && c ? {id: Number(f[1]), ...c} : null;
  }).filter(x => x);
  const sp = q.search_params || {};
  // 「確認：有中斷的任務。繼續這項任務嗎?」（遊戲重開後進任務畫面時跳出；通用的確認視窗，沒有自己的屬性名）：
  // 找寫著「中斷」的文字，和寫著 ok 的文字底下那顆可以按的按鈕（材質 btn_gene）
  let resume = null;
  const top = (q.children ? q.children.list : []).filter(o => vis(o) && o.depth >= 100);
  const texts = o => o.type === 'Text' ? [String(o.text)] : (o.list || []).filter(vis).flatMap(texts);
  if (top.some(o => texts(o).some(t => /中斷|中断|interrupt/i.test(t)))) {
    const t = top.find(o => o.type === 'Text' && /^ok$/i.test(String(o.text).trim()));
    const b = t && top.find(o => o.type === 'Image' && o.texture && o.texture.key === 'btn_gene'
                                 && Math.abs(o.x - t.x) < 2 && Math.abs(o.y - t.y) < 2);
    if (b) resume = {x: Math.round(b.x), y: Math.round(b.y), inp: !!(b.input && b.input.enabled)};
  }
  return JSON.stringify({
    resume,
    active: game.scene.isActive('Quest'),
    current: q.quest.current_quest_id,
    ap: q.player_ap ? q.player_ap.ap : null,
    rows: (q.quest_list || []).map(r => ({y: Math.round(r.y), data: r.quest_list_data, name: r.list_name && r.list_name.text})),
    page: q.quest_list_page, pages: q.quest_list_page_max,
    listvis: (q.quest_list || []).some(vis),
    start: pos(q.quest_start_btn),
    found: pos(q.quest_found_ok_btn),
    party: deck ? deck.chara_card_id.filter(x => x) : [],
    deck: q.deck_name ? q.deck_name.text : null,
    // 換隊伍用：目前第幾組、共幾組、每組有幾張角色卡、「下一組」箭頭（任務進行中時是隱藏的）
    deck_no: q.deck_now, deck_max: q.deck_max, deck_next: ctr(q.deck_next),
    decks: (q.deck || []).map(d => ({id: d.deck_id, n: d.chara_card_id.filter(x => x).length})),
    // 搜索任務用
    maps, labels, region: q.region_now,
    count: num(q.quest_list_count), max: num(q.quest_list_max),
    land: !!q.quest_land_bg,
    map_select: ctr(q.btn_map_select),
    regions: Array.isArray(q.select_btn) ? q.select_btn.map(ctr) : [],
    search: vis(q.search_ok) ? {ok: ctr(q.search_ok), close: ctr(q.search_close), map: sp.map_id, time: sp.search_time,
                                cost: num(q.search_ap), label: q.search_time_text ? q.search_time_text.text : null,
                                // 搜索時間滑桿的最左端（0 分）：紅色量條的起點就是滑桿數值 0 的位置
                                zero: q.search_guage && q.search_guage.scene
                                  ? {x: Math.round(q.search_guage.x) + 1, y: Math.round(q.search_guage.y) + 1} : null} : null,
    error: ctr(q.error_ok_btn),
  });
})()"""


def _quest_ap() -> dict[int, int]:
    rows = json.loads((ROOT / "data" / "revive" / "Quests.json").read_text(encoding="utf-8"))
    return {r["id"]: int(r.get("ap") or 0) for r in rows}


def _iso(t: str) -> float:
    return datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()


def version_info() -> dict:
    """套件版本 + git 狀態（commit、日期、是否有未提交的修改）。"""
    try:
        from importlib.metadata import version as _v
        pkg = _v("ul-agent")
    except Exception:  # noqa: BLE001
        pkg = "?"
    info = {"version": pkg, "commit": None, "date": None, "dirty": None, "subject": None}
    if FROZEN:                                             # app 內沒有 git：用打包時寫下的版本資訊
        try:
            info.update(json.loads((ROOT / "build_info.json").read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
        return info
    try:
        g = lambda *a: subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, timeout=5).stdout.strip()
        info["commit"] = g("rev-parse", "--short", "HEAD") or None
        info["date"] = g("log", "-1", "--format=%ad", "--date=format:%Y-%m-%d %H:%M") or None
        info["subject"] = g("log", "-1", "--format=%s") or None
        info["dirty"] = bool(g("status", "--porcelain", "--untracked-files=no"))
    except Exception:  # noqa: BLE001
        pass
    return info


def version_str(info: dict | None = None) -> str:
    i = info or version_info()
    s = f"ulbot {i['version']}"
    if i.get("commit"):
        s += f"（{i['commit']}，{i['date']}" + ("，含未提交的修改" if i.get("dirty") else "") + "）"
    return s


def cmd_version():
    i = version_info()
    print(version_str(i))
    if i.get("subject"):
        print(f"最新提交：{i['subject']}")
    pid = _running()
    if pid:
        info = _pidinfo()
        started = (info and info[2]) or "?"
        print(f"執行中的程序（pid {pid}）啟動時的版本：{started}")
        if started != version_str(i):
            print("　→ 和目前的程式不同，要套用新版請 ulbot restart")
    try:                                                   # 只檢查，不更新
        latest = latest_version()
    except RuntimeError as e:
        print(f"無法檢查更新：{e}")
        return 0
    if _newer(latest, i["version"]):
        print(f"有新版：{latest}（" + ("更新：ulbot upgrade" if FROZEN else "從原始碼執行：git pull") + "）")
    else:
        print("已是最新版")
    return 0


REPO = "sjchuang/ul-agent"
CLI_MARK = "# ulbot-installer"           # install.sh 寫的 ulbot 指令小腳本裡的標記


def _vtuple(v: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in v.strip().lstrip("v").split("."))
    except ValueError:
        return ()


def _newer(latest: str, current: str) -> bool:
    return _vtuple(latest) > _vtuple(current)


def latest_version(timeout: float = 5.0) -> str:
    """GitHub 上最新 release 的版本（例如 0.1.6）。查不到時丟 RuntimeError。
    看 releases/latest 轉址到哪個標籤（和 install.sh 一樣；不用 API，沒有每小時 60 次的限制）。"""
    url = f"https://github.com/{REPO}/releases/latest"
    try:
        if sys.platform == "darwin":       # app 內的 Python 不一定找得到根憑證：用系統的 curl
            r = subprocess.run(["/usr/bin/curl", "-fsSI", "-m", str(int(timeout)), "-o", "/dev/null",
                                "-w", "%{redirect_url}", url], capture_output=True, text=True, timeout=timeout + 5)
            if r.returncode:
                raise RuntimeError(r.stderr.strip() or f"curl 失敗（{r.returncode}）")
            loc = r.stdout.strip()
        else:
            import urllib.error
            import urllib.request

            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **k):
                    return None
            req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "ulbot"})
            try:
                urllib.request.build_opener(NoRedirect).open(req, timeout=timeout).close()
                loc = ""
            except urllib.error.HTTPError as e:
                loc = e.headers.get("Location", "") if 300 <= e.code < 400 else ""
                if not loc:
                    raise
    except (OSError, ValueError, subprocess.SubprocessError) as e:
        raise RuntimeError(str(e) or type(e).__name__) from e
    tag = loc.rstrip("/").rsplit("/", 1)[-1]
    if "/releases/tag/" not in loc or not _vtuple(tag):
        raise RuntimeError(f"找不到最新版本（{loc or '沒有轉址'}）")
    return tag.lstrip("v")


def _clean_env() -> dict[str, str]:
    """啟動另一個（新版的）ulbot 用的環境：拿掉 PyInstaller 留給自己用的變數。"""
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("_PYI", "_MEI")) and k not in ("TCL_LIBRARY", "TK_LIBRARY")}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


UPGRADE_RESULT = HOME / "upgrade-result.txt"   # 更新的結果（ok <版本> / failed）：視窗下次打開時顯示，也給自動測試看
UPGRADE_LOG = HOME / "upgrade.log"             # 從視窗按「升級」時，更新過程的輸出


def _bot_mode() -> str | None:
    """背景機器人在跑的模式（start / record），沒在跑是 None：更新時先停止，裝好後用這個模式重新開始。"""
    if not _running():
        return None
    info = _pidinfo()
    return "record" if info and info[1] and info[1].name.endswith("-rec") else "start"


def cmd_upgrade(force: bool = False, gui_pid: int | None = None, in_app: bool = False) -> int:
    """gui_pid：從視窗按「升級」時帶入。等那個視窗關掉再裝，裝好（或失敗）後重新打開視窗。"""
    if gui_pid:
        for _ in range(50):
            if not _alive(gui_pid):
                break
            time.sleep(0.2)
    cur = version_info()["version"]
    try:
        latest = latest_version()
    except RuntimeError as e:
        print(f"無法檢查更新：{e}")
        return 1
    if not force and not _newer(latest, cur):
        print(f"已是最新版（{cur}）")
        return 0
    if not FROZEN:
        print(f"最新版是 {latest}（目前 {cur}）。這是從原始碼執行：請用 git pull 更新")
        return 1
    mode = _bot_mode()
    print(f"更新 ulbot：{cur} → {latest}" if latest != cur else f"重新安裝 ulbot {latest}")
    if mode:
        print("背景執行中的機器人會先停止，裝好後自動重新開始")
    sys.stdout.flush()
    UPGRADE_RESULT.unlink(missing_ok=True)
    if in_app:
        return _upgrade_in_app(latest, mode)
    reopen = bool(gui_pid)
    return _upgrade_windows(latest, mode, reopen) if WINDOWS else _upgrade_macos(latest, mode, reopen)


def _upgrade_in_app(version: str, mode: str | None) -> int:
    """和視窗按「升級」相同的流程（ulbot/upgrade.py），不打開視窗：給自動測試用。"""
    from . import upgrade as updater
    shown = [-1]

    def progress(done: int, total: int):
        pct = done * 100 // total if total else 0
        if pct // 10 != shown[0]:
            shown[0] = pct // 10
            print(f"  {pct}%（{done / 1048576:.1f} / {total / 1048576:.1f} MB）", flush=True)
    try:
        pkg = updater.fetch(version, progress)
        if not WINDOWS:
            staged = updater.stage(pkg, updater.app_path())
            pkg.unlink(missing_ok=True)
            pkg = staged
        updater.finish(version, pkg, os.getpid(), mode, reopen=False)
    except (RuntimeError, OSError) as e:
        print(f"更新失敗：{e}")
        return 1
    print(f"新版準備好了：這個指令結束後換上，結果寫在 {UPGRADE_RESULT}")
    return 0


def _upgrade_macos(version: str, mode: str | None, reopen: bool = False) -> int:
    """把自己換成執行 install.sh 的 bash（app 會被整個換掉，不能讓舊程式還在跑）。"""
    import shlex
    import shutil
    exe = Path(sys.executable).resolve()                       # …/ulbot.app/Contents/MacOS/ulbot
    app = exe.parents[2]
    if app.suffix != ".app":
        print(f"找不到 app 的位置（{exe}）：請用安裝指令更新")
        return 1
    env = _clean_env()
    env.update(ULBOT_VERSION=version, ULBOT_DEST=str(app.parent), ULBOT_NO_OPEN="1")
    if not env.get("ULBOT_BIN_DIR"):     # ulbot 指令放回原本的位置（從視窗啟動時 PATH 很短，也看常見的位置）
        for cur in (shutil.which("ulbot"), "/usr/local/bin/ulbot", str(Path.home() / ".local/bin/ulbot")):
            try:
                if cur and CLI_MARK in Path(cur).read_text(encoding="utf-8", errors="replace"):
                    env["ULBOT_BIN_DIR"] = str(Path(cur).parent)
                    break
            except OSError:
                pass
    gui = reopen or subprocess.run(["/usr/bin/pgrep", "-fx", str(exe)], capture_output=True).returncode == 0
    if gui:                                                    # 視窗開著：裝好後重新打開
        env.pop("ULBOT_NO_OPEN")
    q = shlex.quote
    url = f"https://raw.githubusercontent.com/{REPO}/v{version}/install.sh"
    script = (f"set -o pipefail; HOME_DIR={q(str(HOME))}; mkdir -p \"$HOME_DIR\"; "
              f"if /usr/bin/curl -fsSL {q(url)} | /bin/bash; then echo 'ok {version}' > {q(str(UPGRADE_RESULT))}; "
              f"else echo failed > {q(str(UPGRADE_RESULT))}; "
              + (f"[ -d {q(str(app))} ] && /usr/bin/open {q(str(app))}; " if gui else "")   # 失敗：把原本的視窗開回來
              + "exit 1; fi")
    if mode:
        script += f"; echo; {q(str(exe))} {mode}"
    os.execve("/bin/bash", ["/bin/bash", "-c", script], env)
    return 1                                                   # 不會到這裡


def _upgrade_windows(version: str, mode: str | None, reopen: bool = False) -> int:
    """執行中的 exe 不能被覆蓋：開一個新的 PowerShell 視窗，等這個程式結束後再跑 install.ps1。"""
    import base64
    q = lambda x: "'" + str(x).replace("'", "''") + "'"
    exe_dir = Path(sys.executable).resolve().parent
    url = f"https://raw.githubusercontent.com/{REPO}/v{version}/install.ps1"
    result = UPGRADE_RESULT
    restart = f"& {q(exe_dir / 'ulbot-cli.exe')} {mode}" if mode else ""
    ps = f"""
$ErrorActionPreference = 'Stop'
try {{
    Wait-Process -Id {os.getpid()} -Timeout 60 -ErrorAction SilentlyContinue
    $gui = {'$true' if reopen else '[bool](Get-Process -Name ulbot -ErrorAction SilentlyContinue)'}
    $env:ULBOT_VERSION = {q(version)}
    $env:ULBOT_NO_OPEN = $(if ($gui) {{ '0' }} else {{ '1' }})
    irm {q(url)} | iex
    {restart}
    Set-Content -LiteralPath {q(result)} -Value 'ok {version}' -Encoding UTF8
    Write-Host ''
    Write-Host '更新完成：ulbot {version}（這個視窗幾秒後會自動關閉）' -ForegroundColor Green
    Start-Sleep 5
}} catch {{
    Set-Content -LiteralPath {q(result)} -Value "failed: $_" -Encoding UTF8
    if ($gui -and (Test-Path {q(exe_dir / 'ulbot.exe')})) {{ Start-Process {q(exe_dir / 'ulbot.exe')} }}   # 把視窗開回來
    Write-Host "更新失敗：$_" -ForegroundColor Red
    Read-Host '按 Enter 關閉'
}}
"""
    HOME.mkdir(parents=True, exist_ok=True)
    result.unlink(missing_ok=True)
    enc = base64.b64encode(ps.encode("utf-16-le")).decode("ascii")
    # 從 PowerShell 7 執行時會繼承它的 PSModulePath，Windows PowerShell 5.1 拿到後載不到內建模組
    # （Get-FileHash 等指令會找不到）：拿掉，讓 5.1 用自己的預設值。Windows 的 os.environ 名稱是大寫，要不分大小寫比對
    env = {k: v for k, v in _clean_env().items() if k.upper() != "PSMODULEPATH"}
    subprocess.Popen(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-EncodedCommand", enc],
                     env=env, close_fds=True, creationflags=subprocess.CREATE_NEW_CONSOLE)
    print("更新會在新開的 PowerShell 視窗進行（要等這個指令結束後才能覆蓋程式）")
    return 0


def _alive(pid: int) -> bool:
    if WINDOWS:                    # Windows 的 os.kill(pid, 0) 會直接結束那個程序，不能拿來檢查
        import ctypes
        k = ctypes.windll.kernel32
        h = k.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
        if not h:
            return False
        try:
            code = ctypes.c_ulong()
            return bool(k.GetExitCodeProcess(h, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(h)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _detach() -> dict:
    """背景程序和啟動它的終端機 / 視窗脫鉤（關掉視窗不會跟著結束）。"""
    if WINDOWS:
        return {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW}
    return {"start_new_session": True}


def _watch_stopfile():
    """Windows：ulbot stop 寫下 STOPFILE 時，在主執行緒丟 KeyboardInterrupt，走正常的結束流程（解除輸入鎖定）。"""
    import _thread
    import threading

    def watch():
        while True:
            time.sleep(0.5)
            try:
                if int(STOPFILE.read_text(encoding="utf-8").split()[0]) == os.getpid():
                    STOPFILE.unlink(missing_ok=True)
                    _thread.interrupt_main()
                    return
            except (OSError, ValueError, IndexError):
                pass

    threading.Thread(target=watch, daemon=True).start()


def _pidinfo() -> tuple[int, Path | None, str] | None:
    """讀 PIDFILE：(pid, 紀錄資料夾, 啟動時的版本)。

    格式是 pid<TAB>資料夾<TAB>版本；路徑可能有空白（例如 ~/Library/Application Support），不能用空白切。
    也讀得懂舊版用空白分隔的格式（版本字串固定以「ulbot 」開頭）。"""
    try:
        text = PIDFILE.read_text(encoding="utf-8").rstrip("\n")
        if "\t" in text:
            pid, out, ver = (text.split("\t", 2) + ["", ""])[:3]
        else:
            pid, _, rest = text.partition(" ")
            out, sep, ver = rest.partition(" ulbot ")
            ver = (sep.strip() + " " + ver).strip() if sep else ""
        return int(pid), (Path(out) if out else None), ver
    except (OSError, ValueError):
        return None


def _running() -> int | None:
    info = _pidinfo()
    return info[0] if info and _alive(info[0]) else None


class Runner:
    unattended = False             # 排程執行（沒有人在旁邊）：斷線視窗沒消失、連不回去就自己重開遊戲
    restarts = 0                   # 這次執行重開過幾次遊戲（> 0：遊戲是我們開的，解完要關）
    broken = False                 # 重開也救不回來而停止

    def __init__(self, out: Path, search: bool = True):
        from .ui import bot as BOT
        from .ui import gamestate as G
        self.out = out
        self.search_on = search        # False：這次執行不自動搜索（--no-search）；True：照設定（settings 的 search）
        self.searched = False          # 上次搜索之後還沒開始過任務（搜到的任務還不能開）：不再搜索
        self.short = False             # 清單裡有任務在等行動力
        self.gs = G.GameState()
        info = self.quest_state()
        if info is None:
            raise SystemExit("讀不到任務畫面：請先把遊戲停在任務地圖畫面")
        self.bot = BOT.Bot(out, info["party"] or [])
        self.unattended = os.environ.get("ULBOT_LAUNCH") == "1"
        if self.unattended:
            self.bot.restart_after = BOT.ERROR_RESTART_S
        self.ap_of = _quest_ap()
        self.done = 0                  # 這次執行完成的任務數（重新連線後繼續累計）
        self.lock = os.environ.get("ULBOT_NOLOCK") != "1"     # 鎖定使用者輸入（重新連線後要再鎖一次）

    def log(self, msg: str):
        self.bot.log(msg)

    def quest_state(self) -> dict | None:
        v = self.gs._eval(_QUEST_JS)
        return json.loads(v) if v and v != "null" else None

    def select_deck(self, n: int) -> str | None:
        """把任務畫面左下的隊伍換成 Deck n（按「下一組」箭頭，讀回確認）。成功回傳 None，否則回傳原因。
        任務進行中不能換：照原本的隊伍接著打，也回傳 None。"""
        from .ui import brain as B
        st = self.quest_state()
        if st is None:
            return "讀不到任務畫面"
        if st["current"] is not None:
            self.log(f"有任務進行中（quest {st['current']}）：隊伍不能換，先用 {st['deck']} 接著打")
            return None
        if not 1 <= n <= (st["deck_max"] or 0):
            return f"沒有 Deck{n}（共 {st['deck_max']} 組）"
        if not next((d["n"] for d in st["decks"] if d["id"] == n), 0):
            return f"Deck{n} 是空的"
        if st["deck_no"] == n:
            return None
        was = st["deck"]
        for _ in range(st["deck_max"]):
            if not (st["deck_next"] and st["deck_next"]["inp"]):
                return "任務畫面上找不到換隊伍的箭頭"
            self.bot.g.click(st["deck_next"]["x"], st["deck_next"]["y"])
            before = st["deck_no"]
            st = self.wait_state(lambda s: s["deck_no"] != before, timeout=2, step=0.2)
            if st is None:
                return "按了換隊伍的箭頭但沒有反應"
            if st["deck_no"] == n:
                self.bot.party = [B.chara(i) for i in st["party"] or []]
                self.log(f"隊伍：{was} → {st['deck']}")
                return None
        return f"換不到 Deck{n}"

    def wait_state(self, cond, timeout: float = 15.0, step: float = 0.5):
        end = time.time() + timeout
        while time.time() < end:
            st = self.quest_state()
            if st and cond(st):
                return st
            time.sleep(step)
        return None

    def pick(self, st: dict):
        """回傳 (要開的列, 原因說明)。只挑：已搜索完成、行動力足夠的任務，依清單順序。"""
        now = time.time()
        searching, short = [], []
        for i, r in enumerate(st["rows"]):
            d = r.get("data") or {}
            qid = d.get("quest_id")
            if qid is None or (d.get("quest_find") and _iso(d["quest_find"]) > now):
                searching.append(i)
                continue
            need = self.ap_of.get(qid, 0)
            if st["ap"] is not None and need > st["ap"]:
                short.append(f"{r.get('name')}（需要 {need}）")
                continue
            self.short = False
            return i, r
        self.short = bool(short)
        why = []
        if not st["rows"]:
            why.append("任務清單是空的")
        if searching:
            why.append(f"{len(searching)} 個還在搜索中")
        if short:
            why.append(f"行動力 {st['ap']} 不夠：{'、'.join(short)}")
        if (st.get("pages") or 1) > 1:
            why.append(f"注意：清單有 {st['pages']} 頁，只看了目前這頁")
        return None, "；".join(why) or "沒有可解的任務"

    def search_target(self, st: dict):
        """要搜索的地圖：還沒完成的那一張（有好幾張時取最新開放的）。回傳 (地圖, None) 或 (None, 不能搜索的原因)。

        只看一般地圖（區域 0–4，和遊戲選區域的規則一樣）；活動地圖不在地圖畫面上，不搜索。"""
        todo = [m for m in st.get("maps") or [] if not m["clear"] and m.get("region") is not None and m["region"] < 5]
        if not todo:
            return None, "所有地圖都已完成，沒有要搜索的地圖"
        m = max(todo, key=lambda m: m["id"])
        if not m.get("ap"):
            return None, f"查不到搜索「{m.get('name')}」要多少行動力"
        return m, None

    def goto_region(self, region: int) -> bool:
        """地圖畫面切到指定區域：按左下的 MAP → 選區域。"""
        st = self.quest_state()
        if not st or not st["map_select"] or not st["map_select"]["inp"]:
            return False
        self.bot.g.click(st["map_select"]["x"], st["map_select"]["y"])
        ready = lambda b: bool(b and b["inp"] and b["a"] >= 1)
        st = self.wait_state(lambda s: len(s["regions"]) > region and ready(s["regions"][region]), timeout=4, step=0.2)
        if not st:
            return False
        b = st["regions"][region]
        self.bot.g.click(b["x"], b["y"])
        return bool(self.wait_state(lambda s: s["region"] == region and not any(s["regions"]), timeout=4, step=0.2))

    def search_off(self) -> str | None:
        """不自動搜索的原因；None = 可以搜索。設定每次重新讀：執行中在視窗介面改勾選也會生效。"""
        if not self.search_on:
            return "這次執行指定不搜索（--no-search）"
        if not settings.get("search"):
            return "自動搜索已關閉"
        return None

    def try_search(self, st: dict) -> str | None:
        """清單沒有可以開的任務時：行動力夠就搜索還沒完成的地圖。
        有搜索（不論結果）回傳 None，由主迴圈重新看清單；沒有搜索回傳原因（空字串 = 不必另外說明）。

        不搜索的情況：清單裡有找到的任務在等行動力（行動力留給它）、上次搜到的任務還不能開始、
        清單滿了、行動力不夠、畫面上有別的視窗。搜索時間不是 0 分就先調回 0 分（調不回去就不搜索）。"""
        if self.short:
            return ""
        if self.searched:
            return "剛才搜索的任務還不能開始，不再搜索"
        m, why = self.search_target(st)
        if m is None:
            return why
        name = m.get("name") or f"地圖 {m['id']}"
        if st.get("count") is not None and st.get("max") is not None and st["count"] >= st["max"]:
            return f"任務清單已滿（{st['count']} / {st['max']}），不能搜索"
        if st["ap"] is None or st["ap"] < m["ap"]:
            return f"行動力 {st['ap']} 不夠搜索「{name}」（需要 {m['ap']}）"
        if st["land"] or st["start"] or st["search"] or st["error"] or any(st["regions"]):
            return "畫面上有其他視窗開著，不搜索"
        if st["region"] != m["region"]:
            if not self.goto_region(m["region"]):
                return f"切換不到「{name}」所在的區域，不搜索"
            self.log(f"地圖切到區域 {m['region']}")
            st = self.quest_state() or st
        lab = next((x for x in st["labels"] if x["id"] == m["id"] and x["inp"]), None)
        if not lab:
            return f"地圖畫面上找不到「{name}」，不搜索"
        self.bot.g.click(lab["x"], lab["y"])
        st2 = self.wait_state(lambda s: bool(s["search"] and s["search"]["ok"] and s["search"]["ok"]["inp"]), timeout=5, step=0.2)
        if not st2:
            return f"點了「{name}」但沒有出現搜索視窗，不搜索"
        sr = st2["search"]
        if sr["map"] != m["id"] or sr["cost"] != m["ap"] or st2["ap"] is None or sr["cost"] > st2["ap"]:
            if sr["close"]:
                self.bot.g.click(sr["close"]["x"], sr["close"]["y"])
            return (f"搜索視窗和預期不同（地圖 {sr['map']}、行動力 {sr['cost']}；"
                    f"預期地圖 {m['id']}、行動力 {m['ap']}），已關閉不搜索")
        if sr["time"] != 0:                            # 搜索時間不是 0 分要等很久：先把滑桿點回最左邊
            was = sr["label"]
            for _ in range(3):
                if not sr.get("zero"):
                    break
                self.bot.g.click(sr["zero"]["x"], sr["zero"]["y"])
                st3 = self.wait_state(lambda s: bool(s["search"]) and s["search"]["time"] == 0, timeout=1.5, step=0.2)
                if st3:
                    st2, sr = st3, st3["search"]
                    break
            if sr["time"] != 0:
                if sr["close"]:
                    self.bot.g.click(sr["close"]["x"], sr["close"]["y"])
                return f"搜索時間是 {was}，調不回 0 分，已關閉不搜索"
            self.log(f"搜索時間原本是 {was}，已調回 {sr['label']}")
        self.log(f"搜索任務：{name}（進度 {m['progress']} / {m['goal']}；花費行動力 {m['ap']}，目前 {st2['ap']}；"
                 f"搜索時間 {sr['label']}）")
        self.bot.g.click(sr["ok"]["x"], sr["ok"]["y"])
        self.searched = True
        result, quiet = "none", 0
        end = time.time() + 15
        while time.time() < end:
            time.sleep(0.4)
            s = self.quest_state()
            if not s:
                continue
            if s["error"] and s["error"]["inp"]:
                self.bot.g.click(s["error"]["x"], s["error"]["y"])
                result = "error"
                break
            if s["found"] and s["found"]["inp"]:
                self.bot.g.click(s["found"]["x"], s["found"]["y"])
                result = "found"
                break
            if s["search"] is None:                    # 視窗關了、沒有彈出通知：再等一下確定沒有錯誤視窗
                quiet += 1
                if quiet >= 4:
                    result = "searching" if (s["count"] or 0) > (st2["count"] or 0) else "none"
                    break
        if result == "found":                          # 等清單出現這個任務（時鐘誤差：搜到的時間可能略晚於本機時間）
            self.wait_state(lambda s: not s["found"] and (self.pick(s)[0] is not None or self.short), timeout=8)
        s = self.quest_state() or {}
        text = {"found": "找到任務", "searching": "任務還在搜索中（搜索時間不是 0 分）",
                "error": "遊戲顯示錯誤視窗（已按 OK）", "none": "按了搜索但沒有反應"}[result]
        self.log(f"搜索結果：{text}（行動力剩 {s.get('ap')}，清單 {s.get('count')} / {s.get('max')}）")
        self.bot.jr.write("search", map=m["id"], name=name, progress=m["progress"], goal=m["goal"], cost=m["ap"],
                          time=sr["time"], result=result, ap=s.get("ap"))
        return None

    def on_quest_screen(self) -> bool:
        """畫面是任務地圖、對戰、或結算 / 彈窗（任務真的在進行）。"""
        from .ui import perception as P
        from .ui import questmap as Q
        im = self.bot.g.screenshot()
        return bool(Q.is_quest_map(im) or P.read_state(im) is not None
                    or P.find_buttons(im, "result_ok", (560, 590, 760, 650)))

    @staticmethod
    def list_shown(st: dict) -> bool:
        """畫面上是任務清單：有看得到的列，或清單是空的（顯示「0 / 4」，沒有列可以看）。"""
        return bool(st.get("listvis") or st.get("count") == 0)

    def is_stale(self, st: dict, tries: int = 4, step: float = 1.5) -> bool:
        """遊戲回報有進行中的任務，但畫面一直停在任務清單：任務其實已結束（過關後遊戲偶爾沒清掉 current_quest_id）。"""
        for _ in range(tries):
            if not self.list_shown(st) or self.on_quest_screen():
                return False
            time.sleep(step)
            st = self.quest_state() or st
        return True

    def start_row(self, i: int, row: dict, stale: bool = False) -> bool:
        """點清單的列 → 等開始鈕出現（確認認得）→ 點開始 → 等任務真的開始。
        stale：遊戲留著上一個任務的 id，不能用「current 有值」判斷開始了，改等畫面變成任務地圖。"""
        self.bot.g.click(580, row["y"])
        st = self.wait_state(lambda s: s["start"] is not None and s["start"]["inp"], timeout=6)
        if not st:
            self.log(f"!! 點了「{row.get('name')}」但沒有出現開始鈕，停止（不亂按）")
            return False
        self.bot.g.click(st["start"]["x"], st["start"]["y"])
        if stale:
            end = time.time() + 15
            while time.time() < end and not self.on_quest_screen():
                time.sleep(0.5)
            st = self.quest_state() if self.on_quest_screen() else None
        else:
            st = self.wait_state(lambda s: s["current"] is not None, timeout=15)
        if not st:
            self.log("!! 按了開始但任務沒有開始，停止")
            return False
        self.searched = False
        self.log(f"開始任務：{row.get('name')}（quest {st['current']}，行動力剩 {st['ap']}）")
        self.bot.jr.write("quest", event="start", quest_id=st["current"], name=row.get("name"), ap=st["ap"])
        return True

    def reconnect(self, err: Exception) -> bool:
        """和遊戲的連線斷了（遊戲重新整理、重新連線、被關掉）：等遊戲回到任務畫面再接上，回傳能不能繼續。

        等的時候輸入沒有鎖定（連線一斷 Chromium 就解除了），需要的話可以自己在遊戲裡操作（例如登入、回到任務畫面）。
        遊戲關掉超過 GAME_GONE_S 秒、或 RECONNECT_S 秒內沒回到任務畫面就放棄。
        """
        from .ui import cdp
        self.log(f"!! 和遊戲的連線中斷（{type(err).__name__}）：遊戲可能在重新整理或重新連線。"
                 f"等遊戲回到任務畫面（最多 {RECONNECT_S // 60} 分鐘），回來後自動繼續")
        self.bot.jr.write("note", what="connection_lost", error=f"{type(err).__name__}: {err}")
        t0 = time.time()
        gone = None                    # 從什麼時候開始看不到遊戲程式
        while time.time() - t0 < RECONNECT_S:
            time.sleep(3)
            if game_state() == "closed":
                gone = gone or time.time()
                if time.time() - gone > GAME_GONE_S:
                    self.log(f"!! 遊戲已經關閉超過 {GAME_GONE_S} 秒，停止")
                    return False
                continue
            gone = None
            try:
                self.gs.connect()
                if self.quest_state() is None:       # 還在載入、標題或其他畫面
                    continue
                self.bot.g.connect()
                if self.bot.gs is not None:
                    self.bot.gs.connect()
                if self.lock:
                    self.bot.g.lock(True)
            except (StopIteration, *cdp.LOST):
                continue
            self.log(f"已重新連上遊戲（{time.time() - t0:.0f} 秒），繼續")
            self.bot.jr.write("note", what="reconnected", after_s=round(time.time() - t0))
            return True
        self.log(f"!! {RECONNECT_S // 60} 分鐘內遊戲沒有回到任務畫面，停止")
        return False

    def relaunch(self, why: str) -> bool:
        """排程執行時斷線救不回來：關掉遊戲重開、走回任務畫面再接上。回傳能不能繼續。
        打到一半的任務遊戲會問要不要繼續（loop 會按 ok）。"""
        from . import launch, steam
        from .ui import cdp
        if self.restarts >= MAX_RESTARTS:
            self.log(f"!! {why}；這次已經重開過 {self.restarts} 次遊戲，停止")
            self.broken = True
            return False
        self.restarts += 1
        self.log(f"!! {why}：重開遊戲（第 {self.restarts} 次）")
        self.bot.jr.write("note", what="relaunch", reason=why, n=self.restarts)
        try:
            steam.close_game(log=lambda _m: None)
            launch.open_or_restart(self.log, self.bot.out, restart=False)
            self.gs.connect()
            self.bot.g.connect()
            if self.bot.gs is not None:
                self.bot.gs.connect()
            if self.lock:
                self.bot.g.lock(True)
        except (launch.LaunchError, steam.SteamError, subprocess.SubprocessError, StopIteration, OSError, *cdp.LOST) as e:
            self.log(f"!! 重開遊戲後沒有接上：{e}")
            self.broken = True
            return False
        return True

    def run(self):
        """解任務直到沒有任務可解；和遊戲的連線斷了（遊戲重新整理、重新連線）就等它回來再接著跑。
        排程執行時等不到就重開遊戲；遊戲被關掉則照樣停止（可能是使用者自己關的）。"""
        from .ui.bot import Disconnected
        from .ui.cdp import LOST
        while True:
            try:
                return self.loop()
            except Disconnected as e:
                if not self.relaunch(str(e)):
                    return self.done
            except LOST as e:
                if self.reconnect(e):
                    continue
                if not self.unattended or game_state() == "closed" or not self.relaunch("沒有回到任務畫面"):
                    return self.done

    def loop(self):
        stuck = 0                      # 連續幾次 Bot.run 回傳 stale，而且遊戲還在同一個任務裡
        ended = False                  # 上一個任務剛結束：這時遊戲還回報「進行中」就是沒清掉的舊 id
        while True:
            if self.bot.server_error(until=time.time() + QUEST_LIMIT):     # 遊戲的「錯誤」視窗（和伺服器斷線）
                continue
            st = self.quest_state()
            if st is None:
                time.sleep(2)
                st = self.quest_state()
                if st is None:
                    self.log("!! 不在任務畫面，停止")
                    break
            if st.get("resume") and st["resume"]["inp"]:    # 遊戲重開後：「有中斷的任務。繼續這項任務嗎?」→ ok，接著打
                self.bot.g.click(st["resume"]["x"], st["resume"]["y"])
                self.log(f"有中斷的任務（quest {st['current']}）：確認視窗 → ok，繼續這個任務")
                self.bot.jr.write("note", what="resume_quest", quest_id=st["current"])
                time.sleep(2.0)
                continue
            if st["found"] and st["found"]["inp"]:          # 搜索完成的通知（遊戲資料確認是這個視窗）
                self.bot.g.click(st["found"]["x"], st["found"]["y"])
                self.log("搜索完成通知 → OK")
                time.sleep(1.5)
                continue
            stale = st["current"] is not None and st["active"] and (
                (ended and self.list_shown(st) and not self.on_quest_screen()) or self.is_stale(st))
            if stale:
                self.log(f"遊戲仍回報任務 {st['current']} 進行中，但畫面停在任務清單：視為已結束，改選下一個")
                self.bot.jr.write("note", what="stale_quest", quest_id=st["current"])
            if st["current"] is None or stale:
                if not st["active"]:
                    time.sleep(2)
                    continue
                i, row = self.pick(st)
                if i is None:
                    why = "" if self.short else self.search_off()   # 有任務在等行動力：開不開搜索都一樣，不必提
                    if why is None:
                        why = self.try_search(st)
                        if why is None:                # 搜索了：重新看清單
                            continue
                    row = f"{row}；{why}" if why else row
                    self.log(f"沒有可解的任務了：{row}")
                    self.bot.jr.write("note", what="no_quest", reason=row)
                    break
                if not self.start_row(i, row, stale=stale):
                    break
                stuck = 0
            elif stuck >= MAX_STUCK:
                self.log(f"!! 任務 {st['current']} 連續 {stuck} 次沒有動靜：停在不認得的畫面，停止（請到遊戲裡處理後再開始）")
                self.bot.jr.write("note", what="stuck", quest_id=st["current"], n=stuck)
                break
            else:
                self.log(f"接續進行中的任務（quest {st['current']}）")
                self.bot.jr.write("quest", event="resume", quest_id=st["current"], ap=st["ap"])
            r = self.bot.run(QUEST_LIMIT)
            ended = r in ("clear", "ended", "stale", "failed")
            stuck = stuck + 1 if r == "stale" else 0
            if r == "clear":
                self.done += 1
            elif r == "timeout":
                self.log(f"!! 任務超過 {QUEST_LIMIT} 秒，停止")
                break
            # 等回到任務清單（結算畫面、彈窗都已處理）
            self.wait_state(lambda s: s["active"] and s["current"] is None, timeout=30, step=1.0)
            time.sleep(2)
        self.log(f"結束：這次完成 {self.done} 個任務")
        return self.done


class Recorder:
    """只記錄不操作：不點擊、不鎖定輸入。每次畫面上的遊戲狀態有變化就寫一筆 state。"""

    def __init__(self, out: Path):
        from .journal import Journal
        from .ui import gamestate as G
        self.gs = G.GameState()
        self.out = out
        self.jr = Journal(out / "game.jsonl")
        self.logf = open(out / "log.txt", "a", encoding="utf-8")

    def log(self, msg: str):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True)
        self.logf.write(line + "\n")
        self.logf.flush()

    def loop(self, step: float = 0.4):
        last_key, last_q, n = None, None, 0
        while True:
            try:
                st = self.gs.read()
                qi = self.gs.quest_info()
            except Exception as e:  # noqa: BLE001  遊戲重整、場景切換中
                time.sleep(1.0)
                try:
                    self.gs = type(self.gs)()
                except Exception:  # noqa: BLE001
                    self.log(f"!! 連不上遊戲：{e}")
                    time.sleep(3.0)
                continue
            qkey = qi and (qi.get("quest_id"), qi.get("land"), len(qi.get("cleared") or []), tuple(qi.get("hp") or []))
            if qkey != last_q:
                self.jr.write("quest_state", **(qi or {}))
                if qi and qi.get("quest_id") and (not last_q or last_q[0] != qi.get("quest_id")):
                    self.log(f"任務 {qi.get('quest_id')}")
                last_q = qkey
            if st:
                f = lambda cs: [(c["up"], c["down"], c.get("event")) for c in cs]
                key = json.dumps([st.get("turn"), st.get("phase"), st.get("dist"), f(st["hand"]), f(st["my_table"]),
                                  f(st["foe_table"]), st.get("foe_backs"), st.get("pts"),
                                  [(c["id"], c["hp"], c["state"]) for c in st["me"] + st["foe"] if c],
                                  st.get("traps")], ensure_ascii=False, default=str)
                if key != last_key:
                    n += 1
                    self.jr.write("state", turn=st.get("turn"), phase=st.get("phase"), dist=st.get("dist"), gs=st)
                    if n % 20 == 1:
                        self.log(f"已記錄 {n} 筆狀態（T{st.get('turn')} {st.get('phase')}）")
                    last_key = key
            time.sleep(step)


GAME_PORT = 9222
PORT_OPTION = f"--remote-debugging-port={GAME_PORT}"      # 要加在 Steam 啟動選項裡的那一段
STEAM_PATH = "Steam 收藏庫 → 對 Unlight: Revive 按右鍵 →「內容」→「一般」→「啟動選項」"


def _game_reachable() -> bool:
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{GAME_PORT}/json/version", timeout=1.0):
            return True
    except OSError:
        return False


def _game_process() -> int | None:
    """遊戲程式有沒有開著。None = 沒有；開著的話回傳它啟動時帶的 --remote-debugging-port
    （沒帶是 0；Windows 看不到其他程序的啟動選項，回傳 -1）。"""
    try:
        if WINDOWS:
            return -1 if any("unlight" in n for n in _windows_process_names()) else None
        out = subprocess.run(["/bin/ps", "-axo", "command="], capture_output=True, timeout=5,
                             stdin=subprocess.DEVNULL).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError):
        return None
    return _find_game(out.splitlines())


def _windows_process_names() -> list[str]:
    """執行中所有程序的檔名（小寫），用 tasklist 取得（不開主控台視窗）。"""
    exe = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "tasklist.exe")
    out = subprocess.run([exe, "/FO", "CSV", "/NH"], capture_output=True, timeout=5, stdin=subprocess.DEVNULL,
                         creationflags=0x08000000).stdout.decode("mbcs", "replace")              # CREATE_NO_WINDOW
    return [line.split('","')[0].strip('"').lower() for line in out.splitlines() if line.strip()]


def _find_game(commands: list[str]) -> int | None:
    """從 ps 的指令列找遊戲主程式（…/UNLIGHT Revive.app/Contents/MacOS/UNLIGHT Revive [選項]），Helper 子程序不算。"""
    import re
    for line in commands:
        if re.search(r"unlight[^/]*\.app/Contents/MacOS/", line, re.I) and "Helper" not in line and "--type=" not in line:
            m = re.search(r"--remote-debugging-port[= ](\d+)", line)
            return int(m.group(1)) if m else 0
    return None


def game_state() -> str:
    """和遊戲的連線狀態：
    ok 連得上；closed 遊戲沒開；starting 有帶啟動選項、還在啟動；noport 開著但沒帶啟動選項；
    port:N 帶的是別的連接埠；unknown 開著但連不上（Windows：看不到啟動選項）。"""
    if _game_reachable():
        return "ok"
    port = _game_process()
    if port is None:
        return "closed"
    if port == GAME_PORT:
        return "starting"
    if port > 0:
        return f"port:{port}"
    return "noport" if port == 0 else "unknown"


def game_hint(state: str) -> str:
    """沒連上遊戲時給使用者看的說明（ok 回傳空字串）。"""
    fix = f"到 {STEAM_PATH}，\n填入 {PORT_OPTION}，再重新啟動遊戲"
    if state == "ok":
        return ""
    if state == "closed":
        return "還沒開啟遊戲：請從 Steam 啟動 Unlight: Revive"
    if state == "starting":
        return "遊戲啟動中，等待連線⋯"
    if state.startswith("port:"):
        return f"遊戲開著，但連接埠是 {state[5:]}，ulbot 要用 {GAME_PORT}。\n請{fix}"
    if state == "noport":
        return f"遊戲開著，但沒有開放連線。\n請{fix}"
    return f"遊戲開著，但連不上（剛開的話請等幾秒）。\n一直連不上的話，請{fix}"


def needs_port_setup(state: str) -> bool:
    """這個狀態要使用者去改 Steam 啟動選項嗎。"""
    return state in ("noport", "unknown") or state.startswith("port:")


def cmd_setup_steam(yes: bool = False) -> int:
    """自動在 Steam 啟動選項加上 PORT_OPTION：關閉遊戲 → 結束 Steam → 改設定（先備份）→ 重新打開並啟動遊戲。"""
    from . import steam
    state = game_state()
    if state == "ok":
        print("已經連得上遊戲，不需要設定")
        return 0
    if not yes:
        print(f"會{'關閉遊戲、' if state != 'closed' else ''}結束 Steam，在 Unlight: Revive 的啟動選項加上 {PORT_OPTION}"
              "（原本的其他選項保留，設定檔先備份），再重新打開 Steam 並啟動遊戲。")
        if input("要繼續嗎？[y/N] ").strip().lower() not in ("y", "yes"):
            print("沒有變更")
            return 1
    try:
        return 0 if steam.setup(log=lambda m: print(m, flush=True)) else 1
    except (steam.SteamError, OSError, subprocess.SubprocessError) as e:
        print(f"設定失敗：{e}")
        return 1


def cmd_start(foreground: bool, mode: str = "start", search: bool = True, launch: bool = False, deck: int = 0):
    """search=False：這次執行不自動搜索（ulbot start --no-search）。True：照設定（settings 的 search，預設開）。
    解任務（mode start）每次開始都先看遊戲在哪個畫面、自己走到任務畫面，遊戲沒開就先啟動（launch.open_game，在背景程序裡做）。
    launch=True（排程、--launch）：遊戲是這次開的，解完就關掉；False：留著。
    deck=N：開始前把隊伍換成 Deck N（Runner.select_deck）；0 = 用遊戲裡目前選的。"""
    if deck and mode == "start":
        os.environ["ULBOT_DECK"] = str(int(deck))
    else:
        os.environ.pop("ULBOT_DECK", None)
    if not search:
        os.environ["ULBOT_NO_SEARCH"] = "1"
    if launch and mode == "start":
        os.environ["ULBOT_LAUNCH"] = "1"
    else:
        os.environ.pop("ULBOT_LAUNCH", None)
    pid = _running()
    if pid:
        print(f"已經在執行中（pid {pid}）。要停止請用 ulbot stop")
        return 1
    state = game_state()
    if state != "ok" and not (mode == "start" and state in ("closed", "starting")):
        print(f"連不上遊戲：{game_hint(state)}")
        return 1
    RUNS.mkdir(parents=True, exist_ok=True)
    out = RUNS / (datetime.now().strftime("%Y%m%d-%H%M%S") + ("-rec" if mode == "record" else ""))
    if not foreground:
        out.mkdir(parents=True, exist_ok=True)
        with open(out / "stdout.txt", "ab") as f:
            p = subprocess.Popen(self_cmd("_run", str(out), mode), cwd=str(RUNS if FROZEN else ROOT),
                                 stdout=f, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 env={**os.environ, "PYTHONUTF8": "1"}, **_detach())
        for _ in range(20):                       # 等子程序寫好 pid 檔，或提早失敗（開遊戲要比較久，不在這裡等）
            time.sleep(0.5)
            if _running() == p.pid or p.poll() is not None:
                break
        if p.poll() is not None:
            print("啟動失敗：")
            print((out / "stdout.txt").read_text(encoding="utf-8", errors="replace")[-1500:])
            return 1
        # 呼叫端若繼續存在（視窗介面），子程序結束時要回收，不然會變殭屍、一直看起來還在執行
        threading.Thread(target=p.wait, daemon=True).start()
        print(f"已在背景開始{'記錄（不操作遊戲）' if mode == 'record' else '解任務'}（pid {p.pid}）")
        print(f"紀錄：{out / 'log.txt'}")
        print("停止：ulbot stop　　查看：ulbot status　　分析：ulbot log")
        return 0
    return _run(out, mode)


def _run(out: Path, mode: str = "start") -> int:
    out.mkdir(parents=True, exist_ok=True)
    vinfo = version_info()
    PIDFILE.write_text(f"{os.getpid()}\t{out}\t{version_str(vinfo)}\n", encoding="utf-8")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))      # ulbot stop → 走 finally 解除鎖定
    if WINDOWS:
        _watch_stopfile()
    RETRYFILE.unlink(missing_ok=True)
    if mode == "record":
        rec = None
        try:
            rec = Recorder(out)
            rec.jr.write("session", event="start", mode="record", version=vinfo)
            rec.log("ulbot record：只記錄、不操作遊戲")
            _prune_note(rec.log)
            rec.loop()
            return 0
        except KeyboardInterrupt:
            return 0
        finally:
            if rec is not None:
                rec.jr.write("session", event="end", mode="record")
                rec.log("停止記錄")
                rec.jr.close()
            _drop_pid()
    runner = None
    opened = finished = False                  # 遊戲是這次開的；解任務正常跑完
    scheduled = os.environ.get("ULBOT_LAUNCH") == "1"      # 排程 / --launch：沒有人在旁邊，解完要關遊戲
    awake.keep()                               # 執行中不讓電腦閒置睡眠（這個程序結束就恢復）
    try:
        from . import launch                   # 每次開始都自己判斷畫面：沒開就開、標題 / 大廳 / 其他畫面就走到任務畫面
        try:
            opened = launch.open_or_restart(lambda m: _plain_log(out, m), out, restart=scheduled)
        except launch.LaunchError as e:
            _plain_log(out, f"!! 沒有開始解任務：{e}")
            if scheduled and e.retry:
                _ask_retry()
            return 1
        runner = Runner(out, search=os.environ.get("ULBOT_NO_SEARCH") != "1")
        if runner.lock:
            runner.bot.g.lock(True)
        want = int(os.environ.get("ULBOT_DECK") or 0)
        why = runner.select_deck(want) if want else None
        if why:
            runner.log(f"!! 沒有開始解任務：{why}")
            return 1
        qs = runner.quest_state() or {}
        runner.log(f"ulbot start（隊伍 {qs.get('deck')}：{runner.bot.party and [c['name'] for c in runner.bot.party if c]}）")
        runner.bot.jr.write("session", event="start", mode="start", deck=qs.get("deck"), party=qs.get("party"),
                            ap=qs.get("ap"), version=vinfo)
        runner.log(version_str(vinfo))
        _prune_note(runner.log)
        runner.run()
        finished = True
        return 0
    except KeyboardInterrupt:
        return 0
    finally:
        broken = runner is not None and runner.broken
        ours = opened or (runner is not None and runner.restarts > 0)
        closing = ours and finished and scheduled      # 排程 / --launch：遊戲是這次開的、也跑完了就關掉
        if broken:
            _ask_retry()
        if runner is not None and closing and not broken:     # 關之前回大廳，把成就獎勵、補償視窗按 OK 收下（還鎖著輸入）
            from . import launch
            try:
                got = launch.collect_gifts(launch.Page(runner.bot.g), runner.log)
                runner.bot.jr.write("note", what="lobby_gifts", n=got)
            except Exception as e:  # noqa: BLE001  收不到也照樣關遊戲
                runner.log(f"!! 回大廳收獎勵失敗：{e}")
        if runner is not None:
            try:
                runner.log("停止")
                runner.bot.jr.write("session", event="end", mode="start")
            except Exception:  # noqa: BLE001
                pass
            runner.bot.g.close()
        if closing:
            from . import steam
            try:
                steam.close_game(log=lambda _m: _plain_log(out, "遊戲是這次開的：關閉遊戲"))
            except (steam.SteamError, OSError, subprocess.SubprocessError) as e:
                _plain_log(out, f"!! {e}")
        _drop_pid()


def _ask_retry() -> None:
    """排程執行沒跑成：留記號給視窗（schedule.Planner 會提早再排一次）。"""
    try:
        RETRYFILE.write_text("", encoding="utf-8")
    except OSError:
        pass


def take_retry() -> bool:
    """上一次排程執行有沒有留下「再試一次」的記號（看過就刪掉）。"""
    try:
        RETRYFILE.unlink()
    except OSError:
        return False
    return True


def _plain_log(out: Path, msg: str) -> None:
    """還沒有（或已經沒有）Runner 的時候寫紀錄：格式和 Bot.log 一樣。"""
    line = f"{time.strftime('%H:%M:%S')} {msg}"
    print(line, flush=True)
    with open(out / "log.txt", "a", encoding="utf-8") as f:
        f.write(line + "\n")


def prune_shots(runs: Path = RUNS, days: int = SHOT_KEEP_DAYS, now: datetime | None = None) -> tuple[int, int]:
    """刪掉 days 天前那幾次執行的截圖（看資料夾名稱的開始時間），文字紀錄留著。回傳 (張數, 位元組)。"""
    cutoff = (now or datetime.now()) - timedelta(days=days)
    n = size = 0
    for d in runs.glob("2*"):
        try:
            started = datetime.strptime(d.name[:15], "%Y%m%d-%H%M%S")
        except ValueError:
            continue
        if started >= cutoff or not d.is_dir():
            continue
        for f in d.iterdir():
            if f.suffix.lower() in (".png", ".jpg") and f.is_file():
                try:
                    sz = f.stat().st_size
                    f.unlink()
                except OSError:
                    continue
                n, size = n + 1, size + sz
    return n, size


def _prune_note(log):
    try:
        n, size = prune_shots()
    except Exception as e:  # noqa: BLE001  清不掉不影響執行
        log(f"清理舊截圖失敗：{e}")
        return
    if n:
        log(f"已清掉 {SHOT_KEEP_DAYS} 天前的截圖 {n} 張（{size / 1e6:.0f} MB），文字紀錄保留")


def _drop_pid():
    info = _pidinfo()
    if info and info[0] == os.getpid():
        PIDFILE.unlink(missing_ok=True)


def cmd_stop():
    pid = _running()
    if not pid:
        print("目前沒有在執行")
        PIDFILE.unlink(missing_ok=True)
        return 0
    if WINDOWS:
        STOPFILE.write_text(f"{pid}\n", encoding="utf-8")
    else:
        os.kill(pid, signal.SIGTERM)
    for _ in range(40 if WINDOWS else 30):
        time.sleep(0.3)
        if not _alive(pid):
            print(f"已停止（pid {pid}）")
            return 0
    os.kill(pid, signal.SIGTERM if WINDOWS else signal.SIGKILL)   # Windows 的 SIGTERM = TerminateProcess
    print(f"已強制停止（pid {pid}）。輸入會在連線中斷後自動恢復，漸層框最晚 45 秒內消失")
    return 0


def cmd_restart(foreground: bool):
    """停止目前的程序，再以同樣的模式（start / record）重新開始。沒有在執行就直接 start。"""
    pid = _running()
    mode = "start"
    if pid:
        info = _pidinfo()
        if info and info[1] and info[1].name.endswith("-rec"):
            mode = "record"
        cmd_stop()
        for _ in range(20):                      # 等舊程序清掉 pid 檔、釋放連線
            if _running() is None:
                break
            time.sleep(0.3)
        time.sleep(1.0)
    else:
        print("目前沒有在執行，直接開始")
    print(version_str())
    return cmd_start(foreground, mode)


def cmd_status():
    pid = _running()
    info = _pidinfo() if pid else None
    out = info[1] if info else None
    if not pid:
        print("目前沒有在執行")
        logs = sorted(RUNS.glob("2*/log.txt")) if RUNS.exists() else []
        out = logs[-1].parent if logs else None
        if out:
            print(f"上一次的紀錄：{out / 'log.txt'}")
    else:
        print(f"執行中（pid {pid}），紀錄：{out / 'log.txt' if out else '?'}")
    if out and (out / "log.txt").exists():
        lines = (out / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
        print("\n".join(lines[-12:]))
    return 0


def cmd_selftest() -> int:
    """打包後的檢查：所有模組與資料表都載得進來（不連線遊戲）。"""
    from .engine import db, ported
    from .ui import bot, questdata  # noqa: F401
    db.use_revive(True)
    n = {name: len(db.table(name)) for name in ("Feats", "CharaCards", "PassiveSkills")}
    n["feat_conditions"] = len(db.feat_conditions())
    n["quests"] = len(_quest_ap())
    print("資料表：" + "，".join(f"{k} {v}" for k, v in n.items()))
    if sys.stdout is not None and (sys.stdout.encoding or "").lower().replace("-", "") != "utf8":
        print(f"輸出編碼不是 UTF-8：{sys.stdout.encoding}".encode("ascii", "replace").decode())
        return 1
    if ported.LOAD_ERRORS:
        print(f"技能批次載入失敗：{ported.LOAD_ERRORS}")
        return 1
    if not all(n.values()):
        print("有資料表是空的")
        return 1
    print("ok")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="ulbot", description="Unlight: Revive 自動解任務")
    sub = ap.add_subparsers(dest="cmd", required=True, metavar="{start,stop,restart,status,record,log,setup-steam,version,upgrade}")
    s = sub.add_parser("start", help="開始解任務，直到沒有可解的任務")
    s.add_argument("-f", "--foreground", action="store_true", help="在前景執行（Ctrl+C 停止）")
    s.add_argument("--no-search", action="store_true", help="這次執行不要自動搜索新任務（不改設定）")
    s.add_argument("--deck", type=int, default=0, metavar="N", help="開始前把隊伍換成 Deck N（預設用遊戲裡目前選的）")
    s.add_argument("--launch", action="store_true", help="遊戲是這次開的話，解完回大廳收下獎勵視窗再把它關掉（排程用；不加也會自己開遊戲、走到任務畫面，只是不關）")
    sub.add_parser("stop", help="停止目前的解任務")
    rs = sub.add_parser("restart", help="停止後用目前的程式重新開始（套用更新）")
    rs.add_argument("-f", "--foreground", action="store_true", help="在前景執行（Ctrl+C 停止）")
    sub.add_parser("status", help="查看執行狀態與最近的紀錄")
    rc = sub.add_parser("record", help="只記錄不操作（你自己玩時記下完整遊戲狀態）")
    rc.add_argument("-f", "--foreground", action="store_true", help="在前景執行（Ctrl+C 停止）")
    lg = sub.add_parser("log", help="分析紀錄（預設最近一次）")
    lg.add_argument("run", nargs="?", help="紀錄資料夾（runs/ 底下的名稱或完整路徑）")
    lg.add_argument("--list", action="store_true", help="列出所有紀錄")
    lg.add_argument("--events", help="輸出原始事件（JSON 一行一筆），可用逗號篩選種類，例如 state,check；all = 全部")
    ss = sub.add_parser("setup-steam", help=f"自動在 Steam 啟動選項加上 {PORT_OPTION}（會關閉並重開遊戲與 Steam）")
    ss.add_argument("-y", "--yes", action="store_true", help="不詢問直接進行")
    sub.add_parser("version", help="版本資訊，並檢查有沒有新版（不會更新）")
    up = sub.add_parser("upgrade", help="有新版就下載安裝")
    up.add_argument("--force", action="store_true", help="即使已是最新版也重新安裝")
    up.add_argument("--gui-pid", type=int, help=argparse.SUPPRESS)   # 內部用：從視窗按「升級」
    up.add_argument("--in-app", action="store_true", help=argparse.SUPPRESS)   # 內部用：走視窗的升級流程（測試）
    sub.add_parser("_selftest")                                # 內部用：打包後檢查資料表都在
    r = sub.add_parser("_run")                                 # 內部用：背景程序的進入點
    r.add_argument("out")
    r.add_argument("mode", nargs="?", default="start")
    a = ap.parse_args(argv)
    if a.cmd == "start":
        return cmd_start(a.foreground, search=not a.no_search, launch=a.launch, deck=a.deck)
    if a.cmd == "version":
        return cmd_version()
    if a.cmd == "setup-steam":
        return cmd_setup_steam(a.yes)
    if a.cmd == "upgrade":
        return cmd_upgrade(a.force, a.gui_pid, a.in_app)
    if a.cmd == "record":
        return cmd_start(a.foreground, "record")
    if a.cmd == "log":
        from .logview import main as logmain
        return logmain(a.run, a.list, a.events)
    if a.cmd == "restart":
        return cmd_restart(a.foreground)
    if a.cmd == "stop":
        return cmd_stop()
    if a.cmd == "status":
        return cmd_status()
    if a.cmd == "_selftest":
        return cmd_selftest()
    if a.cmd == "_run":
        return _run(Path(a.out), a.mode)
    return 1


if __name__ == "__main__":
    sys.exit(main())
