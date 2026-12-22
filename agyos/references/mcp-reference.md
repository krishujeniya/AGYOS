# AGYOS MCP Reference (14 Tools)

Zero-dependency stdio JSON-RPC 2.0 server (`mcp/agyos-mcp.cjs`). Tool FQNs (`mcp_agyos_agyos_<tool>`) stay ≤ 31 chars.

| Tool | Purpose |
| :--- | :--- |
| `state` | Read active gate, milestone, and revision from `PLUGIN_DATA` |
| `current` | Read `CURRENT.md` session summary |
| `graph` | Read `context-graph.json` dependency map |
| `checkpoint` | Read or write structured milestone checkpoints |
| `decide` | Deterministically pick role, pod, and skill (+ optional runbook) |
| `find_skill` | Search 2,289 archival skills |
| `get_skill` | Fetch full archival runbook JIT |
| `role` | Query 104-role matrix across 5 pods |
| `rule` | Search or fetch 148 modular engineering rules |
| `workflow` | Search or fetch 101 workflows |
| `memory` | Read/write/list persistent `memory.json` entries |
| `sysinfo` | Diagnostics, counts, and isolation status |
| `pipeline` | 7-step autonomous cycle & 5-gate SOP plan |
| `workspace_state` | Transactional workspace status & checkpoints |
