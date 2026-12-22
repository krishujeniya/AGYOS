import { describe, test, expect } from "bun:test";
import { readFileSync, existsSync } from "fs";
import { resolve } from "path";
import { gunzipSync } from "zlib";

const pluginRoot = resolve(import.meta.dir, "../../..");
const rulesArchivePath = resolve(pluginRoot, "data/rules-archive.json.gz");

function loadRulesArchive(): Record<string, string> {
  expect(existsSync(rulesArchivePath)).toBe(true);
  return JSON.parse(gunzipSync(readFileSync(rulesArchivePath)).toString("utf8"));
}

describe("AGYOS SDLC Gates & Handoff Contracts", () => {
  test("handoff contract rule exists and specifies schema", () => {
    const rules = loadRulesArchive();
    const content = rules["agyos-handoff-contract"] ?? "";
    expect(content.length).toBeGreaterThan(0);
    expect(content).toContain("handoff_id");
    expect(content).toContain("from_role");
    expect(content).toContain("to_role");
    expect(content).toContain("phase");
    expect(content).toContain("gate");
    expect(content).toContain("artifacts[]");
    expect(content).toContain("evidence[]");
    expect(content).toContain("status");
  });

  test("legal clearance gate rule requires SBOM evidence and verdict", () => {
    const rules = loadRulesArchive();
    const content = rules["agyos-gate-legal-clearance"] ?? "";
    expect(content.length).toBeGreaterThan(0);
    expect(content).toContain("Gate: Legal Clearance");
    expect(content).toContain("oss-license-risk-audit");
    expect(content).toContain("gate-verdict.toon");
    expect(content).toContain("gate:legal-cleared");
    expect(content).toContain("role-ip-patent-attorney");
  });

  test("DSAR evidence gate rule requires subject-data inventory and TIA", () => {
    const rules = loadRulesArchive();
    const content = rules["agyos-gate-dsar-evidence"] ?? "";
    expect(content.length).toBeGreaterThan(0);
    expect(content).toContain("Gate: DSAR Evidence");
    expect(content).toContain("dsar-pipeline");
    expect(content).toContain("tia-report.toon");
  });

  test("policy guard hooks enforce PreToolUse and Stop via agyos_guard.py", () => {
    const hooksFile = resolve(pluginRoot, "hooks.json");
    expect(existsSync(hooksFile)).toBe(true);
    const parsed = JSON.parse(readFileSync(hooksFile, "utf8"));
    const guard = parsed["agyos-guard"];
    expect(typeof guard).toBe("object");
    expect(Array.isArray(guard.PreToolUse)).toBe(true);
    expect(Array.isArray(guard.Stop)).toBe(true);
    expect(existsSync(resolve(pluginRoot, "hooks/agyos_guard.py"))).toBe(true);
  });
});
