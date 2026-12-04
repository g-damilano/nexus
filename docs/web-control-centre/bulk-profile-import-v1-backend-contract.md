# Backend batch candidate — API freeze before implementation/tests

Parent authorization follows local `6ff406294df50ab6fcce7d68545dbddbe4223bf2`.
Scope: backend only; L01/L02 remain qualified, L03 remains HOLD for independent
review and later UI qualification. No existing route/parser/expert replacement,
account/service/selection/runtime/event behavior changes.

## Request

`POST /api/profiles/batch`, same existing authenticated same-origin/CSRF boundary.
Exact envelope `{"files":[...]}`; 1–32 entries, each exact current single-upload
fields `region`, `filename`, `content_base64` (strings), optionally
`credential_mode:"managed"`. No other keys, path/target, expected hash,
replacement, credentials/dependencies/archive or parser options.

Before **any** importer call: parse bounded JSON (duplicate keys rejected at
every depth), validate envelope and all entry types/keys/opt-ins, validate every
strict Base64 value, individual encoded/decoded limits and aggregate limits.
1MiB decoded per item,2MiB decoded aggregate,3MiB raw request. Encoded item ceiling
`4*ceil(1MiB/3)`; aggregate ceiling `4*ceil(2MiB/3)+4*(32-1)` accommodates
per-item rounding only; actual decoded total is independently checked.
Only this new route gets the3MiB cap; old single route/other routes unchanged.

Region/basename/extension/parser/filesystem checks remain canonical **per-item**
importer decisions, not a new parser. Thus a late invalid body type/Base64/budget
rejects the entire request before writes; a late syntactically valid string with
an invalid basename gets its canonical blocked row while earlier successes stay.
Do not confuse structural preflight with whole-batch static validation/atomicity.

## Response / HTTP status

Application responses have exactly:
`outcome`, `reasons`, `results`, `live_verification:"not_run"`,
`runtime_applied:false`.

Pre-mutation errors have `outcome:"rejected"`, `results:[]`:

| HTTP | Fixed reason |
|---|---|
|400| `invalid_batch_fields` (envelope/files type/keys), `invalid_batch_count` (0 or>32), `invalid_upload_fields` (any entry shape/type/opt-in), `invalid_base64` |
|400| `content_encoding_not_supported` (same identity-only rule) |
|400/415| `invalid_request_body` (JSON/media; duplicate keys included) |
|413| `profile_too_large` (individual encoded/decoded), `batch_too_large` (raw/aggregate) |

Existing middleware401/403/etc responses remain unchanged and precede body reads;
they do not manufacture a batch ledger.

**HTTP200** means a complete bounded ledger was formed, not that every file was
accepted or every row was attempted. Rows preserve input order and contain
exactly `index`, `outcome`, `reasons`, `profile`. No unsafe name echo; index
correlates with the caller's own input. Profile is null or the existing safe
endpoint_id/region/status/connectivity projection, with managed marker only
when canonical. Never raw contents/dependencies/fingerprints/host paths/errors.

| Canonical result | Row outcome |
|---|---|
|`imported`|`accepted`|
|`conflict`, `profile_exists`|`duplicate_existing`; no identical-content/causality claim|
|`validation_hold` with canonical `unsupported_*` reason|`unsupported`|
|other definite canonical holds/rejections|`blocked`, retain canonical safe reason|
|`profile_write_failed`|`unconfirmed`, retain fixed reason; stop suffix|
|unexpected exception/result/projection possibly after write|`unconfirmed`, fixed `profile_import_unconfirmed`; stop suffix|
|suffix after unconfirmed|`not_attempted`, `prior_import_unconfirmed`, null profile|

Top outcome is `completed`, reasons[] when no unconfirmed row; otherwise
`unconfirmed`, reasons[`import_unconfirmed`]. Canonical reason metadata must
be fixed/allowlisted; unrecognized data cannot be echoed as an error.

## Execution and uncertainty

Bounded sequential canonical `ProfileLibrary.import_profile`, create-only
`expected_sha256=None`, no second writer/journal/rollback, rename or target
reassignment. Same-target second item encounters the original no-clobber policy.
Retain accepted prefix and unrelated bytes. Existing locks do not establish
interprocess atomicity or protection against privileged external writers.

Unconfirmed rows remain fenced: no reconciliation/retry system in this slice.
Only definite nonwrites/not-attempted may later be explicitly selected as new
intent. A lost HTTP delivery leaves attempted writes unknown; inventory IDs
alone cannot prove content/causality. Synchronous imports cannot promise that
network cancellation stops work already running. Bounded work may finish;
never unsafe rollback or automatic replay. Accepted response plus failed
inventory refresh stays accepted. No management-event instrumentation.

Implementation tests will freeze exact population and candidate bytes before
execution, use existing guarded socket-free aiohttp fixtures, and clearly label
synthetic faults/delivery loss. No actual network transport claim from those
fixtures. No UI/graphical/deployment/live acceptance.
