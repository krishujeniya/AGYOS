---
name: agyos-start
description: Onboard a vibe developer to AGYOS, check plugin health, and route any request to the right pod, role, or archival skill. Use when starting a session or asked what AGYOS can do.
---

# AGYOS Quickstart

## Steps
1. Call MCP `sysinfo` (or run `./bin/agyos info`) to confirm `PLUGIN_DATA` isolation and catalog counts (2,289 skills, 104 roles, 148 rules, 101 workflows).
2. Classify the user's goal into one of the 5 pods: `pod-build`, `pod-growth`, `pod-customer`, `pod-gna`, `pod-people`.
3. Call MCP `decide` with `include_runbook: true` to fetch the top specialist skill runbook JIT.
4. Proceed directly using the 7-step cycle (`agyos-cycle`) for multi-file or high-risk work.

## Done means
- Active runtime diagnostics verified and the top matching skill runbook loaded JIT.
