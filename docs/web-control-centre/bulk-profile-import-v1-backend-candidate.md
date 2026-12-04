# A08 / L03 backend candidate — bounded server-owned batch

**Backend PASS_SCOPED; parent independent review and L03/UI remain HOLD.**
Implements the [pre-implementation API freeze](bulk-profile-import-v1-backend-contract.md)
at `88fc1de4828b31806daa87cb09cac0d0b6e06cbd`, following requirements-first
`6bca0804` and NO_CHANGE baseline `6ff40629`. L01/L02 remain qualified;
the historical131 tests are not relabelled as this candidate's execution.

## API handoff

`POST /api/profiles/batch` accepts exactly `{"files":[...]}`,1–32 entries.
Each entry uses existing region/filename/Base64 strings and optional explicit
`credential_mode:"managed"`. No target/replacement/hash, credential/dependency
upload, archive, new profile syntax, account assignment or service selection.

Existing authority middleware runs before body reads. Only the new route has
the3MiB raw cap; per item stays1MiB decoded, aggregate2MiB. All shapes, strict
JSON/duplicate keys, Base64 and encoded/decoded budgets are checked before any
import. Canonical basename/region/parser/filesystem refusals are per-file rows.
Only the original `ProfileLibrary.import_profile(...,expected_sha256=None)`
writes files; no second writer, journal, rollback, rename or hidden retry.

HTTP400/413/415 preflight errors have an empty ledger; unchanged middleware
auth/origin/CSRF errors retain their existing behavior. HTTP200 is a **complete
ledger**, not all-success: input-index rows are accepted/duplicate_existing/
blocked/unsupported/unconfirmed/not_attempted, with fixed canonical reasons and
safe profile metadata only. Unconfirmed stops the suffix. Accepted prefix
remains stored; duplicate-existing claims neither identical content nor causality.
`profile_write_failed` or unexpected per-item result/exception/projection is
unconfirmed, never proof of nonwrite.

Unconfirmed delivery/results remain fenced. No reconciliation facility exists
in this slice; only definite nonpublications/not-attempted may later be reviewed
as explicit new intent. Inventory IDs alone prove neither content nor request
causality. Synchronous imports may finish after cancellation/delivery loss;
no network-cancellation-stop, whole-batch atomicity, exactly-once or interprocess
guarantee. Definite parser holds may create/clean private stage files; “nonwrite”
here means no target-profile publication, not zero filesystem activity.
Confirmed acceptance followed by inventory failure remains accepted.

## Implementation boundaries

Small service/preflight/projection functions in existing `profile_library.py`;
one new server route. Root mirrors match. Existing writer/expert replacement,
single-upload handler and middleware/management authority have unchanged ASTs.
VPN parser, accounts, service/runtime code, app/hooks/UI, management-event
instrumentation, entrypoints and dependencies unchanged.

The shared JSON helper has one new optional internal `strict_constants` flag,
**default false**; only the new route passes true. This fixes the first-run
reason boundary below without changing legacy JSON handling or adding a request
option. New-route non-finite JSON constants reject before imports.

## Actual validation / retained failure

| Frozen scope | Actual result |
|---|---|
| First raw-Git population |218 executed:217 passed,1 failed,0 skipped;10.665s |
| First failure |`test_json_refusals_before_import` NaN case: expected400/invalid_request_body; actual400/invalid_upload_fields. Legacy loader accepted NaN, then batch field-type validation refused it. No accepted publication. Original source/log/XML/oracle retained. |
| Originating repair |New-route strict JSON constant rejection; default legacy behavior preserved. Failing oracle unchanged; Infinity/-Infinity controls added. |
| Affected replay |141 passed,0 failed/skipped;9.981s:98 batch cases +43 existing single-upload/body-parser cases. |
| Additional encoded-budget edges |3 passed; at/below encoded total proceeds to the real decoded-item bound, above total rejects before decoding. Production and all previous test definitions unchanged; only these three additional cases executed. |
| Retained unaffected scope |79 original passes (canonical importer, managed safety, NO_CHANGE app cases); not another final-source full replay. |

Named union is223 cases across these runs, **not one223-case run**. Each run
retains its exact frozen node/source/outcome population and one existing asyncio
fixture-loop deprecation warning. Guard self-check passed; collection/execution
audit events empty. No skip/oracle weakening, hidden retry or broad suite replay.

Cases cover at/below/beyond limits, late invalid preflight with zero importer
calls, safe mixed results/same target/no-clobber/case/link/dependency boundaries,
managed opt-in without credential-file reads, unknown result/secret projection,
accepted prefix/unconfirmed stop, unexpected before/after-write failures,
unrelated selected config/key/profile preservation and no import events.
Five corruption controls exercise the actual response evaluator; they are not
independent review or proof of every possible client evaluator.

Request payload transport is mocked; real aiohttp middleware/body parser/routes,
canonical importer and own filesystem execute under existing `safe_pytest`.
Lost delivery and request-task cancellation are explicitly **synthetic**, not
observed numeric-loopback/network behavior. No listener, browser/UI, Docker,
deployment, graphical/native inspection, VPN or real profiles.

## Source and custody

Tests ran with explicit existing F: Python, packaged imports, bytecode disabled,
fresh external own G: temp/cache/state. Materialized bytes were verified against
raw Git objects before/after, not inferred from checkout line endings.
All93 package/root pairs and five unchanged console entrypoint declarations
verified. Failed/final raw trees and private logs remain sealed.

No wheel/install was useful here: packaging/entrypoints are unchanged and this
scope exercises raw-Git packaged source directly. No installed-wheel claim.
[Source custody and populations](evidence/bulk-profile-import-backend-v1/qualification.json)
include the exact source hashes, first failure,218-case history,141-case
affected replay and three additional edge controls. No raw credentials/profile
contents/private logs/method bytes.

**Stop before UI.** Parent owns independent review, feature integration and
main/index. Current tooling-review, native/full-method, human, installation and
whole-product/live holds remain; no acceptance inferred from backend tests.
