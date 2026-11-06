// Read-only CodeGraph audit. Run: node analyze-codegraph.cjs [workspace root]
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const { DatabaseSync } = require('node:sqlite');
const workspace = path.resolve(process.argv[2] || 'D:/CodexData');
const project = '.chatgpt-projects/g-p-6ac071b07cb88191927555708c8dd823/';
const db = new DatabaseSync(path.join(workspace, '.codegraph/codegraph.db'), { readOnly: true });
const rows = sql => db.prepare(sql).all();
const files = rows('SELECT * FROM files');
const nodes = rows('SELECT * FROM nodes');
const byId = new Map(nodes.map(n => [n.id, n]));
const edges = rows('SELECT * FROM edges');
const short = f => f.startsWith(project) ? f.slice(project.length) : f;
const runtime = f => /^(helpdesk\/backend\/app\/|helpdesk\/frontend\/src\/)/.test(short(f));
const scope = f => {
  const s = short(f);
  if (runtime(f)) return 'runtime';
  for (const name of ['evidence', 'tests', 'scripts', 'backend/migrations']) {
    if (s.startsWith('helpdesk/' + name + '/')) return 'helpdesk/' + name;
  }
  return s.startsWith('helpdesk/') ? 'helpdesk/build-and-smoke' : s.split('/')[0];
};
const sha = b => crypto.createHash('sha256').update(b).digest('hex');
const freshness = files.map(f => {
  const absolute = path.join(workspace, f.path);
  if (!fs.existsSync(absolute)) return { path: short(f.path), state: 'missing' };
  const current = sha(fs.readFileSync(absolute));
  return { path: short(f.path), state: current === f.content_hash ? 'match' : 'changed', indexed_hash: f.content_hash, current_hash: current };
});
const groups = {};
for (const f of files) {
  const s = scope(f.path);
  groups[s] ||= { files: 0, nodes: 0 };
  groups[s].files++; groups[s].nodes += f.node_count;
}
const importMap = new Map();
for (const e of edges.filter(e => e.kind === 'imports')) {
  const a = byId.get(e.source), b = byId.get(e.target);
  if (!a || !b || !runtime(a.file_path) || !runtime(b.file_path) || a.file_path === b.file_path) continue;
  const key = a.file_path + '\n' + b.file_path;
  if (!importMap.has(key)) importMap.set(key, { from: short(a.file_path), to: short(b.file_path) });
}
const imports = [...importMap.values()];
const graph = new Map();
for (const i of imports) { if (!graph.has(i.from)) graph.set(i.from, new Set()); graph.get(i.from).add(i.to); }
// Tarjan strongly connected components for only resolved runtime import edges.
let counter = 0;
const indices = new Map(), low = new Map(), stack = [], onStack = new Set(), cycles = [];
function visit(v) {
  indices.set(v, counter); low.set(v, counter++); stack.push(v); onStack.add(v);
  for (const w of graph.get(v) || []) {
    if (!indices.has(w)) { visit(w); low.set(v, Math.min(low.get(v), low.get(w))); }
    else if (onStack.has(w)) low.set(v, Math.min(low.get(v), indices.get(w)));
  }
  if (low.get(v) === indices.get(v)) {
    const component = []; let w;
    do { w = stack.pop(); onStack.delete(w); component.push(w); } while (w !== v);
    if (component.length > 1) cycles.push(component);
  }
}
for (const v of graph.keys()) if (!indices.has(v)) visit(v);
function walk(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap(e => {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) return e.name === '__pycache__' ? [] : walk(p);
    return /\.(py|ts|tsx|mjs)$/.test(e.name) ? [p] : [];
  });
}
const actualRuntime = ['helpdesk/backend/app', 'helpdesk/frontend/src'].flatMap(s => walk(path.join(workspace, project, s)));
const indexedPaths = new Set(files.map(f => f.path));
const runtimeInventory = actualRuntime.map(p => {
  const relative = path.relative(workspace, p).replaceAll('\\', '/');
  const text = fs.readFileSync(p, 'utf8');
  return { path: short(relative), lines: text.split(/\r?\n/).length - (text.endsWith('\n') ? 1 : 0), indexed: indexedPaths.has(relative) };
});
const runtimeNodes = nodes.filter(n => runtime(n.file_path));
const counts = items => items.reduce((m, x) => (m[x] = (m[x] || 0) + 1, m), {});
const sourceChecks = { wildcard_imports: [], long_lines: [], routes: [] };
for (const p of actualRuntime) {
  const relative = path.relative(path.join(workspace, project), p).replaceAll('\\', '/');
  const lines = fs.readFileSync(p, 'utf8').split(/\r?\n/);
  lines.forEach((s, index) => {
    if (/^from .+ import \*/.test(s)) sourceChecks.wildcard_imports.push({ path: relative, line: index + 1, text: s });
    if (s.length > 120) sourceChecks.long_lines.push({ path: relative, line: index + 1, length: s.length });
    const route = s.match(/@(?:r|router|app)\.(get|post|put|patch|delete)\(['"]([^'"]+)/);
    if (route) sourceChecks.routes.push({ path: relative, line: index + 1, method: route[1].toUpperCase(), route: route[2] });
  });
}
const modelText = fs.readFileSync(path.join(workspace, project, 'helpdesk/backend/app/models/__init__.py'), 'utf8');
sourceChecks.table_names = [...modelText.matchAll(/(?:^|\n)\w+\s*=\s*table\('([^']+)'/g)].map(m => m[1]);
const historicalPath = 'helpdesk/evidence/2026-11-06/P4-review-01/pytest-native.xml';
const xml = fs.readFileSync(path.join(workspace, project, historicalPath), 'utf8');
sourceChecks.historical_junit = { path: historicalPath, suite_attributes: xml.match(/<testsuite\s+[^>]+>/)?.[0], testcase_count: [...xml.matchAll(/<testcase\s/g)].length };
const metrics = {
  collected_at: new Date().toISOString(), database: '.codegraph/codegraph.db', access: 'SQLite readOnly; no CodeGraph MCP tool exposed',
  metadata: rows('SELECT * FROM project_metadata'),
  totals: { files: files.length, nodes: nodes.length, edges: edges.length },
  scope_counts: groups, freshness_counts: counts(freshness.map(f => f.state)),
  freshness, parse_errors: files.filter(f => f.errors && f.errors !== '[]'),
  unresolved_statuses: rows('SELECT language,status,count(*) total FROM unresolved_refs GROUP BY language,status'),
  runtime: { actual_files: actualRuntime.length, indexed_files: files.filter(f => runtime(f.path)).length,
    nodes: runtimeNodes.length, node_kinds: counts(runtimeNodes.map(n => n.kind)),
    resolved_import_file_pairs: imports.length, import_cycles: cycles,
    missing_from_index: runtimeInventory.filter(f => !f.indexed), inventory: runtimeInventory },
  source_crosscheck: sourceChecks,
  resolved_runtime_imports: imports,
  runtime_call_edges: edges.filter(e => e.kind === 'calls').flatMap(e => {
    const a = byId.get(e.source), b = byId.get(e.target);
    return a && b && runtime(a.file_path) && runtime(b.file_path)
      ? [{ from: short(a.file_path) + ':' + a.name, to: short(b.file_path) + ':' + b.name, line: e.line, metadata: e.metadata }] : [];
  }),
  runtime_symbols: runtimeNodes.filter(n => ['function', 'class', 'method'].includes(n.kind)).map(n => ({ path: short(n.file_path), kind: n.kind, name: n.name, start: n.start_line, end: n.end_line })),
  work_symbols: nodes.filter(n => short(n.file_path).startsWith('work/') && ['function','class','method'].includes(n.kind)).map(n => ({ path: short(n.file_path), kind:n.kind, name:n.name, start:n.start_line,end:n.end_line }))
};
db.close();
fs.writeFileSync(path.join(__dirname, 'codegraph-evidence.json'), JSON.stringify(metrics, null, 2) + '\n');
const diagramPaths = [...new Set(imports.flatMap(i => [i.from, i.to]))];
const diagramIds = new Map(diagramPaths.map((p, i) => [p, 'n' + i]));
fs.writeFileSync(path.join(__dirname, 'runtime-dependencies.mmd'), 'flowchart LR\n'
  + diagramPaths.map(p => `  ${diagramIds.get(p)}[${JSON.stringify(p)}]`).join('\n') + '\n'
  + imports.map(i => `  ${diagramIds.get(i.from)} --> ${diagramIds.get(i.to)}`).join('\n') + '\n');
console.log(JSON.stringify({ totals: metrics.totals, groups, freshness: metrics.freshness_counts, runtime: { ...metrics.runtime, inventory: undefined } }, null, 2));
