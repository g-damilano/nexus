# A08 / conditional L03 — bounded import contract proposal, NO_CHANGE baseline

**Parent review required; no production/UI/route implementation or push.**
Base `b6f60e3bee6dc4c22a92f5160a0a69be5ce55010`; owner
`work/bulk-profile-import-v1`. Requirements/cohort frozen **before import
implementation inspection** at `6bca08044816c0c42191fe45a2bf8be688fe9b96`.
[Requirements](bulk-profile-import-v1-requirements.md) and its original oracle
remain unchanged. Stage06 **L01/L02 PASS_SCOPED is preserved; L03 HOLD**.
This is single-agent product/architecture/test analysis, not independent review,
human usability, installation, live or native-method acceptance.

## 1. Recovered authority / scope

Read AGENTS, handoff/current goal, UXv0.2, selectionv0.3, deployment/design
baseline, UX plan Stage06§10, audit A08, acceptance L01–L03 and qualified Stage06
receipt. The historical handoff82b429cf is not the recovered parent; no old
implementation was restored. Private Kairos pinned commit/path/blob/SHA verified
in memory, with no private source copied or published. Native authority remains
separate/partial per method-authority-recovery; no method certification claimed.
Only public locators/hash custody and bounded project procedures are used here.

No viewer session/app/hooks/core implementation touched. Profile/parser,
account, service membership, source mirrors and engine remain unchanged.
Existing raw profile bytes may include inline certificate/key secrets; accepted
opaque inline data is not a license to export it. Credential-file access stays
blocked under existing parser policy; managed-account syntax remains explicit
opt-in and does not assign credentials or service members.

## 2. Actual existing contract map

Line locators are at the parent; input/source hashes are in the evidence.

| Authority | Existing contract / consequence |
|---|---|
| `ProfileLibrary.import_profile`, profile_library.py93–203 | One region/filename/byte buffer; canonical parser/static evidence; module RLock serializes this process only. Existing create path has no-clobber publication. Service also supports explicit expected-hash replacement/unchanged, **not exposed by browser upload**. Do not expand or erase that expert contract. |
| profile_library.py29–47,104–119 | 1MiB profile cap; region≤80, filename≤128, basename≤123; ASCII component grammar, reserved/trailing/alias restrictions; lowercase `.ovpn`. No archive or arbitrary path. |
| profile_library.py124–191,211–266 | Backend derives target under canonical configured root; link/junction/directory/case checks, bounded private stage, repeated evidence/conflict checks, no-clobber publish and best-effort temp cleanup. Not an interprocess/privileged-writer sandbox or whole-batch transaction. |
| `POST /api/profiles`, server.py346–395 | Strict JSON strings `{region,filename,content_base64}` plus optional exact `credential_mode:"managed"`; no replace/hash/target-directory request field. Auth/origin/CSRF precede body read. No batch body or file-result ledger. |
| server.py33–34,362–385 | Raw request cap1,406,296 bytes; encoded field≤1,398,104 chars; strict Base64 and decoded≤1,048,576 bytes. Content encoding unsupported except identity; other routes retain16KiB. Duplicate JSON keys/invalid types rejected. |
| server.py349–360,391–394 | `201 imported`, `409 conflict`, `422 validation_hold`, `400 rejected` (also400/413/415 body refusals). Safe profile projection only; `live_verification:not_run`, `runtime_applied:false`. Existing names/statuses are not changed by proposal terminology. |
| `GET /api/inventory`, server.py131–162,343–344 | Read-only discovery of existing configured library; exact `region:stem` IDs, static/account metadata. No arbitrary filesystem browse, raw profile, content hash, batch receipt or causal operation identity. |
| `/api/accounts`, `/api/services` | Remain separate canonical stores/explicit transactions. Import cannot assign credentials, edit services, widen membership or activate routing. |

**Existing API is sufficient for the qualified single-file workflow and library
discovery, not for L03's bounded server-owned multi-file result/retry contract.**
A browser loop—even sequential—does not establish the missing batch contract.
No new endpoint has been implemented.

## 3. Frozen actual NO_CHANGE baseline

One guarded run: **131 passed,0 failed,0 skipped**,7.328s JUnit scope;
one retained asyncio fixture-loop deprecation warning.118 unchanged selected
tests + five new socket-free app cases + eight proposal canaries (one positive,
seven negative). Existing guard self-check passed separately; both collection
and execution had zero unexpected audit events. Exact131 node IDs frozen before
execution; no full/backend227/installed1194/browser suite replay.

Tests use the actual aiohttp middleware/body parser/route and importer with
synthetic own files and mocked request payload transport (`app._handle`).
**No HTTP listener, real network response loss, browser or live transport was
executed.** Existing fixture login/key/token/ACL protection is confined to fresh
own G: state; no operator profiles, credentials or global permission changes.
F: supported Python, packaged `src/nexus` enforced, bytecode off; all temp/cache/
logs/JUnit external on own G:. Relevant root/package pairs verified equal.

| Frozen obligation | Observed scope |
|---|---|
| B01 discovery | Existing library file discovered without reimport; read-only missing-library case. |
| B02/B03 normal/mixed | Actual201, duplicate409, unsafe/unsupported/file-auth422, extension400; prior accepted bytes retained, exact IDs, no profile temp residue, config/key unchanged. Managed opt-in imports without account assignment. Mixed calls are explicitly **single-file requests**, not batch. |
| B04 uncertain | Injected post-publication observation fault produces actual400 `profile_write_failed` **with file already stored**. Source catch surrounds publication. This is a labelled fault counterexample, not a naturally reproduced production failure or a Stage06 reversal. Lost-response UI semantics remain historical Stage06/source-contract evidence, not a new transport/browser replay. |
| B05 refresh | Confirmed201 followed by injected inventory500 retains accepted file; fresh GET recovers without another POST. Existing source-contract assertion preserves unconfirmed-vs-imported distinction; no UI usability claim. |
| B06/B07 security | Actual middleware-before-body, JSON/type/Base64/media/encoding/raw+encoded+decoded limits; basename/path/control/reserved/case, synthetic symlinks and no-clobber race controls. These platform symlink tests executed, not waived. No hardlink/interprocess sandbox claim. |
| B08 preservation | Existing exact selected service membership test passes; unchanged config/account-key/old profile bytes, managed file-auth refusal before credential dependency read, no activation/live readiness. |

The proposal oracle rejects all-accepted masking, overwrite/retention loss,
unconfirmed replay, auto-selection, secret export, unbounded payload and
unsupported atomic/exactly-once claims. These eight canaries validate **only
the proposed evaluator**, not a nonexistent batch backend.

## 4. Same-task textual alternatives (not human measurements)

Tasks: reuse an already installed library; add several new profiles with mixed
locations/outcomes; recover an interrupted/unconfirmed response.

| Candidate | Operator choices / dependency / safety / cost | Rank |
|---|---|---|
| Existing configured-library discovery | No reimport for profiles already present; inspect actual IDs then explicitly select members/accounts. Lowest new cost; cannot ingest new local files. Retain as first applicable path. | Best for already-present library |
| NO_CHANGE repeated single file | Existing qualified fallback: repeat file/location/opt-in decisions and per-file submit/recovery. No new backend cost, but repetition scales with files and no batch ledger. | Baseline, not L03 delivery |
| Bounded explicit multi-file set | Choose a bounded set, explicitly map locations/managed opt-in, inspect per-file outcomes, leave successes retained/unselected. Reuse importer/parser, add one server-owned sequential adapter and tests, then qualify UI separately. No file-tree traversal/dependency upload. | **First new-capability candidate** |
| Directory import | Server-directory browsing would exceed authority; browser-relative trees need additional hierarchy/collision/link/credential/dependency rules and platform/file-picker qualification. No silent region inference or credential sidecars. Higher dependency/security/validation cost without evidence it is necessary now. | Defer |

No proposed UI labels, visual design, click/time quota or subjective human
performance claim. All options use the same canonical library; no new framework.

## 5. Minimal candidate contract for parent review — NOT IMPLEMENTED

1. One bounded server batch route/service adapter, reusing
   `ProfileLibrary.import_profile` create-only (`expected_sha256=None`).
   Preserve original single-file route unchanged. Tentative route naming is
   nonbinding; server file-level contract must qualify **before UI**.
2. Envelope: ordered entries with current per-file region/basename/Base64 and
   explicit optional managed opt-in only. No server directory/target path,
   replacement, dependency or credential-file upload. No archives/new parser
   options, implicit filename/location inference or new syntax.
3. Provisional hard bounds for approval: **1–32 files**, **1MiB per file** (same
   canonical cap), **2MiB decoded total**, **3MiB raw request**. Strict types,
   duplicate-key rejection, encoding/media/auth/CSRF checks and per-file/aggregate
   encoded+decoded accounting precede any mutation. Bound metadata/correlation
   fields; retain canonical region80/filename128 grammar. Reject excess envelopes
   with no attempted writes. These are proposal limits, not existing batch facts.
4. Validate transport/shape/all byte budgets before writes; then bounded
   **sequential** canonical calls in explicit input order. Continue past definite
   per-file holds/conflicts; retain successes. No whole-batch rollback/atomicity
   or exactly-once promise. Shared canonical lock/owner constraints remain.
5. Return a bounded row for each input index, with safe canonical reason/profile
   metadata and semantic accepted/duplicate-existing/blocked/unsupported/
   unconfirmed/not-attempted result. Do not echo unsafe names, secret bytes,
   raw errors, dependencies or host paths. Existing-target duplicate does **not**
   prove identical content or which request imported it. Canonical case-alias
   collision stays its actual reason, not invented content deduplication.
6. Preserve exact low-level outcome mapping: imported→accepted; existing-target
   conflict→duplicate/existing; validation holds/rejections keep canonical reasons.
   Unsupported syntax/extension remains unsupported/blocked without widening the
   parser. **`profile_write_failed` is conservatively unconfirmed**, not proof
   of nonwrite. Stop further items at unconfirmed boundary and explicitly mark
   remaining items not attempted; no hidden continuation/retry.
7. Complete-response accepted rows remain accepted even if subsequent inventory
   refresh fails. Lost/ambiguous HTTP delivery can leave any item unconfirmed,
   including writes completed server-side. No blind client fan-out or replay.
   Current inventory identity alone lacks content/operation proof; it cannot
   reconcile causality or make unconfirmed rows retry-safe.
8. Minimum safe initial policy: unconfirmed rows remain fenced, successes are
   never retried, definite nonwrites/not-attempted may be explicitly reviewed as
   new bounded intent. **No automated uncertain reconciliation is delivered**.
   If parent requires resumable uncertain rows, a separate bounded backend-owned
   receipt/reconciliation policy must be specified/qualified before enabling
   their retry; do not silently add an operation journal, arbitrary file-read
   route or exactly-once claim in this slice.

Threat closure still needs new-contract tests for count/aggregate/raw limits,
all-before-write validation, same-target-in-batch, early accepted+later failures,
abort/not-attempted suffix, cancellation/lost delivery, ambiguous write, malicious
cross-platform basenames, aliases/links/overwrites, temp cleanup and secret
projection. Existing privileged external writer/interprocess/crash-durability
limits remain explicit; no parser or credential policy expansion to hide them.

## 6. Stop / next gate

Parent chooses this contract and the uncertain-row/reconciliation requirement
before any route/UI/production change. L03 remains HOLD; no batch acceptance,
independent review or method/human/live qualification inferred from this work.
Requirements/cohort, test sources and [exact population/evidence](evidence/bulk-profile-import-v1/baseline.json)
are local immutable checkpoints. No push/main/index changes authorized.
Primary viewer/session work remains separate; no app/hooks/core edits.
