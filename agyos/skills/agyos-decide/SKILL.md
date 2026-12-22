---
name: agyos-decide
description: Deterministically select the best enterprise role, operational pod, and specialist skill from the 2,289-skill AGYOS archive before executing work. Use at the start of any non-trivial task.
---

# AGYOS Decision Router

## Steps
1. Call MCP `decide` with `{"task": "<user objective>", "include_runbook": true}` (or `./bin/agyos decide "<objective>"`).
2. Read the returned `recommended_role`, `recommended_pod`, `selected_skill`, and `runbook`.
3. If the top match is off-target, run `find_skill` with refined domain keywords and fetch the right runbook with `get_skill`.
4. Follow the selected runbook instructions while respecting higher-priority safety invariants.

## Done means
- Role, pod, and specialist skill runbook selected and read before mutating files.
