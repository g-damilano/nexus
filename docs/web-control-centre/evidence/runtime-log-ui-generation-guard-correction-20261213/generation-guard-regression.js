// LOG-Q generation-guard regression (2026-12-13) — source-owned, new evidence.
// Standing decision under test: a REAL registered input event on a query
// control while a request is pending invalidates relevance (generation
// bump); the in-flight response must NOT be downloaded (export window) or
// rendered/stored (query window). A stale-labelled file is NOT equivalent.
// Offline only: stub DOM in a vm context, no browser, no sockets, no network.
// Loads the FULL app.js so real listener/api/downloadJson wiring executes.
// Download counts are asserted directly (no conditional-pass inference).
const fs = require("fs");
const vm = require("vm");

const appSrc = fs.readFileSync(process.argv[2], "utf8");

// ---- stubs (same offline family as the reviewer harnesses, written here) ----
const nodes = new Map();
function makeNode(id) {
  return {
    id, value: "", disabled: false, hidden: true, checked: false, open: false,
    textContent: "", className: "", childElementCount: 0, children: [],
    handlers: {},
    classList: { add() {}, remove() {}, toggle() {}, contains() { return false; } },
    addEventListener(type, handler) { this.handlers[type] = handler; },
    removeEventListener() {},
    replaceChildren() { this.children = []; this.childElementCount = 0; },
    append(...kids) { this.children.push(...kids); this.childElementCount += kids.length; },
    setAttribute() {}, removeAttribute() {}, focus() {}, reset() {}, close() {},
    scrollIntoView() {}, dataset: {}, style: {},
  };
}
function nodeFor(id) {
  if (!nodes.has(id)) nodes.set(id, makeNode(id));
  return nodes.get(id);
}

const downloads = [];
const blobStore = new Map();
const fetchCalls = [];
let fetchQueue = [];
const storageMaps = { local: new Map(), session: new Map() };
function storageStub(map) {
  return {
    _map: map,
    getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => { map.set(k, String(v)); },
    removeItem: (k) => { map.delete(k); },
  };
}
const documentStub = {
  body: makeNode("__body"),
  getElementById: (id) => nodeFor(id),
  createElement: (tag) => {
    const n = makeNode(`<${tag}>`);
    n.tagName = tag;
    n.click = () => {
      if (typeof n.href === "string" && n.href.startsWith("blob:") && blobStore.has(n.href.slice(5))) {
        downloads.push({ filename: n.download, json: blobStore.get(n.href.slice(5)).json });
      }
    };
    n.remove = () => {};
    return n;
  },
  createTextNode: (text) => ({ text }),
  querySelectorAll: () => [],
};
class BlobStub {
  constructor(parts) {
    this.json = parts.map((p) => String(p)).join("");
    this.id = `b${blobStore.size}`;
    blobStore.set(this.id, this);
  }
}
class URLStub {
  static createObjectURL(blob) { return `blob:${blob.id}`; }
  static revokeObjectURL() {}
}
function defaultQueryResult(overrides) {
  return Object.assign({
    contract: "nexus.runtime-log-query/1",
    rows: [],
    query: { from_utc: null, to_utc: null, severity: "error", limit: 64 },
    query_coverage: "retrieved_snapshot64_only_not_complete_window_or_history",
    retrieved_count: 0, matched_count: 0, returned_count: 0, query_truncated: 0,
    source_snapshot: {
      coverage: "connection_executor_attempt_failure_only",
      retention: "volatile_attach_window_not_continuous_or_durable_audit",
      truncated: 0, oldest_sequence: null, latest_sequence: null,
      evicted: 0, discarded_on_attach: 0, rejected: 0, ignored: 0,
      attach_generation: 1, capacity: 256, snapshot_limit: 64,
    },
  }, overrides || {});
}
async function fetchStub(url, opts) {
  fetchCalls.push({ path: url, method: opts && opts.method, body: opts && opts.body ? JSON.parse(opts.body) : undefined });
  if (fetchQueue.length) return fetchQueue.shift()();
  return { status: 200, ok: true, text: async () => JSON.stringify(defaultQueryResult()) };
}
const results = [];
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "DEFECT", detail: detail || "" }); }
function okResponse(result) { return { status: 200, ok: true, text: async () => JSON.stringify(result) }; }
const tick = () => new Promise((r) => setImmediate(r));

const context = vm.createContext({
  console,
  document: documentStub,
  window: { addEventListener() {} },
  localStorage: storageStub(storageMaps.local),
  sessionStorage: storageStub(storageMaps.session),
  fetch: fetchStub,
  Blob: BlobStub,
  URL: URLStub,
  performance: { now: () => Date.now() },
  setTimeout: () => 0,
  clearTimeout: () => {},
  setImmediate: (fn) => setImmediate(fn),
  TextEncoder, TextDecoder,
  downloads, fetchCalls, fetchQueue, defaultQueryResult, okResponse, record, results,
  tick,
  node: (id) => nodeFor(id),
});

vm.runInContext(appSrc, context, { filename: "app.js" });

const testSrc = `(async () => {
  await tick();
  session = "stub-session"; csrf = "stub-csrf";
  node("runtime-log-limit").value = "64";

  // ---- Scenario 1: REAL input event during a DEFERRED EXPORT -------------
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, marker: "QUERY_A" })));
  node("runtime-log-run").handlers.click();
  await tick(); await tick();
  const freshBefore = runtimeLogFresh !== null;

  let resolveExport;
  const exportGate = new Promise((res) => { resolveExport = res; });
  fetchQueue.push(() => exportGate.then(() => okResponse(defaultQueryResult({ retrieved_count: 5, marker: "EXPORT_B" }))));
  const pExport = node("runtime-log-export").handlers.click();
  await tick(); await tick();
  const pendingDuringExport = runtimeLogPending === true;

  // The REAL registered input listener fires (limit 64 -> 32).
  const genBefore = runtimeLogGeneration;
  node("runtime-log-limit").value = "32";
  node("runtime-log-limit").handlers.input();
  const genAfter = runtimeLogGeneration;

  resolveExport();
  await pExport;
  await tick();

  record("G1 download-count-zero-after-real-input-during-deferred-export",
    downloads.length === 0 && freshBefore && pendingDuringExport && genAfter === genBefore + 1,
    "downloads=" + downloads.length +
    (downloads.length ? "; marker=" + JSON.parse(downloads[0].json).marker : "") +
    "; generation " + genBefore + "->" + genAfter +
    "; status='" + node("runtime-log-status").textContent + "'");
  record("G1b no-stale-enable-or-display-after-diverged-export",
    runtimeLogFresh === null && node("runtime-log-export").disabled === true
    && node("runtime-log-run").disabled === false && runtimeLogPending === false
    && runtimeLogRequestOwner === null
    && /Controls changed/.test(node("runtime-log-status").textContent),
    "fresh=" + (runtimeLogFresh === null ? "null" : "kept") +
    "; exportDisabled=" + node("runtime-log-export").disabled +
    "; runDisabled=" + node("runtime-log-run").disabled +
    "; pending=" + runtimeLogPending + "; owner=" + runtimeLogRequestOwner);

  // ---- Scenario 2: REAL input event during a DEFERRED QUERY --------------
  node("runtime-log-limit").value = "64";
  let resolveQuery;
  const queryGate = new Promise((res) => { resolveQuery = res; });
  fetchQueue.push(() => queryGate.then(() => okResponse(defaultQueryResult({ retrieved_count: 10, marker: "QUERY_C" }))));
  const pQuery = node("runtime-log-run").handlers.click();
  await tick(); await tick();
  const pendingDuringQuery = runtimeLogPending === true;

  node("runtime-log-limit").value = "16";
  node("runtime-log-limit").handlers.input();
  // Evidence keeps the PREVIOUS successful query's display (existing verified
  // behavior); what must be proved is that the stale response is NOT rendered
  // into it and does not become fresh.
  const evidenceBefore = node("runtime-log-evidence").childElementCount;

  resolveQuery();
  await pQuery;
  await tick();

  record("G2 download-count-zero-and-stale-query-ignored-after-real-input-during-deferred-query",
    downloads.length === 0 && pendingDuringQuery
    && runtimeLogFresh === null
    && node("runtime-log-evidence").childElementCount === evidenceBefore
    && node("runtime-log-export").disabled === true
    && node("runtime-log-run").disabled === false && runtimeLogPending === false
    && runtimeLogRequestOwner === null
    && /Controls changed/.test(node("runtime-log-status").textContent)
    && !/Query completed/.test(node("runtime-log-status").textContent),
    "downloads=" + downloads.length + "; fresh=" + (runtimeLogFresh === null ? "null" : "kept") +
    "; evidenceUnchanged=" + (node("runtime-log-evidence").childElementCount === evidenceBefore) +
    "; status='" + node("runtime-log-status").textContent + "'");

  // ---- Scenario 3: late ERROR after control change must not overwrite -----
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, marker: "QUERY_A2" })));
  await runRuntimeLogQuery();
  await tick();
  let rejectExport;
  const errGate = new Promise((_, rej) => { rejectExport = rej; });
  fetchQueue.push(() => errGate.then(() => ({ status: 503, ok: false, text: async () => "unavailable" })));
  const pErr = node("runtime-log-export").handlers.click();
  await tick(); await tick();
  node("runtime-log-limit").value = "32";
  node("runtime-log-limit").handlers.input();
  const statusAfterEdit = node("runtime-log-status").textContent;
  rejectExport();
  await pErr;
  await tick();

  record("G3 late-export-error-does-not-overwrite-control-change-status",
    downloads.length === 0 && node("runtime-log-status").textContent === statusAfterEdit
    && /Controls changed/.test(node("runtime-log-status").textContent)
    && runtimeLogPending === false && node("runtime-log-run").disabled === false
    && node("runtime-log-export").disabled === true && runtimeLogFresh === null,
    "downloads=" + downloads.length + "; status='" + node("runtime-log-status").textContent + "'");

  // ---- Scenario 4: unchanged-controls export still downloads actual B -----
  node("runtime-log-limit").value = "64";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 4, marker: "QUERY_A3" })));
  await runRuntimeLogQuery();
  await tick();
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 6, marker: "EXPORT_D" })));
  downloads.length = 0;
  const pOk = node("runtime-log-export").handlers.click();
  await pOk;
  await tick();

  record("G4 unchanged-controls-export-downloads-actual-response",
    downloads.length === 1 && JSON.parse(downloads[0].json).marker === "EXPORT_D"
    && runtimeLogFresh !== null && runtimeLogFresh.result.retrieved_count === 6
    && node("runtime-log-export").disabled === false
    && /Exported as/.test(node("runtime-log-status").textContent),
    "downloads=" + downloads.length +
    (downloads.length ? "; marker=" + JSON.parse(downloads[0].json).marker : "") +
    "; freshRetrieved=" + (runtimeLogFresh ? runtimeLogFresh.result.retrieved_count : "none"));

  const defectCount = results.filter((r) => r.verdict === "DEFECT").length;
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "— " + r.detail : "");
  console.log("SUMMARY checks=" + results.length + " defects=" + defectCount + " harnessError=false");
  return defectCount;
})()`;

vm.runInContext(testSrc, context, { filename: "regression-tests.js" }).then((defects) => {
  process.exitCode = defects > 0 ? 1 : 0;
}).catch((err) => {
  console.log("HARNESS-ERROR", err && err.stack ? err.stack : String(err));
  process.exitCode = 2;
});