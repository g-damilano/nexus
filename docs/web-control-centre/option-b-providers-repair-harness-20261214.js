// Option B providers repair harness — behavioral counterexamples for the five
// reviewer findings (P1..P5) plus bounded state hygiene (2026-12-14).
// Producer-owned companion to:
//   docs/web-control-centre/evidence/option-b-providers-independent-20261214/probe-findings-20261214.md
//   (and its erratum E1..E6).
// Every gate asserts the POST-REPAIR invariant. Run against the current
// (post-repair) app.js they pass (GREEN). With --prefix the in-memory
// pre-repair reconstruction makes the repair gates fail (RED) — genuine
// failing-run evidence, not assertion counts.
//
// Run:
//   node docs/web-control-centre/option-b-providers-repair-harness-20261214.js
//   node docs/web-control-centre/option-b-providers-repair-harness-20261214.js --prefix
// Exit 0 = harness ran cleanly (all gates pass in the selected mode);
// exit 1 = assertion failure or harness error;
// exit 2 = --prefix reconstruction could not find a post-repair fragment.
//
// PROVENANCE of the --prefix reconstruction: the pre-repair (build-slice)
// app.js bytes are NOT recoverable from git — HEAD f07d1bfe predates the whole
// slice and the only stash is based on older commit b2a448e. The pairs below
// reverse the repair edits to their best-evidenced pre-repair form, taken from
// the reviewer's cited line references and observed behavior (probe-findings
// E1..E4) and the edit history of this session. This is a behavioral
// reconstruction, not a byte-faithful snapshot; declarations that became inert
// are retained so the reconstruction stays loadable. The harness exits 2 loudly
// if any post-repair fragment no longer matches the source.
//
// Pattern: docs/web-control-centre/option-b-workspace-repair-harness-20261214.js
// (node + vm + stub DOM; no browser, no DOM engine, no network). All provider
// snapshots are SYNTHETIC fixtures in this file only; no real VPN login, no
// persistent provider account, no runtime access.
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const prefixMode = process.argv.includes("--prefix");
const source = fs.readFileSync(appPath, "utf8");

// app.js is pure CRLF; harness literals are LF. Normalize edit pairs to the
// source's dominant EOL (workspace-repair-harness pattern).
const eol = source.includes("\r\n") ? "\r\n" : "\n";
const toSourceEol = (text) => text.replace(/\r\n/g, "\n").replace(/\n/g, eol);

const PREFIX_EDITS = [
  // 1. loadProviderSetup success path: a removed/ambiguous selection clears the
  //    credential inputs before the panel hides (P3). Pre-repair: fields
  //    untouched (probe-findings E2).
  [
`    if (value.providers.some((row) => row.id === selected)
        && providerIdentityCounts().get(selected) === 1) $("provider-select").value = selected;
    else $("provider-select").value = ""; // Removed or ambiguous selection is never auto-replaced.
    providerSelectedId = $("provider-select").value;
    // A removed or ambiguous selection never leaves the previous row's staged
    // credential inputs behind: clear them before the panel hides, so nothing
    // lingers hidden or transfers to another provider's identity.
    if ($("provider-select").value !== selected) clearProviderCredentialSecrets();`,
`    if (value.providers.some((row) => row.id === selected)
        && providerIdentityCounts().get(selected) === 1) $("provider-select").value = selected;
    else $("provider-select").value = ""; // Removed or ambiguous selection is never auto-replaced.`,
  ],
  // 2. loadProviderSetup catch: request-epoch fence symmetric with the success
  //    path (P2) + credential clear on the unavailable path (P3). Pre-repair:
  //    view/session guard only, fields untouched (probe-findings E1/E2).
  [
`    if (view !== providerViewEpoch || request !== providerFetchEpoch || capability !== session) return;
    providerProjection = null;
    $("provider-select").disabled = true;
    $("provider-select").value = "";
    providerSelectedId = "";
    clearProviderCredentialSecrets();`,
`    if (view !== providerViewEpoch || capability !== session) return;
    providerProjection = null;
    $("provider-select").disabled = true;
    $("provider-select").value = "";`,
  ],
  // 3. renderProviderList: capture keyboard focus before rebuild (P1, workspace
  //    F2 pattern). Pre-repair: rebuild with no focus capture (probe-findings E3).
  [
`function renderProviderList() {
  const list = $("provider-list");
  // Capture keyboard focus before rebuild (workspace F2 pattern): if focus is
  // inside the list, restore the matching entry by its stable provider key.
  // Never steal focus from outside the list or a modal; a removed or ambiguous
  // identity falls back to the enabled provider select or the visible pane
  // heading — never <body>.
  const focused = list.contains(document.activeElement) ? document.activeElement : null;
  const focusKey = focused?.dataset.providerKey;
  list.replaceChildren();`,
`function renderProviderList() {
  const list = $("provider-list");
  list.replaceChildren();`,
  ],
  // 4. renderProviderList: restore focus by stable provider key; removed or
  //    ambiguous identity falls back to the enabled select or the pane heading
  //    — never <body> (P1). Pre-repair: no restoration, focus lands on <body>.
  [
`    node.setAttribute("aria-label", label);
    list.append(node);
  }
  if (focusKey) {
    const restored = [...list.querySelectorAll("button")].find((node) =>
      node.dataset.providerKey === focusKey && !node.disabled);
    const select = $("provider-select");
    const target = restored || (select.disabled ? $("providers-title") : select);
    if (target && !target.disabled) target.focus({preventScroll: true});
  }
}`,
`    node.setAttribute("aria-label", label);
    list.append(node);
  }
}`,
  ],
  // 5. closeProviderView: committed-selection mirror reset (P4 companion state).
  //    Pre-repair: select value cleared but providerSelectedId left stale.
  [
`  $("provider-setup-panel").hidden = true;
  $("provider-select").value = "";
  providerSelectedId = "";
  $("provider-list").replaceChildren();`,
`  $("provider-setup-panel").hidden = true;
  $("provider-select").value = "";
  $("provider-list").replaceChildren();`,
  ],
  // 6. providerOperation late reconciliation: ownership identity fence (P5).
  //    Pre-repair gate was !providersViewActive (probe-findings E4): after
  //    leave->reopen the view is active, so a late result is dropped without
  //    reconciliation — and without an ownership check a superseded late
  //    result would still fire its cancel over newer staging. The post-repair
  //    fragment tracks the residual-repair evolution (2026-12-14): the late
  //    branch also fires for a row explicitly abandoned by a mid-flight
  //    switch, and the abandonment marker is consumed once by that result.
  [
`    if ((view !== providerViewEpoch || providerOperationAbandoned.has(row.id)) && capability === session
        && providerOperationOwner.get(row.id) === owner) {`,
`    if (view !== providerViewEpoch && capability === session && !providersViewActive) {`,
  ],
  // 7. selectProvider: the explicit-switch compensation block (P4), extended
  //    by the residual repair (2026-12-14) with the abandonment marker for a
  //    pending previous row. Pre-repair there was no switch cancel and no
  //    marker: a switch silently discarded the previous row's staging (the
  //    leave path's cancel predates the repair and is kept).
  [
`  const previous = providerProjection?.providers.find((row) => row.id === providerSelectedId);
  // Explicit provider switch: the previous row's server-side staging is not
  // discarded by the local form reset. Reconcile it once with the exact CAS
  // revision before new work on another provider; a conflict leaves a visible
  // unconfirmed hold on the affected provider, never a silent discard. A
  // provider with an in-flight operation is excluded: its pending fence
  // already blocks new work, and the operation's own authoritative result
  // reconciles the row through the late/finally path — a mid-flight cancel
  // would only add a CAS conflict, not cleanup.
  if (previous && previous.id !== id && !providerPending.has(previous.id)) {
    cancelProviderDraft(previous, session);
  }
  if (previous && previous.id !== id && providerPending.has(previous.id)) {
    // Switching away from a row with an in-flight operation: the pending fence
    // blocks a mid-flight cancel, so the row is marked abandoned and the
    // operation's own result reconciles it once through the late path — with
    // its CAS revision and the ownership/session fences — instead of the
    // switch silently discarding server-side staging.
    providerOperationAbandoned.add(previous.id);
  }
  $("provider-select").value = id;`,
`  $("provider-select").value = id;`,
  ],
];

let effectiveSource = source;
if (prefixMode) {
  for (const [index, [after]] of PREFIX_EDITS.entries()) {
    if (!source.includes(toSourceEol(after))) {
      console.error(`--prefix reconstruction failed: edit ${index + 1} post-repair text not found in ${appPath}`);
      process.exit(2);
    }
  }
  for (const [after, before] of PREFIX_EDITS) {
    effectiveSource = effectiveSource.replace(toSourceEol(after), () => toSourceEol(before));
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
    // Correct ancestor walk (the old providers harness compared `current === node`
    // instead of the target, so contains() was always true).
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
    // A form's reset() clears every input it contains; the credential inputs are
    // wired as direct children of the credentials form (index.html:78-82).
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
// drops focus to <body> (workspace-repair-harness seam). Without this the P1
// pre-repair reconstruction would never surface the focus loss.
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
// Minimal boot fixtures (same shape as the providers harness boot).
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

// Provider snapshot factory — SYNTHETIC fixtures only.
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

// Mutable provider-route state.
let providerSnapshot = snapshot([]);
let cancelResponder = null;     // function(options) => value|{status,...}: governs cancel POSTs
let heldGet = false;             // the next GET /api/provider-setup is held
let heldGetReject = null;        // rejects the held GET when called
let heldPost = null;             // function(body) => true when this POST is held
let heldPostResolve = null;      // resolves the held POST when called

function fullProviderRoute(options) {
  if (options.method === "GET") {
    if (heldGet) {
      heldGet = false;
      return new Promise((resolve, reject) => {
        heldGetReject = () => reject(new Error("stale network failure"));
      });
    }
    return providerSnapshot;
  }
  const body = JSON.parse(options.body || "{}");
  if (body.operation === "cancel") {
    if (cancelResponder) return cancelResponder(options);
    return providerSnapshot;
  }
  if (heldPost && heldPost(body)) {
    return new Promise((resolve) => { heldPostResolve = resolve; });
  }
  return providerSnapshot;
}
route("/api/provider-setup", fullProviderRoute);

// ------------------------------------------------------------------ boot
vm.runInContext(effectiveSource, context, { filename: prefixMode ? "app.js(prefix)" : "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }

// Mirror the real form topology: credential inputs are direct children of the
// credentials form (index.html:78-82), so form.reset() reaches them.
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
function submitCredentials() {
  const form = document.getElementById("provider-credentials-form");
  for (const handler of form.listeners.get("submit") || []) handler({ preventDefault() {} });
}
function setSecrets(user, pass) {
  document.getElementById("provider-username").value = user;
  document.getElementById("provider-password").value = pass;
}
function secretsCleared() {
  return document.getElementById("provider-username").value === ""
    && document.getElementById("provider-password").value === "";
}
// Leave the providers view through the real path (Overview rail chip ->
// renderWorkspace -> closeProviderView), then re-enter with a fresh fixture.
async function leaveAndEnter(providers) {
  railByText("Overview").click();
  await flush();
  providerSnapshot = snapshot(providers);
  railByText("Providers").click();
  await flush();
}

let failures = 0;
let checks = 0;
function ok(condition, label) {
  checks += 1;
  if (!condition) { failures += 1; console.log(`FAIL ${label}`); }
  else console.log(`pass ${label}`);
}

(async () => {
  await flush(); // boot: /api/auth -> /api/session -> openWorkspace -> refresh

  // ================================================================ P1
  // Focus restoration in renderProviderList (workspace F2 pattern): keyboard
  // focus inside the list survives a rebuild; focus outside is never stolen;
  // a removed or ambiguous identity falls back to the enabled select or the
  // pane heading — never <body>.
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN")]);
  railByText("Providers").click();
  await flush();
  ok(g("controlView") === "providers" && document.getElementById("providers").hidden === false,
    "P1 setup: providers workspace open");

  const alphaChip = chipByPrefix("Alpha VPN");
  ok(Boolean(alphaChip), "P1 setup: alpha chip rendered");
  alphaChip.focus();
  ok(document.activeElement === alphaChip, "P1 setup: focused chip holds focus before re-render");
  alphaChip.click(); // selectProvider -> renderProviderSetup -> renderProviderList rebuild
  const rebuiltAlpha = chipByPrefix("Alpha VPN");
  ok(Boolean(rebuiltAlpha) && rebuiltAlpha !== alphaChip, "P1-a setup: list rebuilt (old chip detached)");
  ok(document.activeElement === rebuiltAlpha,
    "P1-a: focus restored to the rebuilt chip by stable provider key, not <body>");

  // Focus outside the list is never stolen by a rebuild.
  document.getElementById("provider-username").focus();
  rebuiltAlpha.click();
  ok(document.activeElement === document.getElementById("provider-username"),
    "P1-b: focus outside the list is never stolen by re-render");

  // Removed identity: focus falls back to the enabled select, never <body>.
  const betaChip = chipByPrefix("Beta VPN");
  betaChip.focus();
  ok(document.activeElement === betaChip, "P1 setup: beta chip focused before removal");
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN")]); // beta removed
  document.getElementById("provider-refresh").click();
  await flush();
  ok(document.activeElement !== document.body,
    "P1-c: removed focused identity never leaves focus on <body>");
  ok(document.activeElement === document.getElementById("provider-select"),
    "P1-c: removed identity falls back to the enabled provider select");

  // Ambiguous identity: the focused entry is rebuilt disabled; the fallback is
  // the enabled select, never <body>.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN")]);
  const alphaChip2 = chipByPrefix("Alpha VPN");
  alphaChip2.focus();
  ok(document.activeElement === alphaChip2, "P1 setup: alpha chip focused before ambiguity");
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN"), providerRow("alpha", "Alpha VPN (dup)")]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(document.activeElement !== document.body,
    "P1-d: ambiguous focused identity never leaves focus on <body>");
  ok(document.activeElement === document.getElementById("provider-select"),
    "P1-d: disabled ambiguous entry falls back to the provider select");

  // ================================================================ P2
  // A superseded failed load must never erase a newer successful load (the
  // request-epoch fence is symmetric between success and catch paths).
  await leaveAndEnter([providerRow("alpha", "Alpha VPN")]);
  heldGet = true;
  railByText("Overview").click(); // leave
  await flush();
  heldGet = true; // re-arm for the held entry
  railByText("Providers").click(); // openProviders -> GET#1 held
  await flush();
  ok(Boolean(heldGetReject) && heldGet === false, "P2 setup: first load is held");
  document.getElementById("provider-refresh").click(); // GET#2, same view epoch, newer request
  await flush();
  ok(g("providerProjection") !== null && providerChips().length === 1,
    "P2 setup: newer successful load rendered");
  heldGetReject(); // GET#1 fails AFTER the newer success
  await flush();
  ok(g("providerProjection") !== null,
    "P2-a: superseded failed load never erases the newer successful projection");
  ok(providerChips().length === 1, "P2-a: chips survive the superseded failure");
  ok(textOf(document.getElementById("provider-scope")).includes("Simulation only"),
    "P2-a: newer success scope text survives, no false 'unavailable'");

  // A same-view failure still degrades honestly (the fence is not over-broad).
  route("/api/provider-setup", () => ({ status: 500, error: "load failed" }));
  document.getElementById("provider-refresh").click();
  await flush();
  ok(g("providerProjection") === null,
    "P2-b: same-view failure still degrades (fence not over-broad)");
  ok(textOf(document.getElementById("provider-scope")).includes("unavailable"),
    "P2-b: honest 'evidence unavailable' shown for the same-view failure");
  route("/api/provider-setup", fullProviderRoute);

  // ================================================================ P3
  // Credential-secret hygiene: a removed/ambiguous selection and an unavailable
  // projection clear the live inputs; secrets never linger hidden or transfer
  // to another provider's identity.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN")]);
  chipByPrefix("Alpha VPN").click();
  setSecrets("draft-user", "draft-secret");
  providerSnapshot = snapshot([providerRow("beta", "Beta VPN")]); // alpha removed
  document.getElementById("provider-refresh").click();
  await flush();
  ok(document.getElementById("provider-select").value === "",
    "P3 setup: removed selection cleared (never auto-replaced)");
  ok(document.getElementById("provider-setup-panel").hidden === true,
    "P3 setup: setup panel hidden after removal");
  ok(secretsCleared(), "P3-a: removed selection clears credential secrets (no hidden residue)");

  await leaveAndEnter([providerRow("beta", "Beta VPN")]);
  chipByPrefix("Beta VPN").click();
  setSecrets("draft-user", "draft-secret");
  providerSnapshot = snapshot([providerRow("beta", "Beta VPN"), providerRow("beta", "Beta VPN (dup)")]);
  document.getElementById("provider-refresh").click();
  await flush();
  ok(document.getElementById("provider-select").value === "",
    "P3 setup: ambiguous selection cleared");
  ok(secretsCleared(), "P3-b: ambiguous selection clears credential secrets");

  await leaveAndEnter([providerRow("alpha", "Alpha VPN")]);
  chipByPrefix("Alpha VPN").click();
  setSecrets("draft-user", "draft-secret");
  route("/api/provider-setup", () => ({ status: 500, error: "load failed" }));
  document.getElementById("provider-refresh").click();
  await flush();
  ok(secretsCleared(), "P3-c: unavailable projection clears credential secrets");
  route("/api/provider-setup", fullProviderRoute);

  // ================================================================ P4
  // An explicit provider switch reconciles the previous row once through the
  // same CAS compensation; a conflict is a visible unconfirmed hold on that
  // provider only — no retry, no unrelated provider disabled.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN"), providerRow("beta", "Beta VPN")]);
  chipByPrefix("Alpha VPN").click();
  setSecrets("svc-user", "svc-pass");
  // The credentials POST and the follow-up GET both answer from this fixture:
  // alpha is staged and cancellable at revision alpha-rev-2.
  providerSnapshot = snapshot([
    providerRow("alpha", "Alpha VPN", { credentials_staged: true, phase: "sample_required",
      can_test: true, can_cancel: true, revision: "alpha-rev-2" }),
    providerRow("beta", "Beta VPN"),
  ]);
  submitCredentials();
  await flush();
  ok(g("providerProjection").providers.find((r) => r.id === "alpha").can_cancel === true,
    "P4 setup: alpha staged and cancellable in the current projection");

  const beforeSwitchCancels = cancelPosts().length;
  chipByPrefix("Beta VPN").click(); // explicit switch alpha -> beta
  await flush();
  ok(cancelPosts().length === beforeSwitchCancels + 1
    && cancelPosts()[cancelPosts().length - 1].provider_id === "alpha"
    && cancelPosts()[cancelPosts().length - 1].expected_revision === "alpha-rev-2",
    "P4-a: switching issues exactly one CAS cancel for the previous row at its revision");
  ok(document.getElementById("provider-select").value === "beta",
    "P4-a: the switch still selects the new provider");
  ok(secretsCleared(), "P4-a: local input secrets cleared on switch (no transfer)");

  // Conflict -> visible unconfirmed hold on the affected provider only.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_cancel: true, revision: "alpha-rev-3" }), providerRow("beta", "Beta VPN")]);
  chipByPrefix("Alpha VPN").click();
  cancelResponder = () => ({ status: 409, error: "provider setup changed", reason: "provider_setup_changed" });
  const beforeConflictCancels = cancelPosts().length;
  chipByPrefix("Beta VPN").click();
  await flush();
  ok(cancelPosts().length === beforeConflictCancels + 1,
    "P4-b: the conflicting switch issued exactly one cancel (no silent discard)");
  ok(g("providerUncertain").has("alpha"),
    "P4-b: CAS conflict leaves a visible unconfirmed hold on the affected provider");
  ok(!g("providerUncertain").has("beta"),
    "P4-b: unrelated provider is not disabled by the conflict");
  ok(textOf(document.getElementById("message")).includes("unconfirmed"),
    "P4-b: conflict is reported for reconciliation, never silently discarded");
  await flush();
  ok(cancelPosts().length === beforeConflictCancels + 1,
    "P4-b: no automatic retry after the conflict");
  cancelResponder = null;

  // Pending fence: a provider with an in-flight operation is skipped by the
  // switch compensation — its own result reconciles via the late/finally path.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_test: true, can_cancel: true, revision: "alpha-rev-4" }), providerRow("beta", "Beta VPN")]);
  chipByPrefix("Alpha VPN").click();
  heldPost = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  ok(g("providerPending").has("alpha"), "P4-c setup: alpha sample request in flight (held)");
  const beforePendingCancels = cancelPosts().length;
  chipByPrefix("Beta VPN").click();
  await flush();
  ok(cancelPosts().length === beforePendingCancels,
    "P4-c: in-flight provider is skipped by the switch compensation (pending fence)");
  heldPostResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_test: true, can_cancel: true, revision: "alpha-rev-5" }), providerRow("beta", "Beta VPN")]));
  await flush();
  heldPost = null;

  // ================================================================ P5
  // Late reconciliation: a result that lands after leave->reopen reconciles
  // once, guarded by ownership, with the CAS revision from its own response
  // snapshot; a superseded late result never cancels newer staging.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" })]);
  chipByPrefix("Alpha VPN").click();
  heldPost = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A, held
  await flush();
  ok(g("providerPending").has("alpha"), "P5 setup: sample request held in flight");

  const beforeP5 = cancelPosts().length;
  railByText("Overview").click(); // leave (alpha not cancellable then -> no cancel)
  await flush();
  ok(cancelPosts().length === beforeP5,
    "P5 setup: leaving issued no cancel (row not cancellable then)");
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-2" })]);
  railByText("Providers").click(); // reopen (epoch++, fresh GET)
  await flush();
  ok(g("providersViewActive") === true, "P5 setup: view reopened (late result must still reconcile)");

  heldPostResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_cancel: true, revision: "alpha-rev-9" })])); // A resolves late
  await flush();
  heldPost = null;
  const lateCancels = cancelPosts().slice(beforeP5);
  ok(lateCancels.length === 1 && lateCancels[0].provider_id === "alpha"
    && lateCancels[0].expected_revision === "alpha-rev-9",
    "P5-a: late result after leave->reopen reconciles once with its own CAS revision");
  ok(!g("providerUncertain").has("alpha"),
    "P5-a: successful late compensation leaves no unconfirmed hold");

  // Superseded ownership: a newer operation replaces the owner entry, so the
  // stale late result must NOT cancel (newer staging preserved). Sequence:
  // A (sample, held) -> refresh to a cancellable projection -> C (cancel, the
  // only operation that bypasses the pending fence) completes -> leave ->
  // resolve A. Pre-repair (no ownership check): A fires a stale cancel.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" })]);
  chipByPrefix("Alpha VPN").click();
  heldPost = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click(); // operation A (owner entry 1), held
  await flush();
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true,
    can_cancel: true, revision: "alpha-rev-2" })]);
  document.getElementById("provider-refresh").click(); // projection now cancellable
  await flush();
  document.getElementById("provider-cancel").click(); // operation C (supersedes A's entry)
  await flush();
  ok(!g("providerPending").has("alpha"), "P5-b setup: the superseding cancel operation completed");
  railByText("Overview").click(); // leave (legitimate leave compensation fires here)
  await flush();
  const cancelsBeforeStale = cancelPosts().length;
  ok(cancelsBeforeStale >= 1, "P5-b setup: leave compensation issued for the cancellable row");
  heldPostResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_cancel: true, revision: "alpha-rev-8" })])); // A resolves late, superseded
  await flush();
  heldPost = null;
  ok(cancelPosts().length === cancelsBeforeStale,
    "P5-b: superseded late result never cancels (ownership fence; newer staging preserved)");

  // Late compensation failure -> visible unconfirmed hold, session-scoped, no retry.
  await leaveAndEnter([providerRow("alpha", "Alpha VPN", { can_test: true, revision: "alpha-rev-1" })]);
  chipByPrefix("Alpha VPN").click();
  heldPost = (body) => body.operation === "sample" && body.provider_id === "alpha";
  document.getElementById("provider-test").click();
  await flush();
  railByText("Overview").click();
  await flush();
  providerSnapshot = snapshot([providerRow("alpha", "Alpha VPN", { can_test: true, can_cancel: true, revision: "alpha-rev-2" })]);
  railByText("Providers").click();
  await flush();
  cancelResponder = () => ({ status: 409, error: "provider setup changed", reason: "provider_setup_changed" });
  heldPostResolve(snapshot([providerRow("alpha", "Alpha VPN", { credentials_staged: true,
    can_cancel: true, revision: "alpha-rev-9" })]));
  await flush();
  heldPost = null;
  cancelResponder = null;
  ok(g("providerUncertain").has("alpha"),
    "P5-c: failed late compensation leaves a visible unconfirmed hold");
  ok(textOf(document.getElementById("message")).includes("unconfirmed"),
    "P5-c: failure reported for reconciliation, no automatic retry claimed");
  const failCount = cancelPosts().length;
  await flush();
  ok(cancelPosts().length === failCount, "P5-c: no automatic retry after the failed compensation");

  // ================================================================ State hygiene
  // Sign-out clears the bounded ownership state, the committed selection mirror,
  // the pending/uncertain sets and the credential inputs; re-entry is guarded.
  call("signedOut()");
  await flush();
  ok(g("providerOperationOwner").size === 0, "S-a: sign-out clears the operation ownership map");
  ok(g("providerSelectedId") === "", "S-a: sign-out clears the committed selection mirror");
  ok(g("providerPending").size === 0 && g("providerUncertain").size === 0,
    "S-a: sign-out clears pending and uncertain sets");
  ok(secretsCleared(), "S-a: sign-out clears credential inputs");
  ok(document.getElementById("providers").hidden === true,
    "S-b: sign-out hides the providers workspace");
  call("openProviders()"); // no session -> guarded
  await flush();
  ok(document.getElementById("providers").hidden === true && g("providersViewActive") === false,
    "S-b: re-entry without a session stays closed (guarded)");

  // -- V10 providers layout unit STAGE A (2026-12-15): the two inert namespace
  //   hooks land in the REAL shipped markup and app.js stays keyed on none of
  //   them. This harness's stub DOM does not parse index.html, so the hook
  //   contract is verified against the shipped files directly. The check is a
  //   static markup contract, so it holds in both --prefix and current modes.
  //   No CSS is landed in STAGE A; row/identity/state/action styling is a later
  //   STAGE B slice.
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
  //   markup checks above (holds in both modes; the behavioural row coverage
  //   lives in the main harness §15 and the P1 focus/key coverage above).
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
  console.log(prefixMode ? "MODE: --prefix (pre-repair reconstruction)" : "MODE: current (post-repair)");
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});