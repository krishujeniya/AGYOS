#!/usr/bin/env node
/**
 * AGYOS Universal MCP Server (Zero-Dependency Stdio JSON-RPC 2.0)
 *
 * Read-only plugin assets resolve from PLUGIN_ROOT (default: parent of mcp/).
 * Mutable state/memory/checkpoints resolve from PLUGIN_DATA (default: ~/.local/state/agyos).
 * Never mutates the plugin install directory.
 */

'use strict';

const fs = require('fs');
const os = require('os');
const path = require('path');
const readline = require('readline');
const zlib = require('zlib');

const MAX_LINE_BYTES = 1024 * 1024;
const PROTOCOL_VERSION = '2024-11-05';
const PLUGIN_ROOT = path.resolve(process.env.PLUGIN_ROOT || path.join(__dirname, '..'));
const DATA_DIR = path.join(PLUGIN_ROOT, 'data');
const PLUGIN_DATA = path.resolve(
  process.env.PLUGIN_DATA || path.join(os.homedir(), '.local', 'state', 'agyos')
);
const SAFE_ID_RE = /^[A-Za-z0-9][A-Za-z0-9._-]{0,95}$/;

// Lazy in-memory caches (O(1) lookup after first read)
let skillsIndexCache = null;
let skillsArchiveCache = null;
let rolesIndexCache = null;
let rulesIndexCache = null;
let rulesArchiveCache = null;
let workflowsIndexCache = null;
let workflowsArchiveCache = null;

function readJsonFile(filePath, fallback) {
  try {
    if (!fs.existsSync(filePath)) return fallback;
    return JSON.parse(fs.readFileSync(filePath, 'utf8'));
  } catch {
    return fallback;
  }
}

function readGzipJson(filePath) {
  if (!fs.existsSync(filePath)) return {};
  const compressed = fs.readFileSync(filePath);
  const raw = zlib.gunzipSync(compressed).toString('utf8');
  return JSON.parse(raw);
}

function ensureDataDir() {
  fs.mkdirSync(PLUGIN_DATA, { recursive: true, mode: 0o700 });
}

function safeStatePath(...segments) {
  const resolved = path.resolve(PLUGIN_DATA, ...segments);
  if (!resolved.startsWith(PLUGIN_DATA + path.sep) && resolved !== PLUGIN_DATA) {
    throw new Error('Path escapes PLUGIN_DATA boundary');
  }
  return resolved;
}

function getSkillsIndex() {
  if (!skillsIndexCache) {
    skillsIndexCache = readJsonFile(path.join(DATA_DIR, 'skills-index.json'), []);
  }
  return skillsIndexCache;
}

function getSkillsArchive() {
  if (!skillsArchiveCache) {
    skillsArchiveCache = readGzipJson(path.join(DATA_DIR, 'skills-archive.json.gz'));
  }
  return skillsArchiveCache;
}

function getRolesIndex() {
  if (!rolesIndexCache) {
    rolesIndexCache = readJsonFile(path.join(DATA_DIR, 'roles-index.json'), []);
  }
  return rolesIndexCache;
}

function getRulesIndex() {
  if (!rulesIndexCache) {
    rulesIndexCache = readJsonFile(path.join(DATA_DIR, 'rules-index.json'), []);
  }
  return rulesIndexCache;
}

function getRulesArchive() {
  if (!rulesArchiveCache) {
    rulesArchiveCache = readGzipJson(path.join(DATA_DIR, 'rules-archive.json.gz'));
  }
  return rulesArchiveCache;
}

function getWorkflowsIndex() {
  if (!workflowsIndexCache) {
    workflowsIndexCache = readJsonFile(path.join(DATA_DIR, 'workflows-index.json'), []);
  }
  return workflowsIndexCache;
}

function getWorkflowsArchive() {
  if (!workflowsArchiveCache) {
    workflowsArchiveCache = readGzipJson(path.join(DATA_DIR, 'workflows-archive.json.gz'));
  }
  return workflowsArchiveCache;
}

function tokenize(text) {
  return String(text || '')
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((t) => t.length >= 2);
}

// Time: O(N * T) scan over compact 2,289-entry index (<5 ms in V8); Space: O(N) cached metadata
function scoreEntries(entries, query, fields) {
  const qTokens = tokenize(query);
  if (qTokens.length === 0) return entries.slice(0, 10);
  const qLower = String(query).toLowerCase().trim();
  const scored = [];
  for (const item of entries) {
    if (item.u === 1) continue; // exclude unavailable stubs from default results
    let score = 0;
    const primary = String(item[fields[0]] || '').toLowerCase();
    if (primary === qLower) score += 20;
    else if (primary.includes(qLower)) score += 10;
    const hay = fields.map((f) => String(item[f] || '').toLowerCase()).join(' ');
    for (const tok of qTokens) {
      if (primary.includes(tok)) score += 4;
      else if (hay.includes(tok)) score += 1.5;
    }
    if (score > 0) scored.push({ score, item });
  }
  scored.sort((a, b) => b.score - a.score);
  return scored;
}

const TOOLS = [
  {
    name: 'state',
    description: 'Read current AGYOS milestone, gate, and revision state from PLUGIN_DATA.',
    inputSchema: { type: 'object', properties: {}, required: [] },
  },
  {
    name: 'current',
    description: 'Read CURRENT.md session status summary from PLUGIN_DATA.',
    inputSchema: { type: 'object', properties: {}, required: [] },
  },
  {
    name: 'graph',
    description: 'Read context-graph.json dependency map from PLUGIN_DATA.',
    inputSchema: { type: 'object', properties: {}, required: [] },
  },
  {
    name: 'checkpoint',
    description: 'Read or write a structured milestone checkpoint inside PLUGIN_DATA/checkpoints/.',
    inputSchema: {
      type: 'object',
      properties: {
        id: { type: 'string', description: 'Milestone identifier (e.g. M1-plugin-core).' },
        summary: { type: 'string', description: 'Optional summary to record.' },
      },
      required: ['id'],
    },
  },
  {
    name: 'decide',
    description: 'Deterministically pick the best role, pod, and specialist skill for a task from the AGYOS catalog.',
    inputSchema: {
      type: 'object',
      properties: {
        task: { type: 'string', description: 'Task description.' },
        include_runbook: { type: 'boolean', description: 'Include full skill runbook text.' },
      },
      required: ['task'],
    },
  },
  {
    name: 'find_skill',
    description: 'Search all 2,289 archival AGYOS skills by keyword or task phrase.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Search query.' },
        limit: { type: 'integer', description: 'Max results (1-25, default 8).' },
      },
      required: ['query'],
    },
  },
  {
    name: 'get_skill',
    description: 'Fetch the full archival runbook for a specific skill name JIT.',
    inputSchema: {
      type: 'object',
      properties: {
        name: { type: 'string', description: 'Exact skill name.' },
      },
      required: ['name'],
    },
  },
  {
    name: 'role',
    description: 'Search or retrieve profiles from the 104-role enterprise matrix and 5 pods.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Role id, department, pod, or keyword.' },
      },
      required: ['query'],
    },
  },
  {
    name: 'rule',
    description: 'Search or fetch one of the 148 modular AGYOS engineering rules.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Rule name or keyword.' },
        fetch: { type: 'boolean', description: 'Return full rule text for top match.' },
      },
      required: ['query'],
    },
  },
  {
    name: 'workflow',
    description: 'Search or fetch one of the 101 AGYOS workflow definitions.',
    inputSchema: {
      type: 'object',
      properties: {
        query: { type: 'string', description: 'Workflow name or keyword.' },
        fetch: { type: 'boolean', description: 'Return full workflow text for top match.' },
      },
      required: ['query'],
    },
  },
  {
    name: 'memory',
    description: 'Read, write, or list persistent key/value entries in PLUGIN_DATA/memory.json.',
    inputSchema: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['get', 'set', 'list'] },
        key: { type: 'string' },
        value: { type: 'string' },
      },
      required: ['action'],
    },
  },
  {
    name: 'sysinfo',
    description: 'Return AGYOS plugin runtime diagnostics (counts, paths, isolation status).',
    inputSchema: { type: 'object', properties: {}, required: [] },
  },
  {
    name: 'pipeline',
    description: 'Return the 7-step AGYOS autonomous cycle and 5-gate SOP execution plan for a goal.',
    inputSchema: {
      type: 'object',
      properties: {
        goal: { type: 'string', description: 'Goal or task objective.' },
        complexity: { type: 'integer', description: 'Estimated complexity (1-5, default 3).' },
      },
      required: ['goal'],
    },
  },
  {
    name: 'workspace_state',
    description: 'Read transactional workspace status, revision, and checkpoints from PLUGIN_DATA.',
    inputSchema: {
      type: 'object',
      properties: {
        action: { type: 'string', enum: ['status', 'checkpoints'] },
      },
      required: [],
    },
  },
];

function handleToolCall(name, args = {}) {
  switch (name) {
    case 'state': {
      return readJsonFile(safeStatePath('state.json'), {
        gate: 'UNDERSTAND',
        milestone: 'unset',
        iteration: 0,
        storage: PLUGIN_DATA,
      });
    }
    case 'current': {
      const fp = safeStatePath('CURRENT.md');
      return { content: fs.existsSync(fp) ? fs.readFileSync(fp, 'utf8') : 'No active CURRENT.md recorded.' };
    }
    case 'graph': {
      return readJsonFile(safeStatePath('context-graph.json'), { nodes: [], edges: [] });
    }
    case 'checkpoint': {
      const id = String(args.id || '').trim();
      if (!SAFE_ID_RE.test(id)) throw new Error('Invalid checkpoint id');
      ensureDataDir();
      const dir = safeStatePath('checkpoints');
      fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
      const fp = safeStatePath('checkpoints', `${id}.json`);
      if (typeof args.summary === 'string' && args.summary.trim()) {
        const record = { id, summary: args.summary.slice(0, 4000), updatedAt: new Date().toISOString() };
        fs.writeFileSync(fp, JSON.stringify(record, null, 2) + '\n', { mode: 0o600 });
        return record;
      }
      return readJsonFile(fp, { id, status: 'not_found' });
    }
    case 'find_skill': {
      const limit = Math.min(25, Math.max(1, Number(args.limit) || 8));
      const hits = scoreEntries(getSkillsIndex(), args.query, ['n', 'r', 'd']).slice(0, limit);
      return {
        query: args.query,
        total_indexed: getSkillsIndex().length,
        matches: hits.map((h) => ({ name: h.item.n, role: h.item.r, description: h.item.d, score: h.score })),
      };
    }
    case 'get_skill': {
      const skillName = String(args.name || '').trim();
      if (!SAFE_ID_RE.test(skillName)) throw new Error('Invalid skill name');
      const meta = getSkillsIndex().find((s) => s.n === skillName);
      if (!meta) return { found: false, name: skillName };
      const body = getSkillsArchive()[skillName] || '';
      return { found: true, name: skillName, role: meta.r, description: meta.d, unavailable: Boolean(meta.u), runbook: body };
    }
    case 'role': {
      const roles = getRolesIndex();
      const q = String(args.query || '').trim().toLowerCase();
      const exact = roles.find((r) => r.id.toLowerCase() === q);
      if (exact) return { matches: [exact] };
      const hits = scoreEntries(roles, q, ['id', 'title', 'dept', 'pod', 'mandate']).slice(0, 8);
      return { matches: hits.map((h) => h.item) };
    }
    case 'rule': {
      const hits = scoreEntries(getRulesIndex(), args.query, ['n', 's']).slice(0, 8);
      const out = { matches: hits.map((h) => ({ name: h.item.n, summary: h.item.s, score: h.score })) };
      if (args.fetch && hits.length > 0) {
        const key = hits[0].item.n;
        out.selected = { name: key, content: getRulesArchive()[key] || '' };
      }
      return out;
    }
    case 'workflow': {
      const hits = scoreEntries(getWorkflowsIndex(), args.query, ['n', 's']).slice(0, 8);
      const out = { matches: hits.map((h) => ({ name: h.item.n, summary: h.item.s, score: h.score })) };
      if (args.fetch && hits.length > 0) {
        const key = hits[0].item.n;
        out.selected = { name: key, content: getWorkflowsArchive()[key] || '' };
      }
      return out;
    }
    case 'decide': {
      const task = String(args.task || '').trim();
      if (!task) throw new Error('task is required');
      const roleHit = scoreEntries(getRolesIndex(), task, ['id', 'title', 'dept', 'pod', 'mandate'])[0];
      const skillHits = scoreEntries(getSkillsIndex(), task, ['n', 'r', 'd']).slice(0, 3);
      const topSkill = skillHits[0] ? skillHits[0].item : null;
      const result = {
        task,
        recommended_role: roleHit ? roleHit.item : null,
        recommended_pod: roleHit ? roleHit.item.pod : 'pod-build',
        selected_skill: topSkill ? { name: topSkill.n, role: topSkill.r, description: topSkill.d } : null,
        alternatives: skillHits.slice(1).map((h) => ({ name: h.item.n, role: h.item.r })),
        execution_status: args.include_runbook && topSkill ? 'runbook_returned' : 'pending_runbook_read',
      };
      if (args.include_runbook && topSkill) {
        result.runbook = getSkillsArchive()[topSkill.n] || '';
      }
      return result;
    }
    case 'memory': {
      ensureDataDir();
      const fp = safeStatePath('memory.json');
      const store = readJsonFile(fp, {});
      if (args.action === 'list') return { keys: Object.keys(store).sort() };
      const key = String(args.key || '').trim();
      if (!SAFE_ID_RE.test(key)) throw new Error('Invalid memory key');
      if (args.action === 'get') return { key, value: Object.prototype.hasOwnProperty.call(store, key) ? store[key] : null };
      if (args.action === 'set') {
        store[key] = String(args.value || '').slice(0, 16000);
        fs.writeFileSync(fp, JSON.stringify(store, null, 2) + '\n', { mode: 0o600 });
        return { key, saved: true };
      }
      throw new Error(`Unsupported memory action: ${args.action}`);
    }
    case 'sysinfo': {
      return {
        plugin: 'agyos',
        protocolVersion: PROTOCOL_VERSION,
        nodeVersion: process.version,
        pluginRootIsolated: !PLUGIN_DATA.startsWith(PLUGIN_ROOT + path.sep),
        counts: {
          skills: getSkillsIndex().length,
          roles: getRolesIndex().length,
          rules: getRulesIndex().length,
          workflows: getWorkflowsIndex().length,
        },
        hasSkillAssetsArchive: fs.existsSync(path.join(DATA_DIR, 'skills-assets.tar.gz')),
        tools: TOOLS.length,
      };
    }
    case 'pipeline': {
      const goal = String(args.goal || '').trim();
      if (!goal) throw new Error('goal is required');
      const complexity = Math.min(5, Math.max(1, Number(args.complexity) || 3));
      const fastPath = complexity <= 2;
      const gates = fastPath ? ['IMPLEMENT', 'VERIFY'] : ['UNDERSTAND', 'ANALYZE', 'PLAN', 'IMPLEMENT', 'VERIFY'];
      const roleHit = scoreEntries(getRolesIndex(), goal, ['id', 'title', 'dept', 'pod', 'mandate'])[0];
      const skillHit = scoreEntries(getSkillsIndex(), goal, ['n', 'r', 'd'])[0];
      return {
        goal,
        complexity,
        mode: fastPath ? 'fast-path' : 'full-sop',
        gates,
        steps: ['Think', 'Plan', 'Build', 'Review', 'Test', 'Ship', 'Reflect'],
        lead_pod: roleHit ? roleHit.item.pod : 'pod-build',
        lead_role: roleHit ? roleHit.item.id : 'role-staff-engineer',
        primary_skill: skillHit ? skillHit.item.n : null,
      };
    }
    case 'workspace_state': {
      const action = args.action || 'status';
      const cpDir = safeStatePath('checkpoints');
      const checkpoints = fs.existsSync(cpDir)
        ? fs.readdirSync(cpDir).filter((f) => f.endsWith('.json')).sort()
        : [];
      if (action === 'checkpoints') return { checkpoints, storage: PLUGIN_DATA };
      const st = readJsonFile(safeStatePath('state.json'), {
        gate: 'UNDERSTAND',
        milestone: 'unset',
        iteration: 0,
        revision: 0,
      });
      return {
        ...st,
        sqliteExists: fs.existsSync(safeStatePath('workspace-state.db')),
        checkpointsCount: checkpoints.length,
        storage: PLUGIN_DATA,
      };
    }
    default:
      throw new Error(`Unknown tool: ${name}`);
  }
}

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + '\n');
}

function handleMessage(rawLine) {
  if (Buffer.byteLength(rawLine, 'utf8') > MAX_LINE_BYTES) {
    send({ jsonrpc: '2.0', id: null, error: { code: -32600, message: 'Message exceeds 1 MiB limit' } });
    return;
  }
  let req;
  try {
    req = JSON.parse(rawLine);
  } catch {
    send({ jsonrpc: '2.0', id: null, error: { code: -32700, message: 'Invalid JSON' } });
    return;
  }
  const { id, method, params } = req || {};
  if (method === 'initialize') {
    send({
      jsonrpc: '2.0',
      id,
      result: {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: { tools: {} },
        serverInfo: { name: 'agyos', version: '4.0.0' },
      },
    });
    return;
  }
  if (method === 'notifications/initialized') return;
  if (method === 'ping') {
    send({ jsonrpc: '2.0', id, result: {} });
    return;
  }
  if (method === 'tools/list') {
    send({ jsonrpc: '2.0', id, result: { tools: TOOLS } });
    return;
  }
  if (method === 'tools/call') {
    try {
      const payload = handleToolCall(params && params.name, (params && params.arguments) || {});
      send({
        jsonrpc: '2.0',
        id,
        result: {
          content: [{ type: 'text', text: JSON.stringify(payload, null, 2) }],
          isError: false,
        },
      });
    } catch (err) {
      send({
        jsonrpc: '2.0',
        id,
        result: {
          content: [{ type: 'text', text: JSON.stringify({ error: err.message }) }],
          isError: true,
        },
      });
    }
    return;
  }
  if (id !== undefined) {
    send({ jsonrpc: '2.0', id, error: { code: -32601, message: `Method not found: ${method}` } });
  }
}

if (require.main === module) {
  const rl = readline.createInterface({ input: process.stdin, terminal: false });
  rl.on('line', (line) => {
    const trimmed = line.trim();
    if (trimmed) handleMessage(trimmed);
  });
}

module.exports = { handleToolCall, TOOLS, scoreEntries };
