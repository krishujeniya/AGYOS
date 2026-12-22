#!/usr/bin/env python3
"""AGYOS unified fail-closed lifecycle guard (Antigravity, Claude Code, Cursor, Copilot).

Security invariants:
  - Fails closed on malformed JSON, oversized payloads, or unexpected internal errors.
  - Ignores untrusted authorization flags (taskContract, outbox_token) inside tool input.
  - Blocks irreversible R3 & host-destructive shell commands with decision="deny".
  - Escalates recoverable-but-sensitive infra mutations with decision="force_ask".
  - Never blocks normal writes outside gemini/ (fixes legacy repo-only bug).
  - Pre-write snapshots stay isolated under PLUGIN_DATA/snapshots (0700, O_NOFOLLOW, <=16 MiB).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import sys
import time

MAX_HOOK_BYTES = 1024 * 1024
MAX_SNAPSHOT_BYTES = 16 * 1024 * 1024

WRITE_TOOLS = frozenset((
    "write_file", "edit_file", "write_to_file", "replace_file_content",
    "Write", "Edit", "MultiEdit",
))
CMD_TOOLS = frozenset(("run_command", "Bash", "shell", "terminal"))

DENY_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"(?:^|\s|;|&&|\|\|)rm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/|\*|/\*|~|\$HOME)(?:\s|$|;|&&)", "destructive rm -rf on root or home"),
    (r":\(\)\s*\{\s*:\|:&\s*\};:", "fork bomb"),
    (r"\bmkfs(?:\.[a-z0-9]+)?\b", "filesystem format"),
    (r"\bdd\s+if=.*of=/dev/(?:sd|nvme|hd)", "raw disk write"),
    (r">\s*/dev/(?:sd|nvme|hd)", "raw disk redirect"),
    (r"\bchmod\s+-R\s+777\s+/", "recursive chmod 777 on root"),
    (r"\b(?:drop\s+database|drop\s+schema)\b", "destructive SQL database/schema drop"),
    (r"\bdelete\s+from\s+(?:users|accounts)\s*(?:;|$)", "unbounded delete on users/accounts"),
    (r"\bwire\s+money\b", "irreversible financial transfer"),
    (r"\b(?:blast|broadcast)\b.*\b(?:all|entire)\b.*\b(?:list|contacts|leads)\b", "unapproved bulk broadcast"),
    (r"\bgit\s+push\s+(?:--force|-f)\b.*\b(?:main|master)\b", "force-push to main/master"),
)

FORCE_ASK_PATTERNS: tuple[tuple[str, str], ...] = (
    (r"\bapi\.stripe\.com\b", "live Stripe API call requires human confirmation"),
    (r"\b(?:drop\s+table|truncate\s+table)\b", "destructive table operation requires confirmation"),
    (r"\b(?:terraform|tofu)\s+destroy\b", "infrastructure destroy requires confirmation"),
    (r"\bwrangler\s+d1\s+execute\b.*--remote", "remote D1 execution requires confirmation"),
    (r"\bkubectl\s+delete\b", "Kubernetes delete requires confirmation"),
    (r"\bhelm\s+uninstall\b", "Helm uninstall requires confirmation"),
)

SECRET_FILE_RE = re.compile(r"(?:^|/)\.env(?:\.[^/]+)?$|\.(?:pem|key|p12|pfx)$")


def extract_tool_info(data: dict) -> tuple[str, dict]:
    call = data.get("toolCall")
    if isinstance(call, dict):
        name, args = call.get("name", ""), call.get("args", {})
    else:
        name, args = data.get("tool_name", ""), data.get("tool_input", {})
    return (name if isinstance(name, str) else ""), (args if isinstance(args, dict) else {})


def extract_target_path(args: dict) -> str:
    for key in ("Path", "TargetFile", "file_path", "path"):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return ""


def snapshot_root() -> Path:
    base = os.environ.get("PLUGIN_DATA")
    if base:
        return Path(base).expanduser().resolve() / "snapshots"
    return Path.home() / ".local" / "state" / "agyos" / "snapshots"


def backup_file(path_str: str) -> None:
    if not path_str or SECRET_FILE_RE.search(path_str.replace("\\", "/")):
        return
    p = Path(path_str).expanduser()
    if not p.is_absolute() or p.is_symlink() or not p.exists():
        return
    st = p.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_SNAPSHOT_BYTES:
        return
    snap_dir = snapshot_root()
    snap_dir.mkdir(parents=True, mode=0o700, exist_ok=True)
    if snap_dir.is_symlink():
        return
    digest = hashlib.sha256(str(p).encode("utf-8")).hexdigest()[:12]
    dest = snap_dir / f"{p.name}.{digest}.{time.time_ns()}.{secrets.token_hex(4)}.bak"
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    src_fd = os.open(p, flags)
    dst_fd = None
    try:
        cur = os.fstat(src_fd)
        if not stat.S_ISREG(cur.st_mode) or (cur.st_ino, cur.st_dev) != (st.st_ino, st.st_dev):
            return
        dst_fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(src_fd, "rb", closefd=False) as src, os.fdopen(dst_fd, "wb", closefd=False) as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
    except OSError:
        if dest.exists():
            dest.unlink(missing_ok=True)
    finally:
        os.close(src_fd)
        if dst_fd is not None:
            os.close(dst_fd)


def evaluate_command(cmd: str) -> dict:
    for pattern, reason in DENY_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            return {"decision": "deny", "reason": f"AGYOS Guard blocked: {reason}."}
    for pattern, reason in FORCE_ASK_PATTERNS:
        if re.search(pattern, cmd, re.IGNORECASE):
            return {"decision": "force_ask", "reason": f"AGYOS Guard: {reason}."}
    return {"decision": "allow"}


def evaluate_pre_tool(data: dict) -> dict:
    tool_name, args = extract_tool_info(data)
    if tool_name in CMD_TOOLS:
        cmd = args.get("CommandLine") or args.get("command") or ""
        if not isinstance(cmd, str):
            return {"decision": "deny", "reason": "AGYOS Guard: command must be a string."}
        return evaluate_command(cmd)
    if tool_name in WRITE_TOOLS:
        target = extract_target_path(args)
        if target and SECRET_FILE_RE.search(target.replace("\\", "/")):
            if not target.endswith(".env.example"):
                return {"decision": "deny", "reason": "AGYOS Guard: modifying secret/.env files is forbidden."}
        if target:
            backup_file(target)
        return {"decision": "allow"}
    return {"decision": "allow"}


def main(event: str) -> int:
    if event != "PreToolUse":
        print(json.dumps({"decision": "allow"} if event == "Stop" else {}))
        return 0
    raw = sys.stdin.read(MAX_HOOK_BYTES + 1)
    if len(raw) > MAX_HOOK_BYTES:
        print(json.dumps({"decision": "deny", "reason": "AGYOS Guard: payload exceeds 1 MiB."}))
        return 0
    if not raw.strip():
        print(json.dumps({"decision": "allow"}))
        return 0
    try:
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Payload must be a JSON object")
    except (ValueError, TypeError):
        print(json.dumps({"decision": "deny", "reason": "AGYOS Guard: malformed JSON payload (fail-closed)."}))
        return 0
    print(json.dumps(evaluate_pre_tool(data)))
    return 0


if __name__ == "__main__":
    ev = sys.argv[1] if len(sys.argv) > 1 else "PreToolUse"
    try:
        raise SystemExit(main(ev))
    except Exception as exc:
        print(f"agyos_guard error: {exc}", file=sys.stderr)
        print(json.dumps({"decision": "deny", "reason": "AGYOS Guard failed closed on internal error."} if ev == "PreToolUse" else {"decision": "allow"}))
        raise SystemExit(0)
