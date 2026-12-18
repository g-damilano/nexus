// SL-5a (2026-12-18) Simple/Expert disclosure contract behavioral replay — offline only.
// Evidence artifact for docs/web-control-centre/sl5a-expert-disclosure-20261218.md.
// Pattern: docs/web-control-centre/option-b-workspace-harness-20261214.js and
// docs/web-control-centre/option-b-providers-harness-20261214.js section 17
// (node + vm + stub DOM, no browser, no DOM engine, no network, no fixtures served).
// Evaluates the FULL packaged src/nexus/management/static/app.js so the real
// advancedPreference()/showAdvanced() gating, the real openWorkspace() preference
// hydration and the real $("advanced") change listener are exercised. SL-5a adds
// no app.js behavior; this replay qualifies the existing governed disclosure
// contract that the new static framing note describes.
// All fixtures below are SYNTHETIC and in this file only; no real VPN, server,
// browser or network access.
// Run: node docs/web-control-centre/sl5a-disclosure-harness-20261218.js
// Exit 0 = every assertion passed; exit 1 = assertion failure or harness error.
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const repo = path.resolve(__dirname, "..", "..");
const appPath = path.resolve(repo, "src", "nexus", "management", "static", "app.js");
const source = fs.readFileSync(appPath, "utf8");
const markup = fs.readFileSync(path.resolve(repo, "src", "nexus", "management", "static", "index.html"), "utf8");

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
    // Known pitfall: the stub .click() fires handlers regardless of disabled
    // state. The SL-5a assertions never rely on a click being refused — they
    // assert state the handlers themselves produce, and the checkbox change is
    // dispatched through the real registered change listener.
    click() {
      for (const handler of this.listeners.get("click") || []) handler({ target: this, preventDefault() {} });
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

function queryAll(root, selector) {
  const wanted = selector.trim().toUpperCase();
  const out = [];
  for (const child of root.childNodes || []) {
    if (child.nodeType === 1 && child.tagName === wanted) out.push(child);
    out.push(...queryAll(child, selector));
  }
  return out;
}

// Known pitfall: getElementById auto-creates a flat DIV for unknown ids, so a
// typo'd id never errors — it silently yields a fresh element. The harness
// therefore asserts hidden/checked state only on the ids the real handlers
// exercise (advanced, advanced-panel), and pins the shipped markup separately.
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
// Real browsers default document.activeElement to <body>, never null; the stub
// must match or render-path focus reads crash on null.dataset.
document.activeElement = document.body;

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

const storage = new Map();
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
// Minimal boot fixtures (same shape as the workspace/providers harness boot).
route("/api/auth", { mode: "password" });
route("/api/session", { csrf: "csrf-fixture" });
route("/api/configuration", { revision: "rev-1", services: [] });
route("/api/inventory", { endpoints: [] });
route("/api/status", { configuration_revision: "rev-1", services: [] });
route("/api/service-control", {
  configuration_revision: "rev-1", runtime_binding: "configured", qualification_acquisition: "none",
  services: [],
});
route("/api/accounts", { state: "managed", accounts: [] });

// ------------------------------------------------------------------ boot
vm.runInContext(source, context, { filename: "app.js" });
function flush() { return new Promise((resolve) => setImmediate(resolve)); }
function g(name) { return vm.runInContext(name, context); }
function call(expr) { return vm.runInContext(expr, context); }
function advancedPanel() { return document.getElementById("advanced-panel"); }
function advancedBox() { return document.getElementById("advanced"); }
function dispatchChange(node) {
  for (const handler of node.listeners.get("change") || []) handler({ target: node });
}

(async () => {
  // Boot WITHOUT a stored session and WITHOUT the advanced preference: the
  // real boot runs /api/auth and stays on the login surface; openWorkspace()
  // and the preference hydration do not run.
  await flush();

  // -- 1. Default (Simple, no preference): the governed Expert presentation
  //   stays closed — nothing writes the preference key at boot, the preference
  //   reads false, and the real showAdvanced() gating keeps the panel hidden
  //   with the checkbox unchecked (the shipped markup's hidden attribute is
  //   pinned statically in section 5 and in tests/test_sl5_expert_disclosure.py).
  ok(g("session") === "",
    "1: boot without a stored session leaves the session empty");
  ok(!storage.has("nexus.management.advanced"),
    "1: boot writes no nexus.management.advanced key (Simple stays the default)");
  ok(g("advancedPreference()") === false,
    "1: advancedPreference() is false without the stored preference");
  ok(advancedBox().checked === false,
    "1: the Advanced checkbox starts unchecked");
  call("showAdvanced()");
  ok(advancedPanel().hidden === true,
    "1: the real showAdvanced() gating keeps the advanced panel hidden by default");
  const getsAtBoot = apiCalls.length;
  ok(getsAtBoot === 1 && apiCalls[0].url === "/api/auth",
    "1: boot issues exactly the one auth probe (no preference-driven call sites)");

  // -- 2. Sign-in WITH the stored preference: mirror the real sign-in handler
  //   state assignment (session/csrf from the login result) and run the real
  //   openWorkspace(), which hydrates the checkbox from localStorage.
  storage.set("nexus.management.session", "sess-fixture");
  storage.set("nexus.management.advanced", "true");
  call('session = "sess-fixture"; csrf = "csrf-fixture";');
  await call("openWorkspace()");
  await flush();
  ok(g("session") === "sess-fixture",
    "2: the fixture session is active for the disclosure replay");
  ok(advancedBox().checked === true,
    "2: openWorkspace hydrates the Advanced checkbox from the stored preference");
  ok(advancedPanel().hidden === false,
    "2: the advanced panel is shown in the control overview with the preference");
  ok(document.getElementById("workspace").hidden === false,
    "2: openWorkspace opened the workspace as in the real flow");

  // -- 3. The existing change listener persists the preference under the one
  //   existing key and re-gates the panel; disclosure is presentation-only.
  const postsBefore = apiCalls.filter((c) => (c.options.method || "GET") === "POST").length;
  advancedBox().checked = false;
  dispatchChange(advancedBox());
  ok(storage.get("nexus.management.advanced") === "false",
    "3: unchecking Advanced persists false under the existing single key");
  ok(advancedPanel().hidden === true,
    "3: unchecking Advanced hides the panel again (existing gating logic)");
  advancedBox().checked = true;
  dispatchChange(advancedBox());
  ok(storage.get("nexus.management.advanced") === "true",
    "3: rechecking Advanced persists true under the same key (no new keys)");
  ok(advancedPanel().hidden === false,
    "3: rechecking Advanced shows the panel again");
  ok(apiCalls.filter((c) => (c.options.method || "GET") === "POST").length === postsBefore,
    "3: disclosure toggling issues zero POSTs (presentation preference only)");
  const storageKeys = [...storage.keys()].sort();
  ok(storageKeys.length === 2
      && storageKeys[0] === "nexus.management.advanced"
      && storageKeys[1] === "nexus.management.session",
    "3: the replay storage holds exactly the session and advanced-preference keys");

  // -- 4. The panel stays hidden outside the control overview even with the
  //   preference on: showAdvanced() keeps the existing mode/view fence.
  call('controlView = "editor"; showAdvanced();');
  ok(advancedPanel().hidden === true,
    "4: the panel stays hidden in the editor view with the preference on");
  call('controlView = "overview"; showAdvanced();');
  ok(advancedPanel().hidden === false,
    "4: returning to the overview restores the panel with the preference on");

  // -- 5. Shipped markup contract of the SL-5a framing note (the stub DOM does
  //   not parse index.html): the note lives inside the advanced panel, uses the
  //   existing nx-muted class, states the contract clauses, and the Advanced
  //   toggle keeps its existing labeled-checkbox markup.
  const panelTag = markup.slice(markup.indexOf('<section id="advanced-panel"'),
    markup.indexOf(">", markup.indexOf('<section id="advanced-panel"')) + 1);
  ok(/\shidden(\s|>)/.test(panelTag),
    "5: the shipped advanced panel carries the hidden attribute by default");
  const panelStart = markup.indexOf('<section id="advanced-panel"');
  const panelEnd = markup.indexOf("</section>", markup.indexOf('id="runtime-log"'));
  const panel = markup.slice(panelStart, panelEnd);
  ok(panelStart >= 0 && panel.includes("Expert view reveals detailed service health"),
    "5: the framing note lives inside the shipped advanced panel");
  ok(panel.includes('class="nx-muted"'),
    "5: the note reuses the existing nx-muted presentation class");
  for (const clause of [
    "grants no additional privileges",
    "does not change routing or permissions",
    "is not the Admin/User authorization level",
    "Normal controls remain available without it",
  ]) {
    ok(panel.includes(clause), `5: the note states "${clause}"`);
  }
  ok(markup.includes('<label id="advanced-toggle" class="nx-check" hidden><input id="advanced" type="checkbox">Advanced</label>'),
    "5: the Advanced toggle keeps its existing labeled-checkbox markup");
  ok(markup.indexOf('id="advanced-panel"') > markup.indexOf('id="control-overview"'),
    "5: the advanced panel follows the normal control overview (additive, not replacing)");

  console.log(`\n${checks - failures}/${checks} assertions passed`);
  process.exit(failures === 0 ? 0 : 1);
})().catch((error) => {
  console.error("HARNESS ERROR:", error);
  process.exit(1);
});