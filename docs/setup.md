# AGYOS Developer Setup Guide

This guide details setting up the AGYOS development environment and local commands.

---

## One-Line Plugin Install

Install `agyos` directly (never overwrites `~/.gemini/` or existing plugins):

```bash
curl -fsSL https://raw.githubusercontent.com/krishujeniya/AGYOS/main/scripts/install-plugin.sh | bash
```

Or directly via Antigravity CLI:

```bash
agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/agyos
```

Or from a local clone:

```bash
make install-plugin
```

---

## Quickstart

### 1. Clone & Verify Working Copy
```bash
git clone https://github.com/krishujeniya/AGYOS.git
cd AGYOS
git status
```

### 2. Python Runtime & Dependencies (`uv` Only)
```bash
# Verify Python syntax across decision kernel and scripts
uv run python -m compileall agyos/kernel/agyos_decision scripts
```

### 3. Static Frontend & Docs Verification
```bash
# Check frontend script syntax
node --check frontend/site.js
```

---

## Unified Makefile Targets

```bash
# Build static frontend and serve locally on http://127.0.0.1:8000
make dev

# Fast test suite
make test

# Syntax and bytecode checks across Python and frontend JS
make typecheck

# Git whitespace hygiene and JS syntax checks
make lint

# Build static frontend bundle into frontend/
make build

# Install unified AGYOS plugin for detected coding agent CLI
make install-plugin

# Clean temporary caches and generated frontend/ artifacts
make clean
```

---

## Cloudflare Deployment

AGYOS deploys its static documentation and skill catalog portal to Cloudflare Pages:
- **Frontend Portal**: Cloudflare Pages (`agyos.pages.dev`, configured via `wrangler.jsonc` and `.github/workflows/deploy.yml`).
See [the deployment guide](deployment.md) for full deployment details.
