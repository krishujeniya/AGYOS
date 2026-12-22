# Cross-Agent Compatibility Matrix

| Host | Manifest | Slash Commands | MCP | Hooks |
| :--- | :--- | :--- | :--- | :--- |
| **Antigravity CLI (`agy`)** | `plugin.json` (`agent-plugins.org/1.0.0`) | Skills (`agyos-*`) | `mcp_config.json` / `mcp.json` | Root `hooks.json` |
| **Claude Code** | `.claude-plugin/plugin.json` | `commands/*.md` | `.mcp.json` | `.claude-plugin/hooks.json` |
| **Gemini CLI** | `gemini-extension.json` | `commands/*.toml` | `gemini-extension.json` | Extension hooks |
| **OpenAI Codex CLI** | `.codex-plugin/plugin.json` (`interface`) | Skills | `.mcp.json` | Host-managed |
| **Cursor** | `.cursor-plugin/plugin.json` | Skills | `mcp.json` | `hooks.json` |
| **VS Code / Copilot** | `plugin.json` + `com.github.copilot/` | Skills | `mcp.json` | `com.github.copilot/hooks/hooks.json` |
| **OpenCode** | `skills/*/SKILL.md` | Skills | `mcp.json` | Host-managed |
