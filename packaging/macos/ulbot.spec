# PyInstaller spec：打包成 ulbot.app。由 packaging/macos/build_dmg.sh 呼叫。
# 資料檔放在 app 內和專案相同的相對位置，程式裡 Path(__file__).parents[N] 的寫法不用改。
import json
import os
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

REPO = Path(SPECPATH).resolve().parents[1]
VERSION = os.environ.get("ULBOT_VERSION", "0.0.0")
BUILD_INFO = Path(workpath) / "build_info.json"
BUILD_INFO.parent.mkdir(parents=True, exist_ok=True)
BUILD_INFO.write_text(json.dumps({
    "version": VERSION,
    "commit": os.environ.get("ULBOT_COMMIT"),
    "date": os.environ.get("ULBOT_DATE"),
    "subject": os.environ.get("ULBOT_SUBJECT"),
    "dirty": False,
}, ensure_ascii=False))

CSV = "reference/Unlight/app/server/data/csv/ja"
CONSTANTS = "reference/Unlight/app/server/src/constants/common_constants.rb"

datas = [
    (str(BUILD_INFO), "."),
    (str(REPO / "data" / "revive"), "data/revive"),
    (str(REPO / "docs" / "chara_feats_tcn.csv"), "docs"),
    (str(REPO / CSV), CSV),
    (str(REPO / CONSTANTS), str(Path(CONSTANTS).parent)),
]
# ulbot 套件裡的非 .py 檔（模板圖、json 資料表、生成的表格）
for f in sorted((REPO / "ulbot").rglob("*")):
    if f.is_file() and f.suffix not in (".py", ".pyc") and "__pycache__" not in f.parts:
        datas.append((str(f), str(f.parent.relative_to(REPO))))

hiddenimports = collect_submodules("ulbot", filter=lambda n: ".porting" not in n)   # porting/ 是開發用工具

a = Analysis(
    [str(REPO / "packaging" / "macos" / "ulbot_app.py")],
    pathex=[str(REPO)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["matplotlib", "pytest", "IPython"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="ulbot", console=False,
          target_arch="arm64", codesign_identity=None)
coll = COLLECT(exe, a.binaries, a.datas, name="ulbot")
app = BUNDLE(
    coll,
    name="ulbot.app",
    bundle_identifier="io.github.sjchuang.ulbot",
    version=VERSION,
    info_plist={
        "CFBundleDisplayName": "ulbot",
        "CFBundleShortVersionString": VERSION,
        "LSMinimumSystemVersion": "12.0",
        "NSHighResolutionCapable": True,
    },
)
