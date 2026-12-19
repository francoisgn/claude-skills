#!/usr/bin/env bash
# Store a secret in the macOS login keychain and/or copy keychain secrets into a
# KeePass file with NO master password (to import later into a protected vault).
# Secret values only travel through stdin or a masked prompt: never argv, files or logs.
#
#   secret-store.sh put SERVICE [-a ACCOUNT] [-l LABEL]
#       value from stdin (pipe) or a masked prompt typed twice; replaces an existing item.
#   secret-store.sh check SERVICE [-a ACCOUNT]
#       says whether the item exists (never prints the value).
#   secret-store.sh kdbx DB GROUP/TITLE -s SERVICE [-a ACCOUNT] [-u USER] [--url URL] [--notes TEXT]
#       copies the keychain item into DB (created with an empty password if missing).
set -euo pipefail

# Self-contained output helpers (same look as dotfiles' lib/ui.sh): the plugin ships alone.
if [ -t 1 ] && [ -z "${NO_COLOR:-}" ]; then
  C_GREEN=$'\033[32m' C_YELLOW=$'\033[33m' C_RED=$'\033[31m' C_RESET=$'\033[0m'
else
  C_GREEN='' C_YELLOW='' C_RED='' C_RESET=''
fi
say() { printf '%s%-7s%s %s\n' "$1" "$2" "$C_RESET" "$3"; }
ok() { say "$C_GREEN" ok "$*"; }
warn() { say "$C_YELLOW" warn "$*"; }
ko() { say "$C_RED" ko "$*" >&2; }

usage() {
  sed -n '5,11p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//' >&2
  exit 2
}

[[ "$OSTYPE" == darwin* ]] || {
  ko "macOS keychain only"
  exit 1
}

kpcli() {
  if command -v keepassxc-cli >/dev/null 2>&1; then
    keepassxc-cli "$@"
  elif [ -x /Applications/KeePassXC.app/Contents/MacOS/keepassxc-cli ]; then
    /Applications/KeePassXC.app/Contents/MacOS/keepassxc-cli "$@"
  else
    ko "keepassxc-cli not found (brew install --cask keepassxc)"
    exit 1
  fi
}

# keychain_get SERVICE [ACCOUNT]: value on stdout (only ever piped, never echoed by callers).
keychain_get() {
  if [ -n "${2:-}" ]; then
    security find-generic-password -s "$1" -a "$2" -w 2>/dev/null
  else
    security find-generic-password -s "$1" -w 2>/dev/null
  fi
}

cmd_put() {
  local service="${1:-}" account="$USER" label="" value value2 esc
  [ -n "$service" ] || usage
  shift
  while [ $# -gt 0 ]; do
    case "$1" in
      -a) account="$2"; shift 2 ;;
      -l) label="$2"; shift 2 ;;
      *) usage ;;
    esac
  done
  if [ -t 0 ]; then
    read -rsp "Value for $service: " value && echo >&2
    read -rsp "Again: " value2 && echo >&2
    [ "$value" = "$value2" ] || {
      ko "values differ, nothing stored"
      exit 1
    }
  else
    value="$(cat)"
    value="${value%$'\n'}"
  fi
  [ -n "$value" ] || {
    ko "empty value, nothing stored"
    exit 1
  }
  # `security -i` reads the command on stdin: the value never shows in ps.
  esc=$(printf '%s' "$value" | sed 's/\\/\\\\/g; s/"/\\"/g')
  printf 'add-generic-password -U -a "%s" -s "%s" -l "%s" -w "%s"\n' \
    "$account" "$service" "${label:-$service}" "$esc" | security -i >/dev/null
  if [ "$(keychain_get "$service" "$account")" = "$value" ]; then
    ok "$service ($account) stored in the login keychain"
  else
    ko "$service: stored value does not match, check Keychain Access"
    exit 1
  fi
}

cmd_check() {
  local service="${1:-}" account=""
  [ -n "$service" ] || usage
  [ "${2:-}" = "-a" ] && account="${3:-}"
  if keychain_get "$service" "$account" >/dev/null; then
    ok "$service is in the keychain"
  else
    warn "$service is not in the keychain"
    exit 1
  fi
}

# KeePassXC refuses to create a database without a key from a pipe: the empty-password
# confirmation is read from the terminal, and the French prompt "[o/N]" only accepts "y".
kdbx_create() {
  local db="$1" cli
  command -v expect >/dev/null 2>&1 || {
    ko "expect not found"
    exit 1
  }
  cli=$(command -v keepassxc-cli || echo /Applications/KeePassXC.app/Contents/MacOS/keepassxc-cli)
  mkdir -p "$(dirname "$db")"
  CLI="$cli" DB="$db" expect >/dev/null 2>&1 <<'EOF'
set timeout 30
spawn $env(CLI) db-create -p $env(DB)
expect {
  -re {\[[a-zA-Z]/N\]} { send "y\r"; exp_continue }
  -re {:\s*$} { send "\r"; exp_continue }
  eof
}
EOF
  [ -f "$db" ] || {
    ko "could not create $db"
    exit 1
  }
  chmod 600 "$db"
  warn "created $db with NO password: import it into a protected vault, then delete it"
}

cmd_kdbx() {
  local db="${1:-}" entry="${2:-}" service="" account="" user="" url="" notes="" group got
  [ -n "$db" ] && [ -n "$entry" ] || usage
  shift 2
  while [ $# -gt 0 ]; do
    case "$1" in
      -s) service="$2"; shift 2 ;;
      -a) account="$2"; shift 2 ;;
      -u) user="$2"; shift 2 ;;
      --url) url="$2"; shift 2 ;;
      --notes) notes="$2"; shift 2 ;;
      *) usage ;;
    esac
  done
  [ -n "$service" ] || usage
  keychain_get "$service" "$account" >/dev/null || {
    ko "$service is not in the keychain: run put first"
    exit 1
  }
  [ -f "$db" ] || kdbx_create "$db"
  # Empty master password: each keepassxc-cli call reads one empty line to unlock.
  if printf '\n' | kpcli show -q "$db" "$entry" >/dev/null 2>&1; then
    ko "$entry already exists in $db (remove it in KeePassXC to replace it)"
    exit 1
  fi
  group="${entry%/*}"
  if [ "$group" != "$entry" ]; then
    printf '\n' | kpcli mkdir -q "$db" "$group" >/dev/null 2>&1 || true
  fi
  { printf '\n'; keychain_get "$service" "$account"; } |
    kpcli add -q -p ${user:+-u "$user"} ${url:+--url "$url"} \
      --notes "${notes:+$notes. }Keychain: $service" "$db" "$entry" >/dev/null
  got=$(printf '\n' | kpcli show -q -s -a password "$db" "$entry" 2>/dev/null)
  if [ "$got" = "$(keychain_get "$service" "$account")" ]; then
    ok "$entry added to $db (matches keychain $service)"
  else
    ko "$entry: value in $db does not match the keychain"
    exit 1
  fi
}

case "${1:-}" in
  put) shift; cmd_put "$@" ;;
  check) shift; cmd_check "$@" ;;
  kdbx) shift; cmd_kdbx "$@" ;;
  *) usage ;;
esac
