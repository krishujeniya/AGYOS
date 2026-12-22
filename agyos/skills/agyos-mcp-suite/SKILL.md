---
name: agyos-mcp-suite
description: Configure and launch all 14 optional AGYOS external MCP server wrappers (AWS, Azure, Clerk, Deepnote, Docker Hub, Gemini Notebook, Google Flow, IBM, Kaggle, MongoDB, Travis, 1Password). Use when connecting cloud or SaaS tools.
---

# AGYOS MCP Launcher Suite

## Available Launchers (`launchers/`)
- Cloud & Infra: `aws-mcp.sh`, `azure-mcp.sh`, `ibm-mcp.sh`, `docker-hub-mcp.sh`, `travis-mcp.sh`
- Data & AI: `deepnote-mcp.sh`, `kaggle-mcp.sh`, `mongodb-mcp.sh`, `gemini-notebook-mcp.sh`, `google-flow-mcp.sh`
- Identity & Auth: `1password-mcp.sh`, `clerk-mcp.sh`
- Setup helper: `setup-all-mcps.sh`

## Security Rules
- Authenticate strictly via environment variables or owner-only credential files (`chmod 600` under `~/.config/<service>-mcp/`).
- Never hardcode, echo, or commit API keys, tokens, or session cookies.

## Done means
- Target MCP launcher configured cleanly via host env/keychain with zero plaintext secrets in git.
