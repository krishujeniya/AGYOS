#!/usr/bin/env python3
"""Strict cross-agent validator for all AGYOS plugins & marketplace catalogs.

Checks:
  1. Agent Plugins 1.0.0 schema basics on plugin.json and mcp.json
  2. agentskills.io frontmatter rules (folder == name, <=64 chars, description <=1024, body <500 lines)
  3. Antigravity MCP rules (no unknown fields in mcp_config.json, tool FQN <= 64 chars)
  4. Real non-symlink assets/logo.svg present on every plugin
  5. Zero personal absolute paths (/home/ai, /Users/) inside plugins/ or marketplace JSONs
  6. Core plugin startup skill metadata budget <= 1,000 estimated tokens
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = REPO_ROOT / "scripts" / "plugin-spec.json"
PLUGINS_DIR = REPO_ROOT

NAME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
FORBIDDEN_PATH_RE = re.compile(r"(/home/ai\b|/Users/[A-Za-z0-9_.-]+)")
ALLOWED_MCP_AGY_FIELDS = {"command", "args", "env", "url", "headers", "cwd"}
MAX_CORE_STARTUP_TOKENS = 1000
MAX_TOOL_FQN_LEN = 64


def parse_frontmatter(md_path: Path) -> tuple[dict[str, str], str]:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return {}, text
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        if ":" in line and not line.startswith(" "):
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip().strip('"').strip("'")
    return meta, parts[2]


def validate_skill(skill_md: Path, errors: list[str]) -> int:
    folder = skill_md.parent.name
    meta, body = parse_frontmatter(skill_md)
    name = meta.get("name", "")
    desc = meta.get("description", "")
    if not name or name != folder:
        errors.append(f"{skill_md}: frontmatter name {name!r} != folder {folder!r}")
    if len(name) > 64 or not NAME_RE.match(name):
        errors.append(f"{skill_md}: invalid skill name {name!r}")
    if not desc or len(desc) > 1024:
        errors.append(f"{skill_md}: missing or oversized description ({len(desc)} chars)")
    line_count = len(body.splitlines())
    if line_count >= 500:
        errors.append(f"{skill_md}: body has {line_count} lines (must be < 500)")
    return max(1, (len(name) + len(desc) + 8) // 4)


def validate_plugin(plugin: dict, errors: list[str]) -> int:
    name = plugin["name"]
    pdir = PLUGINS_DIR / name
    if not pdir.is_dir():
        errors.append(f"Missing plugin dir: {pdir}")
        return 0

    for rel in (
        "plugin.json",
        ".claude-plugin/plugin.json",
        ".codex-plugin/plugin.json",
        ".cursor-plugin/plugin.json",
        "gemini-extension.json",
        "assets/logo.svg",
    ):
        target = pdir / rel
        if not target.exists():
            errors.append(f"{name}: missing {rel}")
        elif rel == "assets/logo.svg" and target.is_symlink():
            errors.append(f"{name}: assets/logo.svg must be a regular file, not symlink")

    pjson = json.loads((pdir / "plugin.json").read_text(encoding="utf-8"))
    if pjson.get("$schema") != "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json":
        errors.append(f"{name}: plugin.json must use Agent Plugins 1.0.0 $schema")
    if pjson.get("name") != name:
        errors.append(f"{name}: plugin.json name mismatch")

    if plugin["mcpServers"]:
        mcp_agy = json.loads((pdir / "mcp_config.json").read_text(encoding="utf-8"))
        for srv_name, cfg in mcp_agy.get("mcpServers", {}).items():
            extra = set(cfg) - ALLOWED_MCP_AGY_FIELDS
            if extra:
                errors.append(f"{name}/mcp_config.json: server {srv_name!r} has unknown fields {sorted(extra)}")
            for tool in plugin.get("toolNames", []):
                fqn = f"mcp_{name}_{srv_name}_{tool}"
                if len(fqn) > MAX_TOOL_FQN_LEN:
                    errors.append(f"{name}: tool FQN {fqn!r} is {len(fqn)} chars (> {MAX_TOOL_FQN_LEN})")

        mcp_port = json.loads((pdir / "mcp.json").read_text(encoding="utf-8"))
        for srv_name, cfg in mcp_port.get("mcpServers", {}).items():
            if cfg.get("type") not in ("stdio", "streamable-http", "sse"):
                errors.append(f"{name}/mcp.json: server {srv_name!r} missing valid transport type")

    if plugin.get("hasHooks") and not (pdir / "hooks.json").is_file():
        errors.append(f"{name}: missing root hooks.json")

    codex = json.loads((pdir / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
    if not isinstance(codex.get("interface"), dict) or not codex["interface"].get("displayName"):
        errors.append(f"{name}: .codex-plugin/plugin.json missing rich interface block")

    if name == "agyos":
        for rel_dir, min_count, glob_pat in (
            ("host-commands", 12, "*.md"),
            ("host-commands", 12, "*.toml"),
            ("references", 5, "*.md"),
            ("evals/cases", 1, "*.json"),
            ("extensions/pods", 5, "pod-*"),
            ("extensions/connectors", 4, "*"),
            ("extensions/mcp-suite/launchers", 14, "*.sh"),
        ):
            dpath = pdir / rel_dir
            found = list(dpath.glob(glob_pat)) if dpath.is_dir() else []
            if len(found) < min_count:
                errors.append(f"agyos/{rel_dir}: expected >={min_count} {glob_pat}, found {len(found)}")
        for ext in ("browser", "security", "media", "mcp-suite", "pods", "connectors"):
            if not (pdir / "extensions" / ext).is_dir():
                errors.append(f"agyos: missing extensions/{ext}")
        for eval_file in (pdir / "evals/cases").glob("*.json"):
            cases = json.loads(eval_file.read_text(encoding="utf-8")).get("cases", [])
            if not cases:
                errors.append(f"{eval_file}: empty eval cases")
        claude = json.loads((pdir / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        if claude.get("commands") != "./host-commands" or claude.get("skills") != "./skills":
            errors.append("agyos/.claude-plugin/plugin.json must declare host-commands and skills paths")

    est_tokens = 0
    skills_dir = pdir / "skills"
    if skills_dir.is_dir():
        for skill_md in sorted(skills_dir.glob("*/SKILL.md")):
            est_tokens += validate_skill(skill_md, errors)

    # Scan text files for personal paths
    for fp in pdir.rglob("*"):
        if not fp.is_file() or fp.suffix in (".gz", ".png", ".jpg", ".svg"):
            continue
        if any(part in ("data", "tools", "runtime", "servers", "node_modules") for part in fp.parts):
            continue
        content = fp.read_text(encoding="utf-8", errors="ignore")
        if FORBIDDEN_PATH_RE.search(content):
            errors.append(f"{fp.relative_to(REPO_ROOT)}: contains personal absolute path")

    return est_tokens


def main() -> int:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    core_tokens = 0

    if (REPO_ROOT / "plugins").exists():
        errors.append("Legacy plugins/ directory must not exist; agyos/ lives at repo root")
    if not (REPO_ROOT / "agyos").is_dir():
        errors.append("Missing root agyos/ directory")

    for plugin in spec["plugins"]:
        toks = validate_plugin(plugin, errors)
        if plugin["name"] == "agyos":
            core_tokens = toks
            if toks > MAX_CORE_STARTUP_TOKENS:
                errors.append(
                    f"agyos: startup skill metadata ~{toks} tokens exceeds cap {MAX_CORE_STARTUP_TOKENS}"
                )

    for mp in (
        "marketplace.json",
        ".claude-plugin/marketplace.json",
        ".codex-plugin/marketplace.json",
        ".cursor-plugin/marketplace.json",
        "gemini-extension.json",
    ):
        mp_path = REPO_ROOT / mp
        if not mp_path.is_file():
            errors.append(f"Missing marketplace catalog: {mp}")
            continue
        raw = mp_path.read_text(encoding="utf-8")
        json.loads(raw)
        if FORBIDDEN_PATH_RE.search(raw):
            errors.append(f"{mp}: contains personal absolute path")

    if errors:
        print(f"VALIDATION FAILED ({len(errors)} error(s)):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"OK: Validated {len(spec['plugins'])} plugins & 5 root catalogs; "
        f"agyos core startup skill metadata ≈ {core_tokens} tokens (cap {MAX_CORE_STARTUP_TOKENS})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
