# ND-10 bounded log-access seam — receipt 2026-12-09

Receipt NEXUS-ND10-LOG-ACCESS-SEAM-20261209-01. Branch
feature/web-control-centre-v01; slice worked from checkpoint HEAD 847be676,
current HEAD 06b04ebb at receipt completion (intervening commits are other
lanes' work; slice files unaffected). Slice output uncommitted; orchestrator
reviews and lands after independent review. Scope: one bounded development
slice — the D02 implementation lane's fixture-only, pure-python bounded
log-access seam (implementation lane L10). Fixture evidence only; no HTTP
wiring, no real log source, no D02 closure.

## Outcome

**Completed, fixture-only.** A pure module provides authenticated, bounded,
redacted log query over caller-injected records with severity/time/service
filters and export-digest custody. D02 remains HOLD in the UX acceptance
register: this seam is source-only support, not the delivered
logging/filter/export feature; "Logs unavailable in this installation"
remains the qualified UI state until backend wiring exists.

## Deliberate placement

`scripts/log_access_seam.py` lives under `scripts/` — **outside** the packaged
source tree `src/nexus` and **outside** the historical root mirror `nexus/`.
This is deliberate: it avoids the mirror-equality obligations and the
packaged-source import surface for a fixture-only support module. The module
installs no runtime behaviour, imports no nexus package, and is not reachable
from any packaged entry point.

## Unit contract (public surface, `__all__`)

- Constants: `RETENTION_CAP = 256`, `QUERY_ROW_CAP = 64`, `MESSAGE_CAP = 400`,
  `SEVERITIES = ("debug","info","warning","error")`, `CAN_LOG_READ =
  "logs.read"`, `CAN_LOG_EXPORT = "logs.export"`.
- `AccessGrant` (frozen dataclass) + `authorized(grant, capability, now)` —
  pure boolean predicate; `require_authorized(...)` raises `AccessDenied`
  without leaking detail. The gate is **not** HTTP auth: no session handling,
  no request objects; queries without a valid, unexpired, capability-bearing
  grant are refused (fail-closed).
- `LogWindow` — explicit source injection: callers push fixture or
  qualified-backend records in; the module never attaches to a global sink,
  never imports loguru, never configures a backend. Ingest is fail-closed:
  malformed records and naive timestamps raise `InvalidQuery` without echoing
  record content; attached-exception keys are dropped at ingest; hostile
  `__str__` is coerced to `[unrenderable]`; oldest rows evicted at the
  retention cap with an honest `evicted` counter.
- `query(window, *, grant, now, severity=..., service=..., since=...,
  until=..., limit=...)` — conjunctive filters that only narrow (never
  widen); unknown severity/service filters narrow to empty, never to all;
  limit capped at `QUERY_ROW_CAP`; unbounded attempts rejected or capped;
  rows returned newest-first and copied only; fixed primitive projection:
  `timestamp` (ISO-8601 UTC), `severity`, `service`, bounded sanitized
  `message`, `correlation_id` — nothing else. Redaction scrubs credentials,
  bearer/JWT/PEM material, attached exception text and raw IPv4/IPv6 by
  default. Metadata reports `omitted_by_cap`/`evicted` honestly; empty window
  is not an error; window is flagged `volatile`, `not_health`,
  `durable: False`.
- `export_digest(rows, window_meta)` — sha256 hex over canonical serialized
  rows + row count + window metadata; stable for identical content, changes
  on **any** content change. `export_receipt(result)` wraps it with an
  explicit `not_durable` note — the digest never asserts a durable save.
- Errors: `SeamError` base, `InvalidQuery`, `AccessDenied`.
- Dependencies: stdlib only (`hashlib`, `json`, `re`, `collections.deque`,
  `dataclasses`, `datetime`). Python 3.12 compatible. No third-party imports.

## Frozen oracle (written and frozen before implementation; 45 exact test ids)

All in `tests/test_log_access_seam.py`:

1. `test_constants_match_log_r_precedent`
2. `test_module_is_source_only_and_import_clean`
3. `test_grant_gate_allows_listed_capability`
4. `test_grant_gate_rejects_missing_capability`
5. `test_grant_gate_rejects_expired_grant`
6. `test_grant_gate_rejects_boundary_expiry`
7. `test_grant_gate_rejects_naive_now_and_naive_ex`
8. `test_require_authorized_raises_without_leaking_detail`
9. `test_query_without_grant_is_refused`
10. `test_query_with_expired_grant_is_refused`
11. `test_query_with_wrong_capability_is_refused`
12. `test_retention_cap_evicts_oldest_and_reports_honestly`
13. `test_ingest_returns_copied_rows_not_shared_state`
14. `test_query_limit_capped_at_query_row_cap`
15. `test_unbounded_query_attempts_are_rejected_or_capped`
16. `test_query_returns_newest_rows_and_copies_only`
17. `test_projection_exposes_only_fixed_primitive_fields`
18. `test_timestamp_is_iso_utc_and_naive_records_rejected`
19. `test_unknown_severity_rejected_fail_closed`
20. `test_malformed_records_rejected_without_echoing_content`
21. `test_redaction_scrubs_passwords_and_tokens`
22. `test_redaction_scrubs_bearer_and_private_key_material`
23. `test_redaction_scrubs_raw_ipv4_by_default`
24. `test_redaction_scrubs_ipv6_and_ipv4_mapped_forms`
25. `test_redaction_scrubs_attached_exception_text`
26. `test_redaction_scrubs_exception_like_keys_and_long_messages`
27. `test_redaction_never_raises_on_hostile_message`
28. `test_severity_filter_narrows_and_never_widens`
29. `test_service_filter_narrows_and_never_widens`
30. `test_time_window_filters_are_inclusive_and_ordered`
31. `test_naive_filter_bounds_rejected`
32. `test_combined_filters_conjunction_does_not_widen`
33. `test_unknown_service_filter_narrows_to_empty_not_all`
34. `test_invalid_severity_filter_rejected`
35. `test_export_digest_stable_for_identical_content`
36. `test_export_digest_changes_on_any_content_change`
37. `test_export_digest_is_sha256_hex_over_canonical_bytes`
38. `test_export_digest_never_claims_durable_save`
39. `test_metadata_reports_omissions_never_fabricates_completeness`
40. `test_metadata_marks_empty_window_not_error`
41. `test_metadata_reports_eviction_from_retention`
42. `test_window_state_is_volatile_not_durable_or_health`
43. `test_seam_touches_no_global_loguru_state`
44. `test_seam_has_no_network_file_or_process_references`
45. `test_seam_placed_outside_packaged_source_and_mirror`

Negative cases required by the lane directive are all present: redaction
scrubs credentials/tokens/attached-exception text (ids 21–27); unbounded
queries rejected or capped (id 15); filter combinations never widen,
including unknown-service → empty-not-all (ids 28–34); export digest changes
on any content change (ids 35–36); stale/expiry semantics (ids 5–7, 10–11).

## Test replay (exact command, interpreter Python 3.12.10 at
J:\GitHub\nexus\.venv\Scripts\python.exe; `$env:PYTHONIOENCODING='utf-8'`
set first; run from repo root; offline guard active)

Command:

```
J:\GitHub\nexus\.venv\Scripts\python.exe -B -P H:\nexus-wcc-v01\scripts\safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin H:\nexus-wcc-v01\tests\test_log_access_seam.py
```

Replay history (exact results, no substitution of earlier runs):

1. Run 1: **43 passed, 2 failed**, exit 1. Earliest cause: test assumption
   referenced the real loguru `logger._core`, but `tests/__init__.py`
   installs a stub logger under safe_pytest (no `_core`). Oracle corrected
   (see Deviations) — test assumption was genuinely wrong; oracle strength
   preserved.
2. Run 2: **44 passed, 1 failed**, exit 1. Earliest cause: dataclasses
   resolves `cls.__module__` via `sys.modules`; the importlib probe module
   was not registered during `exec_module`. Probe corrected.
3. Run 3 (final): **45 passed in 0.08s, exit code 0**, offline guard
   `blocked events: []`. Collection check: `45 tests collected`, exit 0.

Known harmless noise: pytest-asyncio deprecation warning about
`asyncio_default_fixture_loop_scope` (repository-wide, unrelated to this
slice).

## Deviations vs LOG-R precedent (with reasons)

1. **Constants re-declared, not imported.** LOG-R
   (`src/nexus/observability/runtime_logs.py`) holds retention 256
   (`deque(maxlen=256)`) and snapshot limit 64 as module-private runtime
   values; importing the runtime module would drag global sink behaviour into
   a pure fixture-only module (and pull loguru). The seam re-declares the
   same bounded values as explicit named constants
   (`RETENTION_CAP=256`, `QUERY_ROW_CAP=64`) with the reference recorded in
   the module docstring, and a frozen test (id 1) pins the values so drift is
   caught. No silent duplication: the reference is explicit and enforced.
2. **`MESSAGE_CAP=400` is seam-local.** LOG-R has no message-length
   precedent (its guards are dict-size ≤32 and row counts). The 400-character
   message bound is an additional seam-local cap required by the lane
   directive; it does not claim a LOG-R lineage.
3. **Oracle correction: subprocess probe → in-process importlib probe** (id
   2). The original probe executed the seam in a fresh-interpreter subprocess
   to prove import-time isolation. `scripts/safe_pytest.py`'s audit guard
   blocks `subprocess.Popen`, so the probe would have been blocked and
   poisoned the run. Replaced with an in-process `importlib` re-execution
   under the private module name `log_access_seam_probe`, asserting the
   `sys.modules` delta contains no `loguru`/`nexus` entries. Isolation claim
   is unchanged in strength for the import-time surface.
4. **Oracle correction: stub-safe global-state assertions** (ids 2, 43). The
   original assertions inspected the real loguru `logger._core` for attached
   handlers; under safe_pytest the loguru module is a stub installed by
   `tests/__init__.py`. Rewritten to assert (a) the seam pulls no
   `loguru`/`nexus` modules at import time (`sys.modules` delta) and (b) no
   attribute of the seam module is or is the global `logger` object. Both
   negative controls remain: a seam that imported loguru or captured the
   logger still fails.

Deviations 3–4 are corrections of genuinely wrong test assumptions under the
mandated harness, not weakenings: every expected negative outcome, reason
code and cap is unchanged, and the frozen-oracle requirement (negative cases
above) is fully retained.

## Approach validation (APPROACH-VALIDATION-20261204.md fields)

- Increment ID: ND-10-log-access-seam-20261209-01.
- Target: D02 implementation lane L10 bounded log-access seam
  (DEVELOPMENT-UNITS.md; UX-IMPLEMENTATION-PLAN-v1.md §11 Stage 07 support).
  Criticality: fixture-only support; no gate closure by inference; D02 stays
  HOLD.
- Candidate/owner: pure seam module + frozen oracle, **single-agent
  implementation; no independent-agent review claimed**. Orchestrator
  reviews and lands.
- Preflight: LOG-R receipt and `runtime_logs.py` read before writing; D02
  register entry (HOLD; INV04/INV08/INV10), invariant definitions,
  `admin_auth.py` capability idiom, `safe_pytest.py` guard behaviour and
  `tests/__init__.py` loguru stub read; sibling receipts ND-05/ND-08 format
  followed. No changed/unproven test family repeated.
- Execution: frozen oracle written first (45 tests), then implementation.
  Two replay retries inside the new family with single earliest-cause
  diagnoses recorded above; one implementation fix (`timezone` import:
  `from datetime import datetime` → `from datetime import datetime,
  timezone`); two oracle corrections for harness-real assumptions (deviations
  3–4). Third run clean.
- Product/validation/custody delta: +2 source files, +45 fixture tests, +1
  receipt; no runtime, default, credential, routing, mirror or live-behavior
  change; no existing doc/test modified; `scripts/management_routing_scope.py`
  and other lanes' untracked files untouched.
- Active/wait elapsed: not instrumented (UNKNOWN). Token/provider cost:
  UNKNOWN.
- Independent reviewer status: not engaged in this slice.
- Dependency unlocked: bounded log-query seam available for later HTTP
  wiring against a qualified backend; does not unlock any host, exposure or
  D02 acceptance gate.
- Next decision/reopen trigger: orchestrator independent review and commit;
  backend qualification and HTTP wiring are separately authorized obligations.

## Open questions / holds

- **HTTP wiring out of scope**: the seam implements no endpoint, no session
  handling, no HTTP auth; `AccessGrant` is a pure predicate only. Wiring to
  the control plane requires its own qualified slice.
- **Real log source qualification out of scope**: no live loguru sink, no
  real backend records, no host evidence. `LogWindow` is fed only by fixtures
  here. Loguru 0.8.0 is the qualified backend by prior receipt context only;
  the seam deliberately does not import it.
- **D02 full closure out of scope**: full logging/filter/export delivery,
  register disposition change and UI wiring remain HOLD; INV04/INV08/INV10
  untouched by this slice.
- Retention/query caps mirror LOG-R values but were not independently
  re-qualified against D02's actual log-volume expectations (UNKNOWN).

## Explicit statement

**No commit, no push, no merge, no deploy, no live VPN operation, no
privileged operation, no network call was performed by this slice** (offline
guard active throughout; `blocked events: []`). Slice files remain untracked
on the feature branch for orchestrator review and landing. No private
source, transcripts, credentials or private logs are contained in any slice
file.

## Fixture vs host evidence

All evidence above is fixture evidence: caller-supplied records evaluated
in-process through a pure module under the safe pytest harness. No HTTP
endpoint, browser screen, host probe, log-source attachment or export-to-disk
replay on any real system was captured. The export digest is a custody
digest only and asserts no durable save.
