---
name: agyos-compact
description: Compact long conversation state into a crisp handoff summary and checkpoint to reclaim context budget. Use when context grows large or switching milestones.
---

# AGYOS Context Compaction

## Steps
1. Summarize completed work, verified facts, open blockers, and exact file paths touched.
2. Persist the handoff via MCP `checkpoint` (`id`, `summary`).
3. Discard bulky raw tool outputs and obsolete exploration traces; keep only active invariants and next action.

## Done means
- Compact checkpoint saved in `PLUGIN_DATA` enabling a clean resume with minimal tokens.
