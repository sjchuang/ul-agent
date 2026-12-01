"""打包後 app 的入口（macOS ulbot.app、Windows ulbot.exe / ulbot-cli.exe）。

沒有參數（從 Finder 打開）→ 視窗介面；有參數 → 當成 ulbot 指令（背景程序 `_run` 就是這樣啟動的）。
從終端機也能用：macOS /Applications/ulbot.app/Contents/MacOS/ulbot status；Windows ulbot-cli status
"""
import sys

if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):       # Windows 的主控台 / 導向檔案預設是系統語系（cp1252 等），印中文會出錯
        if stream is not None and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = [a for a in sys.argv[1:] if not a.startswith("-psn_")]   # 舊版 Finder 會帶 -psn_ 參數
    if args:
        from ulbot.cli import main
        sys.exit(main(args))
    from ulbot.app import main
    main()
