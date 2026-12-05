#!/bin/bash
# ulbot 安裝 / 更新（macOS 15 以上）：
#   curl -fsSL https://raw.githubusercontent.com/sjchuang/ul-agent/main/install.sh | bash
# 用 curl 下載不會被標記為「從網路下載」，所以裝好後第一次打開不會被 Gatekeeper 擋。
# 可用的環境變數：ULBOT_VERSION=0.1.1（指定版本，預設最新）、ULBOT_DEST=<資料夾>（預設 /Applications，
# 不能寫入時改用 ~/Applications）、ULBOT_NO_OPEN=1（裝好後不要自動打開）、
# ULBOT_BIN_DIR=<資料夾>（終端機 ulbot 指令放哪裡，預設 /usr/local/bin，不能寫入時改用 ~/.local/bin 並加進 PATH）。
set -euo pipefail

REPO=sjchuang/ul-agent

say() { printf '%s\n' "$*"; }
die() { printf 'ulbot 安裝失敗：%s\n' "$*" >&2; exit 1; }

CLI_MARK="# ulbot-installer"

install_cli() {   # 終端機的 ulbot 指令：在 PATH 上放一個小腳本，轉呼叫 app 裡的程式
  local app=$1 bin=${ULBOT_BIN_DIR:-} target
  if [ -z "${bin}" ]; then
    bin=/usr/local/bin
    [ -d "${bin}" ] && [ -w "${bin}" ] || bin="${HOME}/.local/bin"
  fi
  mkdir -p "${bin}" || { say "（略過 ulbot 指令：無法建立 ${bin}）"; return 0; }
  target="${bin}/ulbot"
  if [ -L "${target}" ] && [ ! -e "${target}" ]; then      # 失效的連結（例如指向已刪除的開發環境）：換掉
    say "（${target} 是失效的連結，指向 $(readlink "${target}")；換成新的 ulbot 指令）"
    rm -f "${target}"
  elif [ -e "${target}" ] && ! grep -q "${CLI_MARK}" "${target}" 2>/dev/null; then
    say "（略過 ulbot 指令：${target} 已經是別的程式）"
    return 0
  fi
  if ! { printf '#!/bin/sh\n%s：轉呼叫 app 裡的 ulbot\nexec "%s/Contents/MacOS/ulbot" "$@"\n' \
           "${CLI_MARK}" "${app}" > "${target}" && chmod 755 "${target}"; } 2>/dev/null; then
    say "（略過 ulbot 指令：無法寫入 ${target}）"       # 指令裝不成不影響 app 本身
    return 0
  fi

  case ":${PATH}:" in
    *":${bin}:"*) say "終端機指令：ulbot status、ulbot start、ulbot stop（ulbot -h 看全部）" ;;
    *)
      local rc
      case "${SHELL:-}" in */bash) rc="${HOME}/.bash_profile" ;; *) rc="${HOME}/.zshrc" ;; esac
      if ! grep -q "${CLI_MARK}" "${rc}" 2>/dev/null; then
        printf '\nexport PATH="%s:$PATH"  %s\n' "${bin}" "${CLI_MARK}" >> "${rc}"
      fi
      say "終端機指令：ulbot status、ulbot start、ulbot stop（ulbot -h 看全部）"
      say "  （${bin} 已加進 ${rc}，開新的終端機視窗後就能用；這個視窗請先執行 source ${rc}）"
      ;;
  esac
}

main() {    # 整個包在函式裡：用 curl | bash 時，bash 讀完整個腳本才開始執行
  [ "$(uname -s)" = Darwin ] || die "這個腳本只支援 macOS（Windows 請用 install.ps1）"
  local os major arch
  os=$(sw_vers -productVersion)
  major=${os%%.*}
  [ "${major}" -ge 15 ] || die "需要 macOS 15 以上（目前是 ${os}）"
  # 在 Rosetta 的終端機裡 uname -m 會是 x86_64，改看硬體
  if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then arch=arm64; else arch=x86_64; fi

  local version=${ULBOT_VERSION:-}
  if [ -z "${version}" ]; then
    version=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "https://github.com/${REPO}/releases/latest")
    version=${version##*/v}
    [ -n "${version}" ] && [ "${version#http}" = "${version}" ] || die "找不到最新版本"
  fi
  local dmg="ulbot-${version}-macos-${arch}.dmg"
  local base="https://github.com/${REPO}/releases/download/v${version}"

  TMP_DIR=$(mktemp -d -t ulbot-install)   # 全域：結束時的 trap 在函式外執行，要讀得到
  local tmp=${TMP_DIR}
  trap 'hdiutil detach -quiet "${TMP_DIR}/mnt" 2>/dev/null </dev/null; rm -rf "${TMP_DIR}"' EXIT

  say "下載 ulbot ${version}（${arch}）⋯"
  curl -fL --progress-bar -o "${tmp}/${dmg}" "${base}/${dmg}" || die "下載失敗：${base}/${dmg}"
  curl -fsSL -o "${tmp}/SHA256SUMS.txt" "${base}/SHA256SUMS.txt" \
    || die "${version} 還在發佈中（檢查碼檔還沒產生，通常要等 Windows 版打包完，約 5–10 分鐘），請稍後再試"
  local want got
  want=$(awk -v f="${dmg}" '$2 == f { print $1 }' "${tmp}/SHA256SUMS.txt")
  got=$(shasum -a 256 "${tmp}/${dmg}" | awk '{ print $1 }')
  [ -n "${want}" ] && [ "${want}" = "${got}" ] || die "檢查碼不符，檔案可能不完整（${dmg}）"

  local dest=${ULBOT_DEST:-}
  if [ -z "${dest}" ]; then
    dest=/Applications
    [ -w "${dest}" ] || { dest="${HOME}/Applications"; mkdir -p "${dest}"; }
  fi
  local app="${dest}/ulbot.app"

  if [ -x "${app}/Contents/MacOS/ulbot" ]; then           # 更新：先停止背景執行的機器人、關掉視窗
    "${app}/Contents/MacOS/ulbot" stop </dev/null >/dev/null 2>&1 || true
    osascript -e 'quit app id "io.github.sjchuang.ulbot"' </dev/null >/dev/null 2>&1 || true
    sleep 1
  fi

  hdiutil attach -quiet -nobrowse -readonly -noautoopen -mountpoint "${tmp}/mnt" "${tmp}/${dmg}" </dev/null \
    || die "無法開啟 ${dmg}"
  rm -rf "${app}"
  ditto "${tmp}/mnt/ulbot.app" "${app}"
  xattr -dr com.apple.quarantine "${app}" 2>/dev/null || true

  say "已安裝：${app}"
  install_cli "${app}"
  if [ "${ULBOT_NO_OPEN:-}" != 1 ]; then
    open "${app}"
  fi
}

main "$@"
