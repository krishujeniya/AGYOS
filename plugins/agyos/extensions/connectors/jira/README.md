# AGYOS Jira MCP (`agyos-jira`)

Opt-in Atlassian Jira remote MCP connector (disabled by default until AGY_JIRA_MCP_TOKEN is configured).

## Install

- **Antigravity CLI:** `agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/plugins/agyos-jira`
- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS` then `/plugin install agyos-jira@agyos`
- **Universal script:** `bash scripts/install-plugin.sh --host auto --packs jira`

## License

Apache-2.0 — see repository `LICENSE`.

## Required Environment Variables

- `AGY_JIRA_MCP_TOKEN` — Atlassian API token for scoped Jira MCP access.
