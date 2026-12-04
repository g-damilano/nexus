# LOG-A — bounded authenticated runtime-log read

Frozen input `0353059a00f8988bafe689def971bca686988673`, 2026-12-04.
One caller integration, not viewer work or default source activation.

## Contract

- Add trusted Python embedding parameter `runtime_log_source=None` to create_app
  and Management. Accept only the exact qualified RuntimeLogSource class or None;
  reject duck types/subclasses before reading any source. No HTTP source selector,
  backend parameter, filesystem path, filter, export, cursor or new setting.
- GET `/api/runtime-logs` uses the unchanged protection middleware: loopback,
  exact Host, matching optional Origin, Fetch-Site, no forwarded/query auth,
  explicit unexpired session header, no-store/CSP/frame/nosniff/referrer policy.
  GET follows existing GET policy; mutations still need CSRF. No auth exceptions.
- Fixed snapshot64 from the qualified256-row source, no reshaping raw logs.
  Unconfigured returns503 with fixed error and state unavailable; configured
  detached/attached returns200 with the source's honest volatile window metadata.
  Empty is not healthy. Source snapshot failure returns fixed503 without exception
  reflection. No query options; middleware already rejects query strings.
- The embedder owns attachment and lifecycle. Construction, reads, rejected reads,
  logout and application cleanup never attach, detach, change handlers or call
  runtime/control. No default logging activation. No management-event append,
  configuration/history read dependency or persistence during log reads.
- Actual canonical ConnectionExecutor controlled retry → existing Logger →
  explicitly attached qualified source → authenticated route must deliver only
  the existing closed schema. No VPN/network/process operation.

## Acceptance / scope

Replay unchanged server protection/login/logout/CSRF representative baseline
before edits, then affected server tests and new route cases. Test real retry
identity/order, canary exclusion including session/CSRF, unauthenticated/expired/
cookie-only/cross-site/host/forwarded/query refusals, unavailable vs detached,
fixed64 truncation, read noninterference, fail-closed source exception and exact
class validation. Actual aiohttp dispatch, no listening sockets. Reuse canonical
Browser and safe_pytest; no duplicated harness, fixture or policy override.

Keep source/mirror identical. Original immutable UI-I and LOG-R proofs stay
unchanged. Version the directly affected exact package closure to pin only the
new server bytes while preserving all other93 members; no wildcard allowance.
One installed caller-seam replay if source passes, no image/browser rebuild.
Independent review must distinguish source execution from carried installed
evidence. Preserve failures; stop on safety/permission or critical unexpected
failure. Routine fixture/locator fixes only are preauthorized; no oracle weakening.

Exit: source/tests/receipt, feature publication and exact remote readback,
README-only main index. Full D02/viewer, ordinary handoff/installation, trust/
acquisition, lifecycle, native authority, human/live and final acceptance remain
held. Existing source qualification carries unchanged. Structured comparison
and bounded counterexample review substitute for unresolved full native methods;
no certification inferred.

Chosen over NO_CHANGE (no caller delivery), automatic global attach (changes
defaults/lifecycle), or viewer integration (held and unnecessary). Cost UNKNOWN;
record actual affected populations and rework, no measured-efficiency claim.
