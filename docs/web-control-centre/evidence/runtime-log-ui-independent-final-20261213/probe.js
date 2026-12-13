// Minimal final probe (2026-12-13): ONE scenario, coordinator-directed.
// Real input event on a query control while an export POST is in flight;
// assert whether the outdated export response is still downloaded.
// Offline only: stub DOM, no browser, no sockets, no network.
// Precondition of the download guard is PROVED (generation bumped by the
// listener) before the download assertion is read — not assumed.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs (same offline pattern as the sealed/focused harnesses) ---------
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
  record, okResponse, downloads, fetchCalls, fetchQueue, defaultQueryResult, results,
});

vm.runInContext(appSrc, context, { filename: "app.js" });
nodeFor("runtime-log-limit").value = "64"; // mirror index.html initial value

const testSrc = `(async () => {
  await new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  session = "stub-session"; csrf = "stub-csrf";

  // Baseline query succeeds with response A (retrieved 3, marker A).
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, marker: "QUERY_A" })));
  node("runtime-log-run").handlers.click();
  await new Promise((r) => setImmediate(r));
  const genAfterQuery = runtimeLogGeneration;
  const freshAfterQuery = runtimeLogFresh !== null;

  // Export click -> deferred export POST (response B will resolve later).
  let resolveExport;
  const exportGate = new Promise((res) => { resolveExport = res; });
  fetchQueue.push(() => exportGate.then(() => okResponse(defaultQueryResult({ retrieved_count: 5, marker: "EXPORT_B" }))));  node("runtime-log-export").handlers.click();
  await new Promise((r) => setImmediate(r));
  const pendingDuringExport = runtimeLogPending;
  const exportCall = fetchCalls.filter((c) => c.body && c.body.export === true).pop();

  // PRECONDITION PROOF: a REAL input event (the app's own registered listener
  // invoked on the control — not merely a programmatic value change) fires
  // while the export POST is in flight. Limit 64 -> 32.
  node("runtime-log-limit").value = "32";
  node("runtime-log-limit").handlers.input();
  const genAfterInput = runtimeLogGeneration;
  const freshAfterInput = runtimeLogFresh !== null;
  const exportDisabledAfterInput = node("runtime-log-export").disabled;

  // The in-flight export POST now succeeds with the actual response B.
  resolveExport();
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const downloaded = downloads.length;
  const downloadedMarker = downloaded ? JSON.parse(downloads[0].json).marker : null;
  const downloadedRetrieved = downloaded ? JSON.parse(downloads[0].json).retrieved_count : null;
  const statusText = node("runtime-log-status").textContent;

  record("P1-pre preconditions", freshAfterQuery && pendingDuringExport && exportCall &&
    genAfterInput === genAfterQuery + 1 && freshAfterInput === false && exportDisabledAfterInput === true,
    "freshAfterQuery=" + freshAfterQuery + "; pendingDuringExport=" + pendingDuringExport +
    "; exportBodyLimit=" + (exportCall ? exportCall.body.limit : "?") +
    "; generation " + genAfterQuery + "->" + genAfterInput + " (listener bump PROVED)" +
    "; freshCleared=" + (freshAfterInput === false) + "; exportDisabled=" + exportDisabledAfterInput);

  // CORE: the prior fixed decision is NO OUTDATED DOWNLOAD. The real input
  // event proved generation divergence; the export response describes the
  // old-controls query (limit 64) while controls show 32. It must NOT be
  // downloaded.
  record("P2-no-outdated-download-after-real-input-during-export",
    downloaded === 0,
    "downloads=" + downloaded + (downloaded ? "; downloaded marker=" + downloadedMarker +
      " retrieved=" + downloadedRetrieved + " filename=" + downloads[0].filename : "") +
    "; status='" + statusText + "'");

  // Provenance honesty: whatever was delivered must be labelled as the
  // outdated-controls response, never as "the displayed query".
  if (downloaded > 0) {
    record("P3-label-honesty", false,
      "delivered file is the outdated-controls export response but status claims: '" + statusText + "'");
  }

  const defectCount = results.filter((r) => r.verdict === "DEFECT").length;
  console.log("");
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "— " + r.detail : "");
  console.log("SUMMARY checks=" + results.length + " defects=" + defectCount + " harnessError=false");
  return defectCount;
})()`;

vm.runInContext(testSrc, context, { filename: "probe-scenario.js" }).then((defects) => {
  process.exitCode = defects > 0 ? 1 : 0;
}).catch((err) => {
  console.log("HARNESS-ERROR", err && err.stack ? err.stack : String(err));
  process.exitCode = 2;
});