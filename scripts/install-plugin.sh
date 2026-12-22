#!/usr/bin/env bash
# install-plugin.sh — One-line non-destructive universal AGYOS plugin installer.
# Works both from a local clone and piped via:
#   curl -fsSL https://raw.githubusercontent.com/krishujeniya/AGYOS/main/scripts/install-plugin.sh | bash
# Never overwrites ~/.gemini/config/GEMINI.md or existing user plugins.
set -euo pipefail

REPO_URL="${AGYOS_REPO_URL:-https://github.com/krishujeniya/AGYOS.git}"
BRANCH="${AGYOS_BRANCH:-main}"
HOST="auto"
PACKS="core"
SCOPE="user"
DRY_RUN=false
TMP_CLONE=""

cleanup() {
  if [[ -n "$TMP_CLONE" && -d "$TMP_CLONE" ]]; then
    rm -rf -- "$TMP_CLONE"
  fi
}
trap cleanup EXIT

usage() {
  cat <<'EOF'
Usage: install-plugin.sh [--host HOST] [--packs LIST] [--scope user|project] [--dry-run]

One-line remote install:
  curl -fsSL https://raw.githubusercontent.com/krishujeniya/AGYOS/main/scripts/install-plugin.sh | bash

Hosts: auto | antigravity | claude | gemini | codex | cursor | copilot | opencode | all
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) HOST="$2"; shift 2 ;;
    --packs) PACKS="$2"; shift 2 ;;
    --scope) SCOPE="$2"; shift 2 ;;
    --dry-run) DRY_RUN=true; shift ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown flag: $1" >&2; usage >&2; exit 2 ;;
  esac
done

REPO_ROOT=""
if [[ -n "${BASH_SOURCE[0]:-}" && -f "${BASH_SOURCE[0]}" ]]; then
  CANDIDATE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  if [[ -f "$CANDIDATE/agyos/plugin.json" ]]; then
    REPO_ROOT="$CANDIDATE"
  fi
fi

if [[ -z "$REPO_ROOT" ]]; then
  command -v git >/dev/null 2>&1 || { echo "Error: git is required for remote install" >&2; exit 1; }
  TMP_CLONE="$(mktemp -d "${TMPDIR:-/tmp}/agyos-install.XXXXXXXX")"
  echo "Fetching AGYOS ($BRANCH)..."
  git clone --depth 1 --branch "$BRANCH" "$REPO_URL" "$TMP_CLONE" >/dev/null 2>&1
  REPO_ROOT="$TMP_CLONE"
fi

run_cmd() {
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

PLUGIN_NAMES=("agyos")

install_antigravity() {
  if ! command -v agy >/dev/null 2>&1; then
    echo "Skip antigravity: 'agy' CLI not found."
    return 0
  fi
  for name in "${PLUGIN_NAMES[@]}"; do
    run_cmd agy plugin install "$REPO_ROOT/$name"
  done
}

install_claude() {
  if ! command -v claude >/dev/null 2>&1; then
    echo "Claude Code CLI not detected. Run inside Claude Code:"
    echo "  /plugin marketplace add krishujeniya/AGYOS"
    for name in "${PLUGIN_NAMES[@]}"; do
      echo "  /plugin install ${name}@agyos"
    done
    return 0
  fi
  run_cmd claude plugin marketplace add "$REPO_ROOT"
  for name in "${PLUGIN_NAMES[@]}"; do
    run_cmd claude plugin install "${name}@agyos"
  done
}

install_gemini() {
  if ! command -v gemini >/dev/null 2>&1; then
    echo "Gemini CLI not detected. Install manually:"
    echo "  gemini extensions install https://github.com/krishujeniya/AGYOS"
    return 0
  fi
  run_cmd gemini extensions install "$REPO_ROOT"
}

install_skills_copy() {
  local label="$1"
  local dest_root="$2"
  for name in "${PLUGIN_NAMES[@]}"; do
    local src="$REPO_ROOT/$name/skills"
    if [[ ! -d "$src" ]]; then continue; fi
    if [[ "$DRY_RUN" == "true" ]]; then
      echo "[dry-run] ($label) copy $src/* -> $dest_root/"
    else
      mkdir -p "$dest_root"
      cp -r "$src/"* "$dest_root/"
    fi
  done
}

if [[ "$HOST" == "auto" ]]; then
  matched=false
  command -v agy >/dev/null 2>&1 && { install_antigravity; matched=true; }
  command -v claude >/dev/null 2>&1 && { install_claude; matched=true; }
  command -v gemini >/dev/null 2>&1 && { install_gemini; matched=true; }
  if [[ "$matched" == "false" ]]; then
    echo "No supported CLI auto-detected. Use --host antigravity|claude|gemini|codex|cursor|copilot|opencode."
    usage
    exit 1
  fi
  exit 0
fi

case "$HOST" in
  antigravity) install_antigravity ;;
  claude) install_claude ;;
  gemini) install_gemini ;;
  codex)
    dest="$HOME/.codex/skills"
    [[ "$SCOPE" == "project" ]] && dest="$PWD/.codex/skills"
    install_skills_copy "codex" "$dest"
    ;;
  cursor)
    dest="$HOME/.cursor/skills"
    [[ "$SCOPE" == "project" ]] && dest="$PWD/.cursor/skills"
    install_skills_copy "cursor" "$dest"
    ;;
  copilot)
    dest="$HOME/.copilot/skills"
    [[ "$SCOPE" == "project" ]] && dest="$PWD/.github/skills"
    install_skills_copy "copilot" "$dest"
    ;;
  opencode)
    dest="$HOME/.config/opencode/skills"
    [[ "$SCOPE" == "project" ]] && dest="$PWD/.opencode/skills"
    install_skills_copy "opencode" "$dest"
    ;;
  all)
    install_antigravity
    install_claude
    install_gemini
    install_skills_copy "codex" "$HOME/.codex/skills"
    install_skills_copy "cursor" "$HOME/.cursor/skills"
    install_skills_copy "copilot" "$HOME/.copilot/skills"
    install_skills_copy "opencode" "$HOME/.config/opencode/skills"
    ;;
  *)
    echo "Unsupported host: $HOST" >&2
    exit 2
    ;;
esac
