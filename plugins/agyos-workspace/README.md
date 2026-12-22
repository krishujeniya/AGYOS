# AGYOS Google Workspace MCP (`agyos-workspace`)

Opt-in Google Workspace MCP connector scoped to AGYOS artifacts (disabled by default until OAuth is configured).

## Install

- **Antigravity CLI:** `agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/plugins/agyos-workspace`
- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS` then `/plugin install agyos-workspace@agyos`
- **Universal script:** `bash scripts/install-plugin.sh --host auto --packs workspace`

## License

Apache-2.0 — see repository `LICENSE`.

## Required Environment Variables

- `AGY_WORKSPACE_OAUTH_REF` — Scoped OAuth bearer token for Google Workspace MCP.
