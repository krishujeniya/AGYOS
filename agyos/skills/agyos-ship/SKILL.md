---
name: agyos-ship
description: Ship verified atomic commits with CI checks, changelog updates, canary readiness, and rollback plans. Use only after review and tests are green.
---

# AGYOS Verified Shipping

## Steps
1. Confirm `git status` contains only intended files and `git diff --check` is clean.
2. Verify required automated tests and CI checks passed on the exact candidate commit.
3. Commit atomically with clear conventional commit messaging; document rollback command.
4. Record the milestone completion via MCP `checkpoint`.

## Done means
- Clean atomic commit delivered with verified green checks and rollback instructions.
