#!/usr/bin/env python3
"""Idempotent generator for AGYOS universal coding-agent plugins & marketplace catalogs.

Generates:
  - plugins/<name>/plugin.json             (Agent Plugins 1.0.0 + Antigravity metadata)
  - plugins/<name>/mcp.json                (Agent Plugins 1.0.0 MCP config)
  - plugins/<name>/mcp_config.json         (Antigravity native MCP config, zero warnings)
  - plugins/<name>/.mcp.json               (Claude Code / Codex MCP config)
  - plugins/<name>/.claude-plugin/plugin.json
  - plugins/<name>/.codex-plugin/plugin.json
  - plugins/<name>/.cursor-plugin/plugin.json
  - plugins/<name>/gemini-extension.json
  - plugins/<name>/hooks.json              (Antigravity root hooks, when hasHooks=true)
  - plugins/<name>/hooks/hooks.json        (Claude Code hooks, when hasHooks=true)
  - plugins/<name>/com.github.copilot/...  (VS Code / Copilot agents & hooks)
  - plugins/<name>/assets/logo.svg         (Real file copy, never a symlink)
  - plugins/agyos/data/*                   (Compact indexes + gzipped TOON archives)
  - plugins/agyos/agents/pod-*.md          (5 operational pod agents)
  - plugins/agyos-pod-*/skills/*/SKILL.md  (Curated static pod skill packs)
  - Root marketplace catalogs:
      marketplace.json
      .claude-plugin/marketplace.json
      .codex-plugin/marketplace.json
      .cursor-plugin/marketplace.json
      gemini-extension.json

Usage:
  uv run --with pyyaml python scripts/build_plugins.py
  uv run --with pyyaml python scripts/build_plugins.py --check
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import shutil
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "scripts" / "plugin-spec.json"
BUILTIN_DIR = REPO_ROOT / "gemini" / "antigravity-cli" / "builtin"
SKILLS_DIR = BUILTIN_DIR / "skills"
AGENTS_DIR = BUILTIN_DIR / "agents"
RULES_DIR = BUILTIN_DIR / "rules"
WORKFLOWS_DIR = BUILTIN_DIR / "workflows"
LOGO_SRC = REPO_ROOT / "assets" / "logo.svg"
PLUGINS_DIR = REPO_ROOT / "plugins"

sys.path.insert(0, str(BUILTIN_DIR))
from agyos_decision import roles as roles_mod  # noqa: E402
from agyos_decision.catalog import read_metadata  # noqa: E402

SCHEMA_PLUGIN_1_0 = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
SCHEMA_MCP_1_0 = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"

POD_DESCRIPTIONS = {
    "pod-build": "Build Operational Pod coordinating Product and Engineering: PRDs, architecture, TDD red-green-refactor, code quality, and regression verification.",
    "pod-growth": "Growth Operational Pod coordinating Marketing, Lead Generation, and Sales: campaign planning, lawful prospect research, CRO, and non-binding proposals.",
    "pod-customer": "Customer Operational Pod coordinating Onboarding, Support, Success, and Documentation: checklists, diagnostics, replies, and API docs.",
    "pod-gna": "G&A Operational Pod coordinating Executive, Finance, Legal, and Compliance: reconciliations, contract risk review, and R3-gated decisions.",
    "pod-people": "People Operational Pod coordinating Hiring, HR Operations, and L&D: objective rubrics, interview packets, and onboarding plans.",
}

POD_TOOLS = {
    "pod-build": ["read_file", "edit_file", "write_file", "run_command", "send_message"],
    "pod-growth": ["read_file", "edit_file", "write_file", "search_web", "send_message"],
    "pod-customer": ["read_file", "edit_file", "write_file", "send_message"],
    "pod-gna": ["read_file", "run_command", "send_message"],
    "pod-people": ["read_file", "write_file", "send_message"],
}

CHECK_MISMATCHES: list[str] = []


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, indent=2, ensure_ascii=False) + "\n"


def write_text(path: Path, content: str, check: bool) -> None:
    if check:
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            CHECK_MISMATCHES.append(str(path.relative_to(REPO_ROOT)))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def write_bytes(path: Path, data: bytes, check: bool) -> None:
    if check:
        if not path.is_file():
            CHECK_MISMATCHES.append(str(path.relative_to(REPO_ROOT)))
            return
        existing = path.read_bytes()
        if path.suffix == ".gz":
            # Compare decompressed canonical payload so --check is independent of OS zlib build.
            try:
                if gzip.decompress(existing) != gzip.decompress(data):
                    CHECK_MISMATCHES.append(str(path.relative_to(REPO_ROOT)))
            except OSError:
                CHECK_MISMATCHES.append(str(path.relative_to(REPO_ROOT)))
            return
        if existing != data:
            CHECK_MISMATCHES.append(str(path.relative_to(REPO_ROOT)))
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def gzip_deterministic(raw: bytes) -> bytes:
    """Produce bit-for-bit reproducible gzip bytes (mtime=0)."""
    return gzip.compress(raw, compresslevel=9, mtime=0)


def parse_toon_text_field(raw: str) -> str:
    """Extract the `text:` field from a two-field AGYOS .toon document."""
    match = re.search(r'^text:\s*"((?:\\.|[^"\\])*)"\s*$', raw, re.MULTILINE)
    if match:
        try:
            return json.loads(f'"{match.group(1)}"')
        except json.JSONDecodeError:
            pass
    return raw


def clean_frontmatter_body(md: str) -> str:
    if md.startswith("---\n"):
        parts = md.split("---\n", 2)
        if len(parts) == 3:
            return parts[2].lstrip("\n")
    return md


def sanitize_single_line(text: str, max_len: int = 240) -> str:
    collapsed = re.sub(r"\s+", " ", text or "").strip()
    if len(collapsed) > max_len:
        collapsed = collapsed[: max_len - 1].rstrip() + "…"
    return collapsed


def build_plugin_json(spec: dict[str, Any], plugin: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "$schema": SCHEMA_PLUGIN_1_0,
        "name": plugin["name"],
        "displayName": plugin["displayName"],
        "version": spec["version"],
        "description": plugin["description"],
        "logo": "assets/logo.svg",
        "author": {
            "name": spec["owner"]["name"],
            "url": spec["owner"]["url"],
        },
        "homepage": spec["homepage"],
        "repository": spec["repository"],
        "license": spec["license"],
        "keywords": plugin["keywords"],
    }
    if plugin.get("disabled"):
        out["disabled"] = True
    if plugin.get("suggestedPrompts"):
        out["suggestedPrompts"] = plugin["suggestedPrompts"]
    return out


def build_mcp_portable(plugin: dict[str, Any]) -> dict[str, Any]:
    servers: dict[str, Any] = {}
    for srv_name, cfg in plugin["mcpServers"].items():
        if cfg["transport"] == "stdio":
            servers[srv_name] = {
                "type": "stdio",
                "command": cfg["command"],
                "args": cfg["args"],
                "cwd": "${PLUGIN_ROOT}",
            }
        else:
            # Agent Plugins 1.0 expands only ${PLUGIN_ROOT}/${PLUGIN_DATA};
            # omit raw ${ENV_VAR} headers in portable mcp.json so validation stays clean.
            servers[srv_name] = {
                "type": cfg["transport"],
                "url": cfg["url"],
            }
    return {
        "$schema": SCHEMA_MCP_1_0,
        "mcpServers": servers,
    }


def build_mcp_antigravity(plugin: dict[str, Any]) -> dict[str, Any]:
    servers: dict[str, Any] = {}
    for srv_name, cfg in plugin["mcpServers"].items():
        if cfg["transport"] == "stdio":
            servers[srv_name] = {
                "command": cfg["command"],
                "args": cfg["args"],
            }
        else:
            entry: dict[str, Any] = {"url": cfg["url"]}
            if cfg.get("headers"):
                entry["headers"] = cfg["headers"]
            servers[srv_name] = entry
    return {"mcpServers": servers}


def build_mcp_claude(plugin: dict[str, Any]) -> dict[str, Any]:
    servers: dict[str, Any] = {}
    for srv_name, cfg in plugin["mcpServers"].items():
        if cfg["transport"] == "stdio":
            servers[srv_name] = {
                "command": cfg["command"],
                "args": [
                    a.replace("./", "${CLAUDE_PLUGIN_ROOT}/") for a in cfg["args"]
                ],
            }
        else:
            entry: dict[str, Any] = {"type": "http", "url": cfg["url"]}
            if cfg.get("headers"):
                entry["headers"] = cfg["headers"]
            servers[srv_name] = entry
    return {"mcpServers": servers}


def build_claude_manifest(spec: dict[str, Any], plugin: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": plugin["name"],
        "displayName": plugin["displayName"],
        "version": spec["version"],
        "description": plugin["description"],
        "author": {
            "name": spec["owner"]["name"],
            "email": spec["owner"]["email"],
        },
        "homepage": spec["homepage"],
        "repository": spec["repository"],
        "license": spec["license"],
        "keywords": plugin["keywords"],
    }
    if plugin.get("hasHooks"):
        out["hooks"] = "./.claude-plugin/hooks.json"
    if plugin.get("settings"):
        out["userConfig"] = {
            s["envVar"]: {
                "type": "string",
                "title": s["name"],
                "description": s["description"],
                "required": True,
            }
            for s in plugin["settings"]
        }
    return out


def build_codex_manifest(spec: dict[str, Any], plugin: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": plugin["name"],
        "version": spec["version"],
        "description": plugin["description"],
    }
    plugin_dir = PLUGINS_DIR / plugin["name"]
    if (plugin_dir / "skills").is_dir() or plugin.get("pod") or plugin["name"] in ("agyos", "agyos-browser", "agyos-security", "agyos-media"):
        out["skills"] = "./skills/"
    if plugin["mcpServers"]:
        out["mcpServers"] = "./.mcp.json"
    return out


def build_cursor_manifest(spec: dict[str, Any], plugin: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": plugin["name"],
        "displayName": plugin["displayName"],
        "version": spec["version"],
        "description": plugin["description"],
        "author": spec["owner"]["name"],
        "license": spec["license"],
        "keywords": plugin["keywords"],
    }
    if plugin["mcpServers"]:
        out["mcpServers"] = "./mcp.json"
    if plugin.get("hasHooks"):
        out["hooks"] = "./hooks.json"
    return out


def build_gemini_extension(spec: dict[str, Any], plugin: dict[str, Any], root_prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {
        "name": plugin["name"],
        "version": spec["version"],
        "description": plugin["description"],
    }
    if plugin.get("hasRules"):
        out["contextFileName"] = f"{root_prefix}rules/AGENTS.md"
    if plugin["mcpServers"]:
        servers: dict[str, Any] = {}
        for srv_name, cfg in plugin["mcpServers"].items():
            if cfg["transport"] == "stdio":
                servers[srv_name] = {
                    "command": cfg["command"],
                    "args": [f"{root_prefix}{a[2:]}" if a.startswith("./") else a for a in cfg["args"]],
                }
            else:
                entry: dict[str, Any] = {"url": cfg["url"]}
                if cfg.get("headers"):
                    entry["headers"] = cfg["headers"]
                servers[srv_name] = entry
        out["mcpServers"] = servers
    if plugin.get("hasHooks"):
        out["hooks"] = "./.claude-plugin/hooks.json"
    if plugin.get("settings"):
        out["settings"] = plugin["settings"]
    return out


def build_antigravity_hooks() -> dict[str, Any]:
    return {
        "agyos-guard": {
            "PreToolUse": [
                {
                    "matcher": "run_command|write_file|edit_file|write_to_file|replace_file_content",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "uv run ./hooks/agyos_guard.py PreToolUse",
                            "timeout": 10,
                        }
                    ],
                }
            ],
            "Stop": [
                {
                    "type": "command",
                    "command": "uv run ./hooks/agyos_guard.py Stop",
                    "timeout": 10,
                }
            ],
        }
    }


def build_claude_hooks() -> dict[str, Any]:
    return {
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash|Write|Edit",
                    "hooks": [
                        {
                            "type": "command",
                            "command": "uv run ${CLAUDE_PLUGIN_ROOT}/hooks/agyos_guard.py PreToolUse",
                            "timeout": 10,
                        }
                    ],
                }
            ],
            "Stop": [
                {
                    "hooks": [
                        {
                            "type": "command",
                            "command": "uv run ${CLAUDE_PLUGIN_ROOT}/hooks/agyos_guard.py Stop",
                            "timeout": 10,
                        }
                    ]
                }
            ],
        }
    }


def build_copilot_hooks() -> dict[str, Any]:
    return {
        "hooks": {
            "PreToolUse": [
                {
                    "type": "command",
                    "command": "uv run ./hooks/agyos_guard.py PreToolUse",
                    "timeout": 10,
                }
            ]
        }
    }


def emit_pod_agents(check: bool) -> None:
    core_dir = PLUGINS_DIR / "agyos"
    for pod_file in sorted(AGENTS_DIR.glob("pod-*.toon")):
        pod_name = pod_file.stem
        decoded = parse_toon_text_field(pod_file.read_text(encoding="utf-8"))
        body = clean_frontmatter_body(decoded).strip()
        desc = POD_DESCRIPTIONS.get(pod_name, f"AGYOS operational pod: {pod_name}.")
        tools = POD_TOOLS.get(pod_name, ["read_file", "send_message"])
        tools_yaml = "\n".join(f"  - {t}" for t in tools)

        agy_agent = (
            f"---\n"
            f"name: {pod_name}\n"
            f"description: {desc}\n"
            f"mainAgent: false\n"
            f"subagent: true\n"
            f"model: inherit\n"
            f"commandExecutionPolicy: sandbox\n"
            f"inheritMcp: false\n"
            f"inheritCustomizations: true\n"
            f"tools:\n{tools_yaml}\n"
            f"---\n\n"
            f"{body}\n"
        )
        write_text(core_dir / "agents" / f"{pod_name}.md", agy_agent, check)

        copilot_agent = (
            f"---\n"
            f"name: {pod_name}\n"
            f"description: {desc}\n"
            f"---\n\n"
            f"{body}\n"
        )
        write_text(
            core_dir / "com.github.copilot" / "agents" / f"{pod_name}.agent.md",
            copilot_agent,
            check,
        )


def collect_catalog(check: bool) -> dict[str, dict[str, Any]]:
    """Build compact searchable indexes + deterministic gzipped archives for plugins/agyos/data/."""
    data_dir = PLUGINS_DIR / "agyos" / "data"
    skills_index: list[dict[str, Any]] = []
    skills_archive: dict[str, str] = {}
    skills_by_name: dict[str, tuple[str, dict[str, Any], str]] = {}

    for role_dir in sorted(SKILLS_DIR.iterdir()):
        if not role_dir.is_dir() or role_dir.name.startswith("."):
            continue
        for sp in sorted(role_dir.iterdir()):
            if not sp.is_dir() or sp.name.startswith("."):
                continue
            st = sp / "SKILL.toon"
            pt = sp / "prompt.toon"
            if not st.is_file() or not pt.is_file():
                continue
            meta = read_metadata(st)
            body = pt.read_text(encoding="utf-8", errors="replace")
            head = body[:300]
            is_unavail = (
                "status: unavailable" in head or 'status: "unavailable"' in head
            )
            desc = sanitize_single_line(meta.get("description") or f"{sp.name} skill", 240)
            entry = {
                "n": sp.name,
                "r": role_dir.name,
                "d": desc,
                "u": 1 if is_unavail else 0,
            }
            skills_index.append(entry)
            skills_archive[sp.name] = body
            skills_by_name[sp.name] = (role_dir.name, meta, body)

    roles_index = [
        {
            "id": r.role_id,
            "title": r.title,
            "dept": r.department,
            "seniority": r.seniority,
            "pod": r.governing_pod,
            "mandate": sanitize_single_line(r.mandate, 240),
            "risk": r.default_risk,
            "primary_skills": list(r.primary_skills),
            "keywords": list(r.keywords)[:12],
        }
        for r in roles_mod.list_roles()
    ]

    rules_index: list[dict[str, str]] = []
    rules_archive: dict[str, str] = {}
    for rf in sorted(RULES_DIR.iterdir()):
        if not rf.is_file() or rf.suffix not in (".toon", ".md"):
            continue
        raw = rf.read_text(encoding="utf-8", errors="replace")
        text = parse_toon_text_field(raw) if rf.suffix == ".toon" else raw
        first_line = next(
            (ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()),
            rf.stem,
        )
        rules_index.append({"n": rf.stem, "s": sanitize_single_line(first_line, 180)})
        rules_archive[rf.stem] = text

    workflows_index: list[dict[str, str]] = []
    workflows_archive: dict[str, str] = {}
    for wf in sorted(WORKFLOWS_DIR.iterdir()):
        if not wf.is_file() or wf.suffix not in (".toon", ".md", ".js"):
            continue
        raw = wf.read_text(encoding="utf-8", errors="replace")
        text = parse_toon_text_field(raw) if wf.suffix == ".toon" else raw
        first_line = next(
            (ln.strip("# ").strip() for ln in text.splitlines() if ln.strip()),
            wf.stem,
        )
        workflows_index.append({"n": wf.stem, "s": sanitize_single_line(first_line, 180)})
        workflows_archive[wf.stem] = text

    def dump_min(obj: Any) -> bytes:
        return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

    write_bytes(data_dir / "skills-index.json", dump_min(skills_index), check)
    write_bytes(data_dir / "skills-archive.json.gz", gzip_deterministic(dump_min(skills_archive)), check)
    write_bytes(data_dir / "roles-index.json", dump_min(roles_index), check)
    write_bytes(data_dir / "rules-index.json", dump_min(rules_index), check)
    write_bytes(data_dir / "rules-archive.json.gz", gzip_deterministic(dump_min(rules_archive)), check)
    write_bytes(data_dir / "workflows-index.json", dump_min(workflows_index), check)
    write_bytes(data_dir / "workflows-archive.json.gz", gzip_deterministic(dump_min(workflows_archive)), check)

    return {"skills": skills_by_name}


def toon_prompt_to_skill_md(name: str, desc: str, body: str) -> str:
    """Convert an archival TOON skill into a compact, valid agentskills.io SKILL.md (<450 lines)."""
    clean_desc = sanitize_single_line(desc or f"AGYOS specialist skill for {name}.", 300)
    clean_desc = clean_desc.replace('"', "'")
    lines = body.strip().splitlines()
    if len(lines) > 380:
        lines = lines[:380] + ["", "_(Truncated for context hygiene; use `agyos` MCP `get_skill` for the full archival runbook.)_"]
    rendered = "\n".join(lines)
    return (
        f"---\n"
        f"name: {name}\n"
        f'description: "{clean_desc}"\n'
        f"---\n\n"
        f"# {name}\n\n"
        f"```yaml\n{rendered}\n```\n"
    )


def emit_pod_pack_skills(
    plugin: dict[str, Any],
    skills_by_name: dict[str, tuple[str, dict[str, Any], str]],
    check: bool,
) -> int:
    pod = plugin["pod"]
    hints: list[str] = plugin.get("skillHints", [])
    max_skills: int = plugin.get("maxSkills", 12)
    pod_roles = {r.role_id for r in roles_mod.list_roles() if r.governing_pod == pod}

    selected: list[str] = []
    for h in hints:
        if h in skills_by_name and h not in selected:
            body = skills_by_name[h][2]
            if "status: unavailable" not in body[:300] and 'status: "unavailable"' not in body[:300]:
                selected.append(h)

    if len(selected) < max_skills:
        for sname in sorted(skills_by_name):
            if len(selected) >= max_skills:
                break
            role_name, _, body = skills_by_name[sname]
            if (
                role_name in pod_roles
                and sname not in selected
                and "status: unavailable" not in body[:300]
                and 'status: "unavailable"' not in body[:300]
            ):
                selected.append(sname)

    pdir = PLUGINS_DIR / plugin["name"] / "skills"
    for sname in selected:
        _, meta, body = skills_by_name[sname]
        md = toon_prompt_to_skill_md(sname, meta.get("description") or "", body)
        write_text(pdir / sname / "SKILL.md", md, check)
    return len(selected)


def copy_logo(plugin_dir: Path, check: bool) -> None:
    logo_bytes = LOGO_SRC.resolve().read_bytes()
    write_bytes(plugin_dir / "assets" / "logo.svg", logo_bytes, check)


def emit_plugin_readme(spec: dict[str, Any], plugin: dict[str, Any], check: bool) -> None:
    name = plugin["name"]
    readme_path = PLUGINS_DIR / name / "README.md"
    if name == "agyos" and readme_path.is_file():
        return
    repo = spec["repository"]
    content = (
        f"# {plugin['displayName']} (`{name}`)\n\n"
        f"{plugin['description']}\n\n"
        f"## Install\n\n"
        f"- **Antigravity CLI:** `agy plugin install {repo}/tree/main/plugins/{name}`\n"
        f"- **Claude Code:** `/plugin marketplace add krishujeniya/AGYOS` then `/plugin install {name}@agyos`\n"
        f"- **Universal script:** `bash scripts/install-plugin.sh --host auto --packs {name.removeprefix('agyos-') if name != 'agyos' else 'core'}`\n\n"
        f"## License\n\n"
        f"{spec['license']} — see repository `LICENSE`.\n"
    )
    if plugin.get("hasHooks"):
        out["hooks"] = "./.claude-plugin/hooks.json"
    if plugin.get("settings"):
        env_lines = "\n".join(
            f"- `{s['envVar']}` — {s['description']}" for s in plugin["settings"]
        )
        content += f"\n## Required Environment Variables\n\n{env_lines}\n"
    write_text(readme_path, content, check)


def emit_marketplaces(spec: dict[str, Any], check: bool) -> None:
    entries_antigravity = []
    entries_portal = []
    entries_claude = []
    entries_codex = []
    entries_cursor = []

    for p in spec["plugins"]:
        source = f"./plugins/{p['name']}"
        plugin_dir = PLUGINS_DIR / p["name"]
        # Deterministic tree digest (replaced by exact release ZIP sha256 in release-plugins.yml)
        h = hashlib.sha256()
        if plugin_dir.is_dir():
            for fp in sorted(x for x in plugin_dir.rglob("*") if x.is_file()):
                h.update(str(fp.relative_to(plugin_dir)).encode("utf-8"))
                h.update(fp.read_bytes())
        tree_sha256 = h.hexdigest()
        base = {
            "name": p["name"],
            "description": p["description"],
            "version": spec["version"],
            "source": source,
            "category": p["category"],
            "keywords": p["keywords"],
            "license": spec["license"],
            "author": {"name": spec["owner"]["name"]},
        }
        entries_portal.append({
            **base,
            "displayName": p["displayName"],
            "disabled": bool(p.get("disabled", False)),
            "githubUrl": f"{spec['repository']}/tree/main/plugins/{p['name']}",
            "archiveUrl": f"{spec['repository']}/releases/download/v{spec['version']}/{p['name']}.zip",
            "treeSha256": tree_sha256,
        })
        entries_antigravity.append({
            "name": p["name"],
            "displayName": p["displayName"],
            "description": p["description"],
            "version": spec["version"],
            "category": p["category"],
            "keywords": p["keywords"],
            "license": spec["license"],
            "author": {"name": spec["owner"]["name"]},
            "disabled": bool(p.get("disabled", False)),
            "source": {
                "type": "archive",
                "url": f"{spec['repository']}/releases/download/v{spec['version']}/{p['name']}.zip",
                "sha256": tree_sha256,
            },
        })
        entries_claude.append({**base, "strict": True})
        entries_codex.append({
            "name": p["name"],
            "source": source,
            "description": p["description"],
            "version": spec["version"],
            "policy": "INSTALLED_BY_DEFAULT" if p["name"] == "agyos" else "AVAILABLE",
        })
        entries_cursor.append({
            "name": p["name"],
            "source": source,
            "description": p["description"],
            "version": spec["version"],
        })

    write_text(
        REPO_ROOT / "marketplace.json",
        canonical_json({
            "name": spec["marketplaceName"],
            "version": spec["version"],
            "description": spec["description"],
            "owner": spec["owner"],
            "plugins": entries_antigravity,
        }),
        check,
    )
    write_text(
        REPO_ROOT / "docs" / "plugins-catalog.json",
        canonical_json({
            "name": spec["marketplaceName"],
            "version": spec["version"],
            "description": spec["description"],
            "owner": spec["owner"],
            "plugins": entries_portal,
        }),
        check,
    )
    write_text(
        REPO_ROOT / ".claude-plugin" / "marketplace.json",
        canonical_json({
            "name": spec["marketplaceName"],
            "version": spec["version"],
            "description": spec["description"],
            "owner": {"name": spec["owner"]["name"], "email": spec["owner"]["email"]},
            "plugins": entries_claude,
        }),
        check,
    )
    write_text(
        REPO_ROOT / ".codex-plugin" / "marketplace.json",
        canonical_json({
            "name": spec["marketplaceName"],
            "version": spec["version"],
            "description": spec["description"],
            "owner": {"name": spec["owner"]["name"]},
            "plugins": entries_codex,
        }),
        check,
    )
    write_text(
        REPO_ROOT / ".cursor-plugin" / "marketplace.json",
        canonical_json({
            "name": spec["marketplaceName"],
            "plugins": entries_cursor,
        }),
        check,
    )
    # Root gemini-extension.json enables `gemini extensions install https://github.com/krishujeniya/AGYOS`
    core_plugin = next(p for p in spec["plugins"] if p["name"] == "agyos")
    write_text(
        REPO_ROOT / "gemini-extension.json",
        canonical_json(build_gemini_extension(spec, core_plugin, root_prefix="plugins/agyos/")),
        check,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Build AGYOS plugins and marketplace catalogs.")
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk.")
    args = parser.parse_args()

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    catalog = collect_catalog(args.check)
    emit_pod_agents(args.check)

    # Copy Obscura server into plugins/agyos-browser/mcp/
    obscura_src = REPO_ROOT / "gemini" / "antigravity-cli" / "mcp" / "obscura-server.cjs"
    write_bytes(
        PLUGINS_DIR / "agyos-browser" / "mcp" / "obscura-server.cjs",
        obscura_src.read_bytes(),
        args.check,
    )

    pod_counts: dict[str, int] = {}
    for plugin in spec["plugins"]:
        pdir = PLUGINS_DIR / plugin["name"]
        copy_logo(pdir, args.check)
        write_text(pdir / "plugin.json", canonical_json(build_plugin_json(spec, plugin)), args.check)
        write_text(pdir / ".claude-plugin" / "plugin.json", canonical_json(build_claude_manifest(spec, plugin)), args.check)
        write_text(pdir / ".codex-plugin" / "plugin.json", canonical_json(build_codex_manifest(spec, plugin)), args.check)
        write_text(pdir / ".cursor-plugin" / "plugin.json", canonical_json(build_cursor_manifest(spec, plugin)), args.check)
        write_text(pdir / "gemini-extension.json", canonical_json(build_gemini_extension(spec, plugin)), args.check)

        if plugin["mcpServers"]:
            write_text(pdir / "mcp.json", canonical_json(build_mcp_portable(plugin)), args.check)
            write_text(pdir / "mcp_config.json", canonical_json(build_mcp_antigravity(plugin)), args.check)
            write_text(pdir / ".mcp.json", canonical_json(build_mcp_claude(plugin)), args.check)

        if plugin.get("hasHooks"):
            write_text(pdir / "hooks.json", canonical_json(build_antigravity_hooks()), args.check)
            write_text(pdir / ".claude-plugin" / "hooks.json", canonical_json(build_claude_hooks()), args.check)
            write_text(pdir / "com.github.copilot" / "hooks" / "hooks.json", canonical_json(build_copilot_hooks()), args.check)

        if plugin.get("pod"):
            pod_counts[plugin["name"]] = emit_pod_pack_skills(plugin, catalog["skills"], args.check)

        emit_plugin_readme(spec, plugin, args.check)

    emit_marketplaces(spec, args.check)

    if args.check:
        if CHECK_MISMATCHES:
            print(f"ERROR: {len(CHECK_MISMATCHES)} generated file(s) out of sync:", file=sys.stderr)
            for item in CHECK_MISMATCHES[:40]:
                print(f"  - {item}", file=sys.stderr)
            return 1
        print("OK: All generated plugins and marketplace catalogs are in sync.")
        return 0

    digest = hashlib.sha256(SPEC_PATH.read_bytes()).hexdigest()[:12]
    print(f"Built {len(spec['plugins'])} plugins (spec={digest}); pod skills: {pod_counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
