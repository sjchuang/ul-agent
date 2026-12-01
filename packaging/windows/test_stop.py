"""CI 用（macOS 也能跑）：在 Windows 上檢查背景程序的偵測與停止（不需要遊戲）。

啟動一個和 `ulbot _run` 一樣寫 pid 檔、監看停止檔的子程序，確認：
_running() 認得它、os.kill(pid, 0) 不會被用到（Windows 上那會直接殺掉程序）、
cmd_stop() 讓它走 KeyboardInterrupt → finally（正常結束、會解除輸入鎖定的那條路）。
"""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from ulbot import cli

CHILD = r"""
import os, signal, sys, time
from pathlib import Path
from ulbot import cli
cli.RUNS.mkdir(parents=True, exist_ok=True)
cli.PIDFILE.write_text(f"{os.getpid()} x test\n", encoding="utf-8")
signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))   # 和 cli._run 相同
if cli.WINDOWS:
    cli._watch_stopfile()
try:
    while True:
        time.sleep(0.2)
except KeyboardInterrupt:
    pass
finally:
    Path(os.environ["DONE"]).write_text("finally", encoding="utf-8")
    cli._drop_pid()
"""

done = Path(cli.RUNS / "test_stop_done.txt")
done.unlink(missing_ok=True)
p = subprocess.Popen([sys.executable, "-c", CHILD], env={**os.environ, "DONE": str(done)}, **cli._detach())
threading.Thread(target=p.wait, daemon=True).start()     # 立刻回收結束的子程序（POSIX 上不然會變殭屍、看起來還活著）
for _ in range(40):
    if cli._running() == p.pid:
        break
    time.sleep(0.25)
assert cli._running() == p.pid, "沒有偵測到背景程序"
assert cli._running() == p.pid, "檢查存活時把程序結束了"
cli.cmd_stop()
p.wait(timeout=5)
assert done.read_text(encoding="utf-8") == "finally", "停止時沒有走 finally"
assert cli._running() is None
done.unlink()
print("stop test ok")
