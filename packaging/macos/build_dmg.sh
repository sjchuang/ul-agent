#!/bin/zsh
# 打包 macOS app 並做成 dmg：dist/ulbot-<版本>-macos-arm64.dmg
#   packaging/macos/build_dmg.sh            用 .venv 的 Python（需要已裝好 requirements.txt）
#   PYTHON=/path/to/python build_dmg.sh     指定其他 Python
set -euo pipefail

REPO=${0:A:h:h:h}
cd "$REPO"
PY=${PYTHON:-.venv/bin/python}

[[ -f reference/Unlight/app/server/data/csv/ja/CharaCards.csv ]] || {
  echo "缺少 reference/Unlight（請先 git submodule update --init）"; exit 1; }

"$PY" -m pip install -q "pyinstaller>=6.10"

export ULBOT_VERSION=$("$PY" -c 'import tomllib;print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])' 2>/dev/null \
  || sed -n 's/^version = "\(.*\)"/\1/p' pyproject.toml)
export ULBOT_COMMIT=$(git rev-parse --short HEAD)
export ULBOT_DATE=$(git log -1 --format=%ad --date=format:'%Y-%m-%d %H:%M')
export ULBOT_SUBJECT=$(git log -1 --format=%s)
if [[ -n $(git status --porcelain --untracked-files=no) ]]; then
  echo "注意：有未提交的修改，app 內記的 commit（$ULBOT_COMMIT）不含這些修改"
fi

rm -rf build/macos dist/ulbot dist/ulbot.app
"$PY" -m PyInstaller --noconfirm --clean --log-level WARN \
  --workpath build/macos --distpath dist packaging/macos/ulbot.spec

# 確認 app 能啟動、技能批次檔都有載入
dist/ulbot.app/Contents/MacOS/ulbot version
dist/ulbot.app/Contents/MacOS/ulbot _selftest

DMG=dist/ulbot-$ULBOT_VERSION-macos-arm64.dmg
STAGE=build/macos/dmg
rm -rf "$STAGE" "$DMG"
mkdir -p "$STAGE"
ditto dist/ulbot.app "$STAGE/ulbot.app"
ln -s /Applications "$STAGE/Applications"
cp packaging/macos/README.txt "$STAGE/使用說明.txt"
hdiutil create -volname "ulbot $ULBOT_VERSION" -srcfolder "$STAGE" -fs HFS+ -format UDZO -ov "$DMG" >/dev/null
echo "完成：$DMG（$(du -h "$DMG" | cut -f1)）"
