# D02 source/query boundary — 2026-12-11

Integrator transcription of same-session protected-product EXPLORE follow-up.
Read-only pin: `8ff4ae67`; no tests, files, browser or network operations by
lane. Current dirty server/configuration/accounts work is excluded.

## Identity and incompatibility

| Pinned file | Blob |
|---|---|
| src/nexus/observability/runtime_logs.py | `5408f510ed24aa521fd3093bce7c4dab2c274ae6` |
| scripts/log_access_seam.py | `ce420ac1ccf2ff9c9ff38c4a3cfaf679e215ae45` |
| src/nexus/management/server.py | `1f46d30fa5ca83f2417a22b9f8e41e26e152481b` |

Production authority: runtime-log-source-contract-v1.md:18–43,
runtime-log-api-contract-v1.md:8–24 and
runtime-log-export-contract-v1.md:10–27 under docs/web-control-centre.
Fixture seam: log_access_seam.py:14–32,126–142,217–245,261–354.

Production accepts exact trusted Loguru objects and one exact executor failure
event. Its closed rows exclude service/correlation, endpoints, transactions,
accounts, paths, URLs/IPs, credentials and arbitrary messages. The fixture
permits explicit injection and coercive/regex sanitization. These are not
equivalent privacy/source contracts. Do not wire LogWindow.ingest into LOG-R
or invent absent attribution fields.

Existing API/export has no filters, rejects query strings and preserves exact
snapshot body/attachment semantics. Fixture grants/completeness metadata do not
establish authenticated-session mapping or production response authority.

## Technically feasible source capability

Filtering a qualified RuntimeLogSource could use one snapshot(64), exact
severity, aware inclusive time bounds and strict integer limit 1–64.
It must preserve closed-schema copied rows, order and upstream loss/coverage
metadata; explicitly limit query coverage to retrieved snapshot64.
Service/correlation/search must be refused, not fabricated or treated as empty.
No source attachment/configuration, coercion, arbitrary ingestion, persistence,
logging changes, health inference or raw-value/exception reflection.

Necessary oracles include actual canonical executor-to-source flow, invalid
time/limit types, unsupported fields, snapshot truncation, detached/evicted/
reattached state, copy isolation, zero read side effects and hostile objects.
None was executed.

## Integrator work-selection decision

Do not launch a detached helper-only BUILD just to fill a fifth slot.
Queue this source capability with a sufficient actual consumer contract:

1. Explicit LOG-A/LOG-E contract amendment choosing compatible additive
   transport and authorization semantics; existing endpoints remain unchanged.
2. Reconcile after advanced-settings BUILD releases shared server.py.
3. Keep service/correlation attribution UNKNOWN pending privacy/source
   authority; no speculative field expansion.
4. Preserve viewer safety STOP at events-ui-review-blocked-20261204.md:24–34:
   no retry, alternate tool/model route, browser qualification or full D02 claim.

This is a concrete integration dependency, not a finding that all D02 source
work is held. Provider binding and advanced settings currently offer more
complete independent delivery increments without inventing another API.
