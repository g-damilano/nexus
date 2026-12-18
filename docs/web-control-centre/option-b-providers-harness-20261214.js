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
// V10 providers STAGE A (real rows, 2026-12-15): #provider-list now renders one
// row wrapper per real DTO (plus a heading and notes), each keyed by
// dataset.providerKey; the actionable node is the row's "Review setup" button.
// providerChips() keeps exactly one entry per DTO (rows); chipByText returns the
// row's action button so every existing .click()/.focus() site selects exactly
// as before. Counts, identity and caps semantics are preserved; the ambiguity
// text stays on the row's visible state, and disabled state lives on the button.
function providerRows() {
  return document.getElementById("provider-list").childNodes
    .filter((n) => n.dataset && n.dataset.providerKey);
}
function providerChips() { return providerRows(); }
function providerActionOf(row) {
  return queryAll(row, "button").find((n) => n.dataset.providerKey);
}
function providerPosts() {
  return apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "POST")
    .map((c) => JSON.parse(c.options.body));
}
function chipByText(prefix) {
  const row = providerRows().find((n) => textOf(n).startsWith(prefix));
  return row ? providerActionOf(row) : undefined;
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
  // STAGE A: rows carry the visible ambiguity state; the actionable Review setup
  // button carries disabled. Same oracle: every duplicate entry is disabled.
  ok(providerChips().length === 2 && providerChips().every((n) => providerActionOf(n).disabled === true),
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
  // Delta-based repair (2026-12-15, authorized narrow): providerPosts() is cumulative
  // across the whole run, and section 4's abandonment reconcile already issued one
  // cancel for alpha@alpha-rev-2 (a distinct, legitimate operation). A cumulative
  // "exactly one cancel" count therefore conflates the two. The leave compensation is
  // measured as the POSTs issued AFTER the leave click; every prior section's checks
  // are untouched and the full unfiltered inventory still records section 4's earlier
  // cancel. Independent pre-edit proof: TEMP v10-provider-baseline-independent-20261215
  // (24/24 probes, VERDICT.txt).
  chipByText("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "alpha selected for leave compensation");
  cancelResponder = () => ({ status: 500, error: "cancel refused" });
  const postsBeforeLeave = providerPosts().length;
  railByText("Overview").click();
  await flush();
  const newPosts = providerPosts().slice(postsBeforeLeave);
  ok(newPosts.length === 1 && newPosts[0].operation === "cancel"
      && newPosts[0].provider_id === "alpha" && newPosts[0].expected_revision === "a9",
    "leaving the view issues exactly one new cancel for the selected provider at its revision");
  ok(textOf(document.getElementById("message")).includes("Provider cancellation is unconfirmed"),
    "failed leave compensation is reported for reconciliation");
  ok(providerChips().length === 0 && g("providerProjection") === null && document.getElementById("providers").hidden === true,
    "provider evidence and list clear on leave (session-bound hygiene)");
  // Full unfiltered inventory (not a waiver, not filtered away): section 4's
  // abandonment reconcile cancel for alpha@alpha-rev-2 is still present, the failed
  // a9 cancel appears exactly once, and no further cancel materializes — never retried.
  const cancels = providerPosts().filter((b) => b.operation === "cancel");
  ok(cancels.some((b) => b.provider_id === "alpha" && b.expected_revision === "alpha-rev-2")
      && cancels.filter((b) => b.expected_revision === "a9").length === 1,
    "full inventory keeps section 4's alpha-rev-2 reconcile plus exactly one unretried a9 cancel");
  await flush();
  ok(providerPosts().length === postsBeforeLeave + 1, "failed compensation is never retried (delta stable across an extra flush)");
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

  // -- 12. V10 providers layout unit STAGE A (2026-12-15): the two inert
  //   namespace hooks land in the REAL markup and app.js stays keyed on none of
  //   them. The harness stub DOM does not parse index.html, so the hook contract
  //   is verified against the shipped file directly. No CSS is landed in STAGE
  //   A; row/identity/state/action styling is a later STAGE B slice.
  const markup = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "index.html"), "utf8");
  const providersMarkup = markup.slice(markup.indexOf('<section id="providers"'), markup.indexOf('<section id="editor"'));
  ok(providersMarkup.includes('class="nx-panel nx-stack nx-v10-service-providers"'),
    "12: the providers pane root carries nx-v10-service-providers");
  ok(providersMarkup.includes('id="provider-list" class="nx-stack nx-v10-providers"'),
    "12: the provider-list container carries nx-v10-providers");
  ok(providersMarkup.split("nx-v10-service-providers").length === 2 && providersMarkup.split("nx-v10-providers").length === 2,
    "12: each V10 hook appears exactly once in the providers pane");
  ok(!fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-providers")
    && !fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "app.js"), "utf8").includes("nx-v10-service-providers"),
    "12: app.js carries no logic keyed on the inert hooks");

  // -- 13. Late 401 under the providers view: a provider operation refused with
  //   401 signs out through the real api() session binding and clears the whole
  //   providers surface. Section 11 left the session signed out, so this section
  //   re-establishes it through the REAL login-form submit wiring first.
  route("/api/login", () => ({ csrf: "csrf-v10", session: "sess-v10" }));
  const loginSubmit = document.getElementById("login-form").listeners.get("submit") || [];
  ok(loginSubmit.length === 1, "13: login-form has exactly one submit listener");
  document.getElementById("token").value = "v10-password";
  await loginSubmit[0]({ preventDefault() {} });
  ok(g("session") === "sess-v10", "13: sign-in restores the session through the real form path");
  call("openProviders()");
  await flush();
  chipByText("Alpha VPN").click();
  ok(document.getElementById("provider-select").value === "alpha", "13: alpha selected before the late-401 operation");
  route("/api/provider-setup", () => ({ status: 401, error: "session expired" }));
  await call('providerOperation("cancel")').catch(() => {});
  ok(g("session") === "", "13: a 401 under the current session signs out (unchanged semantics)");
  ok(g("providersViewActive") === false && document.getElementById("providers").hidden === true,
    "13: the late 401 hides the providers workspace");
  ok(providerChips().length === 0 && g("providerProjection") === null && document.getElementById("provider-select").value === "",
    "13: the late 401 clears the provider list, projection and selection");

  // -- 14. Account library not present: when /api/accounts is unreadable the
  //   providers/library surface reports the unavailable evidence and stays
  //   usable; the failure is contained and never crashes the workspace. Section
  //   13's 401 signed out again, so the session is re-established here.
  route("/api/login", () => ({ csrf: "csrf-v10b", session: "sess-v10b" }));
  const loginSubmit2 = document.getElementById("login-form").listeners.get("submit") || [];
  document.getElementById("token").value = "v10-password-b";
  await loginSubmit2[0]({ preventDefault() {} });
  ok(g("session") === "sess-v10b", "14: sign-in restores the session for the account-library probe");
  route("/api/accounts", () => ({ status: 500, error: "account library unavailable" }));
  await call("refresh()").catch(() => {});
  ok(textOf(document.getElementById("account-summary")).includes("Account metadata unavailable"),
    "14: an unreadable account library reports unavailable evidence, not a crash");
  ok(g("accountProjection") === null, "14: the unreadable account library leaves the projection null");
  route("/api/accounts", { state: "managed", accounts: [] });

  // -- 15. V10 providers STAGE A real rows (2026-12-15): renderProviderList
  //   emits one row wrapper per real DTO under a neutral heading. Rows carry
  //   the five dynamic Stage-B styling hooks, the stable dataset.providerKey,
  //   the library identity (version + profile count, never a connectivity
  //   claim), the phase text via providerPhaseText and a "Review setup"
  //   action wired to selectProvider(row.id). Rendering the list issues no
  //   POST: listing is presentation-only. Section 13's 401 responder is
  //   replaced here with the snapshot-serving route.
  route("/api/provider-setup", () => providerSnapshot);
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { can_test: true }),
    providerRow("dup", "Dup VPN", { revision: "d1" }),
    providerRow("dup", "Dup VPN", { revision: "d2" }),
  ]);
  const postsBeforeRender = providerPosts().length;
  call("openProviders()");
  await flush();
  const v10List = document.getElementById("provider-list");
  ok(v10List.childNodes[0].tagName === "H3" && textOf(v10List.childNodes[0]) === "Provider libraries",
    "15: the list heads with the neutral 'Provider libraries' heading");
  ok(providerChips().length === 3, "15: one row wrapper per real DTO");
  ok(providerChips().every((n) => n.className.includes("nx-v10-provider-row")),
    "15: every row wrapper carries the dynamic nx-v10-provider-row hook");
  const alphaRow = providerChips().find((n) => n.dataset.providerKey === "alpha");
  ok(!!alphaRow, "15: rows are keyed by the stable dataset.providerKey");
  const identity = queryAll(alphaRow, "div").find((n) => n.className.includes("nx-v10-provider-identity"));
  ok(!!identity && textOf(identity).includes("Alpha VPN"),
    "15: the row identity carries the library name under its dynamic hook");
  const library = queryAll(alphaRow, "p").find((n) => n.className.includes("nx-v10-provider-library"));
  ok(library && textOf(library).includes("Library 1.0.0 · 2 profiles")
      && textOf(library).includes("connectivity is not established by this count"),
    "15: the row reports version and profile count and disclaims connectivity");
  const phase = queryAll(alphaRow, "p").find((n) => n.className.includes("nx-v10-provider-state"));
  ok(phase && textOf(phase) === "Enter this provider's service login.",
    "15: the row state is the providerPhaseText phase label");
  const actionWrap = queryAll(alphaRow, "div").find((n) => n.className.includes("nx-v10-provider-action"));
  const alphaAction = providerActionOf(alphaRow);
  ok(!!actionWrap && alphaAction.tagName === "BUTTON" && textOf(alphaAction) === "Review setup"
      && alphaAction.dataset.providerKey === "alpha",
    "15: the row action is a 'Review setup' button keyed by the row's provider key");
  const dupRows = providerChips().filter((n) => n.dataset.providerKey === "dup");
  ok(dupRows.length === 2 && dupRows.every((n) => providerActionOf(n).disabled === true
      && providerActionOf(n).title.includes("ambiguous")),
    "15: duplicate rows are disabled with an explicit ambiguity reason");
  ok(dupRows.every((n) => textOf(n).includes("Provider identity ambiguous — duplicate provider id; disabled")),
    "15: duplicate rows carry the visible ambiguity state");
  alphaAction.click();
  await flush();
  ok(document.getElementById("provider-select").value === "alpha"
      && document.getElementById("provider-setup-panel").hidden === false,
    "15: Review setup selects the provider through the existing selectProvider path");
  // Increment 3 adjudication: the row-action contract moved the single
  // aria-current indicator from the row wrapper to the actionable node itself
  // (the prior rail-button contract). This assertion follows the contract —
  // it is not removed or weakened: it now pins BOTH that exactly one indicator
  // exists, on the selected row's action node, AND that no row wrapper carries
  // aria-current (no duplicate parent/child indicator).
  ok(providerChips().filter((n) => providerActionOf(n).getAttribute("aria-current") === "true").length === 1
      && providerActionOf(providerChips().find((n) => n.dataset.providerKey === "alpha")).getAttribute("aria-current") === "true"
      && providerChips().every((n) => n.getAttribute("aria-current") === null),
    "15: exactly one aria-current indicator, on the selected row's action node (never on the wrapper)");
  ok(providerPosts().length === postsBeforeRender,
    "15: rendering and selecting issue no provider POST (listing is presentation-only)");

  // Empty catalogue state is distinct from the unavailable state: the real
  // refresh flow renders the empty note; the unavailable branch is reached by
  // the renderer's null-projection contract.
  providerSnapshot = snapshot([]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(providerChips().length === 0
      && textOf(v10List).includes("no libraries are offered yet")
      && !textOf(v10List).includes("Provider setup evidence is unavailable"),
    "15: the empty catalogue state is distinct from the unavailable state");
  call("providerProjection = null");
  call("renderProviderList()");
  ok(providerChips().length === 0
      && textOf(v10List).includes("Provider setup evidence is unavailable")
      && textOf(v10List).includes("Refresh to reconcile"),
    "15: the unavailable state reports truthfully with zero rows");
  ok(providerPosts().length === postsBeforeRender,
    "15: neither evidence state issues a provider POST");

  // -- 16. V10 providers STAGE A INCREMENT 3 (2026-12-15): the real Manual
  //   import header entry, the provider-specific row accessible names and the
  //   single selected-current indicator on the actionable node. The stub DOM
  //   does not parse index.html, so the header button's static markup contract
  //   is pinned by tests/test_management_v10_providers.py; here the REAL
  //   listener wiring is replayed: the existing gated
  //   openLibrary("providers", true) path — no new workflow, no new endpoint,
  //   no new POST site — plus its Close returning to the providers view and
  //   the unchanged leave-time CAS cancel compensation.
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "a3-rev-1" }),
    providerRow("beta", "Beta VPN", { revision: "b3-rev-1" }),
  ]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "16: the providers view is the replay origin for the Manual import entry");

  // Provider-specific accessible names: every row action carries this row's
  // library identity as DOM text (setAttribute), never an account or
  // connectivity claim.
  const namedActions = providerChips().map((n) => providerActionOf(n).getAttribute("aria-label"));
  ok(namedActions[0] === "Review setup for Alpha VPN" && namedActions[1] === "Review setup for Beta VPN",
    "16: every row action carries a provider-specific accessible name");
  ok(providerChips().every((n) => !textOf(providerActionOf(n)).includes("account")
      && !textOf(providerActionOf(n)).includes("connect")),
    "16: the row action labels claim no account and no connectivity");

  // Single selected-current indicator on the actionable node. Selecting alpha
  // from no selection issues no cancel: there is no previous provider.
  chipByText("Alpha VPN").click();
  await flush();
  const currentActions = providerChips().map((n) => providerActionOf(n))
    .filter((n) => n.getAttribute("aria-current") === "true");
  ok(currentActions.length === 1 && currentActions[0].dataset.providerKey === "alpha",
    "16: exactly one aria-current indicator, on the selected row's action node");
  ok(providerChips().every((n) => n.getAttribute("aria-current") === null),
    "16: no row wrapper carries aria-current (one indicator, not parent+child)");

  // Manual import round trip: library credential fields are cleared on entry,
  // the import task opens and focus lands on #import-region. The leave-time
  // cancel compensation is issued by the click's OWN leave path (closeProvider
  // View inside openLibrary), so the cancel delta is measured across the whole
  // round trip (manual click + Close), not just around the Close click.
  const cancelBefore = providerPosts().filter((b) => b.operation === "cancel").length;
  document.getElementById("account-username").value = "leftover-user";
  document.getElementById("account-password").value = "leftover-pass";
  document.getElementById("import-file").value = "leftover-file";
  document.getElementById("provider-manual-import").click();
  await flush();
  ok(g("controlView") === "library" && g("libraryTask") === "import" && g("libraryOrigin") === "providers",
    "16: Manual import opens the existing library import task from the providers origin");
  ok(document.getElementById("library-tasks").open === true && document.getElementById("profile-import").open === true,
    "16: the library tasks and the profile-import disclosure open");
  ok(document.activeElement === document.getElementById("import-region"),
    "16: focus lands on the import region");
  ok(document.getElementById("account-username").value === ""
      && document.getElementById("account-password").value === ""
      && document.getElementById("import-file").value === "",
    "16: entering the library clears the credential fields (no secret retention)");

  // Leaving the providers view issues the unchanged leave compensation:
  // exactly ONE additional cancel for the selected can_cancel row at its exact
  // CAS revision, issued by the click's own leave path; Close then returns to
  // the providers view through the existing origin branch without a second
  // cancel (the selection was cleared by the leave).
  document.getElementById("library-close").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "16: the library Close returns to the providers view through the existing origin path");
  const cancelAfter = providerPosts().filter((b) => b.operation === "cancel").length;
  ok(cancelAfter === cancelBefore + 1,
    "16: the round trip issues exactly one additional cancel (selected row is cancellable)");
  const leaveCancel = providerPosts().filter((b) => b.operation === "cancel").at(-1);
  ok(Boolean(leaveCancel) && leaveCancel.provider_id === "alpha" && leaveCancel.expected_revision === "a3-rev-1",
    "16: the leave cancel targets the selected provider at its exact CAS revision");

  // Zero-POST guard: closeProviderView cleared the selection on the first
  // leave, so the second round trip leaves with NOTHING selected and issues
  // zero additional provider POSTs (cancelProviderDraft guards on row?.can_cancel).
  const cancelBeforeSecond = providerPosts().filter((b) => b.operation === "cancel").length;
  document.getElementById("provider-manual-import").click();
  await flush();
  ok(g("controlView") === "library" && g("libraryOrigin") === "providers",
    "16: the second Manual import round trip reopens the library import task");
  document.getElementById("library-close").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "16: the second round trip returns to the providers view");
  ok(providerPosts().filter((b) => b.operation === "cancel").length === cancelBeforeSecond,
    "16: leaving with nothing selected issues zero additional provider POSTs");

  // Busy guard: while the app is busy the Manual import click is refused by
  // the existing openLibrary fence — no state change, no POST.
  const postsBeforeBusy = providerPosts().length;
  call("busy = true");
  document.getElementById("provider-manual-import").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("library-tasks").open === false,
    "16: the busy guard refuses the Manual import click (view and library state unchanged)");
  call("busy = false");
  ok(providerPosts().length === postsBeforeBusy,
    "16: the refused Manual import click issues no POST");

  // -- 17. SL-3 (2026-12-18): Settings-driven entry into the SAME guided
  //   providers view. The stub DOM has no showModal, so the open dialog is
  //   represented directly; the entry click closes the dialog as a navigation
  //   and invokes the existing openProviders() flow — one gated GET, zero
  //   POSTs, focus on the providers heading. Later-change framing reuses the
  //   existing phase labels unchanged. The static markup contract is pinned
  //   against the shipped index.html, as in section 12.
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { can_cancel: true, revision: "sl3-rev-1" }),
  ]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(g("controlView") === "providers",
    "17: the providers view is the replay origin for the settings entry");
  const getsBeforeEntry = apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "GET").length;
  const postsBeforeEntry = providerPosts().length;
  document.getElementById("settings-dialog").open = true; // the dialog is open for the entry
  document.getElementById("settings-providers").click();
  await flush();
  ok(document.getElementById("settings-dialog").open === false,
    "17: the settings entry closes the settings dialog");
  ok(document.getElementById("settings-dialog").returnValue === "navigate",
    "17: the dialog closes as a navigation (no focus restore; the view focuses itself)");
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "17: the entry opens the SAME existing providers view (no new wizard or route)");
  ok(document.activeElement === document.getElementById("providers-title"),
    "17: focus lands on the providers heading through the existing openProviders flow");
  const getsAfterEntry = apiCalls.filter((c) => c.url === "/api/provider-setup" && c.options.method === "GET").length;
  ok(getsAfterEntry === getsBeforeEntry + 1,
    "17: the entry loads evidence through the existing gated GET (exactly one new)");
  ok(providerPosts().length === postsBeforeEntry,
    "17: the entry issues zero provider POSTs (no new operation site)");
  ok(providerChips().length === 1 && textOf(providerChips()[0]).includes("Alpha VPN"),
    "17: the existing catalogue renders through the unchanged provider list renderer");
  ok(call('PROVIDER_PHASE_LABELS.account_state_changed') === "Canonical account state changed. Stage credentials and test again.",
    "17: later-change framing reuses the existing account_state_changed label");
  // Busy guard: while the app is busy the entry is refused by the handler's
  // own fence — the dialog stays open, nothing loads, no POST.
  document.getElementById("settings-dialog").open = true;
  call("busy = true");
  document.getElementById("settings-providers").click();
  await flush();
  ok(document.getElementById("settings-dialog").open === true,
    "17: the busy guard refuses the entry (the dialog stays open)");
  ok(g("controlView") === "providers",
    "17: the refused entry leaves the view unchanged");
  ok(providerPosts().length === postsBeforeEntry,
    "17: the refused entry issues no POST");
  call("busy = false");
  document.getElementById("settings-dialog").open = false;

  // Static markup contract of the shipped dialog (the stub DOM does not parse
  // index.html, as in section 12): the entry is a plain secondary button
  // beside the existing global controls, the row keeps its single primary,
  // and the disclaimer reflects the guided entry instead of disclaiming it.
  const settingsDialogStart = markup.indexOf('<dialog id="settings-dialog"');
  const settingsDialog = markup.slice(settingsDialogStart,
    markup.indexOf("</dialog>", settingsDialogStart) + "</dialog>".length);
  ok(settingsDialog.includes('<button id="settings-providers" class="nx-btn" type="button">Open provider setup</button>'),
    "17: the shipped settings dialog carries the guided provider entry as a plain secondary button");
  ok(settingsDialog.split("<button").length - 1 === 5,
    "17: the settings dialog holds exactly five buttons (the four globals plus the entry)");
  ok(settingsDialog.split("nx-btn-primary").length - 1 === 1
      && settingsDialog.includes('id="settings-import" class="nx-btn nx-btn-primary"'),
    "17: the dialog keeps one primary action (Import provider files) per row group");
  ok(!settingsDialog.includes("not a setting here")
      && settingsDialog.includes("Provider library setup is a guided workspace view"),
    "17: the disclaimer reflects the guided entry instead of disclaiming the integration");
  ok(!settingsDialog.includes('id="provider'),
    "17: no provider-pane element id leaks into the settings dialog");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});