---
name: agyos-tdd
description: Execute Red-Green-Refactor TDD with a monotonic test ratchet and Maker/Checker separation. Use when implementing features or fixing bugs.
---

# AGYOS TDD & Test Ratchet

## Steps
1. **RED**: Add a focused failing test covering the target behavior or bug reproduction (happy, edge, and negative error/auth paths).
2. **GREEN**: Write the smallest implementation that makes the test pass.
3. **REFACTOR**: Simplify without altering behavior or deleting assertions.
4. Never weaken, skip, or delete existing tests to force a green run (monotonic test ratchet).

## Done means
- New failing-then-passing tests committed alongside minimal code with zero weakened assertions.
