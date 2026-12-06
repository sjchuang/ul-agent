"""從視窗升級（ulbot/upgrade.py）：下載與進度、取消、檢查碼、macOS 先複製新版再換掉。

用本機的 HTTP 伺服器和假的 ulbot.app，不碰 GitHub 也不碰真的 /Applications。
"""
import hashlib
import http.server
import subprocess
import sys
import threading
import time
from functools import partial

import pytest

from ulbot import cli
from ulbot import upgrade as U

BIG = bytes(range(256)) * 12_000          # 約 3 MB


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/slow":                    # 慢慢送（測取消）
            self.send_response(200)
            self.send_header("Content-Length", str(10 * 1024 * 1024))
            self.end_headers()
            try:
                for _ in range(160):
                    self.wfile.write(b"x" * 65536)
                    time.sleep(0.02)
            except OSError:
                pass
            return
        super().do_GET()

    def do_HEAD(self):
        if self.path == "/slow":
            self.send_response(200)
            self.send_header("Content-Length", str(10 * 1024 * 1024))
            self.end_headers()
            return
        super().do_HEAD()


@pytest.fixture
def server(tmp_path):
    root = tmp_path / "www"
    root.mkdir()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), partial(Handler, directory=str(root)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield root, f"http://127.0.0.1:{srv.server_port}"
    srv.shutdown()


@pytest.fixture
def home(tmp_path, monkeypatch):
    h = tmp_path / "home"
    h.mkdir()
    monkeypatch.setattr(cli, "HOME", h)
    monkeypatch.setattr(cli, "UPGRADE_RESULT", h / "upgrade-result.txt")
    monkeypatch.setattr(cli, "UPGRADE_LOG", h / "upgrade.log")
    monkeypatch.setattr(U, "DIR", h / "upgrade")
    return h


def test_download_reports_progress(server, tmp_path):
    root, url = server
    (root / "a.bin").write_bytes(BIG)
    seen = []
    out = tmp_path / "a.bin"
    U.download(f"{url}/a.bin", out, lambda d, t: seen.append((d, t)))
    assert out.read_bytes() == BIG and not (tmp_path / "a.bin.part").exists()
    assert seen[-1] == (len(BIG), len(BIG))


def test_download_urllib(server, tmp_path):
    """Windows 用的寫法（macOS 用 curl）：兩種都要能用。"""
    root, url = server
    (root / "a.bin").write_bytes(BIG)
    seen = []
    part = tmp_path / "a.part"
    U._download_urllib(f"{url}/a.bin", part, lambda d, t: seen.append((d, t)), None)
    assert part.read_bytes() == BIG and seen[-1] == (len(BIG), len(BIG))


@pytest.mark.parametrize("how", ["default", "urllib"])
def test_cancel_stops_download(server, tmp_path, monkeypatch, how):
    _, url = server
    if how == "urllib":
        monkeypatch.setattr(U.sys, "platform", "win32")          # macOS 平常用 curl：也測 Windows 的寫法
    stop = threading.Event()
    out = tmp_path / "slow.bin"

    def progress(done, total):
        if done > 0:
            stop.set()
    t0 = time.monotonic()
    with pytest.raises(U.Cancelled):
        U.download(f"{url}/slow", out, progress, stop)
    assert time.monotonic() - t0 < 3
    assert not out.exists() and not (tmp_path / "slow.bin.part").exists()


@pytest.mark.parametrize("how", ["default", "urllib"])
def test_404_is_missing(server, tmp_path, monkeypatch, how):
    _, url = server
    if how == "urllib":
        monkeypatch.setattr(U.sys, "platform", "win32")
    for progress in (None, lambda d, t: None):                   # 有沒有進度（macOS 有進度時先用 HEAD 問大小）
        with pytest.raises(U.Missing):
            U.download(f"{url}/nope", tmp_path / "x", progress)
    assert not (tmp_path / "x").exists() and not (tmp_path / "x.part").exists()


def _release(root, monkeypatch, url, name="ulbot-9.9.9-test.bin", data=BIG, sums=True, digest=None):
    monkeypatch.setattr(U, "asset", lambda v: name)
    monkeypatch.setattr(U, "_base", lambda v: url)
    (root / name).write_bytes(data)
    if sums:
        d = digest or hashlib.sha256(data).hexdigest()
        (root / "SHA256SUMS.txt").write_text(f"{'0' * 64}  other.dmg\n{d}  {name}\n")


def test_fetch_verifies_checksum(server, home, monkeypatch):
    root, url = server
    _release(root, monkeypatch, url)
    p = U.fetch("9.9.9", lambda d, t: None)
    assert p.read_bytes() == BIG and p.parent == U.DIR
    assert not (U.DIR / "SHA256SUMS.txt").exists()


def test_fetch_bad_checksum(server, home, monkeypatch):
    root, url = server
    _release(root, monkeypatch, url, digest="f" * 64)
    with pytest.raises(RuntimeError, match="檢查碼不符"):
        U.fetch("9.9.9")
    assert not list(U.DIR.glob("ulbot-*"))


def test_fetch_while_still_publishing(server, home, monkeypatch):
    root, url = server
    _release(root, monkeypatch, url, sums=False)
    with pytest.raises(RuntimeError, match="還在發佈中"):
        U.fetch("9.9.9")


def test_fetch_unknown_asset_falls_back(server, home, monkeypatch):
    """檢查碼檔裡沒有這個檔名（打包方式改了）：Missing → 視窗改用安裝腳本。"""
    root, url = server
    _release(root, monkeypatch, url)
    monkeypatch.setattr(U, "asset", lambda v: "ulbot-9.9.9-renamed.dmg")
    with pytest.raises(U.Missing):
        U.fetch("9.9.9")


def test_asset_names():
    name = U.asset("1.2.3")
    if sys.platform == "win32":
        assert name == "ulbot-1.2.3-windows-x64-setup.exe"
    else:
        assert name in ("ulbot-1.2.3-macos-arm64.dmg", "ulbot-1.2.3-macos-x86_64.dmg")


# ── macOS：準備新版、換掉舊版 ─────────────────────────
mac = pytest.mark.skipif(sys.platform != "darwin", reason="只有 macOS")


def _fake_app(app, tag, log):
    exe = app / "Contents" / "MacOS" / "ulbot"
    exe.parent.mkdir(parents=True)
    exe.write_text(f'#!/bin/sh\necho "{tag} $*" >> "{log}"\n')
    exe.chmod(0o755)
    (app / "Contents" / "Resources").mkdir()
    (app / "Contents" / "Resources" / "data.bin").write_bytes(BIG)
    return exe


@mac
def test_stage_copies_new_app_next_to_old(tmp_path, home):
    src = tmp_path / "src"
    _fake_app(src / "ulbot.app", "new", tmp_path / "log")
    dmg = tmp_path / "new.dmg"
    subprocess.run(["/usr/bin/hdiutil", "create", "-quiet", "-srcfolder", str(src), "-volname", "ulbot",
                    "-format", "UDZO", str(dmg)], check=True)
    apps = tmp_path / "Applications"
    old = apps / "ulbot.app"
    _fake_app(old, "old", tmp_path / "log")
    seen = []
    staged = U.stage(dmg, old, lambda d, t: seen.append((d, t)))
    assert staged == apps / U.STAGE / "ulbot.app"
    assert (staged / "Contents" / "Resources" / "data.bin").read_bytes() == BIG
    assert "new" in (staged / "Contents" / "MacOS" / "ulbot").read_text()
    assert seen and seen[-1][0] == seen[-1][1] > len(BIG)
    assert not (U.DIR / "mnt" / "ulbot.app").exists()            # 用完卸載


def _swap_setup(tmp_path, monkeypatch, stage_new=True):
    log = tmp_path / "calls.log"
    apps = tmp_path / "Applications"
    app = apps / "ulbot.app"
    _fake_app(app, "old", log)
    staged = apps / U.STAGE / "ulbot.app"
    if stage_new:
        _fake_app(staged, "new", log)
    opener = tmp_path / "open"
    opener.write_text(f'#!/bin/sh\necho "open $*" >> "{log}"\n')
    opener.chmod(0o755)
    monkeypatch.setattr(U, "OPEN", str(opener))
    monkeypatch.setattr(U, "app_path", lambda: app)
    gui = subprocess.Popen(["/bin/sleep", "30"])                   # 假裝是視窗的程序
    return log, app, staged, gui


def _wait_result(log, lines, timeout=15):
    """等換程式的小程序做完：結果寫好，而且打開 app、重新開始機器人（log 有 lines 行）。"""
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = cli.UPGRADE_RESULT.read_text().strip() if cli.UPGRADE_RESULT.exists() else ""
        if r and log.exists() and len(log.read_text().splitlines()) >= lines:
            time.sleep(0.2)
            return r
        time.sleep(0.1)
    raise AssertionError("升級沒有做完：" + (cli.UPGRADE_LOG.read_text() if cli.UPGRADE_LOG.exists() else ""))


@mac
def test_finish_swaps_after_window_closes(tmp_path, home, monkeypatch):
    log, app, staged, gui = _swap_setup(tmp_path, monkeypatch)
    U.finish("9.9.9", staged, gui.pid, "start")
    time.sleep(0.5)
    assert not log.exists()                                       # 視窗還開著：什麼都不做
    gui.kill()
    gui.wait()
    assert _wait_result(log, 3) == "ok 9.9.9"
    assert log.read_text().splitlines() == ["old stop", f"open {app}", "new start"]
    assert "new" in (app / "Contents" / "MacOS" / "ulbot").read_text()
    assert not (app.parent / U.STAGE).exists()


@mac
def test_finish_without_bot(tmp_path, home, monkeypatch):
    log, app, staged, gui = _swap_setup(tmp_path, monkeypatch)
    gui.kill()
    gui.wait()
    U.finish("9.9.9", staged, gui.pid, None)
    assert _wait_result(log, 1) == "ok 9.9.9"
    assert log.read_text().splitlines() == [f"open {app}"]


@mac
def test_finish_failure_keeps_old_app(tmp_path, home, monkeypatch):
    log, app, staged, gui = _swap_setup(tmp_path, monkeypatch, stage_new=False)
    gui.kill()
    gui.wait()
    U.finish("9.9.9", staged, gui.pid, None)
    r = _wait_result(log, 1)
    assert r.startswith("failed: 準備好的新版不見了")
    assert "old" in (app / "Contents" / "MacOS" / "ulbot").read_text()
    assert log.read_text().splitlines() == [f"open {app}"]          # 把原本的視窗開回來


@mac
def test_finish_without_reopen(tmp_path, home, monkeypatch):
    """ulbot upgrade --in-app（自動測試）：裝好不打開視窗。"""
    log, app, staged, gui = _swap_setup(tmp_path, monkeypatch)
    gui.kill()
    gui.wait()
    U.finish("9.9.9", staged, gui.pid, "record", reopen=False)
    assert _wait_result(log, 2) == "ok 9.9.9"
    assert log.read_text().splitlines() == ["old stop", "new record"]
