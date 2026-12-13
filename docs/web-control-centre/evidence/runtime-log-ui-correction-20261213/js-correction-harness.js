// LOG-Q UI correction regression harness — 2026-12-13 (new versioned evidence;
// the 2026-12-13 independent reviewer artifacts are immutable and untouched).
// Offline only: stub DOM in a vm context, no browser, no sockets, no network.
// Loads the FULL app.js so real signedOut/api/downloadJson wiring executes.
// Asserts the settled export semantics and D1/D2/D3 regressions plus guards.
const fs = require("fs");
const vm = require("vm");

const appSrc = fs.readFileSync(process.argv[2], "utf8");
const indexPath = process.argv[3];
const htmlSrc = fs.readFileSync(indexPath, "utf8");

// ---- stubs (same family as the independent harness, written fresh here) ----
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
  return { _map: map, getItem: (k) => (map.has(k) ? map.get(k) : null),
    setItem: (k, v) => { map.set(k, String(v)); }, removeItem: (k) => { map.delete(k); } };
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
  constructor(parts) { this.json = parts.map((p) => String(p)).join(""); this.id = `b${blobStore.size}`; blobStore.set(this.id, this); }
}
class URLStub { static createObjectURL(blob) { return `blob:${blob.id}`; } static revokeObjectURL() {} }
async function fetchStub(url, opts) {
  fetchCalls.push({ path: url, method: opts && opts.method, body: opts && opts.body ? JSON.parse(opts.body) : undefined });
  if (fetchQueue.length) return fetchQueue.shift()();
  return { status: 200, ok: true, text: async () => JSON.stringify(defaultQueryResult()) };
}
function defaultQueryResult(overrides) {
  return Object.assign({
    contract: "nexus.runtime-log-query/1", rows: [],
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
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "FAIL", detail: detail || "" }); }
function okResponse(result) { return { status: 200, ok: true, text: async () => JSON.stringify(result) }; }
function errResponse(status, body) { return { status, ok: false, text: async () => JSON.stringify(body) }; }
function fetchCallsFor(p) { return fetchCalls.filter((c) => c.path === p); }

const context = vm.createContext({
  console,
  document: documentStub,
  window: { addEventListener() {} },
  localStorage: storageStub(storageMaps.local),
  sessionStorage: storageStub(storageMaps.session),
  fetch: fetchStub, Blob: BlobStub, URL: URLStub,
  performance: { now: () => Date.now() },
  setTimeout: () => 0, clearTimeout: () => {}, setImmediate: (fn) => setImmediate(fn),
  navigator: { clipboard: { writeText: async () => {} } },
  TextEncoder, TextDecoder,
  record, okResponse, errResponse, fetchCallsFor, downloads, fetchCalls, fetchQueue, defaultQueryResult,
});

vm.createContext; // no-op guard against accidental reuse
vm.runInContext(appSrc, context, { filename: "app.js" });
nodeFor("runtime-log-limit").value = "64";

const Q = "/api/runtime-logs/query";
const testSrc = `(async () => {
  await new Promise((r) => setImmediate(r));
  await new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  const click = (id) => node(id).handlers.click();

  session = "stub-session"; csrf = "stub-csrf";

  // R0: successful query stores the immutable identity (body export:false).
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 7 })));
  await runRuntimeLogQuery();
  record("R0 immutable-identity-stored",
    runtimeLogFresh !== null && runtimeLogFresh.body.export === false &&
    runtimeLogFresh.body.limit === 64 && runtimeLogFresh.result.retrieved_count === 7 &&
    node("runtime-log-export").disabled === false, "");

  // R1 (D1 regression): invalid controls block export: no download, no call.
  node("runtime-log-limit").value = "0";
  downloads.length = 0;
  const before1 = fetchCallsFor("${Q}").length;
  await click("runtime-log-export");
  record("R1 invalid-export-no-download-no-call",
    downloads.length === 0 && fetchCallsFor("${Q}").length === before1 &&
    !/exported as/i.test(node("runtime-log-status").textContent),
    "downloads=" + downloads.length + " extraCalls=" + (fetchCallsFor("${Q}").length - before1));

  // R2/R3 (D2 regression): export sends the bound successful body with
  // export:true (never the edited controls) and downloads the displayed result.
  node("runtime-log-limit").value = "32";
  await click("runtime-log-export");
  const last2 = fetchCallsFor("${Q}").slice(-1)[0];
  record("R2 export-sends-bound-body-export-true",
    last2 && last2.body.limit === 64 && last2.body.export === true &&
    Object.keys(last2.body).sort().join(",") === "export,from_utc,limit,severity,to_utc",
    JSON.stringify(last2 && last2.body));
  record("R3 download-is-displayed-result",
    downloads.length > 0 &&
    downloads[downloads.length - 1].json === JSON.stringify(runtimeLogFresh.result) &&
    downloads[downloads.length - 1].filename === "nexus-runtime-retry-log-query.json",
    "downloads=" + downloads.length);

  // R4 (D3 regression): busy blocks export with typed status, no download.
  busy = true;
  downloads.length = 0;
  await click("runtime-log-export");
  record("R4 busy-no-download-typed-status",
    downloads.length === 0 && /already running|unavailable/.test(node("runtime-log-status").textContent),
    "downloads=" + downloads.length + " status=" + node("runtime-log-status").textContent);
  busy = false;

  // R5: control edit invalidates freshness/export until Run query succeeds.
  node("runtime-log-limit").value = "16";
  node("runtime-log-limit").handlers.input();
  record("R5 edit-invalidates-freshness",
    runtimeLogFresh === null && node("runtime-log-export").disabled === true &&
    /Controls changed/.test(node("runtime-log-status").textContent), "");
  const before5 = fetchCallsFor("${Q}").length;
  downloads.length = 0;
  await click("runtime-log-export");
  record("R5b invalidated-export-blocked",
    downloads.length === 0 && fetchCallsFor("${Q}").length === before5, "");
  node("runtime-log-limit").value = "64";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 8 })));
  await runRuntimeLogQuery();
  record("R5c rerun-restores-export",
    runtimeLogFresh !== null && node("runtime-log-export").disabled === false, "");

  // R6: export 400 -> no download, freshness cleared, evidence hidden/clear.
  fetchQueue.push(errResponse(400, { error: "Invalid runtime log query.", reason: "invalid_runtime_log_query" }));
  downloads.length = 0;
  await click("runtime-log-export");
  record("R6 parse400-no-download-clear-evidence",
    downloads.length === 0 && runtimeLogFresh === null &&
    node("runtime-log-evidence").hidden === true && node("runtime-log-evidence").childElementCount === 0 &&
    !/exported as/i.test(node("runtime-log-status").textContent), "");

  // R7: sign-out during pending export -> no download, no new-login carry.
  session = "stub-session";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 9 })));
  await runRuntimeLogQuery();
  let resolve7;
  const gate7 = new Promise((r) => { resolve7 = r; });
  fetchQueue.push(() => gate7.then(() => okResponse(defaultQueryResult({ retrieved_count: 10 }))));
  downloads.length = 0;
  const p7 = click("runtime-log-export");
  signedOut("logout");
  resolve7();
  await p7;
  record("R7 signout-no-download-evidence-cleared",
    downloads.length === 0 && runtimeLogFresh === null &&
    node("runtime-log-evidence").hidden === true && node("runtime-log-evidence").childElementCount === 0, "");
  session = "new-session-after-login";
  record("R7b no-new-login-carry",
    downloads.length === 0 && runtimeLogFresh === null && node("runtime-log-export").disabled === true, "");

  // R8: duplicate export while pending -> exactly one POST, one download.
  session = "stub-session";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 11 })));
  await runRuntimeLogQuery();
  let resolve8;
  const gate8 = new Promise((r) => { resolve8 = r; });
  fetchQueue.push(() => gate8.then(() => okResponse(defaultQueryResult({ retrieved_count: 12 }))));
  const before8 = fetchCallsFor("${Q}").length;
  downloads.length = 0;
  const p8 = click("runtime-log-export");
  await click("runtime-log-export"); // ignored while pending
  resolve8();
  await p8;
  record("R8 duplicate-export-single-post-single-download",
    fetchCallsFor("${Q}").length === before8 + 1 && downloads.length === 1,
    "posts=" + (fetchCallsFor("${Q}").length - before8) + " downloads=" + downloads.length +
    " status=" + node("runtime-log-status").textContent + " pending=" + runtimeLogPending +
    " fresh=" + (runtimeLogFresh !== null) + " session=" + (session ? "set" : "empty"));

  // R9: generation supersession during export -> stale response not downloaded.
  session = "stub-session";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 13 })));
  await runRuntimeLogQuery();
  let resolve9;
  const gate9 = new Promise((r) => { resolve9 = r; });
  fetchQueue.push(() => gate9.then(() => okResponse(defaultQueryResult({ retrieved_count: 14 }))));
  downloads.length = 0;
  const p9 = click("runtime-log-export");
  signedOut("expired");
  session = "stub-session";
  fetchQueue.push(() => okResponse(defaultQueryResult({ retrieved_count: 15 })));
  await runRuntimeLogQuery(); // newer generation supersedes
  resolve9();
  await p9;
  record("R9 superseded-export-not-downloaded",
    downloads.length === 0 && runtimeLogFresh.result.retrieved_count === 15,
    "downloads=" + downloads.length + " fresh=" + (runtimeLogFresh && runtimeLogFresh.result.retrieved_count));

  // R10: no result/secret persistence.
  const persisted = [];
  for (const [k, v] of localStorage._map) persisted.push(v);
  for (const [k, v] of sessionStorage._map) persisted.push(v);
  record("R10 no-result-persistence",
    !persisted.some((v) => /runtime-log|retrieved_count|connection_executor/.test(String(v))), "");
})().catch((e) => { console.error("HARNESS-ERROR", e && e.stack); globalThis.__harnessError = true; });`;

const runPromise = vm.runInContext(testSrc, context, { filename: "correction-tests.js" });

(async () => {
  await runPromise;
  // Static product-text correction check (D4), independent of the vm run.
  const stale = htmlSrc.includes("redacted log export are not delivered");
  const truthful = htmlSrc.includes("redacted JSON export") && htmlSrc.includes("Export current query");
  const unsupported = htmlSrc.includes("streaming") && htmlSrc.includes("pause and resume") && htmlSrc.includes("are not delivered");
  record("R11 product-text-corrected", !stale && truthful && unsupported,
    "stale=" + stale + " truthful=" + truthful + " unsupported-listed=" + unsupported);
  let fails = 0;
  for (const r of results) {
    if (r.verdict === "FAIL") fails += 1;
    console.log(`${r.verdict}  ${r.name}${r.detail ? " — " + r.detail : ""}`);
  }
  console.log(`SUMMARY checks=${results.length} failures=${fails} harnessError=${Boolean(context.__harnessError)}`);
  process.exitCode = (fails > 0 || context.__harnessError) ? 1 : 0;
})();
