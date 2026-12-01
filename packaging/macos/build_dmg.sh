#!/bin/zsh
# 打包 macOS app 並做成 dmg：dist/ulbot-<版本>-macos-<架構>.dmg
#   packaging/macos/build_dmg.sh              Apple Silicon 版（arm64），用 .venv
#   packaging/macos/build_dmg.sh x86_64       Intel 版，在 Rosetta 下用 .venv-x86_64（沒有就自動建立）
#   packaging/macos/build_dmg.sh all          兩個都做
#   PYTHON=/path/to/python build_dmg.sh ...   指定其他 Python（需要已裝好 requirements.txt）
# Intel 版需要 universal2 的 Python（python.org 安裝版）與 Rosetta。
set -euo pipefail

REPO=${0:A:h:h:h}
cd "$REPO"
ARCH=${1:-arm64}
if [[ $ARCH == all ]]; then
  "$0" arm64 && "$0" x86_64
  exit
fi
[[ $ARCH == arm64 || $ARCH == x86_64 ]] || { echo "架構只能是 arm64、x86_64 或 all"; exit 1; }

[[ -f reference/Unlight/app/server/data/csv/ja/CharaCards.csv ]] || {
  echo "缺少 reference/Unlight（請先 git submodule update --init）"; exit 1; }

run() { arch -$ARCH "$@"; }      # 用指定架構執行（x86_64 走 Rosetta）

if [[ $ARCH == arm64 ]]; then
  PY=${PYTHON:-.venv/bin/python}
else
  PY=${PYTHON:-.venv-x86_64/bin/python}
  if [[ ! -x $PY ]]; then
    BASE=$(.venv/bin/python -c 'import sys;print(sys._base_executable)')
    echo "建立 Intel 用的 venv：$PY（$BASE）"
    run "$BASE" -m venv "${PY:h:h}"
    run "$PY" -m pip install -q --upgrade pip
    run "$PY" -m pip install -q -r requirements.txt
  fi
fi
run "$PY" -c 'import platform,sys; m=platform.machine(); sys.exit(0 if m=="'$ARCH'" else f"Python 跑在 {m}，不是 '$ARCH'")'
run "$PY" -m pip install -q "pyinstaller>=6.10"

export ULBOT_ARCH=$ARCH
export ULBOT_VERSION=$(sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
export ULBOT_COMMIT=$(git rev-parse --short HEAD)
export ULBOT_DATE=$(git log -1 --format=%ad --date=format:'%Y-%m-%d %H:%M')
export ULBOT_SUBJECT=$(git log -1 --format=%s)
if [[ -n $(git status --porcelain --untracked-files=no) ]]; then
  echo "注意：有未提交的修改，app 內記的 commit（$ULBOT_COMMIT）不含這些修改"
fi

WORK=build/macos-$ARCH
OUT=dist/$ARCH
rm -rf "$WORK" "$OUT"
run "$PY" -m PyInstaller --noconfirm --clean --log-level WARN \
  --workpath "$WORK" --distpath "$OUT" packaging/ulbot.spec
APP=$OUT/ulbot.app

# 確認 app 的架構正確、能啟動、技能批次檔都有載入
file "$APP/Contents/MacOS/ulbot" | grep -q "$ARCH" || { echo "app 不是 $ARCH"; exit 1; }
run "$APP/Contents/MacOS/ulbot" version
run "$APP/Contents/MacOS/ulbot" _selftest

DMG=dist/ulbot-$ULBOT_VERSION-macos-$ARCH.dmg
STAGE=$WORK/dmg
rm -rf "$STAGE" "$DMG"
mkdir -p "$STAGE"
ditto "$APP" "$STAGE/ulbot.app"
ln -s /Applications "$STAGE/Applications"
cp packaging/macos/README.txt "$STAGE/使用說明.txt"
hdiutil create -volname "ulbot $ULBOT_VERSION" -srcfolder "$STAGE" -fs HFS+ -format UDZO -ov "$DMG" >/dev/null 2>&1
echo "完成：$DMG（$(du -h "$DMG" | cut -f1)）"
