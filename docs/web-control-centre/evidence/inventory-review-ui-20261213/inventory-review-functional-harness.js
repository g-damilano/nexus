// Inventory change-review UI functional harness (2026-12-13).
// Full-app NodeVM harness with a stub DOM: the real app.js source is loaded
// and its real registered click listeners are invoked. Offline only: no
// browser, no sockets, no network, normal permissions. Mocked responses use
// the exact committed backend schemas (server.py routes + inventory_review.py
// _response_payload + ControlError details serialization).
// Run: node inventory-review-functional-harness.js <path-to-app.js>
// Exit codes: 0 = all checks pass, 1 = defects found, 2 = harness error.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs (same offline pattern as the committed log-review harnesses) ----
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
  if (typeof node.text === "string") return node.text; // createTextNode stub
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
  createElement: (tag) => {
    const n = makeNode(`<${tag}>`);
    n.tagName = tag;
    return n;
  },
  createTextNode: (text) => ({ text }),
  querySelectorAll: () => [],
};
// Default answers for the boot probe and the library refresh fan-out; the
// review scenarios always push explicit queued responses first.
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
function errorResponse(status, body) { return { status, ok: false, text: async () => JSON.stringify(body) }; }

// Exact backend schemas (server.py routes; inventory_review.py payload).
function captureOk(id, endpoints, regions) {
  return { baseline_id: id, counts: { endpoints, regions }, consistency: "per_file_only" };
}
function changesOk(overrides) {
  return Object.assign({
    contract: "nexus.inventory-change-report/1",
    baseline_id: "base_A1",
    captured_at: "2026-12-13T00:00:00Z",
    scan_complete: true,
    scan_reasons: [],
    consistency: "per_file_only",
    changes: [],
    counts: { added: 0, missing: 0, unchanged: 2, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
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
  record, okResponse, errorResponse, captureOk, changesOk, fetchCalls, fetchQueue, deepText, results,
});

vm.runInContext(appSrc, context, { filename: "app.js" });

const testSrc = `(async () => {
  const tick = () => new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  const reviewCalls = () => fetchCalls.filter((c) => c.path === "/api/inventory/baseline" || c.path === "/api/inventory/changes");

  // -- Phase 0: boot. Only the /api/auth probe may fire on load. -----------
  await tick(); await tick();
  record("boot-only-auth-probe", fetchCalls.length === 1 && fetchCalls[0].path === "/api/auth",
    "calls=" + JSON.stringify(fetchCalls.map((c) => c.path)));

  // Sign in for the harness (mirrors the login-success state: session+csrf).
  session = "sess-A"; csrf = "stub-csrf";

  // -- Phase 1: Library disclosure + task navigation fire NO requests. -----
  node("library-review").handlers.click();
  await tick();
  record("navigation-no-requests", fetchCalls.length === 1,
    "calls=" + JSON.stringify(fetchCalls.map((c) => c.path)));
  record("review-task-visible", node("inventory-review").hidden === false &&
    node("library-task-title").textContent === "Review inventory changes",
    "title=" + node("library-task-title").textContent);
  record("no-baseline-controls-disabled", node("inventory-review-run").disabled === true &&
    node("inventory-baseline-replace").disabled === true && node("inventory-capture").disabled === false,
    "run=" + node("inventory-review-run").disabled + " replace=" + node("inventory-baseline-replace").disabled);

  // -- Phase 2: explicit capture. ------------------------------------------
  fetchQueue.push(() => okResponse(captureOk("base_A1", 3, 2)));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  const cap = fetchCalls.filter((c) => c.path === "/api/inventory/baseline").pop();
  record("capture-exact-payload", cap && cap.method === "POST" &&
    JSON.stringify(Object.keys(cap.body).sort()) === '["expected_baseline_id"]' && cap.body.expected_baseline_id === null,
    "body=" + JSON.stringify(cap && cap.body));
  record("capture-stored-and-reported", inventoryBaseline !== null && inventoryBaseline.id === "base_A1" &&
    inventoryBaseline.session === session && deepText(node("inventory-baseline-note")).includes("baseline is captured"),
    "baseline=" + JSON.stringify(inventoryBaseline) + " note='" + deepText(node("inventory-baseline-note")) + "'");
  record("capture-status-unverified-consistency", deepText(node("inventory-review-status")).includes("3 endpoints") &&
    deepText(node("inventory-review-status")).includes("connectivity is unverified"),
    "status='" + deepText(node("inventory-review-status")) + "'");
  record("capture-enables-review-replace", node("inventory-review-run").disabled === false &&
    node("inventory-baseline-replace").disabled === false, "run/replace disabled flags");

  // -- Phase 3: explicit review with the real diff schema. ------------------
  fetchQueue.push(() => okResponse(changesOk({
    changes: [
      { endpoint_id: "ep-new", classification: "added", changed_fields: [], previous_status: null, current_status: "static_valid", reasons: [], changed_dependency_count: 0, affected_services: ["svc-main"] },
      { endpoint_id: "ep-gone", classification: "missing", changed_fields: ["status"], previous_status: "static_valid", current_status: "missing", reasons: ["file_absent"], changed_dependency_count: 0, affected_services: "unknown" },
      { endpoint_id: "ep-chg", classification: "changed_profile", changed_fields: ["profile_sha256", "status"], previous_status: "static_valid", current_status: "blocked", reasons: ["profile_blocked"], changed_dependency_count: 1, affected_services: [] },
    ],
    counts: { added: 1, missing: 1, unchanged: 2, changed_profile: 1, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 7 },
  })));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rev = fetchCalls.filter((c) => c.path === "/api/inventory/changes").pop();
  record("review-exact-payload", rev && rev.method === "POST" &&
    JSON.stringify(Object.keys(rev.body).sort()) === '["baseline_id"]' && rev.body.baseline_id === "base_A1",
    "body=" + JSON.stringify(rev && rev.body));
  record("review-only-two-inventory-requests", reviewCalls().length === 2,
    "reviewCalls=" + reviewCalls().length);
  const rowsText = deepText(node("inventory-review-rows"));
  record("review-counts-rendered", rowsText.includes("Added: 1") && rowsText.includes("Missing: 1") &&
    rowsText.includes("Unchanged: 2") && rowsText.includes("Changed profile: 1"),
    "counts rendered in results");
  record("review-classification-labels", rowsText.includes("ep-new — Added since the baseline") &&
    rowsText.includes("ep-gone — Missing since the baseline") &&
    rowsText.includes("ep-chg — Profile content changed"), "labels present");
  record("review-old-new-status", rowsText.includes("Previous status: static_valid") &&
    rowsText.includes("Current status: missing") && rowsText.includes("Current status: blocked"), "statuses");
  record("review-affected-srefs-and-unknown", rowsText.includes("svc-main") &&
    rowsText.includes("Saved-service impact is unknown"), "refs/unknown");
  record("review-suppresses-total", !rowsText.includes("7") && !rowsText.includes("affected_services_total"),
    "total pair-count must never render");
  record("review-unverified-and-per-file", rowsText.includes("Connectivity is unverified") &&
    deepText(node("inventory-review-notice")).includes("per file only"), "claims");
  record("review-no-auto-advance", inventoryBaseline.id === "base_A1" && reviewCalls().length === 2 &&
    deepText(node("inventory-review-status")).includes("baseline is unchanged"),
    "baseline untouched by review; no capture re-fired");

  // -- Phase 4: draft/service-selection untouched by the whole flow. -------
  draft = { selected: new Set(["ep-keep"]), dirty: true, values: { service_id: "svc-main", port: "8443", region: "*" } };
  node("library-overview").handlers.click();
  node("library-review").handlers.click();
  await tick();
  record("draft-unchanged-across-navigation", draft.selected.has("ep-keep") && draft.selected.size === 1 &&
    draft.dirty === true, "selected=" + JSON.stringify([...draft.selected]) + " dirty=" + draft.dirty);

  // -- Phase 5: Replace baseline = separate confirm/cancel flow. -----------
  node("inventory-baseline-replace").handlers.click();
  await tick();
  record("replace-opens-confirm-no-request", node("inventory-replace-confirm").hidden === false &&
    reviewCalls().length === 2, "confirm hidden=" + node("inventory-replace-confirm").hidden + " calls=" + reviewCalls().length);
  node("inventory-replace-confirm-no").handlers.click();
  await tick();
  record("replace-cancel-nothing-changed", node("inventory-replace-confirm").hidden === true &&
    inventoryBaseline.id === "base_A1" && reviewCalls().length === 2 &&
    deepText(node("inventory-review-status")).includes("cancelled"),
    "cancel status='" + deepText(node("inventory-review-status")) + "'");
  node("inventory-baseline-replace").handlers.click();
  await tick();
  fetchQueue.push(() => okResponse(captureOk("base_A2", 3, 2)));
  node("inventory-replace-confirm-yes").handlers.click();
  await tick(); await tick();
  const rep = fetchCalls.filter((c) => c.path === "/api/inventory/baseline").pop();
  record("replace-confirmed-uses-captured-id", rep && rep.body.expected_baseline_id === "base_A1" &&
    inventoryBaseline.id === "base_A2", "body=" + JSON.stringify(rep && rep.body) + " new id=" + inventoryBaseline.id);

  // -- Phase 6: 409 conflict recovery, no auto-retry. ----------------------
  const beforeConflict = reviewCalls().length;
  fetchQueue.push(() => errorResponse(409, {
    reason: "inventory_baseline_conflict", error: "inventory_baseline_conflict",
    current_baseline_id: "base_CUR", detail: "stored baseline differs",
  }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("conflict-shown-no-auto-retry", node("inventory-conflict").hidden === false &&
    reviewCalls().length === beforeConflict + 1 &&
    node("inventory-conflict-use-current").hidden === false &&
    deepText(node("inventory-conflict-detail")).includes("base_CUR"),
    "calls=" + reviewCalls().length + " detail='" + deepText(node("inventory-conflict-detail")) + "'");
  // Choice settles the local reference only; NOTHING runs automatically.
  node("inventory-conflict-use-current").handlers.click();
  await tick();
  record("use-current-settles-without-request", inventoryBaseline.id === "base_CUR" &&
    inventoryConflict === null && node("inventory-conflict").hidden === true &&
    reviewCalls().length === beforeConflict + 1,
    "baseline=" + JSON.stringify(inventoryBaseline) + " calls=" + reviewCalls().length);
  // Stale-required conflict: current id null -> only explicit fresh capture.
  fetchQueue.push(() => errorResponse(409, { reason: "inventory_baseline_required", error: "inventory_baseline_required" }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  record("required-conflict-only-fresh-choice", node("inventory-conflict").hidden === false &&
    node("inventory-conflict-use-current").hidden === true &&
    reviewCalls().length === beforeConflict + 2,
    "calls=" + reviewCalls().length);
  node("inventory-conflict-capture-new").handlers.click();
  await tick();
  record("fresh-choice-clears-stale-id-no-auto-request", inventoryBaseline === null &&
    node("inventory-conflict").hidden === true && reviewCalls().length === beforeConflict + 2,
    "baseline=" + JSON.stringify(inventoryBaseline) + " calls=" + reviewCalls().length);
  fetchQueue.push(() => okResponse(captureOk("base_A3", 3, 2)));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("explicit-recapture-after-choice", inventoryBaseline.id === "base_A3",
    "baseline=" + JSON.stringify(inventoryBaseline));

  // -- Phase 7: failed scan keeps baseline, marks results stale. -----------
  const staleBefore = reviewCalls().length;
  fetchQueue.push(() => errorResponse(409, {
    reason: "inventory_scan_incomplete", error: "inventory_scan_incomplete",
    reasons: ["regions_dir_missing", "entry_vanished"],
  }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const staleStatus = deepText(node("inventory-review-status"));
  record("scan-incomplete-baseline-retained", inventoryBaseline.id === "base_A3" &&
    reviewCalls().length === staleBefore + 1, "baseline=" + JSON.stringify(inventoryBaseline));
  record("scan-incomplete-fixed-codes-only", staleStatus.includes("regions_dir_missing") &&
    staleStatus.includes("entry_vanished") && !staleStatus.includes("Traceback") &&
    !staleStatus.includes("Exception"), "status='" + staleStatus + "'");
  record("scan-incomplete-results-stale-not-diff", deepText(node("inventory-review-notice")).includes("stale") &&
    deepText(node("inventory-review-notice")).includes("not a current comparison"),
    "notice='" + deepText(node("inventory-review-notice")) + "'");

  // -- Phase 8: malformed 200 is never fresh. -------------------------------
  fetchQueue.push(() => okResponse({ baseline_id: "not a valid id!", counts: { endpoints: 1, regions: 1 }, consistency: "per_file_only" }));
  const idBefore = inventoryBaseline.id;
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("malformed-capture-not-adopted", inventoryBaseline.id === idBefore &&
    deepText(node("inventory-review-status")).includes("malformed"),
    "baseline=" + JSON.stringify(inventoryBaseline) + " status='" + deepText(node("inventory-review-status")) + "'");
  fetchQueue.push(() => okResponse({ contract: "wrong", rows: [] }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  record("malformed-review-not-rendered", deepText(node("inventory-review-status")).includes("malformed"),
    "status='" + deepText(node("inventory-review-status")) + "'");

  // -- Phase 9: late response cannot resurrect a signed-out baseline. ------
  let resolveLate;
  const lateGate = new Promise((res) => { resolveLate = res; });
  fetchQueue.push(() => lateGate.then(() => okResponse(captureOk("base_LATE", 1, 1))));
  node("inventory-capture").handlers.click();
  await tick();
  const pendingDuringLate = inventoryReviewPending;
  signedOut(); // Simulates sign-out / 401 while the capture is in flight.
  await tick();
  resolveLate();
  await tick(); await tick();
  record("late-response-no-resurrection", inventoryBaseline === null && pendingDuringLate === true &&
    node("inventory-review-results").hidden === true &&
    node("inventory-conflict").hidden === true,
    "baseline=" + JSON.stringify(inventoryBaseline) + " pendingDuring=" + pendingDuringLate);

  // -- Phase 10: session binding — a new login never inherits. -------------
  inventoryBaseline = { session: "sess-A", id: "base_LATE" };
  session = "sess-B"; // new sign-in token
  record("new-session-baseline-inert", inventoryBaselineActive() === false &&
    node("inventory-review-run").disabled === true,
    "active=" + inventoryBaselineActive() + " runDisabled=" + node("inventory-review-run").disabled);
  session = "";
  signedOut();
  record("signout-clears-everything", inventoryBaseline === null && inventoryConflict === null &&
    node("inventory-review-results").hidden === true, "clean sign-out state");

  // -- Phase 11: library refresh never touches the review endpoints. -------
  session = "sess-B";
  const reviewBeforeRefresh = reviewCalls().length;
  await refresh().catch(() => {});
  await tick();
  record("refresh-never-reviews", reviewCalls().length === reviewBeforeRefresh,
    "review calls " + reviewBeforeRefresh + " -> " + reviewCalls().length + " (refresh fired none)");

  const defectCount = results.filter((r) => r.verdict === "DEFECT").length;
  console.log("");
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "— " + r.detail : "");
  console.log("SUMMARY checks=" + results.length + " defects=" + defectCount + " harnessError=false");
  return defectCount;
})()`;

vm.runInContext(testSrc, context, { filename: "inventory-review-scenario.js" }).then((defects) => {
  process.exitCode = defects > 0 ? 1 : 0;
}).catch((err) => {
  console.log("HARNESS-ERROR", err && err.stack ? err.stack : String(err));
  process.exitCode = 2;
});