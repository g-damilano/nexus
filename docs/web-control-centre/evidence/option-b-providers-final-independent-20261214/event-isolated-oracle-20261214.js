// Option B providers residual — INDEPENDENT event-isolated oracle (2026-12-14).
// Review evidence file: written by the independent re-test role, NOT by the
// producer. Runs against the CURRENT packaged src/nexus/management/static/app.js
// (SHA-256 180AB3413E3CC2EFCACAB57EF67E54FC9632ACC12A68A88239E7A496AABC35DA,
// machine-verified in this session). node + vm + stub DOM; no browser, no DOM
// engine, no network. All provider snapshots are SYNTHETIC fixtures in this file
// only. No producer harness or oracle was edited or weakened.
//
// Purpose 1 (frozen-harness delta disposition): the frozen 60-assertion provider
// harness now reports 58/60 (exit 1). Its two failures are the CUMULATIVE cancel
// counts at harness lines 459/465. This oracle reproduces those two events in
// isolation and in sequence, counting cancels per event:
//   Event A = frozen section 4 event (pending alpha -> switch to beta -> alpha's
//     own held sample result arrives in the same view). Post-repair, the R2 late
//     reconcile issues ONE cancel for alpha at the response's own revision.
//   Event B = frozen section 10 event (alpha selected at a9, cancel refused,
//     leave the view). ONE cancel for alpha at a9, no retry.
//   Event C = A then B in one session: cumulative cancels = 2, decomposed as
//     A's abandoned-row reconcile + B's leave compensation; each event's own
//     delta is exactly 1. If A issued no cancel or B issued two, or the extra
//     cancel belonged to any event other than A's abandoned reconcile, this file
//     FAILS and the frozen delta would be a real duplicate/stranding defect.
//
// Purpose 2 (providerOperationAbandoned lifecycle inspection): the set is
// id-only. Probes cover mark / consume-once / sign-out clear / failed-request
// survival / newer-operation supersession, plus the CAS-conflict hold lifecycle.
// Probe F is a DEFECT-PRESENCE probe: it asserts what the current source
// actually does on the failed-request-then-return path; a FAIL there means the
// invariant held, a PASS there means the defect is present (labelled as such).

const fs = require("fs");
const path = require("path");
const vm = require("vm");

const appPath = path.resolve(__dirname, "..", "..", "..", "..", "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) { failures += 1; console.log(`FAIL ${label}`); }
  else console.log(`pass ${label}`);
}

// ---------------------------------------------------------------- stub DOM
// Same seam pattern as the producer residual harness (stub DOM, form.reset()
// reaches direct-child inputs, focused-subtree removal drops focus to body).
function makeClassList(node) {
  const set = new Set();
  return {
    add(...names) { for (const n of names) set.add(n); sync(); },
    remove(...names) { for (const n of names) set.delete(n); sync(); },
    toggle(name, force) {
      const on = force === undefined ? !set.has(name) : Boolean(force);
      if (on) set.add(name); else set.delete(name);
      sync();
      return on;
    },
    contains(name) { return set.has(name); },
  };
  function sync() { node.className = [...set].join(" "); }
}

let elementCount = 0;
function makeElement(tag) {
  const node = {
    tagName: String(tag).toUpperCase(),
    nodeType: 1,
    childNodes: [],
    parentNode: null,
    dataset: {},
    attributes: new Map(),
    listeners: new Map(),
    style: {},
    value: "",
    checked: false,
    disabled: false,
    hidden: false,
    open: false,
    id: "",
    className: "",
    textContent: "",
    returnValue: "",
    title: "",
    uid: `el${++elementCount}`,
    classList: null,
    append(...children) {
      for (const child of children) {
        if (child.parentNode) child.parentNode.removeChild(child);
        child.parentNode = this;
        this.childNodes.push(child);
      }
    },
    replaceChildren(...children) {
      for (const child of this.childNodes) detach(child);
      this.childNodes = [];
      this.append(...children);
    },
    removeChild(child) {
      const index = this.childNodes.indexOf(child);
      if (index >= 0) this.childNodes.splice(index, 1);
      detach(child);
    },
    remove() { this.parentNode && this.parentNode.removeChild(this); },
    setAttribute(name, value) { this.attributes.set(name, String(value)); },
    getAttribute(name) { return this.attributes.has(name) ? this.attributes.get(name) : null; },
    removeAttribute(name) { this.attributes.delete(name); },
    addEventListener(type, handler) {
      if (!this.listeners.has(type)) this.listeners.set(type, []);
      this.listeners.get(type).push(handler);
    },
    focus() { document.activeElement = this; },
    querySelectorAll(selector) { return queryAll(this, selector); },
    contains(target) {
      let current = target;
      while (current) {
        if (current === this) return true;
        current = current.parentNode;
      }
      return false;
    },
    getClientRects() { return [{}]; },
    click() {
      for (const handler of this.listeners.get("click") || []) handler({ target: this, preventDefault() {} });
    },
    reset() {
      this.value = "";
      for (const child of this.childNodes) {
        if (typeof child.value === "string") child.value = "";
      }
    },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
  };
  node.classList = makeClassList(node);
  return node;
}

function containsFocused(node) {
  let current = document.activeElement;
  while (current) {
    if (current === node) return true;
    current = current.parentNode;
  }
  return false;
}
function detach(child) {
  if (child.nodeType === 1 && containsFocused(child)) document.activeElement = document.body;
  child.parentNode = null;
}

function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.data;
  return node.childNodes.length ? [...node.childNodes].map(textOf).join("") : (node.textContent || "");
}

function queryAll(root, selector) {
  const out = [];
  const want = String(selector).toUpperCase();
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1) {
      if (child.tagName === want) out.push(child);
      out.push(...queryAll(child, selector));
    }
  }
  return out;
}

const byId = new Map();
function elementById(id) {
  if (!byId.has(id)) {
    const node = makeElement("div");
    node.id = id;
    byId.set(id, node);
  }
  return byId.get(id);
}

const document = {
  activeElement: null,
  body: makeElement("body"),
  getElementById: elementById,
  createElement: makeElement,
  createElementNS: (_ns, tag) => makeElement(tag),
  createTextNode: (data) => ({ nodeType: 3, data: String(data), parentNode: null }),
};

// ------------------------------------------------------------ stub globals
const apiCalls = [];
const routes = new Map();
function route(url, responder) { routes.set(url, responder); }

async function fetchStub(url, options) {
  apiCalls.push({ url, options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  const status = value.status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body ?? value) };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => storage.has(key) ? storage.get(key) : null,
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = { ...sessionStorageStub };

const context = vm.createContext({
  document,
  window: { addEventListener() {}, scrollX: 0, scrollY: 0 },
  scrollX: 0, scrollY: 0, scrollTo() {},
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStub,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:" },
  performance: { now: () => 1000 },
  setTimeout: () => 0,
  clearTimeout: () => {},
  console,
});

// ---------------------------------------------------------------- fixtures
function providerRow(id, name, extra) {
  return {
    id, name, version: "1.0.0", profile_count: 2,
    phase: "credentials_required", credentials_staged: false, setup_hold: false,
    revision: `${id}-rev-1`,
    can_stage: true, can_test: false, can_complete: false, can_cancel: false,
    ...(extra || {}),
  };
}
function snapshot(providers, extra) {
  return { providers, verification_scope: "synthetic", cleanup_hold: false,
    runtime_applied: false, ...(extra || {}) };
}

let providerSnapshot = snapshot([]);
let cancelResponder = null;    // responder for cancel POSTs
let postResponder = null;      // responder for non-cancel POSTs (default: providerSnapshot)
let providerGetFails = false;  // provider GETs fail (no authoritative evidence)
let heldSample = null;         // predicate: hold this sample POST
let heldSampleResolve = null;  // resolve the held sample POST
let heldCancel = null;         // predicate: hold this cancel POST
let heldCancelReject = null;   // reject the held cancel POST

route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", {
  revision: "rev-1",
  services: [{ service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
    incarnation: "inc-a", desired_revision: 1, configured_address: "10.20.0.5:9001" }],
});
route("/api/inventory", { endpoints: [{ endpoint_id: "de-fra-01", status: "static_valid", credential_requirement: "none" }] });
route("/api/status", { configuration_revision: "rev-1", services: [] });
route("/api/service-control", {
  configuration_revision: "rev-1", runtime_binding: "configured", qualification_acquisition: "none",
  services: [{ service_id: "svc-alpha", observed: null, runtime_applied: false, operation_pending: false, cleanup_required: false }],
});
route("/api/accounts", { state: "managed", accounts: [] });
route("/api/login", { csrf: "csrf-second", session: "sess-second" });

route("/api/provider-setup", (options) => {
  if (options.method === "GET") {
    if (providerGetFails) return { status: 503, error: "provider setup unavailable" };
    return providerSnapshot;
  }
  const body = JSON.parse(options.body || "{}");
  if (body.operation === "cancel") {
    if (cancelResponder) return cancelResponder(options);
    if (heldCancel && heldCancel(body)) {
      return new Promise((resolve, reject) => { heldCancelReject = () => resolve({ status: 500, error: "cancel refused" }); });
    }
    return providerSnapshot;
  }
  if (heldSample && heldSample(body)) {
    return new Promise((resolve) => { heldSampleResolve = resolve; });
  }
  if (postResponder) return postResponder(options);
  return providerSnapshot;
});

// ------------------------------------------------------------------ boot
vm.runInContext(source, context);

function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }

document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"));

function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
function providerChips() { return document.getElementById("provider-list").childNodes; }
function chipByPrefix(prefix) {
  return providerChips().find((n) => textOf(n).startsWith(prefix));
}
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function cancelPosts() { return providerPosts().filter((b) => b.operation === "cancel"); }
function resetFixtures() {
  cancelResponder = null;
  postResponder = null;
  providerGetFails = false;
  heldSample = null;
  heldSampleResolve = null;
  heldCancel = null;
  heldCancelReject = null;
}

async function boot(providers, keepCalls) {
  resetFixtures();
  if (!keepCalls) apiCalls.length = 0;
  providerSnapshot = snapshot(providers);
  railByText("Providers").click();
  await flush();
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ================================================================ Event A
  // Frozen section 4 event, isolated: pending alpha -> explicit switch to beta
  // (pending fence blocks a mid-flight cancel; the row is marked abandoned) ->
  // alpha's own held sample result arrives in the SAME view. Post-repair the
  // late branch fires on the marker: exactly ONE cancel for alpha at the
  // response's own revision; the marker is consumed once; no hold; beta is not
  // cancelled and keeps working.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  ok(g("controlView") === "providers" && g("providerProjection") !== null, "A setup: providers view open with evidence");
  chipByPrefix("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "A setup: alpha selected");
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "A setup: alpha sample in flight (pending)");

  const beforeA = cancelPosts().length;
  chipByPrefix("Beta VPN").click(); // explicit switch away from the PENDING row
  await flush();
  ok(cancelPosts().length === beforeA, "A: the switch issues no mid-flight cancel for the pending row");
  ok(g("providerOperationAbandoned").has("alpha"), "A: the switched-away pending row is marked abandoned");
  ok(document.getElementById("provider-select").value === "beta", "A: the switch still selects beta");

  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  const aCancels = cancelPosts().slice(beforeA);
  ok(aCancels.length === 1 && aCancels[0].provider_id === "alpha" && aCancels[0].expected_revision === "alpha-rev-2",
    "A: the abandoned row reconciles exactly once at its own response revision (the frozen harness's extra cancel)");
  ok(!g("providerOperationAbandoned").has("alpha"), "A: the marker is consumed exactly once by that result");
  ok(!g("providerPending").has("alpha") && !g("providerUncertain").has("alpha"),
    "A: no stranded pending and no unconfirmed hold after a successful reconciliation");
  ok(cancelPosts().every((b) => b.provider_id === "alpha"), "A: beta was never cancelled by this event");

  // ================================================================ Event B
  // Frozen section 10 event, isolated on a clean state: alpha selected at a9
  // with a refused cancel compensation on leave. Event-local: exactly ONE
  // cancel at a9; visible unconfirmed hold; never retried.
  await boot([providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "a9" })]);
  chipByPrefix("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "B setup: alpha selected for leave compensation");
  cancelResponder = () => ({ status: 500, error: "cancel refused" });
  const beforeB = cancelPosts().length;
  railByText("Overview").click(); // leave -> closeProviderView -> one cancel
  await flush();
  const bCancels = cancelPosts().slice(beforeB);
  ok(bCancels.length === 1 && bCancels[0].provider_id === "alpha" && bCancels[0].expected_revision === "a9",
    "B: leaving the view issues exactly one cancel for the selected provider at its revision");
  ok(g("providerUncertain").has("alpha"), "B: the refused compensation leaves a visible unconfirmed hold");
  ok(textOf(document.getElementById("message")).includes("Provider cancellation is unconfirmed"),
    "B: the refusal is reported for reconciliation");
  cancelResponder = null;
  const afterB = cancelPosts().length;
  await flush();
  ok(cancelPosts().length === afterB, "B: the failed compensation is never retried");

  // ================================================================ Event C
  // A then B in ONE session (the frozen harness's cumulative sequence). The
  // cumulative cancel count is 2, decomposed as A's abandoned-row reconcile +
  // B's leave compensation. Each event still issues exactly one; the second
  // cancel belongs to B's explicitly selected row at a9, NOT to any newer
  // session or newer operation. This is why the frozen harness's cumulative
  // assertions at lines 459/465 observe 2 where they expect 1.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click(); // mark alpha abandoned while pending
  await flush();
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  const midC = cancelPosts().length;
  ok(midC === 1 && cancelPosts()[0].provider_id === "alpha" && cancelPosts()[0].expected_revision === "alpha-rev-2",
    "C: event A portion issues exactly one abandoned-row cancel (alpha-rev-2)");

  // Re-enter with alpha cancellable at a9 (the frozen harness's section 7/10 state).
  // Keep the cumulative call history so the cumulative cancel count is observable.
  await boot([providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "a9" })], true);
  chipByPrefix("Alpha VPN").click();
  cancelResponder = () => ({ status: 500, error: "cancel refused" });
  railByText("Overview").click();
  await flush();
  cancelResponder = null;
  const cCancels = cancelPosts();
  ok(cCancels.length === 2, "C: cumulative cancels across the sequence = 2 (1 abandoned reconcile + 1 leave compensation)");
  ok(cCancels[0].expected_revision === "alpha-rev-2" && cCancels[1].provider_id === "alpha" && cCancels[1].expected_revision === "a9",
    "C: the extra cancel is the earlier explicitly abandoned alpha operation; the leave event still issues exactly one at a9");
  ok(cCancels[1].operation === "cancel" && !g("providerOperationAbandoned").has("alpha"),
    "C: no abandonment marker survives into the leave event; no newer operation cancels it");

  // ================================================================ Event D
  // Lifecycle: CAS conflict on the abandoned-row reconciliation leaves a visible
  // session-scoped hold, no retry; the hold survives a view close (navigation)
  // and is reconciled only by a later authoritative successful refresh.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click();
  await flush();
  cancelResponder = () => ({ status: 409, error: "provider setup changed", reason: "provider_setup_changed" });
  providerGetFails = true; // the same-result refresh cannot produce evidence (R2-b pattern)
  const beforeD = cancelPosts().length;
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  ok(cancelPosts().length === beforeD + 1 && cancelPosts()[beforeD].expected_revision === "alpha-rev-2",
    "D: the conflicted reconciliation issued exactly one cancel, no silent discard");
  ok(g("providerUncertain").has("alpha") && !g("providerUncertain").has("beta"),
    "D: the CAS conflict holds alpha only; beta is unaffected");
  ok(!g("providerOperationAbandoned").has("alpha"), "D: the marker was consumed once even though the cancel conflicted");
  ok(textOf(document.getElementById("message")).includes("unconfirmed"),
    "D: the conflict is reported for reconciliation, never silently discarded");
  const afterD = cancelPosts().length;
  await flush();
  ok(cancelPosts().length === afterD, "D: no automatic retry after the conflict");

  // Navigation: closing the view must not silently drop the visible hold, and a
  // re-entry whose evidence still cannot be confirmed must not clear it either.
  railByText("Overview").click(); // leave; closeProviderView does not clear holds
  await flush();
  ok(g("providerUncertain").has("alpha"), "D: the visible hold survives a view close (navigation)");
  railByText("Providers").click(); // re-enter; providerGetFails still true -> catch path, no clear
  await flush();
  ok(g("providerUncertain").has("alpha"),
    "D: the hold survives a re-entry whose refresh cannot confirm it");
  // A later authoritative successful refresh reconciles the hold (documented contract).
  providerGetFails = false;
  document.getElementById("provider-refresh").click();
  await flush();
  ok(!g("providerUncertain").has("alpha"),
    "D: a later authoritative successful refresh reconciles the hold (never silently discarded, never retried)");

  // ================================================================ Event E
  // Lifecycle: sign-out clears the abandonment marker with the rest of the
  // provider state (no cross-session leak).
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click();
  await flush();
  ok(g("providerOperationAbandoned").has("alpha"), "E setup: alpha marked abandoned while pending");
  call("signedOut()");
  await flush();
  ok(g("providerOperationAbandoned").size === 0 && g("providerPending").size === 0
      && g("providerUncertain").size === 0 && g("providerOperationOwner").size === 0,
    "E: sign-out clears the abandonment marker and all provider operation state");
  // The old session's in-flight sample must not reconcile in a NEW session.
  const beforeE = cancelPosts().length;
  document.getElementById("token").value = "second-password";
  for (const handler of document.getElementById("login-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  ok(g("session") === "sess-second", "E setup: a new session is established");
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  heldSample = null;
  await flush();
  ok(cancelPosts().length === beforeE, "E: the old session's late result never cancels in the new session");
  ok(g("providerOperationAbandoned").size === 0, "E: no marker leak across the session boundary");

  // ================================================================ Event F
  // Lifecycle probe (DEFECT-PRESENCE): an abandoned row whose operation FAILS
  // never consumes its marker (the catch path returns before the late branch).
  // The marker survives a refresh (refresh clears uncertain, not the marker).
  // Returning to the row and performing a NEW successful operation therefore
  // meets the late branch via the stale marker: the new operation's own result
  // consumes the marker and, when its response reports the row cancellable,
  // issues a cancel of the NEWER work — a mistaken new cancel over fresh staging.
  // The source comment (app.js ~887-888) claims a newer operation supersedes the
  // marker; the code does not clear or consume the marker at issue time, so the
  // supersession happens only through the new result's late branch.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  chipByPrefix("Beta VPN").click(); // mark alpha abandoned while pending
  await flush();
  // The held sample resolves as a REFUSED result (status 500): the abandoned
  // row's operation fails, so the catch path runs and the late branch never does.
  heldSampleResolve({ status: 500, error: "verifier refused" });
  heldSample = null;
  await flush();
  ok(g("providerUncertain").has("alpha"), "F setup: the failed abandoned operation holds alpha uncertain");
  ok(g("providerOperationAbandoned").has("alpha"),
    "F-1 (DEFECT PRESENCE): the failed request never consumes the abandonment marker — it leaks past the failure");

  // Refresh reconciles the uncertain hold but NOT the marker.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, credentials_staged: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]);
  ok(!g("providerUncertain").has("alpha"), "F setup: a fresh view clears the prior uncertain hold");
  ok(g("providerOperationAbandoned").has("alpha"),
    "F-2 (DEFECT PRESENCE): a reload/refresh does not clear the stale abandonment marker");

  // Return to alpha and perform a NEW successful operation. Its response reports
  // alpha cancellable at alpha-rev-3 (the fresh staging). The stale marker fires
  // the late branch on THIS operation's result: the marker is consumed and a
  // cancel of the NEWER staging is issued — the user never asked for it.
  chipByPrefix("Alpha VPN").click();
  const beforeF = cancelPosts().length;
  postResponder = () => snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-3" }),
    providerRow("beta", "Beta VPN"),
  ]);
  document.getElementById("provider-username").value = "fresh-user";
  document.getElementById("provider-password").value = "fresh-pass";
  for (const handler of document.getElementById("provider-credentials-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  postResponder = null;
  const fCancels = cancelPosts().slice(beforeF);
  ok(fCancels.length === 1 && fCancels[0].provider_id === "alpha" && fCancels[0].expected_revision === "alpha-rev-3",
    "F-3 (DEFECT PRESENCE): a NEW successful operation over the stale marker issues a mistaken cancel of the newer staging");
  ok(!g("providerOperationAbandoned").has("alpha"), "F-3: the stale marker is consumed by the newer operation's result (at-most-once holds)");

  // Contrast: with NO stale marker, the same new operation issues no cancel.
  await boot([
    providerRow("alpha", "Alpha VPN", { can_test: true, credentials_staged: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]);
  call("providerOperationAbandoned.delete('alpha')"); // clean-slate control
  chipByPrefix("Alpha VPN").click();
  const beforeG = cancelPosts().length;
  postResponder = () => snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-3" }),
    providerRow("beta", "Beta VPN"),
  ]);
  document.getElementById("provider-username").value = "fresh-user";
  document.getElementById("provider-password").value = "fresh-pass";
  for (const handler of document.getElementById("provider-credentials-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  postResponder = null;
  ok(cancelPosts().length === beforeG, "G (control): with no stale marker, the same new operation issues no cancel");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR", error);
  process.exit(1);
});
