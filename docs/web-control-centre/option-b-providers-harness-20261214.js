// Option B providers workspace replay harness — offline only.
// Evidence artifact for docs/web-control-centre/option-b-providers-receipt-20261214.md.
// Pattern: docs/web-control-centre/option-b-workspace-harness-20261214.js
// (node + vm + stub DOM, no browser, no DOM engine, no network, no fixtures served).
// Evaluates the FULL packaged src/nexus/management/static/app.js so the real
// boot wiring, real api()/signedOut(), the real provider epoch/session fences and
// the real renderProviderList()/closeProviderView() compensation are exercised.
// All provider snapshots below are SYNTHETIC fixtures in this file only; no real
// VPN login, no persistent provider account, no runtime/browser/network access.
// Exit 0 = every assertion passed; exit 1 = assertion failure or harness error.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const source = require("fs").readFileSync(appPath, "utf8");

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) {
    failures += 1;
    console.log(`FAIL ${label}`);
  } else {
    console.log(`pass ${label}`);
  }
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
      for (const child of this.childNodes) child.parentNode = null;
      this.childNodes = [];
      this.append(...children);
    },
    removeChild(child) {
      const index = this.childNodes.indexOf(child);
      if (index >= 0) this.childNodes.splice(index, 1);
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
      for (const handler of this.listeners.get("click") || []) handler({ target: this, preventDefault() {} });
    },
    // A <form>'s reset() clears every input it contains; the stub walks the
    // attached input nodes (harness wiring mirrors the real form topology).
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

function textOf(node) {
  if (!node) return "";
  if (node.nodeType === 3) return node.data;
  let text = node.textContent || "";
  for (const child of node.childNodes) text += textOf(child);
  return text;
}

// Minimal selector support: only simple tag selectors ("button") are used by
// the code under test (rail queries, archive-items button sweeps).
function queryAll(root, selector) {
  const wanted = selector.trim().toUpperCase();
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
// Minimal boot fixtures (same shape as the workspace harness boot).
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

// Provider snapshot factory — SYNTHETIC fixture shapes only.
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

// Mutable route state for /api/provider-setup.
let providerSnapshot = snapshot([], { verification_scope: "unavailable" });
let postOverride = null;      // function(body) => value, when set, governs POSTs
let holdArmed = false;        // when true, alpha's next sample POST is held
let holdResolve = null;       // resolver for the held sample POST
let cancelResponder = null;   // function(options) => value, when set, governs cancel POSTs
route("/api/provider-setup", (options) => {
  if (options.method === "POST") {
    const body = JSON.parse(options.body || "{}");
    if (holdArmed && body.operation === "sample" && body.provider_id === "alpha") {
      holdArmed = false;
      return new Promise((resolve) => { holdResolve = resolve; });
    }
    if (cancelResponder && body.operation === "cancel") return cancelResponder(options);
    if (postOverride) return postOverride(body);
    return providerSnapshot;
  }
  return providerSnapshot;
});

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }

// Mirror the real form topology: the credential inputs live inside the
// credentials form, so form.reset() reaches them exactly as in the browser.
document.getElementById("provider-credentials-form").append(
  document.getElementById("provider-username"),
  document.getElementById("provider-password"));

function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }
function railByText(label) {
  return queryAll(document.getElementById("object-rail"), "button").find((n) => textOf(n).trim() === label);
}
function providerChips() { return document.getElementById("provider-list").childNodes; }
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function chipByText(prefix) {
  return providerChips().find((n) => textOf(n).startsWith(prefix));
}
function submitCredentials() {
  const form = document.getElementById("provider-credentials-form");
  for (const handler of form.listeners.get("submit") || []) handler({ preventDefault() {} });
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // -- 1. Empty shipped catalogue: verifier unavailable => everything blocked.
  railByText("Providers").click();
  await flush(); // the open triggers the gated provider load
  ok(g("controlView") === "providers", "Providers opens the first-class provider workspace");
  ok(document.getElementById("providers").hidden === false, "providers pane is visible");
  ok(document.getElementById("settings-dialog").open === false, "settings dialog stays closed (global settings separated)");
  ok(railByText("Providers").getAttribute("aria-current") === "true", "Providers rail chip is current");
  ok(document.getElementById("provider-select").disabled === true, "provider select disabled with empty catalogue");
  const options = document.getElementById("provider-select").childNodes;
  ok(options.length === 1 && options[0].value === "" && textOf(options[0]) === "No provider libraries available",
    "empty catalogue offers exactly one disabled 'No provider libraries available' option");
  ok(providerChips().length === 0, "provider list renders zero chips for the empty catalogue");
  ok(textOf(document.getElementById("provider-scope")).includes("No distributable provider libraries"),
    "scope note states no distributable provider libraries");
  ok(providerPosts().length === 0, "empty catalogue issues zero provider POSTs (no enabled secrets)");
  ok(document.getElementById("provider-setup-panel").hidden === true, "setup panel hidden with no provider");

  // -- 2. Synthetic multi-provider catalogue: list, selection, phase gating.
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "alpha-rev-1" }),
    providerRow("beta", "Beta VPN", { revision: "beta-rev-1" }),
  ]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(providerChips().length === 2, "list renders one chip per provider");
  ok(textOf(document.getElementById("provider-scope")).includes("Simulation only: no real VPN login"),
    "synthetic scope is labelled as simulation only");
  chipByText("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "chip selection selects the provider");
  ok(document.getElementById("provider-setup-panel").hidden === false, "details panel shown for selected provider");
  ok(textOf(document.getElementById("provider-phase")).includes("Enter this provider's service login."),
    "credentials_required phase text shown");
  ok(document.getElementById("provider-cancel").disabled === false, "cancel enabled when can_cancel");
  ok(document.getElementById("provider-test").disabled === true && document.getElementById("provider-complete").disabled === true,
    "test/complete gated by can_test/can_complete");

  // -- 3. Dirty form: unstaged text, stage POST carries revision; staged phase follows.
  document.getElementById("provider-username").value = "svc-user";
  document.getElementById("provider-password").value = "svc-pass";
  call("renderProviderSetup()");
  ok(textOf(document.getElementById("provider-phase")).includes("New credentials are not staged"),
    "dirty form reports credentials are not staged/tested");
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "alpha-rev-2",
      credentials_staged: true, phase: "sample_required", can_test: true }),
    providerRow("beta", "Beta VPN", { revision: "beta-rev-1" }),
  ]);
  submitCredentials();
  await flush();
  const credPost = providerPosts().find((b) => b.operation === "credentials");
  ok(Boolean(credPost) && credPost.provider_id === "alpha" && credPost.expected_revision === "alpha-rev-1",
    "credentials POST targets the provider with its expected revision");
  ok(Boolean(credPost) && credPost.username === "svc-user" && credPost.password === "svc-pass",
    "credentials POST carries the staged draft credentials");
  ok(document.getElementById("provider-username").value === "" && document.getElementById("provider-password").value === "",
    "form is cleared after staging (no secret retention in the form)");
  ok(textOf(document.getElementById("provider-phase")).includes("Credentials staged."),
    "phase advances to sample_required after staging");

  // -- 4. Held sample request: pending fences this provider, other providers stay usable.
  holdArmed = true;
  chipByText("Alpha VPN").click();
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "sample request marks the provider pending");
  ok(document.getElementById("provider-credential-fields").disabled === true, "pending provider fields are disabled");
  // Independence: beta remains fully operable while alpha is pending.
  chipByText("Beta VPN").click();
  ok(document.getElementById("provider-select").value === "beta", "another provider can be selected while one is pending");
  document.getElementById("provider-username").value = "beta-user";
  document.getElementById("provider-password").value = "beta-pass";
  call("renderProviderSetup()");
  submitCredentials();
  await flush();
  const betaPost = providerPosts().find((b) => b.operation === "credentials" && b.provider_id === "beta");
  ok(Boolean(betaPost) && betaPost.expected_revision === "beta-rev-1",
    "pending alpha does not block beta's own request (per-provider pending)");
  holdResolve(providerSnapshot);
  await flush();
  ok(!g("providerPending").has("alpha"), "pending clears after the held response arrives");

  // -- 5. Failed operation: refused result shown, uncertain blocks new actions, refresh reconciles.
  providerSnapshot = snapshot([
    providerRow("beta", "Beta VPN", { credentials_staged: true, phase: "sample_required",
      can_test: true, revision: "beta-rev-3" }),
  ]);
  postOverride = () => ({ status: 500, error: "verifier refused" });
  document.getElementById("provider-refresh").click(); // load the new state first
  await flush();
  chipByText("Beta VPN").click();
  document.getElementById("provider-test").click();
  await flush();
  ok(!document.getElementById("provider-result").hidden
    && textOf(document.getElementById("provider-result")).includes("refused or incomplete"),
    "refused operation shows an explicit result (no silent failure)");
  ok(g("providerUncertain").has("beta"), "failed operation marks the provider uncertain");
  const beforeUncertain = providerPosts().length;
  document.getElementById("provider-test").click();
  await flush();
  ok(providerPosts().length === beforeUncertain, "uncertain provider blocks further non-cancel operations");
  postOverride = null;
  providerSnapshot = snapshot([providerRow("beta", "Beta VPN", { revision: "beta-rev-4", credentials_staged: true, can_test: true })]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(!g("providerUncertain").has("beta"), "refresh reconciles the uncertain state");
  ok(!document.getElementById("provider-result").hidden
    && textOf(document.getElementById("provider-result")).includes("refused or incomplete"),
    "refusal evidence persists across refresh until the next explicit action");

  // -- 6. Removal fence: a removed selection is never auto-replaced.
  chipByText("Beta VPN").click();
  ok(document.getElementById("provider-select").value === "beta", "beta selected before removal");
  providerSnapshot = snapshot([providerRow("gamma", "Gamma VPN", { revision: "gamma-rev-1" })]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(document.getElementById("provider-select").value === "", "removed provider selection is cleared, never auto-replaced");
  ok(document.getElementById("provider-setup-panel").hidden === true, "details panel hidden after selection removal");
  ok(providerChips().length === 1 && textOf(chipByText("Gamma VPN")).length > 0, "list re-renders with the remaining provider only");

  // -- 6b. Duplicate provider ids: ambiguous, disabled, never selected.
  providerSnapshot = snapshot([
    providerRow("dup", "Dup VPN", { revision: "d1" }),
    providerRow("dup", "Dup VPN", { revision: "d2" }),
  ]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(providerChips().length === 2 && providerChips().every((n) => n.disabled === true),
    "duplicate provider ids render every matching entry disabled");
  ok(providerChips().every((n) => textOf(n).includes("identity ambiguous")),
    "duplicate entries carry the explicit ambiguity label");
  ok(document.getElementById("provider-select").value === "", "ambiguous selection is never auto-selected");
  call("selectProvider('dup')");
  ok(document.getElementById("provider-select").value === "", "ambiguous id cannot be selected programmatically");
  document.getElementById("provider-select").value = "dup";
  for (const handler of document.getElementById("provider-select").listeners.get("change") || []) handler();
  ok(document.getElementById("provider-select").value === "", "select change handler rejects ambiguous ids too");

  // -- 7. Stale epoch fence: a late load from a left view never repopulates.
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "a9" })]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(providerChips().length === 1, "single provider listed before the stale-load test");
  call("loadProviderSetup()"); // in flight, captured under the current epoch
  railByText("Overview").click(); // leave via the real rail path: epoch++ and state cleared
  await flush();
  ok(g("providerProjection") === null, "stale load response is ignored after the view epoch moved");
  ok(providerChips().length === 0, "stale response does not repopulate the cleared list");
  ok(g("providersViewActive") === false, "leaving the view deactivates it");

  // -- 7b. Session fence: a response bound to an older session never lands.
  call("loadProviderSetup()");
  call("session = 'sess-other-fence'");
  await flush();
  ok(g("providerProjection") === null, "response under an older session never lands in the current session");
  call("session = 'sess-fixture'");

  // -- 8. Library round trip through the providers workspace.
  call("openProviders()");
  await flush();
  document.getElementById("providers-library").click();
  ok(g("controlView") === "library" && g("libraryOrigin") === "providers", "VPN library opens from the providers workspace");
  ok(document.getElementById("providers").hidden === true, "providers pane hidden while the library is open");
  document.getElementById("library-close").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "closing the library returns to the providers workspace");
  ok(apiCalls.filter((c) => c.url === "/api/provider-setup").length > 0,
    "returning to providers reloads its evidence through api()");

  // -- 9. Refresh inside the providers view: view preserved, no focus steal, no service bleed.
  const focusBefore = document.getElementById("provider-username");
  focusBefore.focus();
  await call("refresh()");
  ok(g("controlView") === "providers", "refresh does not leave the providers view");
  ok(document.getElementById("providers").hidden === false, "providers pane survives refresh");
  ok(document.activeElement === focusBefore, "refresh does not steal focus from the providers pane");

  // -- 10. Leave compensation: cancel is issued once; failed compensation is reported, never retried.
  chipByText("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "alpha selected for leave compensation");
  cancelResponder = () => ({ status: 500, error: "cancel refused" });
  railByText("Overview").click();
  await flush();
  const cancels = providerPosts().filter((b) => b.operation === "cancel");
  ok(cancels.length === 1 && cancels[0].provider_id === "alpha" && cancels[0].expected_revision === "a9",
    "leaving the view issues exactly one cancel for the selected provider at its revision");
  ok(textOf(document.getElementById("message")).includes("Provider cancellation is unconfirmed"),
    "failed leave compensation is reported for reconciliation");
  ok(providerChips().length === 0 && g("providerProjection") === null && document.getElementById("providers").hidden === true,
    "provider evidence and list clear on leave (session-bound hygiene)");
  ok(providerPosts().filter((b) => b.operation === "cancel").length === 1, "failed compensation is never retried");
  cancelResponder = null;

  // -- 11. Sign-out clears the whole providers view state.
  call("openProviders()");
  await flush();
  call("signedOut()");
  ok(g("providersViewActive") === false && document.getElementById("providers").hidden === true,
    "sign-out hides the providers workspace");
  ok(providerChips().length === 0 && document.getElementById("provider-select").value === ""
    && g("providerProjection") === null && g("providersViewActive") === false,
    "sign-out clears provider list, projection and view state");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});