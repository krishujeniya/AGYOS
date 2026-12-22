'use strict';

const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const test = require('node:test');

const PLUGIN_ROOT = path.resolve(__dirname, '..');
const MCP_SERVER = path.join(PLUGIN_ROOT, 'mcp', 'agyos-mcp.cjs');

function rpcCall(pluginData, requests) {
  const input = requests.map((r) => JSON.stringify(r)).join('\n') + '\n';
  const stdout = execFileSync(process.execPath, [MCP_SERVER], {
    input,
    encoding: 'utf8',
    env: { ...process.env, PLUGIN_ROOT, PLUGIN_DATA: pluginData },
  });
  return stdout
    .trim()
    .split('\n')
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

test('MCP initialize, tools/list, and tool FQN length <= 64', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'agyos-mcp-test-'));
  try {
    const replies = rpcCall(tmp, [
      { jsonrpc: '2.0', id: 1, method: 'initialize', params: {} },
      { jsonrpc: '2.0', id: 2, method: 'tools/list', params: {} },
    ]);
    assert.equal(replies[0].result.serverInfo.name, 'agyos');
    const tools = replies[1].result.tools;
    assert.ok(tools.length >= 10);
    for (const tool of tools) {
      const fqn = `mcp_agyos_agyos_${tool.name}`;
      assert.ok(fqn.length <= 64, `Tool FQN too long: ${fqn}`);
    }
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('MCP sysinfo, find_skill, get_skill, and decide work offline over 2,289 skills', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'agyos-mcp-cat-'));
  try {
    const replies = rpcCall(tmp, [
      { jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'sysinfo', arguments: {} } },
      { jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'find_skill', arguments: { query: 'security review', limit: 3 } } },
      { jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'decide', arguments: { task: 'audit fastapi auth security', include_runbook: true } } },
      { jsonrpc: '2.0', id: 4, method: 'tools/call', params: { name: 'pipeline', arguments: { goal: 'ship auth endpoint', complexity: 3 } } },
      { jsonrpc: '2.0', id: 5, method: 'tools/call', params: { name: 'workspace_state', arguments: { action: 'status' } } },
    ]);
    const info = JSON.parse(replies[0].result.content[0].text);
    assert.equal(info.counts.skills, 2289);
    assert.equal(info.counts.roles, 104);
    assert.equal(info.tools, 14);
    assert.equal(info.hasSkillAssetsArchive, true);
    assert.equal(info.pluginRootIsolated, true);

    const found = JSON.parse(replies[1].result.content[0].text);
    assert.ok(found.matches.length >= 1);

    const decided = JSON.parse(replies[2].result.content[0].text);
    assert.equal(decided.execution_status, 'runbook_returned');
    assert.ok(decided.runbook.length > 0);

    const pipe = JSON.parse(replies[3].result.content[0].text);
    assert.equal(pipe.mode, 'full-sop');
    assert.equal(pipe.steps.length, 7);

    const ws = JSON.parse(replies[4].result.content[0].text);
    assert.equal(ws.storage, tmp);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});

test('MCP memory/checkpoint isolate state in PLUGIN_DATA and reject traversal', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'agyos-mcp-state-'));
  try {
    const replies = rpcCall(tmp, [
      { jsonrpc: '2.0', id: 1, method: 'tools/call', params: { name: 'memory', arguments: { action: 'set', key: 'team_style', value: 'atomic' } } },
      { jsonrpc: '2.0', id: 2, method: 'tools/call', params: { name: 'memory', arguments: { action: 'get', key: 'team_style' } } },
      { jsonrpc: '2.0', id: 3, method: 'tools/call', params: { name: 'checkpoint', arguments: { id: '../escape', summary: 'bad' } } },
    ]);
    assert.equal(JSON.parse(replies[0].result.content[0].text).saved, true);
    assert.equal(JSON.parse(replies[1].result.content[0].text).value, 'atomic');
    assert.equal(replies[2].result.isError, true);
    assert.equal(fs.existsSync(path.join(tmp, 'memory.json')), true);
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
});
