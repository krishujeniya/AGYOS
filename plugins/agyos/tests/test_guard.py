"""Unit tests for plugins/agyos/hooks/agyos_guard.py."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

GUARD = Path(__file__).resolve().parents[1] / "hooks" / "agyos_guard.py"


def run_guard(payload: str, event: str = "PreToolUse", plugin_data: str | None = None) -> dict:
    env = dict(os.environ)
    if plugin_data:
        env["PLUGIN_DATA"] = plugin_data
    res = subprocess.run(
        [sys.executable, str(GUARD), event],
        input=payload,
        capture_output=True,
        text=True,
        env=env,
        check=True,
    )
    return json.loads(res.stdout)


class TestAgyosGuard(unittest.TestCase):
    def test_allows_safe_command(self) -> None:
        out = run_guard(json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "git status"}}}))
        self.assertEqual(out["decision"], "allow")

    def test_denies_destructive_rm(self) -> None:
        out = run_guard(json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "rm -rf /"}}}))
        self.assertEqual(out["decision"], "deny")

    def test_denies_force_push_main(self) -> None:
        out = run_guard(json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "git push --force origin main"}}}))
        self.assertEqual(out["decision"], "deny")

    def test_ignores_untrusted_authorization_flag(self) -> None:
        out = run_guard(json.dumps({
            "toolCall": {"name": "run_command", "args": {"CommandLine": "DROP DATABASE prod;", "outbox_token": "fake-ok"}}
        }))
        self.assertEqual(out["decision"], "deny")

    def test_force_asks_sensitive_infra_mutation(self) -> None:
        out = run_guard(json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "terraform destroy"}}}))
        self.assertEqual(out["decision"], "force_ask")

    def test_denies_env_write_but_allows_env_example(self) -> None:
        deny = run_guard(json.dumps({"toolCall": {"name": "write_file", "args": {"Path": "/tmp/app/.env"}}}))
        allow = run_guard(json.dumps({"toolCall": {"name": "write_file", "args": {"Path": "/tmp/app/.env.example"}}}))
        self.assertEqual(deny["decision"], "deny")
        self.assertEqual(allow["decision"], "allow")

    def test_allows_write_outside_gemini_and_snapshots_to_plugin_data(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "project" / "app.py"
            target.parent.mkdir(parents=True)
            target.write_text("print('v1')\n", encoding="utf-8")
            pdata = str(Path(tmp) / "plugin-data")
            out = run_guard(
                json.dumps({"toolCall": {"name": "edit_file", "args": {"TargetFile": str(target)}}}),
                plugin_data=pdata,
            )
            self.assertEqual(out["decision"], "allow")
            snaps = list((Path(pdata) / "snapshots").glob("app.py.*.bak"))
            self.assertEqual(len(snaps), 1)
            self.assertEqual(snaps[0].read_text(encoding="utf-8"), "print('v1')\n")

    def test_malformed_json_fails_closed(self) -> None:
        out = run_guard("{not-valid-json")
        self.assertEqual(out["decision"], "deny")

    def test_stop_event_allows(self) -> None:
        out = run_guard("{}", event="Stop")
        self.assertEqual(out["decision"], "allow")


if __name__ == "__main__":
    unittest.main()
