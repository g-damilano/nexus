// Independent LOG-Q UI validation harness — 2026-12-13.
// Offline only: stub DOM, no browser, no sockets, no network, no real credentials.
// Loads the FULL candidate app.js in a vm context with stubs so the real
// signedOut/api/downloadJson wiring is exercised, not a producer-extracted region.
// Assertions are independent of the producer harness; producer JS claims are not assumed.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs ---------------------------------------------------------------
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

const downloads = [];           // {filename, json}
const blobStore = new Map();
let blobSeq = 0;
const fetchCalls = [];          // {path, method, body}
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
        const rec = blobStore.get(n.href.slice(5));
        downloads.push({ filename: n.download, json: rec.json });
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

// harness-side helpers exposed into the vm context
const results = [];
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "DEFECT", detail: detail || "" }); }
function quality(name, detail) { results.push({ name, verdict: "QUALITY", detail }); }
function deferred() {
  let resolve;
  const promise = new Promise((r) => { resolve = r; });
  return { promise, resolve };
}
function okResponse(result) { return { status: 200, ok: true, text: async () => JSON.stringify(result) }; }
function errResponse(status, body) { return { status, ok: false, text: async () => JSON.stringify(body) }; }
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
  record, quality, deferred, okResponse, errResponse, fetchCallsFor, results,
  downloads, fetchCalls, fetchQueue, defaultQueryResult,
});

vm.runInContext(appSrc, context, { filename: "app.js" });
// mirror index.html's initial Limit value="64" in the stub DOM
nodeFor("runtime-log-limit").value = "64";

// ---- assertions run INSIDE the context so lexical bindings are reachable --
const testSrc = `(async () => {
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));

  const node = (id) => document.getElementById(id);
  const click = (id) => node(id).handlers.click();

  // S1: no automatic query on load (explicit action only)
  record("S1 no-auto-query-on-load", fetchCallsFor("/api/runtime-logs/query").length === 0,
    "query fetches at load: " + fetchCallsFor("/api/runtime-logs/query").length);

  // establish session state (boot leaves session empty)
  session = "stub-session"; csrf = "stub-csrf";

  // S2: successful query renders, enables export, five-key POST
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 3, matched_count: 3, returned_count: 3 })));
  await runRuntimeLogQuery(false);
  const q1 = fetchCallsFor("/api/runtime-logs/query");
  record("S2a one-five-key-POST",
    q1.length === 1 && q1[0].method === "POST" &&
    JSON.stringify(Object.keys(q1[0].body).sort()) === JSON.stringify(["export", "from_utc", "limit", "severity", "to_utc"]) &&
    q1[0].body.severity === "error",
    JSON.stringify(q1[0] && q1[0].body));
  record("S2b export-enabled-after-success", node("runtime-log-export").disabled === false, "");
  record("S2c honest-empty-status", node("runtime-log-status").textContent.includes("not proof of health"),
    node("runtime-log-status").textContent);

  // S3: duplicate prevention while pending
  {
    const before = fetchCallsFor("/api/runtime-logs/query").length;
    let resolveFirst;
    const gate = new Promise((r) => { resolveFirst = r; });
    fetchQueue.push(() => gate.then(okResponse(defaultQueryResult())));
    const p = runRuntimeLogQuery(false);
    await runRuntimeLogQuery(false); // ignored while pending
    resolveFirst();
    await p;
    record("S3 duplicate-prevention", fetchCallsFor("/api/runtime-logs/query").length === 2,
      "total query fetches: " + fetchCallsFor("/api/runtime-logs/query").length + " (expected 2)");
  }

  // S4: server 503 -> fresh cleared, stale wording, no health claim
  fetchQueue.push(errResponse(503, { error: "Runtime log source unavailable.", state: "unavailable", coverage: "connection_executor_attempt_failure_only" }));
  await runRuntimeLogQuery(false);
  record("S4a error-clears-fresh", runtimeLogFresh === null, "fresh=" + runtimeLogFresh);
  record("S4b error-states-stale", /stale/.test(node("runtime-log-status").textContent), node("runtime-log-status").textContent);
  record("S4c error-disables-export", node("runtime-log-export").disabled === true, "");
  record("S4d pending-cleared", runtimeLogPending === false, "");

  // S5 (integrator DEFECT A): success, then invalid local validation, then Export.
  // Required: no download, no false exported status, no stale re-delivery.
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 7 })));
  await runRuntimeLogQuery(false);
  const freshBefore = runtimeLogFresh;
  record("S5-pre fresh-exists", freshBefore !== null, "");
  node("runtime-log-limit").value = "0"; // invalid: local validation must throw
  downloads.length = 0;
  const callsBeforeExport = fetchCallsFor("/api/runtime-logs/query").length;
  await click("runtime-log-export");
  record("S5a DEFECT-A no-download-after-invalid-validation",
    downloads.length === 0,
    "downloads after invalid export click: " + downloads.length +
    (downloads[0] ? "; filename=" + downloads[0].filename + "; stale-body=" + (/\"retrieved_count\"\s*:\s*7/.test(downloads[0].json)) : ""));
  record("S5b no-new-server-call-for-invalid-export",
    fetchCallsFor("/api/runtime-logs/query").length === callsBeforeExport,
    "extra server calls: " + (fetchCallsFor("/api/runtime-logs/query").length - callsBeforeExport));
  record("S5c no-false-exported-status",
    !/exported as/i.test(node("runtime-log-status").textContent),
    node("runtime-log-status").textContent);
  node("runtime-log-limit").value = "64";

  // S6 (integrator DEFECT B): Export must be bound to the last successful query,
  // not to fields edited afterwards.
  node("runtime-log-limit").value = "32";
  await click("runtime-log-export");
  const lastCall = fetchCallsFor("/api/runtime-logs/query").slice(-1)[0];
  record("S6a export-bound-to-last-successful-query",
    lastCall && lastCall.body.limit === 64,
    "export ran with limit=" + (lastCall && lastCall.body.limit) + " while last successful query used limit=64");
  record("S6b download-is-the-displayed-result",
    downloads.length > 0 && downloads[downloads.length - 1].json === JSON.stringify(freshBefore.result),
    "downloaded body differs from the previously displayed successful result");
  node("runtime-log-limit").value = "64";

  // S7: sign-out while pending; late response must not repopulate.
  session = "stub-session";
  let resolveLate;
  const lateGate = new Promise((r) => { resolveLate = r; });
  fetchQueue.push(() => lateGate.then(okResponse(defaultQueryResult({ retrieved_count: 5 }))));
  const pLate = runRuntimeLogQuery(false);
  signedOut("expired");
  resolveLate();
  await pLate;
  record("S7a late-response-after-signout-not-rendered",
    node("runtime-log-evidence").childElementCount === 0 && node("runtime-log-evidence").hidden === true,
    "evidence children=" + node("runtime-log-evidence").childElementCount + " hidden=" + node("runtime-log-evidence").hidden);
  record("S7b fresh-cleared-export-disabled",
    runtimeLogFresh === null && node("runtime-log-export").disabled === true, "");
  record("S7c inputs-reset", node("runtime-log-from").value === "" && node("runtime-log-limit").value === "64", "");

  // S8: sign-out + new login, then late response from the old session.
  session = "stub-session";
  let resolveLate2;
  const lateGate2 = new Promise((r) => { resolveLate2 = r; });
  fetchQueue.push(() => lateGate2.then(okResponse(defaultQueryResult({ retrieved_count: 4 }))));
  const pLate2 = runRuntimeLogQuery(false);
  signedOut("expired");
  session = "new-session-after-login";
  resolveLate2();
  await pLate2;
  record("S8 late-response-after-new-login-not-rendered",
    node("runtime-log-evidence").childElementCount === 0 && runtimeLogFresh === null,
    "evidence children=" + node("runtime-log-evidence").childElementCount + " fresh=" + (runtimeLogFresh !== null));

  // S9: supersession — old in-flight response discarded after a newer query.
  session = "stub-session";
  let resolveOld;
  const oldGate = new Promise((r) => { resolveOld = r; });
  fetchQueue.push(() => oldGate.then(okResponse(defaultQueryResult({ retrieved_count: 11 }))));
  const pOld = runRuntimeLogQuery(false);
  signedOut("expired"); // clears pending so a new query may start
  session = "stub-session";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 22 })));
  let s9Error = "";
  try { await runRuntimeLogQuery(false); } catch (e) { s9Error = String(e && e.message); }
  resolveOld();
  await pOld;
  record("S9 superseded-response-discarded",
    runtimeLogFresh && runtimeLogFresh.result.retrieved_count === 22,
    "fresh retrieved=" + (runtimeLogFresh && runtimeLogFresh.result.retrieved_count) + " (expected 22); err=" + s9Error +
    "; pending=" + runtimeLogPending + "; gen=" + runtimeLogGeneration + "; session=" + (session ? "set" : "empty") +
    "; queueLeft=" + fetchQueue.length + "; status=" + node("runtime-log-status").textContent);

  // S10: invalid schema must not be presented as fresh / partial evidence.
  runtimeLogFresh = null;
  fetchQueue.push(() => okResponse({ contract: "nexus.runtime-log-query/1" })); // missing source_snapshot/counts/rows
  await runRuntimeLogQuery(false);
  record("S10a invalid-schema-not-fresh", runtimeLogFresh === null, "fresh=" + runtimeLogFresh);
  record("S10b invalid-schema-no-partial-evidence",
    node("runtime-log-evidence").childElementCount === 0,
    "evidence children=" + node("runtime-log-evidence").childElementCount + " hidden=" + node("runtime-log-evidence").hidden + " status=" + node("runtime-log-status").textContent);
  record("S10c invalid-schema-no-completed-claim",
    !/Query completed/.test(node("runtime-log-status").textContent),
    node("runtime-log-status").textContent);

  // S11: busy guard — Export while busy must not silently download stale fresh.
  runtimeLogFresh = { generation: runtimeLogGeneration, result: defaultQueryResult() };
  node("runtime-log-export").disabled = false;
  busy = true;
  downloads.length = 0;
  await click("runtime-log-export");
  record("S11 busy-export-no-silent-stale-download",
    downloads.length === 0,
    "downloads while busy: " + downloads.length);
  busy = false;
  runtimeLogFresh = null;
  node("runtime-log-export").disabled = true;

  // S12: no result/secret persistence in any storage.
  const persisted = [];
  for (const [k, v] of localStorage._map) persisted.push([k, v]);
  for (const [k, v] of sessionStorage._map) persisted.push([k, v]);
  record("S12 no-result-persistence",
    !persisted.some(([, v]) => /runtime-log|retrieved_count|connection_executor/.test(String(v))),
    JSON.stringify(persisted.map(([k]) => k)));

  // S13: stamp calendar quality — client regex vs impossible calendar dates.
  node("runtime-log-from").value = "2026-02-30T00:00:00.000000Z";
  let clientAccepted = true;
  try { runtimeLogQueryBody(false); } catch (_) { clientAccepted = false; }
  quality("S13 client-regex-accepts-2026-02-30",
    "client accepted=" + clientAccepted + "; committed backend parses with datetime.fromisoformat and rejects (source-verified, not executed)");
  node("runtime-log-from").value = "";

  // S14: invalid limit values refused locally.
  for (const bad of ["1.5", "65", "0", "-3", "abc"]) {
    node("runtime-log-limit").value = bad;
    let threw = false;
    try { runtimeLogQueryBody(false); } catch (_) { threw = true; }
    record("S14 limit-" + bad + "-refused", threw, "");
  }
  node("runtime-log-limit").value = "64";

  globalThis.__defects = results.filter((r) => r.verdict === "DEFECT").length;
})().catch((e) => { console.error("HARNESS-ERROR", e && e.stack); globalThis.__harnessError = true; });
`;

const runPromise = vm.runInContext(testSrc, context, { filename: "independent-tests.js" });

(async () => {
  await runPromise; // the in-context IIFE catches its own errors into __harnessError
  let defects = 0, qualityCount = 0;
  for (const r of results) {
    if (r.verdict === "DEFECT") defects += 1;
    if (r.verdict === "QUALITY") qualityCount += 1;
    console.log(`${r.verdict}  ${r.name}${r.detail ? " — " + r.detail : ""}`);
  }
  console.log(`SUMMARY checks=${results.length} defects=${defects} quality=${qualityCount} harnessError=${Boolean(context.__harnessError)}`);
  process.exitCode = (defects > 0 || context.__harnessError) ? 1 : 0;
})();
