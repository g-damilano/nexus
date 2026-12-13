// Approved temp extension (2026-12-13) — narrow generation-guard retest support.
// ONE file, bounded scenarios, independent of the producer's G1–G4 harness
// (producer evidence is custody-verified only; NOT an independent execution
// claim). Offline only: stub DOM, no browser, no sockets, no network.
//
// E1 (G2 window): deferred QUERY + REAL registered input event -> late SUCCESS
//   response must be ignored (no download, no render, no store, no
//   "Query completed"), pending cleanup observed.
// E2 (late-error status, query window): deferred QUERY + real input + late 503
//   -> status NOT overwritten by the late error; downloads 0; cleanup.
// E3 (late-error + cleanup, export window): export pending + real input +
//   late 503 -> status preserved, downloads 0, pending/owner cleaned.
// E4 (mandatory critical): result A -> B export with controls UNCHANGED ->
//   downloads == 1 and downloaded == B (distinct marker), fresh identity
//   updated to the actual response.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs (same offline pattern as sealed/focused/probe harnesses) -------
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
async function fetchStub(url, opts) {
  fetchCalls.push({ path: url, method: opts && opts.method, body: opts && opts.body ? JSON.parse(opts.body) : undefined });
  if (fetchQueue.length) return fetchQueue.shift()();
  return { status: 200, ok: true, text: async () => JSON.stringify(defaultQueryResult()) };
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
const results = [];
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "DEFECT", detail: detail || "" }); }
function okResponse(result) { return { status: 200, ok: true, text: async () => JSON.stringify(result) }; }
function err503() { return { status: 503, ok: false, text: async () => "service unavailable" }; }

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
  navigator: { clipboard: { writeText: async () => {} } },
  TextEncoder, TextDecoder,
  record, okResponse, err503, downloads, fetchCalls, fetchQueue, defaultQueryResult, results,
});

vm.runInContext(appSrc, context, { filename: "app.js" });
nodeFor("runtime-log-limit").value = "64"; // mirror index.html initial value

const testSrc = `(async () => {
  await new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  session = "stub-session"; csrf = "stub-csrf";
  const settle = async () => { await new Promise((r) => setImmediate(r)); await new Promise((r) => setImmediate(r)); };
  const status = () => node("runtime-log-status").textContent;
  const cleanupOk = () => runtimeLogPending === false && runtimeLogRequestOwner === null &&
    node("runtime-log-run").disabled === false && node("runtime-log-export").disabled === true &&
    runtimeLogFresh === null;

  // ---- E1 (G2 window): deferred QUERY + real input; late SUCCESS ignored ----
  downloads.length = 0;
  let r1; const g1 = new Promise((res) => { r1 = res; });
  fetchQueue.push(() => g1.then(() => okResponse(defaultQueryResult({ retrieved_count: 9, marker: "QUERY_LATE" }))));
  node("runtime-log-run").handlers.click();
  await settle();
  const genE1 = runtimeLogGeneration;
  node("runtime-log-limit").value = "32";
  node("runtime-log-limit").handlers.input(); // REAL registered input event
  const bumpedE1 = runtimeLogGeneration === genE1 + 1 && runtimeLogFresh === null &&
    node("runtime-log-export").disabled === true;
  r1();
  await settle();
  record("E1-g2-deferred-query-real-input-late-success-ignored",
    bumpedE1 && downloads.length === 0 && runtimeLogFresh === null &&
    node("runtime-log-evidence").childElementCount === 0 && node("runtime-log-evidence").hidden === true &&
    !/Query completed/.test(status()) && cleanupOk(),
    "gen bump proved=" + bumpedE1 + "; downloads=" + downloads.length +
    "; fresh=" + runtimeLogFresh + "; evidence children=" + node("runtime-log-evidence").childElementCount +
    " hidden=" + node("runtime-log-evidence").hidden + "; status='" + status() + "'; cleanup=" + cleanupOk());

  // ---- E2: late 503 during QUERY pending after real input; status kept ----
  downloads.length = 0;
  let r2; const g2 = new Promise((res) => { r2 = res; });
  fetchQueue.push(() => g2.then(() => err503()));
  node("runtime-log-run").handlers.click();
  await settle();
  const genE2 = runtimeLogGeneration;
  node("runtime-log-limit").value = "16";
  node("runtime-log-limit").handlers.input();
  const bumpedE2 = runtimeLogGeneration === genE2 + 1;
  const statusBefore = status();
  r2();
  await settle();
  record("E2-late-503-query-window-status-not-overwritten",
    bumpedE2 && status() === statusBefore && downloads.length === 0 && cleanupOk(),
    "bump proved=" + bumpedE2 + "; status kept='" + status() + "' (was '" + statusBefore +
    "'); downloads=" + downloads.length + "; cleanup=" + cleanupOk());

  // ---- E3: late 503 during EXPORT pending after real input; cleanup ----
  downloads.length = 0;
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, marker: "QUERY_E3" })));
  node("runtime-log-run").handlers.click();
  await settle();
  const freshE3 = runtimeLogFresh !== null && runtimeLogFresh.generation === runtimeLogGeneration;
  let r3; const g3 = new Promise((res) => { r3 = res; });
  fetchQueue.push(() => g3.then(() => err503()));
  node("runtime-log-export").handlers.click();
  await settle();
  const genE3 = runtimeLogGeneration;
  node("runtime-log-limit").value = "8";
  node("runtime-log-limit").handlers.input();
  const bumpedE3 = runtimeLogGeneration === genE3 + 1;
  const statusBefore3 = status();
  r3();
  await settle();
  record("E3-late-503-export-window-cleanup-and-status-kept",
    freshE3 && bumpedE3 && status() === statusBefore3 && downloads.length === 0 &&
    runtimeLogPending === false && runtimeLogRequestOwner === null &&
    node("runtime-log-run").disabled === false && node("runtime-log-export").disabled === true,
    "freshE3=" + freshE3 + "; bump proved=" + bumpedE3 + "; status kept='" + status() +
    "'; downloads=" + downloads.length + "; pending=" + runtimeLogPending +
    "; owner=" + runtimeLogRequestOwner + "; runDisabled=" + node("runtime-log-run").disabled +
    "; exportDisabled=" + node("runtime-log-export").disabled);

  // ---- E4 (mandatory critical): A -> B export, controls UNCHANGED ----
  downloads.length = 0;
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, marker: "QUERY_A" })));
  node("runtime-log-run").handlers.click(); // controls stay 8; no input event
  await settle();
  const freshE4 = runtimeLogFresh !== null && runtimeLogFresh.generation === runtimeLogGeneration;
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 5, marker: "EXPORT_B" })));
  node("runtime-log-export").handlers.click();
  await settle();
  const lastExport = fetchCalls.filter((c) => c.body && c.body.export === true).pop();
  const dl = downloads.length ? JSON.parse(downloads[downloads.length - 1].json) : null;
  record("E4-a-b-export-controls-unchanged-downloads-actual-B",
    freshE4 && downloads.length === 1 && dl && dl.marker === "EXPORT_B" && dl.retrieved_count === 5 &&
    lastExport && lastExport.body.limit === 8 && lastExport.body.export === true &&
    runtimeLogFresh && runtimeLogFresh.result && runtimeLogFresh.result.marker === "EXPORT_B" &&
    /Exported as/.test(status()),
    "freshE4=" + freshE4 + "; downloads=" + downloads.length +
    "; downloaded marker=" + (dl ? dl.marker : "none") + " retrieved=" + (dl ? dl.retrieved_count : "-") +
    "; exportBodyLimit=" + (lastExport ? lastExport.body.limit : "-") +
    "; fresh.result.marker=" + (runtimeLogFresh && runtimeLogFresh.result ? runtimeLogFresh.result.marker : "-") +
    "; status='" + status() + "'");

  const defects = results.filter((r) => r.verdict === "DEFECT").length;
  record("SUMMARY", defects === 0, results.length + " checks, " + defects + " defects");
  return defects;
})()`;

vm.runInContext(testSrc, context, { filename: "extension.js" }).then((defects) => {
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "— " + r.detail : "");
  process.exitCode = defects > 0 ? 1 : 0;
});