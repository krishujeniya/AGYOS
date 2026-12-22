#!/usr/bin/env python3
"""Self-contained idempotent generator for AGYOS plugins & marketplace catalogs.

Reads strictly from scripts/plugin-spec.json, plugins/agyos/data/, and plugins/agyos/kernel/
(zero dependency on any legacy gemini/ directory).

Usage:
  uv run --with pyyaml python scripts/build_plugins.py
  uv run --with pyyaml python scripts/build_plugins.py --check --verify-archive
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "scripts" / "plugin-spec.json"
PLUGINS_DIR = REPO_ROOT / "plugins"
CORE_DIR = PLUGINS_DIR / "agyos"
DATA_DIR = CORE_DIR / "data"
LOGO_SRC = REPO_ROOT / "assets" / "logo.svg"

sys.path.insert(0, str(CORE_DIR / "kernel"))
from agyos_decision import roles as roles_mod  # noqa: E402

SCHEMA_PLUGIN_1_0 = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
SCHEMA_MCP_1_0 = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"

CORE_COMMANDS = [
    ("start", "Onboard to AGYOS, check plugin health, and route any request to the right pod or archival skill.", "agyos-start"),
    ("cycle", "Execute the 7-step AGYOS autonomous cycle (Think, Plan, Build, Review, Test, Ship, Reflect).", "agyos-cycle"),
    ("decide", "Select the best role, operational pod, and specialist skill from the 2,289-skill archive.", "agyos-decide"),
    ("intent", "Compile a request into a typed task contract and apply the one-question EVPI gate.", "agyos-intent"),
    ("architect", "Produce Working Backwards framing, PRD, C4/ADR blueprint, and vertical slice plan.", "agyos-architect"),
    ("tdd", "Execute Red-Green-Refactor TDD with a monotonic test ratchet and Maker/Checker separation.", "agyos-tdd"),
    ("review", "Run an independent Checker audit covering correctness, OWASP Top 10:2025, secrets, and hygiene.", "agyos-review"),
    ("ship", "Ship verified atomic commits with CI proof, changelog, and rollback notes.", "agyos-ship"),
    ("roles", "Query the 104-role enterprise organization matrix across 5 operational pods.", "agyos-roles"),
    ("skills", "Search and load any of the 2,289 archival skills, 148 rules, or 101 workflows JIT.", "agyos-skills"),
    ("council", "Run multi-perspective adversarial deliberation on high-stakes decisions.", "agyos-council"),
    ("compact", "Compact session state into a crisp handoff checkpoint in PLUGIN_DATA.", "agyos-compact"),
]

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


def sanitize_single_line(text: str, max_len: int = 240) -> str:
    collapsed = re.sub(r"\s+", " ", text or "").strip()
    if len(collapsed) > max_len:
        collapsed = collapsed[: max_len - 1].rstrip() + "…"
    return collapsed


def verify_archives() -> None:
    skills_idx = json.loads((DATA_DIR / "skills-index.json").read_text(encoding="utf-8"))
    skills_arc = json.loads(gzip.decompress((DATA_DIR / "skills-archive.json.gz").read_bytes()).decode("utf-8"))
    roles_idx = json.loads((DATA_DIR / "roles-index.json").read_text(encoding="utf-8"))
    rules_idx = json.loads((DATA_DIR / "rules-index.json").read_text(encoding="utf-8"))
    rules_arc = json.loads(gzip.decompress((DATA_DIR / "rules-archive.json.gz").read_bytes()).decode("utf-8"))
    wf_idx = json.loads((DATA_DIR / "workflows-index.json").read_text(encoding="utf-8"))
    wf_arc = json.loads(gzip.decompress((DATA_DIR / "workflows-archive.json.gz").read_bytes()).decode("utf-8"))

    assert len(skills_idx) == len(skills_arc) == 2289, f"Expected 2289 skills, got {len(skills_idx)}/{len(skills_arc)}"
    assert len({s["n"] for s in skills_idx}) == 2289, "Duplicate skill names detected"
    assert len(roles_idx) == 104, f"Expected 104 roles, got {len(roles_idx)}"
    assert len(rules_idx) == len(rules_arc) and len(rules_idx) >= 148, f"Rules mismatch: {len(rules_idx)}/{len(rules_arc)}"
    assert len(wf_idx) == len(wf_arc) and len(wf_idx) >= 100, f"Workflows mismatch: {len(wf_idx)}/{len(wf_arc)}"

    assets_tar = DATA_DIR / "skills-assets.tar.gz"
    assert assets_tar.is_file(), "Missing plugins/agyos/data/skills-assets.tar.gz"
    with tarfile.open(assets_tar, "r:gz") as tf:
        asset_count = sum(1 for m in tf.getmembers() if m.isfile())
    assert asset_count >= 1000, f"Expected >=1000 skill helper assets, got {asset_count}"
    assert (DATA_DIR / "roles-skills-matrix.json").is_file(), "Missing roles-skills-matrix.json"
    assert (DATA_DIR / "sources.json").is_file(), "Missing sources.json"
    print(
        f"ARCHIVE OK: skills={len(skills_idx)}, assets={asset_count}, "
        f"roles={len(roles_idx)}, rules={len(rules_idx)}, workflows={len(wf_idx)}"
    )


def build_plugin_json(spec: dict[str, Any], plugin: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {
        "$schema": SCHEMA_PLUGIN_1_0,
        "name": plugin["name"],
        "displayName": plugin["displayName"],
        "version": spec["version"],
        "description": plugin["description"],
        "logo": "assets/logo.svg",
        "author": {"name": spec["owner"]["name"], "url": spec["owner"]["url"]},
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
            servers[srv_name] = {"type": cfg["transport"], "url": cfg["url"]}
    return {"$schema": SCHEMA_MCP_1_0, "mcpServers": servers}


def build_mcp_antigravity(plugin: dict[str, Any]) -> dict[str, Any]:
    servers: dict[str, Any] = {}
    for srv_name, cfg in plugin["mcpServers"].items():
        if cfg["transport"] == "stdio":
            servers[srv_name] = {"command": cfg["command"], "args": cfg["args"]}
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
                "args": [a.replace("./", "${CLAUDE_PLUGIN_ROOT}/") for a in cfg["args"]],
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
        "author": {"name": spec["owner"]["name"], "email": spec["owner"]["email"]},
        "homepage": spec["homepage"],
        "repository": spec["repository"],
        "license": spec["license"],
        "keywords": plugin["keywords"],
    }
    pdir = PLUGINS_DIR / plugin["name"]
    if (pdir / "skills").is_dir():
        out["skills"] = "./skills"
    if plugin["name"] == "agyos":
        out["commands"] = "./host-commands"
        out["experimental"] = {"evals": "evals/cases"}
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
        "author": {"name": spec["owner"]["name"], "url": spec["owner"]["url"]},
        "homepage": spec["homepage"],
        "repository": spec["repository"],
        "license": spec["license"],
    }
    pdir = PLUGINS_DIR / plugin["name"]
    if (pdir / "skills").is_dir() or plugin.get("pod"):
        out["skills"] = "./skills/"
    if plugin["mcpServers"]:
        out["mcpServers"] = "./.mcp.json"
    out["interface"] = {
        "displayName": plugin["displayName"],
        "shortDescription": sanitize_single_line(plugin["description"], 120),
        "longDescription": plugin["description"],
        "developerName": spec["owner"]["name"],
        "category": plugin["category"],
        "capabilities": ["Interactive", "Read", "Write"],
        "defaultPrompt": plugin.get("suggestedPrompts", [f"Use {plugin['displayName']} to help with this task"]),
    }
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
    if plugin.get("settings"):
        out["settings"] = plugin["settings"]
    return out


def build_antigravity_hooks() -> dict[str, Any]:
    return {
        "agyos-guard": {
            "PreToolUse": [
                {
                    "matcher": "run_command|write_file|edit_file|write_to_file|replace_file_content",
                    "hooks": [{"type": "command", "command": "uv run ./hooks/agyos_guard.py PreToolUse", "timeout": 10}],
                }
            ],
            "Stop": [{"type": "command", "command": "uv run ./hooks/agyos_guard.py Stop", "timeout": 10}],
        }
    }


def build_claude_hooks() -> dict[str, Any]:
    return {
        "hooks": {
            "PreToolUse": [
                {
                    "matcher": "Bash|Write|Edit",
                    "hooks": [{"type": "command", "command": "uv run ${CLAUDE_PLUGIN_ROOT}/hooks/agyos_guard.py PreToolUse", "timeout": 10}],
                }
            ],
            "Stop": [{"hooks": [{"type": "command", "command": "uv run ${CLAUDE_PLUGIN_ROOT}/hooks/agyos_guard.py Stop", "timeout": 10}]}],
        }
    }


def build_copilot_hooks() -> dict[str, Any]:
    return {
        "hooks": {
            "PreToolUse": [{"type": "command", "command": "uv run ./hooks/agyos_guard.py PreToolUse", "timeout": 10}]
        }
    }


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
    if plugin.get("settings"):
        env_lines = "\n".join(f"- `{s['envVar']}` — {s['description']}" for s in plugin["settings"])
        content += f"\n## Required Environment Variables\n\n{env_lines}\n"
    write_text(readme_path, content, check)


def emit_core_commands(check: bool) -> None:
    cmd_dir = CORE_DIR / "host-commands"
    for cmd_name, desc, skill_name in CORE_COMMANDS:
        md_content = (
            f"---\n"
            f'description: "{desc}"\n'
            f"---\n\n"
            f"# /{cmd_name}\n\n"
            f"Load and follow the `{skill_name}` skill (`skills/{skill_name}/SKILL.md`) for the user's request.\n\n"
            f"$ARGUMENTS\n"
        )
        toml_content = (
            f'description = "{desc}"\n'
            f'prompt = """\n'
            f"Load and follow the {skill_name} skill (skills/{skill_name}/SKILL.md) for the user's request.\n\n"
            f"{{{{args}}}}\n"
            f'"""\n'
        )
        write_text(cmd_dir / f"{cmd_name}.md", md_content, check)
        write_text(cmd_dir / f"{cmd_name}.toml", toml_content, check)


def _list_plugin_files_for_hash(pdir: Path) -> list[Path]:
    """List non-ignored files deterministically so treeSha256 matches local and CI runners."""
    if not pdir.is_dir():
        return []
    rel_dir = str(pdir.relative_to(REPO_ROOT))
    try:
        res = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", rel_dir],
            cwd=REPO_ROOT,
            capture_output=True,
            check=True,
        )
        paths = [
            REPO_ROOT / entry
            for entry in res.stdout.decode("utf-8").split("\0")
            if entry
        ]
        return sorted(
            fp for fp in paths
            if fp.is_file() and "__pycache__" not in fp.parts and fp.suffix != ".mp4"
        )
    except (OSError, subprocess.CalledProcessError):
        return sorted(
            fp for fp in pdir.rglob("*")
            if fp.is_file() and "__pycache__" not in fp.parts and fp.suffix != ".mp4"
        )


def emit_marketplaces(spec: dict[str, Any], check: bool) -> None:
    entries_antigravity, entries_portal, entries_claude, entries_codex, entries_cursor = [], [], [], [], []
    for p in spec["plugins"]:
        source = f"./plugins/{p['name']}"
        pdir = PLUGINS_DIR / p["name"]
        h = hashlib.sha256()
        for fp in _list_plugin_files_for_hash(pdir):
            h.update(str(fp.relative_to(pdir)).encode("utf-8"))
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

    write_text(REPO_ROOT / "marketplace.json", canonical_json({"name": spec["marketplaceName"], "version": spec["version"], "description": spec["description"], "owner": spec["owner"], "plugins": entries_antigravity}), check)
    write_text(REPO_ROOT / "docs" / "plugins-catalog.json", canonical_json({"name": spec["marketplaceName"], "version": spec["version"], "description": spec["description"], "owner": spec["owner"], "plugins": entries_portal}), check)
    write_text(REPO_ROOT / ".claude-plugin" / "marketplace.json", canonical_json({"name": spec["marketplaceName"], "version": spec["version"], "description": spec["description"], "owner": {"name": spec["owner"]["name"], "email": spec["owner"]["email"]}, "plugins": entries_claude}), check)
    write_text(REPO_ROOT / ".codex-plugin" / "marketplace.json", canonical_json({"name": spec["marketplaceName"], "version": spec["version"], "description": spec["description"], "owner": {"name": spec["owner"]["name"]}, "plugins": entries_codex}), check)
    write_text(REPO_ROOT / ".cursor-plugin" / "marketplace.json", canonical_json({"name": spec["marketplaceName"], "plugins": entries_cursor}), check)
    core_plugin = next(p for p in spec["plugins"] if p["name"] == "agyos")
    write_text(REPO_ROOT / "gemini-extension.json", canonical_json(build_gemini_extension(spec, core_plugin, root_prefix="plugins/agyos/")), check)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build AGYOS plugins and marketplace catalogs.")
    parser.add_argument("--check", action="store_true", help="Fail if generated files differ from disk.")
    parser.add_argument("--verify-archive", action="store_true", help="Verify compressed archive counts & integrity.")
    args = parser.parse_args()

    if args.verify_archive:
        verify_archives()

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    logo_bytes = LOGO_SRC.resolve().read_bytes()
    emit_core_commands(args.check)

    for plugin in spec["plugins"]:
        pdir = PLUGINS_DIR / plugin["name"]
        write_bytes(pdir / "assets" / "logo.svg", logo_bytes, args.check)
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

    print(f"Built {len(spec['plugins'])} plugins from plugins/agyos/data/ (roles={len(roles_mod.list_roles())})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
