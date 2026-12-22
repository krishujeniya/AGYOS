---
name: agyos-roles
description: Query the 104-role AGYOS enterprise organization matrix across 12 departments and delegate cleanly across the 5 operational pods (depth <= 2). Use for multi-domain or team-style work.
---

# AGYOS 104-Role Matrix & Pods

## Pods
- `pod-build` (43 roles): Executive CTO/VP, Product, Engineering, Data/AI, Design, IT/Platform.
- `pod-growth` (21 roles): Marketing, SEO/GEO, CRO, Content, Sales & BD.
- `pod-customer` (8 roles): Onboarding, Support, Success, Technical Writing.
- `pod-gna` (27 roles): CEO/CFO/COO/CSO, Finance, Legal, Compliance, Risk.
- `pod-people` (5 roles): Hiring, HR Ops, L&D.

## Steps
1. Call MCP `role` with a role ID, department, pod, or keyword to load the mandate and `primary_skills`.
2. Delegate independent work to the matching `pod-*` subagent with bounded scope (max depth 2: Coordinator -> Pod -> Worker).
3. Keep `R3` approvals (payments, contracts, hiring offers, production deploys) strictly human-gated.

## Done means
- Correct role/pod assigned with clear boundaries and deliverables.
