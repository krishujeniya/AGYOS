# Changelog

## 4.0.0

- Converted AGYOS from a destructive `~/.gemini/` sync repository into a universal, modular multi-agent plugin and marketplace ecosystem.
- Added Agent Plugins 1.0.0 + Antigravity + Claude Code + Gemini CLI + Codex CLI + Cursor + VS Code/Copilot manifests.
- Added zero-dependency `mcp/agyos-mcp.cjs` with `PLUGIN_DATA` isolation and JIT paging across 2,289 archival skills, 104 roles, 148 rules, and 101 workflows.
- Added unified fail-closed `hooks/agyos_guard.py` (removes legacy `gemini/`-only write block, supports `TargetFile`/`Path`/`file_path`, isolates snapshots in `PLUGIN_DATA`).
- Added 14 `agyos-*` core skills and 5 operational pod agents (`pod-build`, `pod-growth`, `pod-customer`, `pod-gna`, `pod-people`).
