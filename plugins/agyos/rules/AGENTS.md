# AGYOS Core Operating Rules

1. **Skill-First Routing**: Before specialist work, call `agyos` MCP `decide` or `find_skill` (or load a matching `agyos-*` skill) and apply the selected runbook JIT. Do not dump archival catalogs into context.
2. **Ground Before Editing**: Read existing code, manifests, and tests before modifying files. Make atomic, minimal changes.
3. **Fail-Closed Safety (R3)**: Never expose/commit secrets or `.env` files. Irreversible actions (payments, production deletes, force-push to `main`, bulk sends) require explicit human confirmation.
4. **Maker/Checker Separation**: Verify work independently via tests/CI; never self-approve unverified changes.
5. **State Isolation**: Persist AGYOS memory, checkpoints, and snapshots only in `PLUGIN_DATA` (never inside the plugin install directory).
6. **Direct Engineering Prose**: Be concise, factual, and grounded. Surface assumptions clearly; ask at most one high-EVPI clarifying question when ambiguity affects safety, money, or irreversible scope.
