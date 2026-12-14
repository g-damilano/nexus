// Independent coordinator probe harness (private holdout, untracked).
// Boots the REAL packaged src/nexus/management/static/app.js in a VM with a stub DOM,
// mirroring the producer harness pattern (node + vm + stub DOM, no browser, no network).
// Reproduces the coordinator probe cases against the actual current code and asserts
// OBSERVED behavior only. Producer oracles are NOT modified.
// Exit 0 = all probes reproduced exactly as stated; exit 1 = anomaly.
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
      let current = this;
      while (current) { if (current === node) return true; current = current.parentNode; }
      return false;
    },
    getClientRects() { return [{}]; },
    click() {
      for (const handler of (this.listeners.get("click") || [])) handler({ target: this, preventDefault() {} });
    },
    reset() {
      this.value = "";
      for (const child of this.childNodes) if (typeof child.value === "string") child.value = "";
    },
    close(value) { this.open = false; if (value !== undefined) this.returnValue = value; },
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
// Minimal selector support: simple tag names only (what app.js uses on the rail).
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

// ---------------------------------------------------------------- fetch stub
const apiCalls = [];
const routes = new Map();
function route(url, responder) { routes.set(url, responder); }
async function fetchStub(url, options) {
  apiCalls.push({ url, options: options });
  const responder = routes.get(url);
  if (!responder) return { status: 404, ok: false, text: async () => JSON.stringify({ error: `unrouted ${url}` }) };
  const value = typeof responder === "function" ? await responder(options) : responder;
  const status = value.status || 200;
  return { status, ok: status >= 200 && status < 300, text: async () => JSON.stringify(value.body ?? value) };
}

const storage = new Map([["nexus.management.session", "sess-fixture"]]);
const sessionStorageStub = {
  getItem: (key) => (storage.has(key) ? storage.get(key) : null),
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
route("/api/inventory", { endpoints: [{ endpoint_id: "de-fra-01", status: "static_valid", credential_requirement: "none" }] });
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
let heldResolve = null;
let staleGetReject = null;
let staleGetArmed = false;
let sampleHoldArmed = false;

route("/api/provider-setup", (options) => {
  if (options.method === "POST") {
    const body = JSON.parse(options.body || "{}");
    if (sampleHoldArmed && body.operation === "sample" && body.provider_id === "alpha") {
      sampleHoldArmed = false;
      return new Promise((resolve) => { heldResolve = resolve; });
    }
    if (body.operation === "cancel") { cancelSeen.push(body); return snapshot([]); }
    return providerRouteState.get();
  }
  if (staleGetArmed) {
    staleGetArmed = false;
    return new Promise((_res, rej) => { staleGetReject = rej; });
  }
  return providerRouteState.get();
});

// Mutable state per probe.
const providerRouteState = {
  value: snapshot([], { verification_scope: "unavailable" }),
  get() { return this.value; },
};

// ---------------------------------------------------------------- boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }

// Mirror real form topology: credential inputs live inside the credentials form.
document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"));

function g(name) { return vm.runInContext(name, context); }
function providerChips() { return document.getElementById("provider-list").childNodes; }
function chipByText(prefix) {
  return providerChips().find((n) => textOf(n).startsWith(prefix));
}
function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
function submitCredentials() {
  const form = document.getElementById("provider-credentials-form");
  for (const handler of form.listeners.get("submit") || []) handler({ preventDefault() {} });
}
async function resetView() {
  // Leave any active view cleanly, let async cancels land, then clear records.
  g("if (controlView === 'providers') closeProviderView(); controlView = 'overview'; renderWorkspace();");
  await flush();
  await flush();
  cancelSeen = [];
}

(async () => {
  await flush(); // boot

  // ====== P1 (NEW defect): renderProviderList drops focused chip without restore ====
  {
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_cancel: true })]);
    await resetView();
    g("openProviders();");
    await flush();
    ok(providerChips().length === 1, "P1 setup: one provider chip rendered");
    const chip = providerChips()[0];
    chip.focus();
    ok(document.activeElement === chip, "P1 setup: chip holds focus before re-render");
    chip.click(); // real path: selectProvider -> renderProviderSetup -> renderProviderList
    await flush();
    ok(document.activeElement !== chip && document.activeElement === document.body,
      "P1 DEFECT REPRODUCED (NEW): focused chip removed by renderProviderList replaceChildren; focus falls to <body>, no presentationKey restore (unlike the service-rail F2 fix)");
  }

  // ====== P2 (pre-existing carryover): stale GET failure erases newer success ======
  {
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    await resetView();
    staleGetArmed = true;
    g("openProviders();");           // GET#1 held (will fail late)
    await flush();
    ok(g("providerProjection") === null || g("providerProjection") === undefined,
      "P2 setup: first load still pending");
    // refresh -> GET#2 succeeds (same view epoch, newer request epoch)
    document.getElementById("provider-refresh").click();
    await flush();
    ok(providerChips().length === 1 && g("providerProjection") !== null,
      "P2 setup: newer successful load rendered");
    // stale GET#1 fails AFTER the newer success landed
    staleGetReject(new Error("stale network failure"));
    await flush();
    ok(g("providerProjection") === null,
      "P2 DEFECT REPRODUCED (pre-existing at HEAD): stale GET failure passes the catch guard (view/session only, NO request-epoch check) and erases the newer successful projection");
    ok(textOf(document.getElementById("provider-scope")).includes("unavailable")
      && providerChips().length === 0,
      "P2: select/list cleared and 'evidence unavailable' shown by the older failed request");
  }

  // ====== P3 (pre-existing gap, inherited by new paths): secrets linger in form ====
  {
    // (a) removal path
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_cancel: true })]);
    await resetView();
    g("openProviders();");
    await flush();
    chipByText("Alpha").click();
    await flush();
    document.getElementById("provider-username").value = "draft-user";
    document.getElementById("provider-password").value = "draft-secret";
    // provider removed from catalogue, then refresh
    providerRouteState.value = snapshot([], { verification_scope: "unavailable" });
    document.getElementById("provider-refresh").click();
    await flush();
    ok(document.getElementById("provider-select").value === "",
      "P3: removed selection cleared (never auto-replaced)");
    ok(document.getElementById("provider-setup-panel").hidden === true, "P3: setup panel hidden after removal");
    ok(document.getElementById("provider-username").value === "draft-user"
      && document.getElementById("provider-password").value === "draft-secret",
      "P3 DEFECT REPRODUCED (pre-existing gap): removal clears selection and hides panel but does NOT reset the credential form; draft secrets remain in hidden inputs");

    // (b) ambiguity path (new else-branch added by this slice inherits the gap)
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN")]);
    await resetView();
    g("openProviders();");
    await flush();
    chipByText("Alpha").click();
    await flush();
    document.getElementById("provider-username").value = "draft-user";
    document.getElementById("provider-password").value = "draft-secret";
    // duplicate ids appear -> selection becomes ambiguous
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN"), providerRow("alpha", "Alpha VPN")]);
    document.getElementById("provider-refresh").click();
    await flush();
    ok(document.getElementById("provider-select").value === "",
      "P3b: ambiguous selection cleared (new else-branch, never auto-selected)");
    ok(document.getElementById("provider-username").value === "draft-user"
      && document.getElementById("provider-password").value === "draft-secret",
      "P3b DEFECT REPRODUCED: the new ambiguity-clear path also leaves draft secrets in the hidden credential form");
  }

  // ====== P4 (pre-existing contract, expanded exposure): switching strands prior row ====
  {
    const staged = snapshot([
      providerRow("alpha", "Alpha VPN", { phase: "sample_required", credentials_staged: true,
        can_cancel: true, revision: "alpha-rev-2" }),
      providerRow("beta", "Beta VPN", { can_cancel: true }),
    ]);
    providerRouteState.value = staged;
    await resetView();
    g("openProviders();");
    await flush();
    chipByText("Alpha").click();
    await flush();
    document.getElementById("provider-username").value = "u";
    document.getElementById("provider-password").value = "p";
    submitCredentials();          // real staging POST; route returns `staged`
    await flush();
    await flush();
    chipByText("Beta").click();   // switch selection, no compensation for alpha
    await flush();
    ok(cancelSeen.length === 0, "P4 setup: switching from alpha (staged) to beta issues no cancel for alpha");
    railByText("Overview").click(); // leave -> closeProviderView cancels CURRENT row only
    await flush();
    ok(cancelSeen.length === 1 && cancelSeen[0].provider_id === "beta",
      "P4 DEFECT REPRODUCED (pre-existing contract): leaving cancels ONLY the currently selected row (beta); alpha's staged draft is never compensated by the view");
    ok(!cancelSeen.some((b) => b.provider_id === "alpha"),
      "P4: no cancel POST for alpha (matches HEAD settings-close contract; receipt equivalence claim holds)");
  }

  // ====== P5 (pre-existing gate semantics, expanded exposure): reopen strands ======
  {
    providerRouteState.value = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: false })]);
    await resetView();
    g("openProviders();");
    await flush();
    chipByText("Alpha").click(); // select so currentProvider() resolves
    await flush();
    sampleHoldArmed = true;
    document.getElementById("provider-test").click(); // sample POST -> held
    await flush();
    ok(g("providerPending.has('alpha')") === true, "P5 setup: sample request pending (held)");
    railByText("Overview").click(); // leave (alpha not cancellable -> no leave-cancel)
    await flush();
    ok(cancelSeen.length === 0, "P5 setup: leave issued no cancel (row not cancellable at that moment)");
    g("openProviders();");          // reopen BEFORE the held POST resolves
    await flush();
    heldResolve(snapshot([providerRow("alpha", "Alpha VPN", { phase: "sample_required",
      credentials_staged: true, can_cancel: true, revision: "alpha-rev-2" })]));
    await flush();
    await flush();
    ok(cancelSeen.length === 0,
      "P5 DEFECT REPRODUCED (pre-existing gate semantics): stale-success compensation gated by !providersViewActive; after leave->reopen the view is active, so the late result is dropped and NO compensating cancel is issued even though the response says the row is cancellable");
    ok(g("providerProjection") !== null,
      "P5: view keeps its stale projection; no crash, no reconciliation of the stranded request");
  }

  console.log("");
  if (failures === 0) {
    console.log("ALL COORDINATOR PROBES REPRODUCED EXACTLY");
    console.log("P1 NEW defect; P2 pre-existing carryover; P3 pre-existing gap inherited by new paths;");
    console.log("P4 pre-existing contract (equivalence claim holds); P5 pre-existing gate semantics preserved.");
  } else {
    console.log(`ANOMALIES: ${failures}`);
  }
  process.exit(failures === 0 ? 0 : 1);
})();