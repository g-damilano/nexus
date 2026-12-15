// Option B providers residual gates — R1/R2 counterexamples (2026-12-14).
// Companion to the independent-review residuals left after the 2026-12-14
// repair slice; producer-owned evidence for the residual repair receipt.
// Every gate asserts the POST-REPAIR invariant and runs against the CURRENT
// packaged src/nexus/management/static/app.js — no --prefix reconstruction:
// against the pre-repair app the R1/R2 gates fail (genuine RED, captured in
// docs/web-control-centre/evidence/option-b-providers-residual-20261214/),
// and after the residual repair they pass (GREEN).
//
// Residuals covered (from the independent review of the Option B providers
// slice, pre-patch app.js SHA-256 31ECD5CA736E6CFB42A371C8ADA49E0E170893462F0FC15828EB063610049BFA):
//   R1: cancelProviderDraft's catch adds providerUncertain and messages
//       BEFORE the session fence, so a cancel refused under an old session
//       holds the NEW session's provider (phantom uncertain hold).
//   R2: switching away from a PENDING provider issues no cancel and marks
//       nothing, so when the in-flight operation's result arrives in the same
//       view the late-reconcile branch (epoch-change only) never fires and the
//       row stays staged/unreconciled — a silent discard of server-side
//       staging.
//
// Pattern: docs/web-control-centre/option-b-providers-repair-harness-20261214.js
// (node + vm + stub DOM; no browser, no DOM engine, no network). All provider
// snapshots are SYNTHETIC fixtures in this file only; no real VPN login, no
// persistent provider account, no runtime/browser/network access.
// Exit 0 = all gates passed; exit 1 = gate failure or harness error.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) { failures += 1; console.log(`FAIL ${label}`); }
  else console.log(`pass ${label}`);
}

// ---------------------------------------------------------------- stub DOM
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
    // A form's reset() clears every input it contains; the credential inputs
    // are wired as direct children of the credentials form (index.html:78-82).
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

// Browser-fidelity seam: removing a subtree that contains the focused element
// drops focus to <body> (repair-harness seam).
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
  let text = node.textContent || "";
  for (const child of node.childNodes) text += textOf(child);
  return text;
}

// Selector support: bare tag names and ".class" (the code under test uses "button").
function queryAll(root, selector) {
  const trimmed = selector.trim();
  const classWant = /^\.([A-Za-z][\w-]*)$/.exec(trimmed);
  const tagWant = classWant ? null : trimmed.toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1) {
      const tagOk = !tagWant || tagWant === child.tagName;
      const classOk = !classWant || child.classList.contains(classWant[1]);
      if (tagOk && classOk) out.push(child);
    }
    out.push(...queryAll(child, selector));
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
// Minimal boot fixtures (same shape as the repair harness boot).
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

// Mutable provider-route state.
let providerSnapshot = snapshot([]);
let cancelResponder = null;                       // governs cancel POSTs
let providerGetFails = false;                     // make provider GETs fail (refresh without evidence)
let heldSample = null;                            // predicate: hold this sample POST
let heldSampleResolve = null;                     // resolve the held sample POST
let heldCancel = null;                            // predicate: hold this cancel POST
let heldCancelReject = null;                      // reject the held cancel POST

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

route("/api/provider-setup", (options) => {
  if (options.method === "GET") {
    if (providerGetFails) return { status: 503, error: "provider setup unavailable" };
    return providerSnapshot;
  }
  const body = JSON.parse(options.body || "{}");
  if (body.operation === "cancel") {
    if (cancelResponder) return cancelResponder(options);
    if (heldCancel && heldCancel(body)) {
      return new Promise((resolve, reject) => { heldCancelReject = () => reject(new Error("cancel refused late")); });
    }
    return providerSnapshot;
  }
  if (heldSample && heldSample(body)) {
    return new Promise((resolve) => { heldSampleResolve = resolve; });
  }
  return providerSnapshot;
});

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }

// Mirror the real form topology: credential inputs are direct children of the
// credentials form, so form.reset() reaches them.
document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"));

function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
// V10 providers STAGE A (real rows, 2026-12-15): #provider-list renders one row
// wrapper per real DTO (plus a heading and notes) keyed by dataset.providerKey;
// the actionable node is the row's "Review setup" button. providerChips() keeps
// one entry per DTO (rows); chipByPrefix returns the row's action button so every
// existing .click()/.focus() site selects exactly as before.
function providerRows() {
  return document.getElementById("provider-list").childNodes
    .filter((n) => n.dataset && n.dataset.providerKey);
}
function providerChips() { return providerRows(); }
function providerActionOf(row) {
  return queryAll(row, "button").find((n) => n.dataset.providerKey);
}
function chipByPrefix(prefix) {
  const row = providerRows().find((n) => textOf(n).startsWith(prefix));
  return row ? providerActionOf(row) : undefined;
}
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function cancelPosts() { return providerPosts().filter((b) => b.operation === "cancel"); }
function setSecrets(user, pass) {
  document.getElementById("provider-username").value = user;
  document.getElementById("provider-password").value = pass;
}
async function leaveAndEnter(providers) {
  providerSnapshot = snapshot(providers);
  railByText("Overview").click();
  await flush();
  railByText("Providers").click();
  await flush();
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ================================================================ R1
  // Session fence on the cancel compensation's failure path: a cancel refused
  // under an OLD session must never mark the NEW session's provider uncertain
  // (phantom hold) — the hold and its message are session-scoped.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "alpha-rev-1" })]);
  ok(g("session") === "sess-fixture", "R1 setup: first session active");
  chipByPrefix("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "R1 setup: alpha selected");

  // Hold the leave compensation's cancel POST in flight under session A.
  heldCancel = (body) => body.operation === "cancel" && body.provider_id === "alpha";
  railByText("Overview").click(); // leave -> closeProviderView -> cancelProviderDraft (held)
  await flush();
  ok(cancelPosts().length === 1, "R1 setup: leave issued exactly one cancel (held in flight)");

  // Session A ends; a NEW session signs in and re-enters the providers view.
  call("signedOut()");
  await flush();
  ok(g("session") === "" && g("providerUncertain").size === 0,
    "R1 setup: sign-out ends the session and clears the uncertain set");
  document.getElementById("token").value = "second-password";
  for (const handler of document.getElementById("login-form").listeners.get("submit") || []) {
    handler({ preventDefault() {} });
  }
  await flush();
  ok(g("session") === "sess-second", "R1 setup: second session established through the real login form");
  railByText("Providers").click(); // re-enter under the new session
  await flush();
  ok(g("controlView") === "providers" && g("providerProjection") !== null,
    "R1 setup: providers view re-entered under the new session");

  // The old session's cancel is now refused. Capture the new session's state.
  const uncertainBefore = [...g("providerUncertain")];
  const messageBefore = textOf(document.getElementById("message"));
  heldCancelReject();
  await flush();
  heldCancel = null;
  ok([...g("providerUncertain")].join("|") === uncertainBefore.join("|"),
    "R1-a: a cancel refused under an old session never marks the new session's provider uncertain");
  ok(!g("providerUncertain").has("alpha"),
    "R1-a: no phantom uncertain hold on alpha in the new session");
  ok(textOf(document.getElementById("message")) === messageBefore,
    "R1-a: the new session's message is untouched by the old session's refusal");
  ok(cancelPosts().length === 1, "R1-a: no retry of the refused cancel (never retried)");

  // ================================================================ R2
  // Switching away from a PENDING provider must still reconcile that row when
  // the in-flight operation's own result arrives: the late-reconcile branch
  // fires on the abandonment marker, once, with the response's own CAS
  // revision — never a silent discard, and never a cancel over newer staging.
  await leaveAndEnter([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "R2 setup: alpha selected");
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // sample POST held -> alpha pending
  await flush();
  ok(g("providerPending").has("alpha"), "R2 setup: alpha sample request in flight (held)");

  const beforeSwitchCancels = cancelPosts().length;
  chipByPrefix("Beta VPN").click(); // explicit switch away from the PENDING row
  await flush();
  ok(cancelPosts().length === beforeSwitchCancels,
    "R2 setup: the pending fence still blocks a mid-flight cancel on switch");
  ok(document.getElementById("provider-select").value === "beta",
    "R2 setup: the switch still selects the new provider");

  // The in-flight operation's result arrives in the SAME view. Its response
  // reports alpha cancellable at alpha-rev-2; the abandoned row must be
  // reconciled once with that exact CAS revision.
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  await flush();
  heldSample = null;
  const reconciles = cancelPosts().slice(beforeSwitchCancels);
  ok(reconciles.length === 1 && reconciles[0].provider_id === "alpha"
    && reconciles[0].expected_revision === "alpha-rev-2",
    "R2-a: the abandoned pending row reconciles once with its own CAS revision");
  ok(!g("providerUncertain").has("alpha"),
    "R2-a: a successful reconciliation leaves no unconfirmed hold");
  ok(!g("providerPending").has("alpha"),
    "R2-a: the abandoned row's pending state is cleared by its own result");

  // Conflict on the abandoned-row reconciliation: a visible, session-scoped
  // hold on the affected provider only — never a silent discard, never retried.
  // The hold persists until an authoritative refresh reconciles it: with the
  // same-result refresh unable to produce evidence (failed GET), the hold must
  // survive; a later successful refresh reconciles it (documented contract —
  // the hold is never silently discarded by a refresh that cannot confirm).
  await leaveAndEnter([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "R2-b setup: alpha sample request in flight (held)");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  cancelResponder = () => ({ status: 409, error: "provider setup changed", reason: "provider_setup_changed" });
  providerGetFails = true; // the same-result refresh cannot produce evidence
  const beforeConflictCancels = cancelPosts().length;
  heldSampleResolve(snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]));
  await flush();
  heldSample = null;
  cancelResponder = null;
  ok(cancelPosts().length === beforeConflictCancels + 1,
    "R2-b: the conflicted reconciliation issued exactly one cancel (no silent discard)");
  ok(g("providerUncertain").has("alpha"),
    "R2-b: a CAS conflict leaves a visible unconfirmed hold while no authoritative refresh confirmed it");
  ok(!g("providerUncertain").has("beta"),
    "R2-b: the unrelated provider is not disabled by the conflict");
  ok(textOf(document.getElementById("message")).includes("unconfirmed"),
    "R2-b: the conflict is reported for reconciliation, never silently discarded");
  const afterConflict = cancelPosts().length;
  await flush();
  ok(cancelPosts().length === afterConflict, "R2-b: no automatic retry after the conflict");
  // A successful authoritative refresh reconciles the unconfirmed hold.
  providerGetFails = false;
  document.getElementById("provider-refresh").click();
  await flush();
  ok(!g("providerUncertain").has("alpha"),
    "R2-b: the authoritative refresh reconciles the unconfirmed hold");

  // ================================================================ R3
  // Ownership safety: an abandoned pending row's late result must never cancel
  // credentials staged by a NEWER operation on the same row (ownership fence).
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" })]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A (held), pending
  await flush();
  ok(g("providerPending").has("alpha"), "R3 setup: operation A in flight (held)");
  // Leave while A is pending, reopen, reselect alpha, then issue operation C
  // (cancel — the only operation that bypasses the pending fence): C supersedes
  // A's owner entry, so A's late result must not cancel over C's staging.
  railByText("Overview").click(); // leave (alpha not cancellable then -> no cancel)
  await flush();
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-2" })]);
  railByText("Providers").click(); // reopen; A's owner entry still owned by A
  await flush();
  ok(g("providersViewActive") === true, "R3 setup: view reopened (A's late result must still be ownership-fenced)");
  chipByPrefix("Alpha VPN").click(); // reselect alpha for operation C
  const beforeStaleCancels = cancelPosts().length;
  document.getElementById("provider-cancel").click(); // operation C (supersedes A's entry)
  await flush();
  ok(!g("providerPending").has("alpha"), "R3 setup: the superseding cancel operation completed");
  const cancelsAfterC = cancelPosts().length;
  ok(cancelsAfterC === beforeStaleCancels + 1, "R3 setup: C issued its own cancel");
  heldSampleResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true, can_cancel: true, revision: "alpha-rev-8" })]));
  await flush();
  heldSample = null;
  ok(cancelPosts().length === cancelsAfterC,
    "R3-a: superseded late result never cancels (ownership fence; newer staging preserved)");

  // ================================================================ S
  // Sign-out clears the abandonment state with the rest of the provider state.
  await leaveAndEnter([
    providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN"),
  ]);
  chipByPrefix("Alpha VPN").click();
  heldSample = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "S setup: alpha pending");
  chipByPrefix("Beta VPN").click(); // abandon alpha while pending
  await flush();
  call("signedOut()");
  await flush();
  // Pre-fix the abandonment state does not exist yet; the gate is a post-fix
  // invariant (typeof is safe for an undeclared binding).
  ok(vm.runInContext("typeof providerOperationAbandoned === 'undefined' || providerOperationAbandoned.size === 0", context),
    "S-a: sign-out clears the abandonment state");
  ok(g("providerPending").size === 0 && g("providerUncertain").size === 0,
    "S-a: sign-out clears pending and uncertain sets");
  ok(g("providerSelectedId") === "", "S-a: sign-out clears the committed selection mirror");

  // -- V10 providers layout unit STAGE A (2026-12-15): the two inert namespace
  //   hooks land in the REAL shipped markup and app.js stays keyed on none of
  //   them. This harness's stub DOM does not parse index.html, so the hook
  //   contract is verified against the shipped files directly. No CSS is landed
  //   in STAGE A; row/identity/state/action styling is a later STAGE B slice.
  const v10Markup = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "index.html"), "utf8");
  const v10Providers = v10Markup.slice(v10Markup.indexOf('<section id="providers"'), v10Markup.indexOf('<section id="editor"'));
  ok(v10Providers.includes('class="nx-panel nx-stack nx-v10-service-providers"'),
    "V10-A: the providers pane root carries nx-v10-service-providers");
  ok(v10Providers.includes('id="provider-list" class="nx-stack nx-v10-providers"'),
    "V10-A: the provider-list container carries nx-v10-providers");
  ok(v10Providers.split("nx-v10-service-providers").length === 2 && v10Providers.split("nx-v10-providers").length === 2,
    "V10-A: each V10 hook appears exactly once in the providers pane");
  ok(!fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-service-providers")
    && !fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-providers"),
    "V10-A: app.js carries no logic keyed on the inert hooks");

  // -- V10 providers STAGE A real rows (2026-12-15): the shipped renderer
  //   contract, verified against the shipped app.js exactly like the V10-A
  //   markup checks above (the behavioural row coverage lives in the main
  //   harness §15; this harness's chipByPrefix selections already exercise the
  //   keyed row wrappers and their Review setup actions throughout).
  const v10App = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8");
  const v10Renderer = v10App.slice(v10App.indexOf("function renderProviderList("), v10App.indexOf("\nfunction cancelProviderDraft("));
  ok(v10Renderer.includes('element("h3", "Provider libraries"')
      && v10Renderer.includes("rowNode.dataset.providerKey = row.id;")
      && v10Renderer.includes("node.dataset.providerKey = row.id;")
      && v10Renderer.includes('button("Review setup", () => selectProvider(row.id))'),
    "V10-B: the renderer emits keyed real rows under the neutral heading with the Review setup action");
  ok(["nx-v10-provider-row", "nx-v10-provider-identity", "nx-v10-provider-library",
      "nx-v10-provider-state", "nx-v10-provider-action"].every((hook) => v10Renderer.includes(hook))
      && v10Renderer.includes("connectivity is not established by this count.")
      && !v10Providers.includes("nx-v10-provider-row"),
    "V10-B: the five dynamic Stage-B hooks are renderer-emitted, the count text disclaims connectivity, and the static markup carries no row hook");

  console.log(`\n${checks - failures}/${checks} assertions passed; failures: ${failures}`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});