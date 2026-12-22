---
name: agyos-memory
description: Manage persistent tiered AGYOS memory, CURRENT.md summaries, and milestone checkpoints strictly inside PLUGIN_DATA. Use for cross-session continuity and durable project facts.
---

# AGYOS Tiered Memory

## Steps
1. Read durable facts via MCP `memory` (`action: "list"` / `"get"`).
2. Store only durable, non-secret conventions, architecture decisions, or validated lessons via `memory` (`action: "set"`).
3. Never store API keys, tokens, passwords, or PII in memory or checkpoints.
4. Record milestone transitions via MCP `checkpoint`.

## Done means
- Durable non-secret context persisted strictly in `PLUGIN_DATA` (zero repo/plugin-dir pollution).
