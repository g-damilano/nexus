// Independent critical-event harness for the inventory change-review UI (2026-12-13).
// Full-app NodeVM harness, stub DOM, offline. Complements the producer harness
// (35 checks) with minimal critical actual-event cases the producer did not cover:
//   - late 401 from an in-flight OLD-session request AFTER a new login (the
//     api() shared-call signout risk: existing production behaviour, not a
//     slice defect — demonstrated, not fixed);
//   - late 409 conflict failure after logout + re-login + new baseline (must
//     not resurrect the stale conflict or clobber the new baseline);
//   - transport ambiguity (fetch rejects): no auto-retry, local baseline kept;
//   - replace confirm single-use with expected-old id, double-click blocked,
//     stale confirm panel closed by a direct capture;
//   - slots-full message-only (no conflict panel, no retry);
//   - 401 never presents a 409 choice;
//   - detail_truncated with NON-zero counts and empty changes: the empty-state
//     paragraph must not claim "No added, missing or changed endpoints"
//     (truthfulness probe).
// Run: node inventory-review-independent-harness.js <path-to-app.js>
// Exit codes: 0 = all checks pass, 1 = defects found, 2 = harness error.
const fs = require("fs");
const vm = require("vm");

const APP_PATH = process.argv[2];
const appSrc = fs.readFileSync(APP_PATH, "utf8");

// ---- stubs (same offline pattern as the producer harness) ----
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
const fetchQueue = [];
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
function defaultAnswer(path) {
  if (path === "/api/auth") return { status: 200, ok: true, text: async () => JSON.stringify({ mode: "password" }) };
  if (path === "/api/inventory") return { status: 200, ok: true, text: async () => JSON.stringify({ endpoints: [] }) };
  if (path === "/api/configuration") return { status: 200, ok: true, text: async () => JSON.stringify({ revision: "rev-1", services: [] }) };
  if (path === "/api/status") return { status: 200, ok: true, text: async () => JSON.stringify({ services: [] }) };
  if (path === "/api/service-control") return { status: 200, ok: true, text: async () => JSON.stringify({ services: [] }) };
  if (path === "/api/accounts") return { status: 200, ok: true, text: async () => JSON.stringify({ accounts: [] }) };
  return { status: 200, ok: true, text: async () => JSON.stringify({}) };
}
function fetchStub(path, opts) {
  fetchCalls.push({
    path,
    method: opts && opts.method,
    body: opts && opts.body !== undefined ? JSON.parse(opts.body) : undefined,
    session: opts && opts.headers ? opts.headers["X-Nexus-Session"] : undefined,
  });
  if (fetchQueue.length) return fetchQueue.shift()();
  return defaultAnswer(path);
}
const results = [];
function record(name, ok, detail) { results.push({ name, verdict: ok ? "PASS" : "DEFECT", detail: detail || "" }); }

// Exact backend schemas (inventory_review.py / server.py at 945d80b).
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
function conflictBody(current) {
  return { error: "inventory_baseline_conflict", reason: "inventory_baseline_conflict", current_baseline_id: current };
}

const context = vm.createContext({
  console,
  document: documentStub,
  window: { addEventListener() {}, confirm: () => true },
  localStorage: storageStub(storageMaps.local),
  sessionStorage: storageStub(storageMaps.session),
  fetch: fetchStub,
  performance: { now: () => Date.now() },
  setTimeout: () => 0,
  clearTimeout: () => {},
  setImmediate: (fn) => setImmediate(fn),
  TextEncoder, TextDecoder,
  record, deepText, fetchCalls, fetchQueue, results,
  captureOk, changesOk, conflictBody,
});

vm.runInContext(appSrc, context, { filename: "app.js" });

const scenarioSrc = `(async () => {
  const tick = () => new Promise((r) => setImmediate(r));
  const node = (id) => document.getElementById(id);
  const reviewCalls = () => fetchCalls.filter((c) => c.path === "/api/inventory/baseline" || c.path === "/api/inventory/changes");
  const lastCall = (path) => fetchCalls.filter((c) => c.path === path).pop();

  // -- A. Boot: only the /api/auth probe; no review endpoint on load. -------
  await tick(); await tick();
  record("A1-boot-only-auth-probe", fetchCalls.length === 1 && fetchCalls[0].path === "/api/auth",
    "calls=" + JSON.stringify(fetchCalls.map((c) => c.path)));

  session = "sess-A"; csrf = "csrf-A";
  node("library-review").handlers.click();
  await tick();
  record("A2-nav-no-review-requests", reviewCalls().length === 0,
    "reviewCalls=" + reviewCalls().length);

  // -- B. Exact payloads: capture null; review frozen id; replace old id. ---
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_A1", 3, 2)) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  const cap1 = lastCall("/api/inventory/baseline");
  record("B1-capture-exact-null-payload", Boolean(cap1) && cap1.method === "POST" &&
    JSON.stringify(Object.keys(cap1.body).sort()) === '["expected_baseline_id"]' &&
    cap1.body.expected_baseline_id === null && cap1.session === "sess-A",
    "body=" + JSON.stringify(cap1 && cap1.body) + " session=" + (cap1 && cap1.session));
  record("B2-baseline-stored-and-reported", inventoryBaseline !== null && inventoryBaseline.id === "base_A1" &&
    inventoryBaseline.session === "sess-A", "baseline=" + JSON.stringify(inventoryBaseline));
  record("B3-capture-claim-per-file-unverified", deepText(node("inventory-review-status")).includes("Per-file consistency only") &&
    deepText(node("inventory-review-status")).includes("connectivity is unverified"),
    "status='" + deepText(node("inventory-review-status")) + "'");

  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(changesOk()) }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rev1 = lastCall("/api/inventory/changes");
  record("B4-review-exact-frozen-id-payload", Boolean(rev1) && rev1.method === "POST" &&
    JSON.stringify(Object.keys(rev1.body).sort()) === '["baseline_id"]' &&
    rev1.body.baseline_id === "base_A1", "body=" + JSON.stringify(rev1 && rev1.body));

  // Replace: open (no request), cancel (no change), reopen, confirm OLD id.
  node("inventory-baseline-replace").handlers.click();
  await tick();
  record("B5-replace-open-no-request", node("inventory-replace-confirm").hidden === false &&
    reviewCalls().length === 2, "calls=" + reviewCalls().length);
  node("inventory-replace-confirm-no").handlers.click();
  await tick();
  record("B6-replace-cancel-no-change", node("inventory-replace-confirm").hidden === true &&
    inventoryBaseline.id === "base_A1" && reviewCalls().length === 2 &&
    deepText(node("inventory-review-status")).includes("cancelled"),
    "calls=" + reviewCalls().length);
  node("inventory-baseline-replace").handlers.click();
  await tick();
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_A2", 3, 2)) }));
  node("inventory-replace-confirm-yes").handlers.click();
  await tick(); await tick();
  const rep = lastCall("/api/inventory/baseline");
  record("B7-replace-confirm-uses-expected-old-id", Boolean(rep) && rep.body.expected_baseline_id === "base_A1" &&
    inventoryBaseline.id === "base_A2" && reviewCalls().length === 3,
    "body=" + JSON.stringify(rep && rep.body) + " new=" + inventoryBaseline.id);
  record("B8-confirm-panel-closed-after-replace", node("inventory-replace-confirm").hidden === true &&
    inventoryReplaceConfirm === false, "hidden=" + node("inventory-replace-confirm").hidden);

  // Double-click confirm while pending: second click must not send a request.
  node("inventory-baseline-replace").handlers.click();
  await tick();
  let gate;
  const gatePromise = new Promise((r) => { gate = r; });
  fetchQueue.push(() => gatePromise.then(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_A3", 1, 1)) })));
  node("inventory-replace-confirm-yes").handlers.click();
  await tick();
  const beforeDouble = reviewCalls().length;
  node("inventory-replace-confirm-yes").handlers.click();
  await tick();
  record("B9-double-click-confirm-blocked-while-pending", reviewCalls().length === beforeDouble &&
    inventoryReviewPending === true, "calls=" + reviewCalls().length + " pending=" + inventoryReviewPending);
  gate();
  await tick(); await tick();
  record("B10-pending-cleared-own-completion-only", inventoryReviewPending === false &&
    inventoryReviewOwner === null && inventoryBaseline.id === "base_A3",
    "pending=" + inventoryReviewPending + " id=" + inventoryBaseline.id);

  // -- C. Stale confirm panel closed by a direct capture. -------------------
  node("inventory-baseline-replace").handlers.click();
  await tick();
  record("C1-confirm-panel-open", node("inventory-replace-confirm").hidden === false, "hidden=" + node("inventory-replace-confirm").hidden);
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_A4", 1, 1)) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("C2-direct-capture-closes-stale-panel", node("inventory-replace-confirm").hidden === true &&
    inventoryReplaceConfirm === false && inventoryBaseline.id === "base_A4",
    "hidden=" + node("inventory-replace-confirm").hidden + " id=" + inventoryBaseline.id);

  // -- D. Conflict recovery: choices run nothing; explicit action after. ----
  fetchQueue.push(() => ({ status: 409, ok: false, text: async () => JSON.stringify(conflictBody("base_CUR")) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("D1-conflict-shown-no-auto-retry", node("inventory-conflict").hidden === false &&
    node("inventory-conflict-use-current").hidden === false && reviewCalls().length === 6 &&
    deepText(node("inventory-conflict-detail")).includes("base_CUR"),
    "calls=" + reviewCalls().length);
  node("inventory-conflict-use-current").handlers.click();
  await tick();
  record("D2-use-current-adopts-no-request", inventoryBaseline.id === "base_CUR" &&
    inventoryConflict === null && reviewCalls().length === 6,
    "id=" + inventoryBaseline.id + " calls=" + reviewCalls().length);
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(changesOk({ baseline_id: "base_CUR", changes: [], counts: { added: 0, missing: 0, unchanged: 1, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 } })) }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  record("D3-explicit-review-after-choice-uses-adopted-id", Boolean(lastCall("/api/inventory/changes")) &&
    lastCall("/api/inventory/changes").body.baseline_id === "base_CUR" && reviewCalls().length === 7,
    "calls=" + reviewCalls().length);

  // -- E. slots-full: message-only, no conflict panel, no retry. ------------
  const beforeSlots = reviewCalls().length;
  fetchQueue.push(() => ({ status: 409, ok: false, text: async () => JSON.stringify({ error: "inventory_baseline_slots_full", reason: "inventory_baseline_slots_full" }) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("E1-slots-full-message-only-no-panel", node("inventory-conflict").hidden === true &&
    reviewCalls().length === beforeSlots + 1,
    "hidden=" + node("inventory-conflict").hidden + " calls=" + reviewCalls().length);
  record("E2-slots-full-fixed-guidance-no-exception-text",
    node("inventory-review-status").textContent.includes("capacity") &&
    node("inventory-review-status").textContent.includes("not retried") &&
    !node("inventory-review-status").textContent.includes("Exception"),
    "status=" + node("inventory-review-status").textContent);

  // -- F. Transport ambiguity: no auto-retry; local baseline kept. ----------
  const beforeTransport = reviewCalls().length;
  fetchQueue.push(() => Promise.reject(new Error("network down")));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  record("F1-transport-failure-no-retry", reviewCalls().length === beforeTransport + 1 &&
    inventoryReviewPending === false, "calls=" + reviewCalls().length + " pending=" + inventoryReviewPending);
  record("F2-transport-keeps-local-baseline", inventoryBaseline.id === "base_CUR",
    "id=" + inventoryBaseline.id);
  record("F3-transport-honest-guidance", node("inventory-review-status").textContent.includes("not retried"),
    "status=" + node("inventory-review-status").textContent);

  // -- G. Late 409 after logout + re-login + new baseline: no resurrection. -
  let lateGate;
  const latePromise = new Promise((r) => { lateGate = r; });
  fetchQueue.push(() => latePromise.then(() => ({ status: 409, ok: false, text: async () => JSON.stringify(conflictBody("base_OLD")) })));
  node("inventory-review-run").handlers.click();
  await tick();
  const oldPendingDuring = inventoryReviewPending;
  signedOut("logout");
  record("G1-signedout-clears-review-state", inventoryBaseline === null && inventoryConflict === null &&
    node("inventory-conflict").hidden === true && node("inventory-review-results").hidden === true &&
    inventoryReviewPending === false, "baseline=" + JSON.stringify(inventoryBaseline));
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_B1", 2, 1)) }));
  session = "sess-B"; csrf = "csrf-B";
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("G2-new-baseline-after-relogin", inventoryBaseline !== null && inventoryBaseline.id === "base_B1" &&
    inventoryBaseline.session === "sess-B", "baseline=" + JSON.stringify(inventoryBaseline));
  lateGate();
  await tick(); await tick();
  record("G3-late-409-no-resurrection-no-clobber", inventoryConflict === null &&
    node("inventory-conflict").hidden === true && inventoryBaseline.id === "base_B1" &&
    inventoryReviewPending === false && oldPendingDuring === true,
    "conflict=" + JSON.stringify(inventoryConflict) + " id=" + inventoryBaseline.id + " pending=" + inventoryReviewPending);

  // -- H. Late 401 from an OLD request AFTER a new login: existing api()
  //    behaviour. The 401 -> signedOut() line exists at base 945d80b (not
  //    added by this slice). Recorded as an existing limitation; the slice's
  //    guards must still keep review state clean afterwards.
  let late401Gate;
  const late401Promise = new Promise((r) => { late401Gate = r; });
  fetchQueue.push(() => late401Promise.then(() => ({ status: 401, ok: false, text: async () => JSON.stringify({ error: "Local login required." }) })));
  node("inventory-review-run").handlers.click();
  await tick();
  signedOut("logout");
  session = "sess-C"; csrf = "csrf-C";
  late401Gate();
  await tick(); await tick();
  record("H1-late-401-signs-out-current-session-existing-behaviour", session === "",
    "new session wiped by old-request 401 = " + (session === "") +
    " (api() 401->signedOut() exists at base 945d80b; NOT introduced by this slice; a bounded fix would require request-session binding inside api(), which is shared production code outside this slice's authority)");
  record("H2-review-state-stays-clean-after-late-401", inventoryBaseline === null &&
    inventoryConflict === null && node("inventory-conflict").hidden === true &&
    node("inventory-review-results").hidden === true,
    "baseline=" + JSON.stringify(inventoryBaseline) + " conflict=" + JSON.stringify(inventoryConflict));

  // -- I. 401 never presents a 409 choice. ----------------------------------
  session = "sess-D"; csrf = "csrf-D";
  fetchQueue.push(() => ({ status: 401, ok: false, text: async () => JSON.stringify({ error: "Local login required." }) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("I1-401-no-conflict-panel-signed-out", node("inventory-conflict").hidden === true &&
    session === "" && inventoryBaseline === null && inventoryConflict === null,
    "hidden=" + node("inventory-conflict").hidden + " session='" + session + "'");

  // -- J. Malformed 200: never adopted; baseline unchanged; no retry. -------
  session = "sess-E"; csrf = "csrf-E";
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(captureOk("base_E0", 1, 1)) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  const beforeMalformed = reviewCalls().length;
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify({ baseline_id: "not-valid!!", counts: { endpoints: 1, regions: 1 } }) }));
  node("inventory-capture").handlers.click();
  await tick(); await tick();
  record("J1-malformed-capture-not-adopted", inventoryBaseline.id === "base_E0" &&
    deepText(node("inventory-review-status")).includes("malformed") &&
    reviewCalls().length === beforeMalformed + 1,
    "id=" + inventoryBaseline.id + " calls=" + reviewCalls().length);

  // -- K. Truncated detail with non-zero counts: no false 'no changes' claim.-
  // Server 64 KiB overflow path: changes=[] + detail_truncated=true while
  // counts stay truthful (inventory_review.py _response_payload).
  fetchQueue.push(() => ({ status: 200, ok: true, text: async () => JSON.stringify(changesOk({
    baseline_id: "base_E0",
    changes: [],
    counts: { added: 3, missing: 1, unchanged: 0, changed_profile: 0, changed_status: 0, changed_dependencies: 0, changed_reasons: 0, affected_services_total: 0 },
    detail_truncated: true,
  })) }));
  node("inventory-review-run").handlers.click();
  await tick(); await tick();
  const rowsText = deepText(node("inventory-review-rows"));
  const countsRendered = rowsText.includes("Added: 3") && rowsText.includes("Missing: 1");
  const noticeText = node("inventory-review-notice").textContent;
  const falseEmptyClaim = rowsText.includes("No added, missing or changed endpoints");
  record("K1-truncation-notice-and-counts", countsRendered &&
    noticeText.includes("counts only") && noticeText.includes("No missing endpoint is claimed"),
    "counts=" + countsRendered + " notice=" + noticeText);
  record("K2-no-false-empty-comparison-claim-under-truncation", !falseEmptyClaim,
    "rendered='No added, missing or changed endpoints in this comparison' alongside non-zero counts (Added: 3, Missing: 1) and detail_truncated=true — the empty-state sentence contradicts the rendered counts");

  // -- L. Draft/selection untouched across library navigation. --------------
  draft = { service: null, dirty: true, selected: new Set(["ep-keep", "ep-two"]), values: { service_id: "svc-main", port: "8443", region: "*" } };
  const callsBeforeNav = fetchCalls.length;
  node("library-overview").handlers.click();
  node("library-review").handlers.click();
  await tick();
  record("L1-draft-selection-preserved-across-nav", draft.selected.has("ep-keep") && draft.selected.has("ep-two") &&
    draft.selected.size === 2 && draft.dirty === true,
    "selected=" + JSON.stringify([...draft.selected]) + " dirty=" + draft.dirty);
  record("L2-navigation-sends-no-requests", fetchCalls.length === callsBeforeNav,
    "calls=" + fetchCalls.length + " (was " + callsBeforeNav + ")");

  const defectCount = results.filter((r) => r.verdict === "DEFECT").length;
  for (const r of results) console.log(r.verdict.padEnd(7), r.name, r.detail ? "- " + r.detail : "");
  console.log("SUMMARY checks=" + results.length + " defects=" + defectCount);
  return defectCount;
})()`;

vm.runInContext(scenarioSrc, context, { filename: "independent-scenario.js" }).then((defects) => {
  process.exitCode = defects > 0 ? 1 : 0;
}).catch((err) => {
  console.log("HARNESS-ERROR", err && err.stack ? err.stack : String(err));
  process.exitCode = 2;
});