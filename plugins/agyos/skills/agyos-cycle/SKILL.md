---
name: agyos-cycle
description: Execute the 7-step AGYOS autonomous cycle (Think, Plan, Build, Review, Test, Ship, Reflect) with EVPI gating and Maker/Checker verification. Use for end-to-end features, refactors, or launches.
---

# AGYOS 7-Step Autonomous Cycle

## Steps
1. **Think**: Compile intent into scope, constraints, and R0–R3 risk class; run `agyos-intent` and call MCP `decide`.
2. **Plan**: Produce an atomic slice plan with files, edge cases, verification, and rollback. Fast-path trivial edits (complexity <= 2).
3. **Build**: Implement one vertical slice at a time following `agyos-tdd`.
4. **Review**: Switch to independent Checker lens (`agyos-review`) for correctness, OWASP, secrets, and diff hygiene.
5. **Test**: Verify via automated tests/CI. Do not self-approve unverified changes.
6. **Ship**: Land clean atomic commits after green checks (`agyos-ship`).
7. **Reflect**: Record milestone outcome via MCP `checkpoint` and durable lessons via MCP `memory`.

## Done means
- Every step has concrete evidence recorded and `checkpoint` updated in `PLUGIN_DATA`.
