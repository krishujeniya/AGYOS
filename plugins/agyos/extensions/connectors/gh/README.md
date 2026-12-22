# AGYOS GitHub MCP (`agyos-gh`)

Opt-in remote GitHub MCP connector (disabled by default until AGY_GITHUB_MCP_PAT is configured).

## Install

- **Antigravity CLI:** `agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/plugins/agyos-gh`
- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS` then `/plugin install agyos-gh@agyos`
- **Universal script:** `bash scripts/install-plugin.sh --host auto --packs gh`

## License

Apache-2.0 — see repository `LICENSE`.

## Required Environment Variables

- `AGY_GITHUB_MCP_PAT` — Fine-grained GitHub personal access token (read-only recommended unless writing issues).
