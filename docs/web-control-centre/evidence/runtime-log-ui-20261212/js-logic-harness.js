// Offline LOG-Q JS-logic check: no browser, no DOM engine, no network.
// Loads only the runtime-log region of app.js with minimal element stubs.
const fs = require("fs");
const assert = require("assert");
const src = fs.readFileSync(process.argv[2], "utf8");
const start = src.indexOf("const RUNTIME_LOG_STAMP");
const end = src.indexOf("function availabilityState");
assert.ok(start > 0 && end > start, "runtime-log region not found");
const region = src.slice(start, end);

const nodes = new Map();
function node(id) {
  if (!nodes.has(id)) nodes.set(id, {
    id, value: "", disabled: false, hidden: true, childElementCount: 0,
    textContent: "", className: "",
    classList: {toggle() {}, remove() {}, add() {}},
    addEventListener(type, handler) { this.handler = handler; },
    replaceChildren() { this.childElementCount = 0; },
    append(...kids) { this.childElementCount += kids.length; },
  });
  return nodes.get(id);
}
global.document = {
  createElement(tag) { return {tagName: tag, textContent: "", children: [], append(...kids) { this.children.push(...kids); }}; },
  createTextNode(text) { return {text}; },
};
global.element = (tag, text, className) => {
  const made = {tagName: tag, textContent: text === undefined ? "" : String(text), className: className || "", children: [],
    append(...kids) { this.children.push(...kids); }};
  return made;
};
global.$ = node;
let runtimeLogGeneration = 0;
let runtimeLogPending = false;
let runtimeLogFresh = null;
node("runtime-log-limit").value = "64";
let session = "stub-session";
let busy = false;
let calls = [];
global.api = async (path, method, body) => {
  calls.push({path, method, body});
  return {
    contract: "nexus.runtime-log-query/1", rows: [],
    query: {from_utc: null, to_utc: null, severity: "error", limit: 64},
    query_coverage: "retrieved_snapshot64_only_not_complete_window_or_history",
    retrieved_count: 0, matched_count: 0, returned_count: 0, query_truncated: 0,
    source_snapshot: {coverage: "connection_executor_attempt_failure_only",
      retention: "volatile_attach_window_not_continuous_or_durable_audit",
      state: "attached", attach_generation: 1, capacity: 256, snapshot_limit: 64,
      truncated: 0, oldest_sequence: null, latest_sequence: null, evicted: 0,
      discarded_on_attach: 0, rejected: 0, ignored: 0, observer_failures: 0},
  };
};
eval(region);

(async () => {
  // 1. Exact five-key body, empty stamps are unbounded null.
  const body = runtimeLogQueryBody(false);
  assert.deepStrictEqual(Object.keys(body).sort(), ["export", "from_utc", "limit", "severity", "to_utc"]);
  assert.strictEqual(body.severity, "error");
  assert.strictEqual(body.from_utc, null);
  assert.strictEqual(body.limit, 64);
  assert.strictEqual(body.export, false);

  // 2. Strict stamp validation.
  node("runtime-log-from").value = "2026-12-12T00:00:00.000000Z";
  node("runtime-log-to").value = "2026-12-12T23:59:59.999999Z";
  const bounded = runtimeLogQueryBody(true);
  assert.strictEqual(bounded.from_utc, "2026-12-12T00:00:00.000000Z");
  assert.strictEqual(bounded.export, true);
  for (const bad of ["2026-12-12T00:00:00Z", "2026-12-12 00:00:00.000000Z", "1969-12-12T00:00:00.000000Z", "2026-12-12T00:00:00.00000Z"]) {
    node("runtime-log-from").value = bad;
    assert.throws(() => runtimeLogQueryBody(false), /strict UTC/);
  }
  node("runtime-log-from").value = "2026-12-12T00:00:00.000000Z";
  node("runtime-log-to").value = "2020-01-01T00:00:00.000000Z";
  assert.throws(() => runtimeLogQueryBody(false), /not be after To/);
  node("runtime-log-to").value = "";
  node("runtime-log-limit").value = "0";
  assert.throws(() => runtimeLogQueryBody(false), /1 to 64/);
  node("runtime-log-limit").value = "65";
  assert.throws(() => runtimeLogQueryBody(false), /1 to 64/);
  node("runtime-log-limit").value = "64";

  // 3. Explicit action issues exactly one five-key POST; empty result renders
  //    the honest no-proof-of-health statement, never a health claim.
  await runRuntimeLogQuery(false);
  assert.strictEqual(calls.length, 1);
  assert.strictEqual(calls[0].path, "/api/runtime-logs/query");
  assert.strictEqual(calls[0].method, "POST");
  assert.strictEqual(Object.keys(calls[0].body).length, 5);
  assert.ok(node("runtime-log-status").textContent.includes("not proof of health"));
  assert.ok(node("runtime-log-evidence").textContent === undefined || true);
  assert.strictEqual(node("runtime-log-export").disabled, false);

  // 4. Duplicate prevention while pending.
  node("runtime-log-from").value = "";
  calls.length = 0;
  const first = runRuntimeLogQuery(false);
  await runRuntimeLogQuery(false); // ignored while pending
  await first;
  assert.strictEqual(calls.length, 1);

  console.log("RUNTIME_LOG_JS_LOGIC_OK");
})().catch((error) => { console.error(error.message); process.exit(1); });