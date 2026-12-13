// D1 regression harness (2026-12-13) — slice-owner minimal fix validation.
// Independent D1 (inventory-review-ui-independent-20261213.md §4, phase K):
// under the backend 64 KiB overflow fallback (changes=[] + detail_truncated
// true + truthful non-zero counts), the UI must NEVER render the empty-state
// "No added, missing or changed endpoints" claim beside the counts.
// Full-app NodeVM, stub DOM, real registered listeners, offline, exact
// committed backend schemas. Producer harness and independent harness are
// left byte-for-byte unchanged.
// Run: node inventory-review-d1-regression-harness.js <path-to-app.js>
// Exit codes: 0 = all checks pass, 1 = defects found, 2 = harness error.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

const nodes = new Map();
function makeNode(id) {
  return {
    id, value: "", disabled: false, hidden: true, checked: false, open: false,
    textContent: "", className: "", childElementCount: 0, children: [],
    handlers: {},
    classList: {
      _set: new Set(),
      add(c) { this._set.add(c); },
      remove(c) { this._set.delete(c); },
      toggle(c, on) { if (on === undefined) on = !this._set.has(c); if (on) this._set.add(c); else this._set.delete(c); return on; },
      contains(c) { return this._set.has(c); },
    },
    addEventListener(type, handler) { this.handlers[type] = handler; },
    removeEventListener() {},
    replaceChildren() { this.children = []; this.childElementCount = 0; },
    append(...kids) { this.children.push(...kids); this.childElementCount += kids.length; },
    setAttribute() {}, removeAttribute() {}, focus() {}, reset() {}, close() {},
    scrollIntoView() {}, getClientRects() { return []; },
    querySelectorAll() { return []; },
    dataset: {}, style: {},
  };
}
function nodeFor(id) {
  if (!nodes.has(id)) nodes.set(id, makeNode(id));
  return nodes.get(id);
}
function deepText(node) {
  if (!node) return "";
  if (typeof node.text === "string") return node.text;
  let out = node.textContent || "";
  for (const child of node.children || []) out += " " + deepText(child);
  return out.replace(/\s+/g, " ").trim();
}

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
  activeElement: makeNode("__active"),
  getElementById: (id) => nodeFor(id),
  createElement: (tag) => { const n = makeNode(`<${tag}>`); n.tagName = tag; return n; },
  createTextNode: (text) => ({ text }),
  querySelectorAll: () => [],
};
function defaultAnswer(path) {
  if (path === "/api/auth") return { status: 200, ok: true, text: async () => JSON.stringify({ mode: "password" }) };
  if (path === "/api/inventory") return { status: 200, ok: true, text: async () => JSON.stringify({ endpoints: [] }) };
  if (path === "/api/configuration") return { status: 200, ok: true, text: async () => JSON.stringify({ revision: "rev-1", services: [] }) };
  if (path === "/api/status") return { status: 200, ok: true, text: async () => JSON.stringify({ services: [] }) };
  if (path === "/api/service-control") return { status: 200, ok: true, text: async () => JSON.stringify({ services: [] }) };
  if (path === "/api/accounts") return { status: 200, ok: true, text: async () => JSON.stringify({ accounts: [] }) };
  return { status: 200, ok: true, text: async () => JSON.stringify({}) };
}
async function fetchStub(url, opts) {
  fetchCalls.push({ path: url, method: opts && opts.method, body: opts && opts.body ? JSON.parse(opts.body) : undefined });
  if (fetchQueue.length) return fetchQueue.shift()();
  return defaultAnswer(url);
}
function okResponse(result) { return { status: 200, ok: true, text: async () => JSON.stringify(result) }; }
function captureOk(id) {
  return { baseline_id: id, counts: { endpoints: 4, regions: 2 }, consistency: "per_file_only" };
}
// Exact success envelope of POST /api/inventory/changes (backend schema).
function changesOk(overrides) {
  return Object.assign({
    contract: "nexus.inventory-change-report/1",
    baseline_id: "base_D1",
    scan_complete: true,
    scan_reasons: [],
    consistency: "per_file_only",
    changes: [],
    counts: { added: 0, missing: 0, unchanged: 0, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
    impact_truncated: false,
    detail_truncated: false,
  }, overrides || {});
}

const results = [];
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "DEFECT", detail: detail || "" }); }

const context = vm.createContext({
  console,
  document: documentStub,
  window: { addEventListener() {} },
  localStorage: storageStub(storageMaps.local),
  sessionStorage: storageStub(storageMaps.session),
  fetch: fetchStub,
  performance: { now: () => Date.now() },
  setTimeout: () => 0,
  clearTimeout: () => {},
  setImmediate: (fn) => setImmediate(fn),
  TextEncoder, TextDecoder,
  record, okResponse, captureOk, changesOk, fetchCalls, fetchQueue, deepText, results,
});

vm.runInContext(appSrc, context, { filename: "app.js" });

const testSrc = `(async () => {
  const tick = () => new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  const EMPTY_CLAIM = "No added, missing or changed endpoints";

  await tick();
  session = "sess-D1"; csrf = "stub-csrf";
  node("library-review").handlers.click();
  await tick();
  fetchQueue.push(() => okResponse(captureOk("base_D1")));
  node("inventory-capture").handlers.click();
  await tick(); await tick();

  // -- R1 (D1 red case): backend 64 KiB overflow — changes=[] +
  // detail_truncated=true + truthful non-zero counts (added 3, missing 1).
  fetchQueue.push(() => okResponse(changesOk({
    baseline_id: "base_D1",
    changes: [],
    counts: { added: 3, missing: 1, unchanged: 0, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
    detail_truncated: true,
  })));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rows1 = deepText(node("inventory-review-rows"));
  const notice1 = node("inventory-review-notice").textContent;
  record("R1-no-empty-claim-under-detail-truncation", !rows1.includes(EMPTY_CLAIM),
    "rows='" + rows1 + "'");
  record("R1-truthful-counts-still-rendered", rows1.includes("Added: 3") && rows1.includes("Missing: 1"),
    "counts in rows");
  record("R1-cap-notice-present", notice1.includes("counts only") &&
    notice1.includes("No missing endpoint is claimed"),
    "notice='" + notice1 + "'");
  record("R1-explicit-detail-unavailable", /detail (is )?unavailable|counts only|too large/i.test(rows1 + " " + notice1),
    "explicit no-detail guidance present");

  // -- R2: impact_truncated with all change counts zero must also never
  // render the empty claim (unknown/truncated impact -> no false zero claim).
  fetchQueue.push(() => okResponse(changesOk({
    baseline_id: "base_D1",
    changes: [],
    counts: { added: 0, missing: 0, unchanged: 0, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
    impact_truncated: true,
  })));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rows2 = deepText(node("inventory-review-rows"));
  record("R2-no-empty-claim-under-impact-truncation", !rows2.includes(EMPTY_CLAIM),
    "rows='" + rows2 + "'");

  // -- R3: fresh, complete, untruncated all-zero report must STILL render the
  // honest no-change claim (the fix must not destroy the true negative).
  fetchQueue.push(() => okResponse(changesOk({ baseline_id: "base_D1" })));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rows3 = deepText(node("inventory-review-rows"));
  record("R3-honest-empty-claim-when-complete-and-zero", rows3.includes(EMPTY_CLAIM) &&
    rows3.includes("Unchanged: 0"),
    "rows='" + rows3 + "'");

  // -- R4: complete report WITH real changes still renders per-row detail
  // (no regression to row rendering from the empty-condition change).
  fetchQueue.push(() => okResponse(changesOk({
    baseline_id: "base_D1",
    changes: [{
      endpoint_id: "ep-gone", classification: "missing", changed_fields: ["status"],
      previous_status: "static_valid", current_status: "missing", reasons: ["file_absent"],
      changed_dependency_count: 0, affected_services: "unknown",
    }],
    counts: { added: 0, missing: 1, unchanged: 0, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
  })));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rows4 = deepText(node("inventory-review-rows"));
  record("R4-row-rendering-intact", rows4.includes("ep-gone — Missing since the baseline") &&
    rows4.includes("Saved-service impact is unknown") && !rows4.includes(EMPTY_CLAIM),
    "rows='" + rows4 + "'");

  const defectCount = results.filter((r) => r.verdict === "DEFECT").length;
  console.log("");
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "— " + r.detail : "");
  console.log("SUMMARY checks=" + results.length + " defects=" + defectCount + " harnessError=false");
  return defectCount;
})()`;

vm.runInContext(testSrc, context, { filename: "inventory-review-d1-regression.js" }).then((defects) => {
  process.exitCode = defects > 0 ? 1 : 0;
}).catch((err) => {
  console.log("HARNESS-ERROR", err && err.stack ? err.stack : String(err));
  process.exitCode = 2;
});