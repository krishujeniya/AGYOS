---
name: agyos-review
description: Run an independent Checker audit over diffs for correctness, OWASP Top 10:2025, secrets, API contract safety, and git hygiene. Use after implementation and before committing or shipping.
---

# AGYOS Independent Checker Review

## Checklist
1. Inspect `git diff` and flag findings by severity: `Critical`, `Nit`, `Optional`, `FYI`.
2. Verify strict boundary validation, authN/authZ, parameterized queries, and zero hardcoded secrets or PII.
3. Check for Hyrum's Law breaking changes, dead code, unbounded loops/retries, and unstripped debug logs.
4. Confirm tests cover negative/error paths and no unrelated files were modified.

## Done means
- Zero unresolved `Critical` findings and clean `git diff --check`.
