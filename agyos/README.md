# AGYOS Core (`agyos`)

Universal, zero-bloat plugin for the **AGYOS Autonomous Cognitive Operating System**.

Works across **Antigravity CLI (`agy`)**, **Claude Code**, **Gemini CLI**, **OpenAI Codex CLI**, **Cursor**, **VS Code / GitHub Copilot**, and **OpenCode** — without overwriting `~/.gemini/` or colliding with your existing plugins.

## Why It Stays Fast

- **14 compact `agyos-*` skills** (~600 startup tokens) instead of dumping 2,289 static skills (~91,560 tokens) into every turn.
- **Full 2,289-skill / 104-role / 148-rule / 101-workflow archive** compressed to ~3.3 MB in `data/` and paged just-in-time via the zero-dependency `agyos` MCP server.
- **Strict state isolation**: memory, checkpoints, and pre-write snapshots live in `${PLUGIN_DATA}` (fallback `~/.local/state/agyos`), never inside the plugin install directory.
- **Fail-closed safety guard**: `hooks/agyos_guard.py` blocks irreversible `R3` / destructive commands and `.env` edits, escalates sensitive infra mutations with `force_ask`, and allows normal project writes.

## Install

- **One-line install (auto-detects CLI):** `curl -fsSL https://raw.githubusercontent.com/krishujeniya/AGYOS/main/scripts/install-plugin.sh | bash`
- **Antigravity CLI:** `agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/agyos`
- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS && /plugin install agyos@agyos`
- **Gemini CLI:** `gemini extensions install https://github.com/krishujeniya/AGYOS`
- **Codex CLI:** `npx codex-marketplace add krishujeniya/AGYOS/agyos --plugin`
- **Local clone:** `bash scripts/install-plugin.sh --host auto`

## Coexistence Matrix

| Plugin | Primary Role | Collisions with `agyos`? |
| :--- | :--- | :--- |
| `agyos` | Enterprise roles, 7-step cycle, state/memory MCP, 2,289-skill JIT archive | None (all skills `agyos-*` prefixed) |
| `md` | Helium AI-SDLC engineering skills + 5 specialized auditors | None |
| `gemini-kit` | Gemini 3.x/4.x prompt, cost, caching & low-RAM optimization | None |

## Bundled Extensions (`extensions/`)

Everything ships inside this **single plugin** with zero missing-sibling errors:
- `extensions/browser/` — Obscura headless browser (`obs` MCP + `bin/obscura`, auto-enabled in root MCP config)
- `extensions/security/` — Strix autonomous security scanner & runner
- `extensions/media/` — Video Studio + Chopify + pipeline scripts
- `extensions/mcp-suite/` — 14 optional external MCP launchers (`aws`, `azure`, `clerk`, `deepnote`, `docker-hub`, `gemini-notebook`, `google-flow`, `ibm`, `kaggle`, `mongodb`, `travis`, `1password`, `setup-all-mcps.sh`)
- `extensions/pods/` — 56 curated static pod skills (`pod-build`, `pod-growth`, `pod-customer`, `pod-gna`, `pod-people`, zero startup bloat)
- `extensions/connectors/` — Credential-gated remote HTTP MCP templates (`gh`, `stripe`, `jira`, `workspace`; opt-in, not auto-enabled)

## License

Apache-2.0 — see repository `LICENSE`.
