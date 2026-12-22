---
name: agyos-intent
description: Compile a vague request into a typed task contract and apply the one-question EVPI clarification gate. Use when requirements are ambiguous or carry financial, legal, or destructive risk.
---

# AGYOS Intent & EVPI Gate

## Steps
1. Extract goal, deliverables, out-of-scope items, acceptance criteria, and risk tier (`R0` read-only, `R1` local reversible, `R2` shared/PR, `R3` irreversible/money/prod/external send).
2. Ask **at most one** short clarifying question (<25 words) **only** when ambiguity materially changes safety, cost, legal commitment, or irreversible effects.
3. For benign ambiguity, proceed immediately under clearly stated assumptions.
4. For `R3` actions, stop and require explicit human confirmation before executing.

## Done means
- Explicit task contract and risk tier defined with zero redundant clarifying questions.
