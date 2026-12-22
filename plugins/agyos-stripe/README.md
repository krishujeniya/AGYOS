# AGYOS Stripe MCP (`agyos-stripe`)

Opt-in Stripe MCP connector for read-only billing inspection (disabled by default; mutations gated as R3).

## Install

- **Antigravity CLI:** `agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/plugins/agyos-stripe`
- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS` then `/plugin install agyos-stripe@agyos`
- **Universal script:** `bash scripts/install-plugin.sh --host auto --packs stripe`

## License

Apache-2.0 — see repository `LICENSE`.

## Required Environment Variables

- `AGY_STRIPE_MCP_KEY` — Stripe restricted read-only API key.
