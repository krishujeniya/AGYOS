# Host compatibility checkpoint

## Plugin ecosystem checkpoint — 2026-12-22 (`agy 1.6.1`)

All AGYOS capabilities ship inside **one single unified plugin** (`plugins/agyos/`), passing `agy plugin validate plugins/agyos --strict --json` with **0 errors and 0 warnings** (`agentPluginsSpec: true`, `skills: 18`, `agents: 5`, `hooks: 1`, `mcpServers: 2` [`agyos` + `obs`], `rules: 1`). All 2,289 archival skills, 1,038 helper assets, 104 roles, 148 rules, and 101 workflows are paged JIT over zero-dependency `PLUGIN_DATA`-isolated MCP; `browser`, `security`, `media`, `mcp-suite`, `pods`, and `connectors` live inside `plugins/agyos/extensions/`.

## Current checkpoint — 2026-11-18

The installed CLI reports `agy 1.5.9`. Version-scoped capability qualification matrix:

| Capability Domain | Host Interface | Status | Qualification Evidence | Operational Constraint |
|---|---|---|---|---|
| **Local CLI Engine** | `plugins/agyos/bin/agyos` | **QUALIFIED** | Syntax verified, all subcommands active | Single-operator, local filesystem |
| **Skill Decision Engine** | `plugins/agyos/kernel/agyos_decision/skills_router.py` | **QUALIFIED** | 100% deterministic accuracy on core test corpus | Offline execution, zero paid API tokens |
| **Workspace State Store** | `plugins/agyos/runtime/agyos-runtime/lib/state-store/` | **QUALIFIED** | Migrations 1-3, CAS revision checks, replay idempotency | Workspace-scoped SQLite, monotonic revisions |
| **Security Hooks & Policy** | `plugins/agyos/hooks/agyos_guard.py` | **QUALIFIED** | Blocks R3 irreversible actions, fails closed | Synthetic negative control & unit tests |
| **Obscura Headless Engine** | `plugins/agyos-browser/bin/obscura` / `plugins/agyos-browser/mcp/obscura-server.cjs` | **QUALIFIED** | CDP endpoint active, GUI strictly disabled | Headless CDP only, zero Chrome windows |
| **Diagnostics & Recovery** | `plugins/agyos/runtime/scripts/export_diagnostics.py` | **QUALIFIED** | Strict secret/path redaction, restore drill verified | 7-day retention for disposable bundles |
| **Autonomous Model Execution** | External LLM API calls | **DISABLED** | Unqualified authorization boundary | Blocked by default; confidential/secret data fails closed (`LOCAL_INFERENCE_UNAVAILABLE`) |
| **Privileged Remote Deploy** | Production deployments | **DISABLED** | Requires manual promotion approval | Only verified CI candidates promoted |

Accordingly, the model registry entries in `plugins/agyos/kernel/agyos_decision/model_router.py` are candidate routing profiles, not verified host models. `verified_on_host` is false for each built-in profile. Privileged autonomous execution remains disabled by default.

Remaining compatibility checks: run harmless allow/deny probes through installed `agy`; capture actual tool inventory and arguments; verify child permission inheritance, timeout, failure handling, and cancellation; establish provider-backed limits and pricing. Do not make paid model calls or enable privileged automation as part of these checks without separate authorization.

Status: **M0 incomplete; runtime mediation is unverified.** The operator approved the implementation plan, which requires separate authorization for paid model calls.

On 2026-11-05, `agy --version` returned **1.5.1**, newer than the 1.5.0 used for the research audit. `agy --help`, `agy agents --help`, and `agy mcp --help` ran successfully. These commands establish CLI availability and advertised command-line flags, not the model's tool schema, hook behavior, subagent inheritance, or cancellation.

The official [hooks reference](https://antigravity.google/docs/hooks), [custom-subagents reference](https://antigravity.google/docs/subagents), and [headless reference](https://antigravity.google/docs/cli/headless) describe candidate interfaces. Actual 1.5.1 behavior must be verified in a disposable workspace before treating the existing hook as an enforcement boundary. In particular, `plugins/agyos/hooks/agyos_guard.py` reads `taskContract`, which is not established as authenticated host authority. A subsequent local fix removed the bypass using a truthy `outbox_token` for matched command patterns. Its file-backup argument handling still does not include the documented `TargetFile` field.

An offline ACP `initialize` handshake using `agy acp --disable-telemetry` and temporary app-data and Gemini directories returned protocol version 1 and agent version 1.5.1. It advertised session and prompt capabilities but no tool inventory or hook enforcement evidence. No session prompt or paid call was made. Pending checks: capture the host's actual tool inventory and arguments; test harmless hook denial and failure behavior; test subagent permission inheritance and cancellation; verify whether all relevant effects are mediated. Any unsupported capability must remain disabled in an autonomous execution mode; that mode is not implemented or certified here.

Next: obtain a separately authorized spending ceiling and run a disposable host probe before treating runtime mediation as certified. Do not treat this record as an M0 pass.
