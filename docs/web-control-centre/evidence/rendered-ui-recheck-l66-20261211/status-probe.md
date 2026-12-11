# L66 /status probe (check 5) — bonus, L61 ND-08 route in a real source run

## In-page fetch from the rendered page (same-origin, no cookie interaction)

`fetch('/status')` from the sign-in shell page →

- status: **200**
- content-type: `application/json; charset=utf-8`
- cache-control: `no-store`
- body (verbatim):

```json
{"contract": "nexus.status-projection/1", "overall": "unknown", "design": "same_process_status_endpoint", "answerable": true, "components": [{"component": "management", "state": "operational", "evidence": "observed"}, {"component": "routing_ingress", "state": "unknown", "evidence": "unavailable"}, {"component": "routing_egress", "state": "unknown", "evidence": "unavailable"}, {"component": "dns", "state": "unconfigured", "evidence": "unavailable"}], "fixture_only": true, "flags": {"qualified_live_status_page": false, "logged_out_browser_qualified": false, "seeded_fault_qualified": false, "configured_reachability_qualified": false, "detection_time_measured": false, "independent_monitor_deployed": false, "independent_agent_reviewed": false}}
```

Coarse JSON with `fixture_only: true` as expected; shape matches the L61 receipt §7
frozen oracle (`overall: unknown`, `answerable: true`, management observed/operational,
routing ingress/egress unknown/unavailable, dns unconfigured, all flags false).

## Direct server-side GET (no browser)

`GET http://127.0.0.1:18775/status` → **200**, byte-identical body to the fetch above.

Conclusion: the login-free `/status` route serves correctly in a real source run at
pin `14792366`, from both a browser same-origin context and a plain HTTP client.
No POST/HEAD/query-param probes were made in this lane (L61 covered those; not
repeated here — recorded as scope, not omission of a required check).
