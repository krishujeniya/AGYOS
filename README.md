<p align="center">
  <img src="assets/logo.svg" alt="AGYOS" width="180" />
</p>

<h1 align="center">AGYOS</h1>

<p align="center">
  <strong>Autonomous Cognitive Operating System for AGY CLI</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-Apache--2.0-blue.svg" alt="Apache 2.0 license" /></a>
  <a href="https://agyos.pages.dev"><img src="https://img.shields.io/badge/Cloudflare_Pages-Active-F38020?style=flat-square&logo=cloudflare" alt="Documentation site" /></a>
  <a href="https://krishujeniya.pages.dev/"><img src="https://img.shields.io/badge/author-krishujeniya-black.svg" alt="Author Krish Ujeniya" /></a>
</p>

**Official Documentation:** [agyos.pages.dev](https://agyos.pages.dev/) · **Author:** [Krish Ujeniya (`@krishujeniya`)](https://krishujeniya.pages.dev/) · **GitHub:** [krishujeniya/AGYOS](https://github.com/krishujeniya/AGYOS)

AGYOS is an autonomous operating system and multi-agent execution kernel for AGY CLI, created and maintained by [Krish Ujeniya (`krishujeniya`)](https://github.com/krishujeniya). It is built for solopreneurs, independent operators, and autonomous agent swarms to plan, build, review, test, and ship software under strict engineering invariants.

The system packages a Python cognitive decision kernel (`agyos/kernel/agyos_decision/`), a static documentation and catalog portal (`frontend/`), and a zero-dependency Node.js MCP server (`agyos/mcp/agyos-mcp.cjs`) with an enterprise organization of 104 operational roles across 12 departments, 2,289 archival skills (+ 1,038 helper scripts/assets), 5 operational pods, 148 modular rules, 101 workflows, and an automated 7-step cycle (`Think -> Plan -> Build -> Review -> Test -> Ship -> Reflect`).

---

## One-Line Plugin Install (All Coding Agents — Recommended)

Install **AGYOS** as **one single self-contained plugin** (`agyos/` — 18 skills under ~920 startup tokens, 5 pod agents, 12 slash commands, 2 local MCP servers / 26 tools, 38 CLI commands, and all bundled extensions under `extensions/`):

```bash
# Universal one-line install (auto-detects Antigravity, Claude Code, Gemini CLI)
curl -fsSL https://raw.githubusercontent.com/krishujeniya/AGYOS/main/scripts/install-plugin.sh | bash

# Antigravity CLI (agy)
agy plugin install https://github.com/krishujeniya/AGYOS/tree/main/agyos

# Claude Code
/plugin marketplace add krishujeniya/AGYOS && /plugin install agyos@agyos

# Gemini CLI
gemini extensions install https://github.com/krishujeniya/AGYOS

# OpenAI Codex CLI
npx codex-marketplace add krishujeniya/AGYOS/agyos --plugin

# Local clone (supports --host antigravity|claude|gemini|codex|cursor|copilot|opencode|all)
git clone https://github.com/krishujeniya/AGYOS.git && cd AGYOS && make install-plugin
```

Bundled inside `agyos/extensions/`: `browser` (Obscura headless MCP + CLI), `security` (Strix), `media` (Video Studio + Chopify), `mcp-suite` (14 external MCP launchers), `pods` (56 curated static skills), and `connectors` (credential-gated templates for GitHub, Stripe, Jira, Google Workspace). See [`agyos/README.md`](agyos/README.md) and [`docs/plugins-catalog.json`](docs/plugins-catalog.json).

---

## Architecture

AGYOS implements a 6-layer hierarchical cognitive architecture that connects operator intent, role/skill routing, MCP syscalls, transactional SQLite state, and gated CI/CD delivery:

```mermaid
flowchart TD
    User(["Operator / User Request"]):::operator

    subgraph L0["Layer 0 & 2: Kernel Hooks & Syscall Bus"]
        CLI["CLI & MCP Bus<br/>bin/agyos • state-server.cjs"]
        Hooks["Safety & Policy Hooks<br/>authorizer.py • agy_os_hook.py"]
    end

    subgraph L4["Layer 4 & 5: Governance, Roles & EVPI"]
        Intent["Intent & EVPI Gate<br/>TaskContract • evpi_clarify.py"]
        Org["104-Role Matrix & 5 Pods<br/>12 Departments • roles.py"]
        Skills["TOON Skill Catalog<br/>2,289 Skills • 103 Role Packs"]
    end

    subgraph L3["Layer 3: 7-Step Autonomous Cycle & 5-Gate SOP"]
        direction LR
        S1["1. Think"] --> S2["2. Plan"]
        S2 --> S3["3. Build"]
        S3 --> S4["4. Review"]
        S4 --> S5["5. Test"]
        S5 --> S6["6. Ship"]
        S6 --> S7["7. Reflect"]
    end

    subgraph L1["Layer 1: State, Memory & Encrypted Vault"]
        SQLite[("ACID SQLite State<br/>CAS • Monotonic Revisions")]
        Projections["Tiered Memory & Snapshots<br/>memory.json • CURRENT.md • state_ledger.py"]
        Vault["Encrypted Private Vault<br/>AES-256-GCM • X25519"]
    end

    subgraph Delivery["Static Portal & Gated Delivery"]
        Portal["Docs & Catalog Portal<br/>frontend/ • build_docs_site.py"]
        CI["GitHub Actions & Main<br/>ci.yml • deploy.yml • codeql.yml"]
    end

    User --> CLI
    CLI <--> Hooks
    CLI --> Intent
    Intent --> Org --> Skills --> L3
    L3 <--> SQLite
    SQLite --- Projections
    SQLite --- Vault
    Skills --> Portal
    S5 --> CI --> S6
    S7 --> Projections

    classDef operator fill:#2563eb,stroke:#1d4ed8,color:#ffffff,stroke-width:2px;
```

---

## Core Components

| Component | Path | Responsibility |
|:---|:---|:---|
| **Decision Kernel** | `agyos/kernel/agyos_decision/` | Intent compilation, Howard 1966 EVPI, 104-role matrix, TOON codec/compiler, and 7-step cycle |
| **CLI Dispatcher** | `agyos/bin/agyos` | Unified CLI entry point across routing, TOON skills, verification, and lifecycle |
| **MCP Daemon** | `agyos/mcp/agyos-mcp.cjs` | Zero-dependency stdio JSON-RPC 2.0 server exposing state, memory, and TOON skill search |
| **Frontend Portal** | `frontend/` | Static documentation portal, skill catalog UI, and SEO files (`sitemap.xml`, `robots.txt`, `llms.txt`) |
| **Scripts & CI** | `agyos/runtime/scripts/` | Site/catalog builders, TOON validators, security scanners, benchmarks, and state-store tests |
| **Deployment** | `deploy/` | Docker containerization manifests (`deploy/docker/`) alongside root `wrangler.jsonc` |

---

## The 7-Step Autonomous Cycle

1. **Think:** Compiles natural language intent into a typed `TaskContract`, computes Howard 1966 EVPI for clarification, assigns the lead role, and identifies specialist skill runbooks.
2. **Plan:** Produces architectural blueprints, acceptance criteria, task breakdowns, and structured milestone checkpoints.
3. **Build:** Executes Maker TDD (RED -> GREEN -> REFACTOR) complying with production invariants.
4. **Review:** Independent Checker audit for code quality, secret leakage, OWASP Top 10 vulnerabilities, and git hygiene.
5. **Test:** Remote static and integration verification via GitHub Actions (`ci.yml`).
6. **Ship:** Delivery to the single `main` branch under verified author identity after passing all gates.
7. **Reflect:** Logs structured handoffs, updates `PLUGIN_DATA/CURRENT.md` and milestone checkpoints, and records durable memory.

---

## 104-Role Organization Matrix

AGYOS models an enterprise organization partitioned into 12 functional departments and governed by 5 operational pods:

- **`pod-build`** (43 roles): Engineering, Architecture, Systems Design, DevOps, QA, and Infrastructure.
- **`pod-growth`** (21 roles): Marketing Strategy, Conversion Rate Optimization, Content Creation, and Sales Pipeline.
- **`pod-customer`** (8 roles): Customer Success, Support Operations, Client Onboarding, and Account Management.
- **`pod-gna`** (27 roles): Finance, Treasury, Legal Compliance, Risk Management, and Corporate Governance.
- **`pod-people`** (5 roles): Talent Acquisition, Human Resources, Compliance, and Learning & Development.

---

## Engineering Invariants

- **Single `main` Branch Exclusive:** All development lands strictly on `main`.
- **Identity Lock:** All commits are authored under `Krish Ujeniya <krishujeniya@users.noreply.github.com>`.
- **GitHub Actions Verification:** Full test suites, catalog builds, and security scans run in GitHub Actions (`ci.yml`, `codeql.yml`); local checks stay fast and loadless (`make typecheck`, `make lint`).
- **Mandatory `uv` for Python:** All Python package management and script execution uses `uv` (`uv run`, `uv pip`).
- **Bounded Working Sets:** Bounded telemetry ring buffers and pre-write snapshot caps (`16 MiB` max file snapshot size).
- **Zero Plaintext Secrets:** Zero hardcoded tokens or secrets; environment variables use startup redaction.

---

## Documentation

- [Developer Setup](docs/setup.md) — Prerequisites (`uv`, Node 22+), local loadless checks, and `Makefile` targets
- [System Architecture](docs/ARCHITECTURE.md) — 6-layer cognitive architecture, 5 pods, 104 roles, and EVPI/Saga controls
- [Skill Routing](docs/SKILL_ROUTING.md) — Discovery contract across the 2,289 TOON skills
- [Rules & Standards](docs/RULES.md) — Modular rule library (`agyos/data/rules-archive.json.gz/`) and precedence
- [Native Workflows](docs/NATIVE_WORKFLOWS.md) — Background multi-agent workflow scripts (`agyos/data/workflows-archive.json.gz/`)
- [Operations Runbook](docs/OPERATIONS_RUNBOOK.md) — SLOs, vault setup, compaction, and disaster recovery
- [Host Compatibility](docs/HOST_COMPATIBILITY.md) — Qualified interfaces and host verification limits
- [Deployment Guide](docs/deployment.md) — Cloudflare Pages (`agyos.pages.dev`) and Docker deployment

---

## License & Security

This project is licensed under the Apache License 2.0. See [`LICENSE`](LICENSE) for details.

Security policies and vulnerability reporting procedures are documented in [`.github/SECURITY.md`](.github/SECURITY.md).
