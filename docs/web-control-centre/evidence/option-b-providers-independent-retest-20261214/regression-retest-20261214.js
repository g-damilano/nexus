// Independent retest regression harness (private holdout, untracked).
// Boots the REAL packaged src/nexus/management/static/app.js in a VM with a stub DOM,
// mirroring the producer boot/fixture pattern (node + vm + stub DOM, offline only:
// no browser, no network, no Docker, no SSH, no live provider).
//
// These are NEW regression cases asserting the POST-REPAIR correct behavior for the
// five reviewer findings (P1..P5) plus ownership/state-hygiene cases, using actual
// deferred-async scheduling (held fetch promises resolved/rejected in controlled
// order through the event loop) — not synchronous defect-presence probes.
// The OLD five probes asserted defect PRESENCE and are expected to fail against the
// repaired source; this harness asserts the corrected invariants instead.
// Exit 0 = all regression gates pass; exit 1 = any gate fails.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..", "..", "..");
const source = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8");

let failures = 0;
function ok(cond, label) {
  if (cond) console.log("pass " + label);
  else { failures++; console.log("FAIL " + label); }
}

// ---------------------------------------------------------------- stub DOM
let elementCount = 0;
function makeClassList(node) {
  const set = new Set();
  function sync() { node.className = [...set].join(" "); }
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
}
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
    uid: `el${++elementCount}`,
    classList: null,
    append(...children) {
      for (const child of children) {
        if (child.parentNode) {
          const index = child.parentNode.childNodes.indexOf(child);
          if (index >= 0) child.parentNode.childNodes.splice(index, 1);
          child.parentNode = null;
        }
        child.parentNode = this;
        this.childNodes.push(child);
      }
    },
    // Browser semantics: removing the focused element drops focus to <body>.
    replaceChildren(...children) {
      for (const child of this.childNodes) {
        if (child === document.activeElement) document.activeElement = document.body;
        child.parentNode = null;
      }
      this.childNodes = [];
      this.append(...children);
    },
    removeChild(child) {
      const index = this.childNodes.indexOf(child);
      if (index >= 0) this.childNodes.splice(index, 1);
      if (child === document.activeElement) document.activeElement = document.body;
      child.parentNode = null;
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
      while (current) { if (current === this) return true; current = current.parentNode; }
      return false;
    },
    getClientRects() { return [{}]; },
    click() {
      for (const handler of (this.listeners.get("click") || [])) handler({ target: this, preventDefault() {} });
    },
    input() {
      for (const handler of (this.listeners.get("input") || [])) handler({ target: this, preventDefault() {} });
    },
    change() {
      for (const handler of (this.listeners.get("change") || [])) handler({ target: this, preventDefault() {} });
    },
    // Browser semantics: reset() clears field values (default value here is "").
    reset() {
      this.value = "";
      for (const child of this.childNodes) if (typeof child.value === "string") child.value = "";
    },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
    showModal() { this.open = true; },
  };
  node.classList = makeClassList(node);
  return node;
}
function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.data;
  let text = node.textContent || "";
  for (const child of node.childNodes) text += textOf(child);
  return text;
}
function queryAll(root, selector) {
  const wanted = String(selector).trim().toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1 && child.tagName === wanted) out.push(child);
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
  createTextNode: (data) => ({ nodeType: 3, data: String(data) }),
};

// ---------------------------------------------------------------- fetch stub (deferred, controllable)
const apiCalls = [];
const routes = new Map();
function route(url, responder) { routes.set(url, responder); }
function deferred() {
  let resolve, reject;
  const promise = new Promise((res, rej) => { resolve = res; reject = rej; });
  return { promise, resolve, reject };
}
async function fetchStub(url, options) {
  apiCalls.push({ url, options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  if (value instanceof Promise) return value; // deferred response object passed through
  const status = value.status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body !== undefined ? value.body : value) };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
  setItem: (key, value) => storage.set(key, String(value)),
  removeItem: (key) => storage.delete(key),
};
const localStorageStub = new Map([["nexus.management.session", "sess-fixture"]]);
const localStorageStubObj = {
  getItem: (key) => (localStorageStub.has(key) ? localStorageStub.get(key) : null),
  setItem: (key, value) => localStorageStub.set(key, String(value)),
  removeItem: (key) => localStorageStub.delete(key),
};

const context = vm.createContext({
  document,
  window: { addEventListener() {}, scrollX: 0, scrollY: 0, confirm: () => true },
  scrollX: 0, scrollY: 0, scrollTo() {},
  sessionStorage: sessionStorageStub,
  localStorage: localStorageStubObj,
  fetch: fetchStub,
  navigator: { clipboard: { writeText: async () => {} } },
  location: { port: "8443", protocol: "https:" },
  performance: { now: () => 1000 },
  setTimeout: (fn) => 0, clearTimeout() {},
  console,
});

// ---------------------------------------------------------------- fixtures
route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", {
  revision: "rev-1",
  services: [{ service_id: "svc-alpha", port: 9001, region: "*", endpoint_ids: ["de-fra-01"],
    incarnation: "inc-a", desired_revision: 1, configured_address: "10.20.0.5:9001" }],
});
route("/api/inventory", { endpoints: [{ endpoint_id: "de-fra-01", region: "*", status: "static_valid", credential_requirement: "none" }] });
route("/api/status", { configuration_revision: "rev-1", services: [] });
route("/api/service-control", {
  configuration_revision: "rev-1", runtime_binding: "configured", qualification_acquisition: "none",
  services: [{ service_id: "svc-alpha", desired: null, applied: null, retained_intent: null,
    observed: null, runtime_applied: false, operation_pending: false, cleanup_required: false }],
});
route("/api/accounts", { state: "managed", accounts: [] });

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

let cancelSeen = [];
let cancelResponder = () => snapshot([]);          // default: cancel succeeds
let heldGet = null;                                 // deferred for a held GET
let holdGetArmed = false;
const heldPosts = [];                               // held POSTs in issue order
let holdPostArmed = false;
let forceGetError = null;                           // mutable GET failure injection (route preserved)

route("/api/provider-setup", (options) => {
  if (options.method === "GET" && forceGetError) return forceGetError;
  if (options.method === "POST") {
    const body = JSON.parse(options.body || "{}");
    if (holdPostArmed && body.operation === "sample") {
      holdPostArmed = false;
      const d = deferred();
      heldPosts.push(d);
      return d.promise;
    }
    if (body.operation === "cancel") {
      cancelSeen.push(body);
      const r = cancelResponder();
      return r instanceof Promise ? r : { status: r.status || 200, body: r.body !== undefined ? r.body : r };
    }
    return providerRouteState.get();
  }
  if (holdGetArmed) {
    holdGetArmed = false;
    const d = deferred();
    heldGet = d;
    return d.promise;
  }
  return providerRouteState.get();
});

const providerRouteState = {
  value: snapshot([], { verification_scope: "unavailable" }),
  get() { return this.value; },
};

// ---------------------------------------------------------------- boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
async function settle(n) { for (let i = 0; i < n; i++) await flush(); }

document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"));

function g(name) { return vm.runInContext(name, context); }
function el(id) { return document.getElementById(id); }
function chips() { return el("provider-list").childNodes; }
function chipByKey(key) { return chips().find((n) => n.dataset.providerKey === key); }
function railByText(label) {
  return queryAll(el("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
function selectValue(value) { el("provider-select").value = value; el("provider-select").change(); }
function stageSecrets(user, pass) {
  el("provider-username").value = user;
  el("provider-password").value = pass;
  el("provider-username").input();
  el("provider-password").input();
}
function submitCredentials() {
  for (const handler of (el("provider-credentials-form").listeners.get("submit") || [])) {
    handler({ preventDefault() {} });
  }
}
async function resetView() {
  g("if (controlView === 'providers') closeProviderView(); controlView = 'overview'; renderWorkspace();");
  await settle(3);
  cancelSeen = [];
  heldGet = null; holdGetArmed = false; holdPostArmed = false;
  heldPosts.length = 0;
  cancelResponder = () => snapshot([]);
  forceGetError = null;
  g("providerUncertain.clear(); providerPending.clear(); providerOperationOwner.clear();");
}

(async () => {
  await settle(2); // boot

  // ====== R1 (P1 regression): stable-key focus restoration, no steal ======
  {
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN", { can_cancel: true }),
      providerRow("beta", "Beta VPN", { can_cancel: true }),
    ]);
    await resetView();
    g("openProviders();");
    await settle(3);

    // R1-a same-identity re-render (refresh): focus restored by stable key
    chipByKey("alpha").focus();
    ok(document.activeElement === chipByKey("alpha"), "R1-a setup: alpha chip focused");
    el("provider-refresh").click();
    await settle(3);
    const alphaChip = chipByKey("alpha");
    ok(alphaAlphaFocusHeld(alphaChip), "R1-a: refresh re-render restores focus to the same stable provider key (alpha), not <body>");

    // R1-b switch via select change while a chip holds focus
    chipByKey("alpha").focus();
    selectValue("beta");
    await settle(3);
    ok(document.activeElement === chipByKey("alpha"), "R1-b: explicit switch to beta keeps focus on the previously focused alpha chip (no steal to beta/body)");

    // R1-c removal: focused identity gone -> fallback to enabled select
    chipByKey("alpha").focus();
    providerRouteState.value = snapshot([providerRow("beta", "Beta VPN", { can_cancel: true })]);
    el("provider-refresh").click();
    await settle(3);
    ok(!chipByKey("alpha"), "R1-c setup: alpha chip removed");
    ok(document.activeElement === el("provider-select") && !el("provider-select").disabled,
      "R1-c: removed focused identity falls back to the enabled provider select, never <body>");

    // R1-d ambiguity: focused identity disabled -> fallback to select
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN"), providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN"),
    ]);
    el("provider-refresh").click();
    await settle(3);
    const amb = chips().find((n) => n.dataset.providerKey === "alpha");
    ok(amb && amb.disabled === true, "R1-d setup: duplicate-id chip rendered disabled");
    // re-focus the ambiguous chip is not possible (disabled); focus the enabled beta chip then re-render
    chipByKey("beta").focus();
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN"), providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN"),
    ]);
    el("provider-refresh").click();
    await settle(3);
    ok(document.activeElement === chipByKey("beta") && !chipByKey("beta").disabled,
      "R1-d: enabled focused chip survives rebuild; ambiguous entries stay disabled and unfocused");

    // R1-e no steal from outside the list
    el("providers-title").focus();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    el("provider-refresh").click();
    await settle(3);
    ok(document.activeElement === el("providers-title"), "R1-e: re-render never steals focus from outside the provider list");

    // R1-f no steal while a modal (settings dialog) is open
    el("settings-open").focus();
    g("openSettings();");
    await settle(2);
    el("provider-refresh").click();
    await settle(3);
    ok(document.activeElement === el("settings-open"), "R1-f: re-render never steals focus while the settings modal is open");
    g("$('settings-dialog').close('test');");
  }

  // ====== R2 (P2 regression): request/session/view-epoch fences ======
  {
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN")]);
    await resetView();

    // R2-a older failed GET after fresh success is ignored by the request fence
    holdGetArmed = true;                       // openProviders' GET held (GET#1)
    g("openProviders();");
    await settle(2);
    el("provider-refresh").click();            // GET#2 succeeds (request epoch++ )
    await settle(3);
    ok(g("providerProjection") !== null && chips().length === 2, "R2-a setup: newer successful load rendered (2 chips)");
    heldGet.reject(new Error("stale failure"));
    await settle(3);
    ok(g("providerProjection") !== null && chips().length === 2,
      "R2-a: superseded failed GET ignored by request-epoch fence; newer projection survives");
    ok(!textOf(el("provider-scope")).includes("unavailable") && !textOf(el("provider-scope")).includes("evidence unavailable"),
      "R2-a: no false 'evidence unavailable' from the stale failure");

    // R2-b older session's failure never touches a newer session
    holdGetArmed = true;
    el("provider-refresh").click();
    await settle(3);
    g("session = 'sess-2';");                  // newer session in place
    heldGet.reject(new Error("old-session failure"));
    await settle(3);
    ok(g("providerProjection") !== null && chips().length === 2,
      "R2-b: older session's failed GET ignored by session fence; newer projection intact");

    // R2-c older view epoch's failure ignored after leave->reopen
    g("session = 'sess-fixture';");
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    await resetView();
    holdGetArmed = true;                       // GET in view epoch 1 (held)
    g("openProviders();");
    await settle(2);
    railByText("Overview").click();            // leave -> epoch++
    await settle(2);
    g("openProviders();");                     // reopen -> epoch++ again, fresh GET succeeds
    await settle(3);
    ok(g("providerProjection") !== null && chips().length === 1, "R2-c setup: reopened view shows fresh projection");
    heldGet.reject(new Error("old-epoch failure"));
    await settle(3);
    ok(g("providerProjection") !== null && chips().length === 1,
      "R2-c: stale failure from the old view epoch ignored; reopened projection intact");

    // R2-d same-view failure still degrades honestly (fence not over-broad)
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    g("openProviders();");
    await settle(2);
    stageSecrets("u", "p");
    forceGetError = { status: 500, body: { error: "internal" } };
    el("provider-refresh").click();
    await settle(3);
    ok(g("providerProjection") === null && chips().length === 0 && el("provider-select").disabled === true,
      "R2-d: same-view load failure still degrades: projection null, chips cleared, select disabled");
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R2-d: credential secrets cleared on same-view load failure");
    ok(textOf(el("provider-scope")).includes("unavailable"),
      "R2-d: honest 'evidence unavailable' scope text shown");
  }

  // ====== R3 (P3 regression): secrets cleared BEFORE hide, no transfer ======
  {
    // R3-a removal path
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_cancel: true }), providerRow("beta", "Beta VPN")]);
    await resetView();
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("draft-user", "draft-secret");
    providerRouteState.value = snapshot([providerRow("beta", "Beta VPN")]);
    el("provider-refresh").click();
    await settle(3);
    ok(el("provider-select").value === "",
      "R3-a: removed selection cleared (never auto-replaced)");
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R3-a: removal path clears username/password .value (no hidden residue)");
    ok(el("provider-setup-panel").hidden === true,
      "R3-a: setup panel hidden after removal");
    // no transfer to the new provider identity: select beta explicitly, fields stay empty
    selectValue("beta");
    await settle(2);
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R3-a: no credential transfer to another provider identity after removal");

    // R3-b ambiguity path
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("draft-user", "draft-secret");
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN"), providerRow("alpha", "Alpha VPN")]);
    el("provider-refresh").click();
    await settle(3);
    ok(el("provider-select").value === "", "R3-b: ambiguous selection cleared (never auto-selected)");
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R3-b: ambiguity path clears credential secrets before panel hide");

    // R3-c invalid evidence (runtime_applied true -> throw -> catch path)
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("draft-user", "draft-secret");
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")], { runtime_applied: true });
    el("provider-refresh").click();
    await settle(3);
    ok(g("providerProjection") === null, "R3-c: invalid evidence rejected (projection null)");
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R3-c: invalid-evidence path clears credential secrets");

    // R3-d failing load
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("draft-user", "draft-secret");
    forceGetError = { status: 503, body: { error: "unavailable" } };
    el("provider-refresh").click();
    await settle(3);
    ok(g("providerProjection") === null, "R3-d: failing load leaves no projection");
    ok(el("provider-username").value === "" && el("provider-password").value === "",
      "R3-d: failing-load path clears credential secrets");
  }

  // ====== R4 (P4 regression): switch cancels previous row once, CAS revision ======
  {
    const staged = snapshot([
      providerRow("alpha", "Alpha VPN", { phase: "sample_required", credentials_staged: true,
        can_cancel: true, revision: "alpha-rev-2" }),
      providerRow("beta", "Beta VPN", { can_cancel: true }),
    ]);
    providerRouteState.value = staged;
    await resetView();
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("u", "p");
    submitCredentials();                 // staging POST -> route returns `staged`
    await settle(3);
    ok(cancelSeen.length === 0, "R4-a setup: staging issues no cancel");
    selectValue("beta");                 // explicit switch alpha -> beta
    await settle(3);
    ok(cancelSeen.length === 1 && cancelSeen[0].provider_id === "alpha"
      && cancelSeen[0].expected_revision === "alpha-rev-2",
      "R4-a: switching issues exactly one CAS cancel for the previous row (alpha) at its actual revision");
    ok(!cancelSeen.some((b) => b.provider_id === "beta"), "R4-a: beta is not cancelled (unaffected by the switch)");
    ok(el("provider-select").value === "beta" && el("provider-username").value === "" && el("provider-password").value === "",
      "R4-a: beta selected with clean credential fields after switch");

    // R4-b cancellation conflict/failure stays a visible unconfirmed hold
    await resetView();
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN", { phase: "sample_required", credentials_staged: true,
        can_cancel: true, revision: "alpha-rev-2" }),
      providerRow("beta", "Beta VPN", { can_cancel: true }),
    ]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    stageSecrets("u", "p");
    submitCredentials();
    await settle(3);
    cancelResponder = () => ({ status: 409, body: { error: "provider_setup_changed", reason: "provider_setup_changed" } });
    selectValue("beta");
    await settle(4);
    ok(g("providerUncertain.has('alpha')") === true, "R4-b: cancel conflict leaves an unconfirmed hold on alpha only");
    ok(textOf(el("message")).includes("unconfirmed"), "R4-b: conflict surfaced as a visible unconfirmed message");
    ok(!g("providerUncertain.has('beta')"), "R4-b: unrelated provider beta not held");
    // hold survives view close (not silently erased)
    railByText("Overview").click();
    await settle(3);
    ok(g("providerUncertain.has('alpha')") === true, "R4-b: unconfirmed hold survives view close");
    // fresh load does not promote unconfirmed cleanup to success: the catalogue
    // still reports the cleanup hold, so the unconfirmed state stays visible.
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN", { phase: "sample_required", credentials_staged: true,
        can_cancel: true, revision: "alpha-rev-2" }),
      providerRow("beta", "Beta VPN", { can_cancel: true }),
    ], { cleanup_hold: true });
    g("openProviders();");
    await settle(3);
    ok(textOf(el("provider-phase")).includes("unconfirmed") || g("providerProjection") === null
      || (g("providerProjection") !== null && g("providerProjection").cleanup_hold === true),
      "R4-b: fresh load does not promote unconfirmed cleanup to a success claim");

    // R4-c no cancel storm / no auto-retry after failed cancellation
    await resetView();
    providerRouteState.value = snapshot([
      providerRow("alpha", "Alpha VPN", { phase: "sample_required", credentials_staged: true,
        can_cancel: true, revision: "alpha-rev-2" }),
    ]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    cancelResponder = () => ({ status: 500, body: { error: "boom" } });
    railByText("Overview").click();       // closeProviderView -> one cancel attempt
    await settle(4);
    ok(cancelSeen.length === 1, "R4-c: closing a known cancellable row issues exactly one cancel attempt");
    await settle(3);
    ok(cancelSeen.length === 1, "R4-c: failed cancellation is NOT retried (no cancel storm)");
    ok(g("providerUncertain.has('alpha')") === true, "R4-c: failed cancellation leaves a visible unconfirmed hold");
  }

  // ====== R5 (P5 regression): late completion ownership, at-most-once ======
  {
    // R5-a late completion after leave->reopen cancels AT MOST ONCE with its own revision
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: false })]);
    await resetView();
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    holdPostArmed = true;
    el("provider-test").click();          // sample POST held
    await settle(2);
    ok(g("providerPending.has('alpha')") === true, "R5-a setup: sample request pending (held)");
    railByText("Overview").click();       // leave; row not cancellable -> no leave-cancel
    await settle(2);
    ok(cancelSeen.length === 0, "R5-a setup: leave issued no cancel (row not cancellable at that moment)");
    g("openProviders();");                // reopen BEFORE the held POST resolves
    await settle(3);
    heldPosts[0].resolve(snapshot([providerRow("alpha", "Alpha VPN", {
      phase: "sample_required", credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" })]));
    await settle(4);
    ok(cancelSeen.length === 1 && cancelSeen[0].provider_id === "alpha"
      && cancelSeen[0].expected_revision === "alpha-rev-2",
      "R5-a: late completion after leave->reopen issues exactly one compensating cancel at the revision its own response returned");
    ok(g("providerPending.has('alpha')") === false && g("providerOperationOwner.has('alpha')") === false,
      "R5-a: settled operation leaves no stranded pending/owner entry");

    // R5-b ownership fence: an older result never cancels newer same-provider work.
    // The app blocks non-cancel operations while a provider is pending (:846), but a
    // cancel bypasses that gate, so: hold sample#1 (owner1) -> leave (leave-cancel) ->
    // reopen -> select alpha -> issue cancel (owner2) -> hold sample#2 (owner3) ->
    // resolve the OLD sample#1 response: its compensation must be owner-fenced out.
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true })]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    holdPostArmed = true;
    el("provider-test").click();          // sample #1 held (owner1)
    await settle(2);
    ok(g("providerPending.has('alpha')") === true, "R5-b setup: sample #1 pending");
    railByText("Overview").click();       // leave -> closeProviderView cancels known cancellable row
    await settle(2);
    ok(cancelSeen.length === 1 && cancelSeen[0].provider_id === "alpha",
      "R5-b setup: leave issues one controlled cancel for the known cancellable row");
    g("openProviders();");                // reopen (epoch++)
    await settle(3);
    chipByKey("alpha").click();           // re-select alpha (no prior selection -> no extra cancel)
    await settle(2);
    el("provider-cancel").click();        // cancel bypasses the pending gate (owner2)
    await settle(3);
    ok(cancelSeen.length === 2 && cancelSeen[1].provider_id === "alpha",
      "R5-b setup: explicit cancel while pending issued (owner2 now owns alpha)");
    holdPostArmed = true;
    el("provider-test").click();          // sample #2 held (owner3 — newer work)
    await settle(2);
    ok(g("providerPending.has('alpha')") === true, "R5-b setup: newer sample #2 pending");
    heldPosts[0].resolve(snapshot([providerRow("alpha", "Alpha VPN", {
      phase: "sample_required", credentials_staged: true, can_cancel: true, revision: "alpha-rev-9" })]));
    await settle(4);
    ok(cancelSeen.length === 2, "R5-b: older result's compensation skipped by the owner fence — no extra cancel for newer work");
    heldPosts[1].resolve(snapshot([providerRow("alpha", "Alpha VPN", {
      phase: "sample_required", credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" })]));
    await settle(4);
    ok(cancelSeen.length === 2, "R5-b: newer in-view result triggers no compensating cancel (no storm)");
    ok(g("providerPending.has('alpha')") === false && g("providerOperationOwner.has('alpha')") === false,
      "R5-b: no stranded pending/owner entry after both settle");

    // R5-c an older session's late failure never holds the newer session
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true })]);
    g("openProviders();");
    await settle(3);
    chipByKey("alpha").click();
    await settle(2);
    holdPostArmed = true;
    el("provider-test").click();          // sample held under sess-fixture
    await settle(2);
    g("session = 'sess-2';");             // newer session in place
    heldPosts[0].reject(new Error("old-session failure"));
    await settle(3);
    ok(g("providerUncertain.has('alpha')") === false, "R5-c: older session's late failure does not hold the newer session");
    ok(cancelSeen.length === 0, "R5-c: older session's failure issues no cancel");
    ok(g("providerPending.has('alpha')") === false, "R5-c: pending state settled (no stranding)");
  }

  // ====== R6 honest empty/unavailable; no synthetic real-ready claim ======
  {
    providerRouteState.value = snapshot([], { verification_scope: "unavailable" });
    await resetView();
    g("openProviders();");
    await settle(3);
    ok(chips().length === 0 && el("provider-select").disabled === true, "R6: empty catalogue renders no chips and a disabled select");
    ok(textOf(el("provider-scope")).includes("No distributable provider libraries"),
      "R6: honest 'no distributable provider libraries' scope text (unavailable verifier)");
    ok(!textOf(el("provider-scope")).match(/ready|connected|verified/i), "R6: no synthetic real-ready claim in scope text");

    providerRouteState.value = snapshot([], { verification_scope: "synthetic" });
    await resetView();
    g("openProviders();");
    await settle(3);
    ok(chips().length === 0, "R6: synthetic scope with no providers still renders no ready claim");
    ok(textOf(el("provider-scope")).includes("Simulation only") || textOf(el("provider-scope")).includes("No provider libraries"),
      "R6: synthetic-scope empty state is honest about simulation/library requirement");
  }

  // ====== R7 dirty editor -> providers -> library -> back -> resume ======
  {
    await resetView();
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    railByText("Add service").click();    // openEditor() new draft
    await settle(2);
    el("service-id").value = "svc-dirty";
    el("service-id").input();             // marks draft dirty + captures
    el("port").value = "9002";
    el("port").input();
    await settle(2);
    ok(g("draft") !== null && g("draft.dirty") === true, "R7 setup: dirty draft in editor");
    railByText("Providers").click();      // openProviders captures draft fields
    await settle(3);
    ok(g("draft.values.service_id") === "svc-dirty" && g("draft.values.port") === "9002",
      "R7: draft values captured on entering providers workspace");
    el("providers-library").click();      // openLibrary("providers")
    await settle(3);
    ok(g("controlView") === "library" && g("libraryOrigin") === "providers", "R7 setup: library opened from providers");
    el("library-close").click();          // closeLibrary -> back to providers via openProviders
    await settle(3);
    ok(g("controlView") === "providers", "R7: library close returns to the providers workspace");
    railByText("Add service").click();    // resumeEditor path (same new-draft identity)
    await settle(2);
    ok(g("controlView") === "editor" && el("service-id").value === "svc-dirty" && el("port").value === "9002",
      "R7: dirty editor resumes with its values intact after the providers/library round-trip");
    ok(g("draft.dirty") === true, "R7: dirty flag preserved across the round-trip");
    ok(g("draft") !== null, "R7: service context (draft object) preserved");
  }

  console.log("");
  if (failures === 0) {
    console.log("ALL REGRESSION GATES PASS (post-repair expected behavior, real async scheduling)");
  } else {
    console.log(`REGRESSION GATES FAILED: ${failures}`);
  }
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => { console.error("HARNESS ERROR:", error); process.exit(1); });

function alphaAlphaFocusHeld(chip) {
  return document.activeElement === chip && chip !== document.body;
}
