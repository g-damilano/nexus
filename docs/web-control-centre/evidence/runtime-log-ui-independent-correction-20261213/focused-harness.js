// Focused LOG-Q correction retest — coordinator's two material checks (2026-12-13).
// Offline only: stub DOM, no browser, no sockets, no network, no real credentials.
// Loads the FULL corrected candidate app.js in a vm context; assertions are
// independent of the producer correction harness and of the sealed reviewer harness.
//
// F1: deterministic backend response A -> B. Required: the export download must
//     serialize the ACTUAL successful export response (B), never the stored
//     displayed result (A). Assert download == B.
// F2: a REAL input event on a query control while a query is pending (deferred
//     response) must not silently let the old-controls response re-enable
//     current-export without honest invalidation/stale marking.
// F3: same window during an in-flight export POST.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs (same pattern as the sealed harness; independent file) ---------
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
function fetchCallsFor(p) { return fetchCalls.filter((c) => c.path === p); }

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
  record, okResponse, fetchCallsFor, downloads, fetchCalls, fetchQueue, defaultQueryResult, results,
});

vm.runInContext(appSrc, context, { filename: "app.js" });
nodeFor("runtime-log-limit").value = "64"; // mirror index.html initial value

const testSrc = `(async () => {
  await new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  session = "stub-session"; csrf = "stub-csrf";

  // ---- F1: deterministic backend response A -> B --------------------------
  // Baseline successful query returns response A (retrieved_count 3).
  const A = defaultQueryResult({ retrieved_count: 3, matched_count: 3, returned_count: 3 });
  fetchQueue.push(() => okResponse(A));
  await runRuntimeLogQuery();
  const storedA = runtimeLogFresh && runtimeLogFresh.result;
  record("F1-pre stored-result-is-A", storedA && storedA.retrieved_count === 3,
    "stored retrieved=" + (storedA && storedA.retrieved_count));

  // The export POST now returns a DIFFERENT, actual response B (retrieved_count 5),
  // as a real backend would when the snapshot advanced between the two requests.
  const B = defaultQueryResult({ retrieved_count: 5, matched_count: 5, returned_count: 5 });
  fetchQueue.push(() => okResponse(B));
  downloads.length = 0;
  const pExp = node("runtime-log-export").handlers.click();
  await pExp;
  const expCall = fetchCallsFor("/api/runtime-logs/query").slice(-1)[0];
  record("F1a export-post-is-stored-body-plus-export-true",
    expCall && expCall.body.export === true && expCall.body.limit === 64 &&
    JSON.stringify(Object.keys(expCall.body).sort()) === JSON.stringify(["export", "from_utc", "limit", "severity", "to_utc"]),
    "export call body: " + JSON.stringify(expCall && expCall.body));
  record("F1b DOWNLOAD-IS-ACTUAL-EXPORT-RESPONSE-B",
    downloads.length === 1 && downloads[0].json === JSON.stringify(B),
    "downloads=" + downloads.length +
    "; downloaded retrieved=" + (downloads[0] ? JSON.parse(downloads[0].json).retrieved_count : "none") +
    " (required: 5 = response B; candidate architecture: download the actual export response)");
  record("F1c download-is-not-stored-A",
    downloads.length === 1 && downloads[0].json !== JSON.stringify(A),
    "downloaded==A means the POST response was discarded and prior data re-delivered as the export");
  record("F1d status-accuracy",
    !/Exported as/.test(node("runtime-log-status").textContent) ||
    (downloads.length === 1 && downloads[0].json === JSON.stringify(B)),
    "status='" + node("runtime-log-status").textContent + "'");

  // ---- F2: real input event while a query is pending ----------------------
  // Start a new deferred query (controls still show limit 64; fresh=A bound).
  let resolveLate;
  const lateGate = new Promise((r) => { resolveLate = r; });
  const C = defaultQueryResult({ retrieved_count: 8, matched_count: 8, returned_count: 8 });
  fetchQueue.push(() => lateGate.then(() => okResponse(C)));
  const pLate = runRuntimeLogQuery();
  // Operator edits Limit DURING the pending query and dispatches the real input event.
  node("runtime-log-limit").value = "32";
  node("runtime-log-limit").handlers.input();
  const invalidatedDuringPending =
    runtimeLogFresh === null || /Controls changed/.test(node("runtime-log-status").textContent);
  record("F2a input-event-during-pending-invalidates-or-marks",
    invalidatedDuringPending,
    "silent-loss check: fresh=" + (runtimeLogFresh ? "kept(generation " + runtimeLogFresh.generation + ")" : "null") +
    "; status='" + node("runtime-log-status").textContent + "'; exportDisabled=" + node("runtime-log-export").disabled +
    " (listener at the input binding returns during pending: no invalidation, no marking)");
  // Resolve the old-controls response; check it does not WRONGLY re-enable export.
  resolveLate();
  await pLate;
  const reEnabled = node("runtime-log-export").disabled === false;
  const controlsDiverge = node("runtime-log-limit").value === "32" && runtimeLogFresh && runtimeLogFresh.body.limit === 64;
  record("F2b old-controls-response-must-not-wrongly-re-enable-current-export",
    !(reEnabled && controlsDiverge) || /Controls changed|stale/i.test(node("runtime-log-status").textContent),
    "reEnabled=" + reEnabled + "; storedBodyLimit=" + (runtimeLogFresh && runtimeLogFresh.body.limit) +
    "; controlsLimit=" + node("runtime-log-limit").value +
    "; status='" + node("runtime-log-status").textContent + "'");
  if (reEnabled && controlsDiverge) {
    // exact failure evidence: what would the export now carry?
    fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 9 })));
    downloads.length = 0;
    await node("runtime-log-export").handlers.click();
    const call = fetchCallsFor("/api/runtime-logs/query").slice(-1)[0];
    record("F2c export-after-divergent-input-carries-stale-controls-query",
      false,
      "export POST limit=" + (call && call.body.limit) + " while controls show " + node("runtime-log-limit").value +
      "; download retrieved=" + (downloads[0] ? JSON.parse(downloads[0].json).retrieved_count : "none") +
      "; status='" + node("runtime-log-status").textContent + "'");
  }

  // ---- F3: real input event while an EXPORT is pending --------------------
  node("runtime-log-limit").value = "64";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 10 })));
  await runRuntimeLogQuery();
  let resolveExp;
  const expGate = new Promise((r) => { resolveExp = r; });
  const D = defaultQueryResult({ retrieved_count: 12, matched_count: 12, returned_count: 12 });
  fetchQueue.push(() => expGate.then(() => okResponse(D)));
  const pExport = node("runtime-log-export").handlers.click();
  node("runtime-log-limit").value = "16";
  node("runtime-log-limit").handlers.input(); // real input event mid-export
  resolveExp();
  await pExport;
  record("F3a input-event-during-export-pending-no-silent-invalidation",
    !(node("runtime-log-limit").value === "16" && runtimeLogFresh && runtimeLogFresh.body.limit === 64 &&
      node("runtime-log-export").disabled === false && !/Controls changed|stale/i.test(node("runtime-log-status").textContent)),
    "storedBodyLimit=" + (runtimeLogFresh && runtimeLogFresh.body.limit) + "; controlsLimit=" + node("runtime-log-limit").value +
    "; reEnabled=" + (node("runtime-log-export").disabled === false) +
    "; status='" + node("runtime-log-status").textContent + "'");
  record("F3b export-download-is-actual-export-response-D",
    downloads.length >= 1 && downloads[downloads.length - 1].json === JSON.stringify(D),
    "last download retrieved=" + (downloads.length ? JSON.parse(downloads[downloads.length - 1].json).retrieved_count : "none") +
    " (required: 12 = response D)");

  globalThis.__defects = results.filter((r) => r.verdict === "DEFECT").length;
})().catch((e) => { console.error("HARNESS-ERROR", e && e.stack); globalThis.__harnessError = true; });`;

const runPromise = vm.runInContext(testSrc, context, { filename: "focused-tests.js" });

(async () => {
  await runPromise;
  let defects = 0;
  for (const r of results) {
    if (r.verdict === "DEFECT") defects += 1;
    console.log(`${r.verdict}  ${r.name}${r.detail ? " — " + r.detail : ""}`);
  }
  console.log(`SUMMARY checks=${results.length} defects=${defects} harnessError=${Boolean(context.__harnessError)}`);
  process.exitCode = (defects > 0 || context.__harnessError) ? 1 : 0;
})();