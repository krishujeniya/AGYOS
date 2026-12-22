---
name: agyos-architect
description: Apply Working Backwards discovery, PRDs, C4 models, and ADRs before coding multi-file features or systems. Use when designing APIs, data models, or new services.
---

# AGYOS Architecture Blueprint

## Steps
1. Ground in the existing codebase, manifests, and constraints before proposing designs.
2. Write concise Working Backwards framing: user outcome, non-goals, failure modes, and acceptance criteria.
3. Capture key trade-offs as a short ADR (options, chosen design, rollback path).
4. Slice implementation into independent vertical steps (schema -> backend -> tests -> UI).

## Done means
- Grounded blueprint, explicit trade-offs, and rollback plan ready before code edits.
