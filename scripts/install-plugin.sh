#!/usr/bin/env bash
# install-plugin.sh — Non-destructive universal AGYOS plugin installer.
# Never overwrites ~/.gemini/config/GEMINI.md or existing user plugins.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
HOST="auto"
PACKS="core"
SCOPE="user"
DRY_RUN=false

usage() {
  cat <<'EOF'
Usage: install-plugin.sh [--host HOST] [--packs LIST] [--scope user|project] [--dry-run]

Hosts: auto | antigravity | claude | gemini | codex | cursor | copilot | opencode | all
Packs: core,browser,security,media,mcp-suite,pod-build,pod-growth,pod-customer,pod-gna,pod-people,gh,stripe,jira,workspace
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

run_cmd() {
  if [[ "$DRY_RUN" == "true" ]]; then
    echo "[dry-run] $*"
  else
    "$@"
  fi
}

IFS=',' read -r -a PACK_ARR <<< "$PACKS"
PLUGIN_NAMES=()
for p in "${PACK_ARR[@]}"; do
  p="${p// /}"
  if [[ -z "$p" ]]; then continue; fi
  if [[ "$p" == "core" || "$p" == "agyos" ]]; then
    PLUGIN_NAMES+=("agyos")
  elif [[ "$p" == agyos-* ]]; then
    PLUGIN_NAMES+=("$p")
  else
    PLUGIN_NAMES+=("agyos-$p")
  fi
done

install_antigravity() {
  if ! command -v agy >/dev/null 2>&1; then
    echo "Skip antigravity: 'agy' CLI not found."
    return 0
  fi
  for name in "${PLUGIN_NAMES[@]}"; do
    run_cmd agy plugin install "$REPO_ROOT/plugins/$name"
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
    local src="$REPO_ROOT/plugins/$name/skills"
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
