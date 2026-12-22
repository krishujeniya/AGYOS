---
name: agyos-vault
description: Audit local plaintext exposure, secret boundaries, and encrypted-exchange readiness (AES-256-GCM / X25519). Use when handling credentials, private artifacts, or privacy reviews.
---

# AGYOS Privacy & Vault Audit

## Steps
1. Verify no `.env`, private keys, tokens, or PII are tracked in git or written to plugin directories.
2. Confirm `PLUGIN_DATA` state files use owner-only permissions (`0700` dirs, `0600` files).
3. Keep confidential data offline/local; fail closed rather than sending secrets to untrusted external endpoints.

## Done means
- Zero plaintext secret exposure found and state-boundary permissions verified.
