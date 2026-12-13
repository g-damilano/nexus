# Inventory change-report contract — 2026-12-12 (v3.1, integrator erratum)

Contract only. Versioned correction of v2 in this file ONLY; no code, tests,
board, other records, commits, push, UI or live operations. Disjoint from the
reviewed credential-change (ACR) work: the moving ACR `accounts.py`/`server.py`
working-tree edits were not read. All source facts come from committed
`fa80de9c6c07455510522e7990ae2e69f05b8439` Git objects: `profile_inventory.py`
blob `359ee8b7…`, `vpn_registry.py` blob `47f792c5…`, `server.py` blob
`74458ff6…`, `configuration.py` blob `5eec75d4…`, `endpoint-selection-v03.md`,
`protected-product.md:42`. v2 rationale (timestamp-neutral diff, set-equality,
policy retention, incomplete-scan fail-closed, caps-before-work) is preserved;
this version tightens capture concurrency, slot lifecycle, enumeration and the
scanner seam.

## 0. Objection traceability (v2 → v3)

| # | Integrator decision | Resolution |
|---|---|---|
| 1 | Capture requires exact `{expected_baseline_id: null | opaque id}`; null create-only, string replace-only; compare before scan AND under lock at publication; stale conflict no overwrite | §2.2, §2.4 |
| 2 | Lost-ID/reload recovery without blind replace: authenticated same-session conflict returns current opaque ID only, for explicit subsequent review | §2.4 |
| 3 | Remove `evicted_count` from public schema; purge invalid incl bootstrap-cleared/expired/revoked; no eviction of live other owners; no raw token retention; explicit per-slot expiry | §2.3, §6 |
| 4 | One bounded error-surfacing walk only; NO production `VPNRegistry` construction/cross-check (unbounded sort/glob); identity parity via scoped future tests | §4.3 |
| 5 | Verify `ProfileInventory.inspect` registry dependencies; concrete nonenumerating root adapter or minimal shared seam | §4.3 (verified: `inspect` touches no registry; adapter supplies `regions_dir` only) |
| 6 | Count ALL scanned entries incl ignored files/empty dirs; separate aggregate caps before sorting/reading; exact-cap vs overflow; per-profile six dependencies | §5 |
| 7 | Fix error wording: top `iterdir` can raise vs swallowed per-region glob; fail closed preserving last complete baseline | §4.1, §2.5 |
| 8 | If new changes are unprovable, record precise gap | §8.1 |

Erratum (v3.1, §3/§9 defects at lines 118–140):

| # | Integrator erratum decision | Resolution |
|---|---|---|
| E1 | Baseline stores only enumerated present profiles; no synthetic missing rows; defer still_missing/reappeared/present_unattributed; absence-only → missing or added; repeated reports compare to the same baseline | §3.1–3.2 |
| E2 | Reject vanished enumerated entries or unreadable/indeterminate scan evidence; distinguish static blocked rows | §3.3 |
| E3 | Shared-ID precedence: profile digest → status → dependencies → reasons/credential requirement, else unchanged; always list all differing fields; same-hash status+dependency change recorded as future discriminator | §3.4 |
| E4 | Policy gate compares scanner policy-constant pair + mode + byte limit, NOT per-row derived policy (profile_inventory.py:153); content toggles compared | §3.5 |
| E5 | §9: single explicit integrator test-first release after ACR checkpoint is the sole pre-build condition; proof list is post-implementation pre-acceptance, not pre-build; no implementation release now | §9 |

## 1. Gap being closed (unchanged from v2)

`ProfileInventory.snapshot(previous=...)` exists (blob `359ee8b7`) but both
production callers — `Management.provider_inventory()` and
`Management.inventory()` (server.py:260–298) — pass no `previous`. No
production baseline exists. Closes `endpoint-selection-v03.md:9,10,13,18` and
`protected-product.md:42` (E01–E05) for the backend projection only.
`GET /api/inventory` (server.py:782–783) stays byte-identical.

## 2. Capture, storage and concurrency

### 2.1 Routes and bodies

- `POST /api/inventory/baseline` — capture. Body must be exactly
  `{"expected_baseline_id": null}` (create-only) or
  `{"expected_baseline_id": "<opaque id>"}` (replace-only); id ≤64 ASCII
  chars. No other keys; duplicate keys rejected by the existing `_json`
  `object_pairs_hook` (server.py:1209ff); `strict_constants=True`;
  `Content-Type: application/json` enforced; no query parameters
  (server.py:398–399); ≤16 KiB `client_max_size` (server.py:494).
- `POST /api/inventory/changes` — report. Body must be exactly
  `{"baseline_id": "<opaque id>"}`, same bounds and parsing rules.

Authentication comes solely from the existing `protect` middleware
(server.py:385–432): non-public routes → 401 `Local login required` without a
valid session; non-GET → exact Origin + constant-time `X-Nexus-CSRF`. Neither
route is in `FENCED_OPERATIONS`; no attestation header. 401 (authentication)
and 409 (baseline state) never substitute for each other.

### 2.2 Expected-baseline-ID protocol (create/replace semantics)

- `expected_baseline_id: null` → **create-only**: succeeds only when the
  session holds NO baseline; an existing baseline yields 409
  `inventory_baseline_conflict` (no overwrite).
- `expected_baseline_id: "<id>"` → **replace-only**: succeeds only when it
  equals the session's currently stored id; otherwise 409
  `inventory_baseline_conflict` (stale client, no overwrite).
- The expected id is compared **before the scan** (fast rejection of stale
  clients) **and again under the store lock at publication** (authoritative
  atomic check). A conflict at either point leaves the stored baseline
  untouched. Publication is a single atomic swap under the lock; the replaced
  id ceases to resolve immediately.

### 2.3 Slot lifecycle (no live-owner eviction, no raw tokens)

- Keyed by the session **digest** (sha256 of the presented token — the same
  digest already used for `self.sessions`, server.py:247–258). Raw tokens are
  never stored in baseline state.
- One slot per session digest; instance capacity 8 (§5). Slots holding
  expired (`SESSION_SECONDS = 8h`, server.py:41), revoked or bootstrap-cleared
  sessions are **purged** — including at the existing `manager.sessions.clear()`
  sites (initialise_admin, server.py:639; session reset, server.py:578) and
  logout/revoke-others (server.py:663ff) via added purge hooks — and lazily on
  any access. Purging removes only invalid slots; **live slots of other owners
  are never evicted**. If capacity is full of live slots, capture is refused
  with fixed 409 `inventory_baseline_slots_full`. No silent expiry: every
  purge is tied to an observable session-lifecycle event or access, and no
  public counter is exposed (`evicted_count` removed from the schema).
- Per-slot expiry is exactly the session expiry above; no separate TTL and no
  clock-independent lifetime.
- Restart clears all slots (in-memory only); no recovery path is claimed.

### 2.4 Lost-ID / reload recovery (no blind replace)

If a client presents a `baseline_id`/`expected_baseline_id` that no longer
resolves (replaced, purged or restart), the fixed 409
`inventory_baseline_conflict` response for an **authenticated same-session**
request may carry only the currently stored opaque `baseline_id` (or `null`
when none exists) — never row content, never another session's id. The client
must then explicitly re-issue capture/report with that id (or `null` for
create). No automatic reconciliation, no cross-session visibility.

### 2.5 Fail-closed on any scan or state failure

- Incomplete probe (§4) → capture rejected 409 `inventory_scan_incomplete`;
  existing baseline preserved.
- Report-side incompleteness → fixed 409 `inventory_scan_incomplete` with
  reason codes and **no diff**; the last complete baseline is preserved
  (fail closed). A complete-empty current scan against a non-empty baseline
  classifies every baseline ID as lost — never an empty diff.
- Handlers await the request body (a yield point): session/CSRF are rechecked
  after body parsing, under the lock before publication, and immediately
  before response publication; any recheck failure yields the fixed 401/403
  with no state change.

## 3. Comparison semantics (v3.1 erratum)

### 3.1 Baseline content: enumerated present profiles only

A baseline stores only profiles that were **enumerated and present** at
capture: `ProfileInventory.inspect` results for every enumerated endpoint,
including statically `blocked` rows. Synthetic missing rows (as produced by
`snapshot(previous=...)`) are NOT used; the baseline contains no fabricated
absence records. Repeated reports always compare against this same stored
baseline until an explicit §2.2 replace; no report advances or rewrites it.

### 3.2 Absence-only classifications

With absence-only baselines, the derivable labels are exactly:

- `missing` — ID enumerated in the baseline, absent from the current complete
  enumeration.
- `added` — ID absent from the baseline, enumerated now.

`still_missing`, `reappeared` and `present_unattributed` are **deferred**:
they are not derivable from two absence-only snapshots and no provenance
source for known-missing history exists in this slice. They may be added only
by a future contract with an explicit missing-record provenance source.

### 3.3 Scan-evidence rejection and blocked rows

Report evidence is rejected — fixed 409 `inventory_scan_incomplete`, no diff,
baseline preserved (fail closed) — when the scan is unreadable or
indeterminate: incomplete probe verdict (§4.2), an enumerated entry that
vanishes indeterminate mid-scan, or any evidence that cannot be attributed to
a definite enumeration state.

**Scan-rejecting row reasons.** `inspect` is called ONLY for an entry that
the bounded walk has already enumerated (blob `359ee8b7`: `profile_missing`
arises solely from `FileNotFoundError`, line 135–136). Therefore a row
carrying `profile_missing` always means the enumerated file **vanished during
this scan** — it is NOT a settled removal — and the whole scan is rejected:
fixed 409 `inventory_scan_incomplete`, no diff, baseline preserved. The
same applies to `linked_path` (line 179), `profile_unreadable` (line 139–140),
`file_changed_during_read` (lines 192, 202) and `dependency_unreadable`
(line 220): all are indeterminate scan evidence. Any row carrying one of
these five reasons — or any unknown reason not fixed by the committed parser
— rejects the ENTIRE scan with fixed 409 `inventory_scan_incomplete`, no
diff, baseline preserved (fail closed), never an ordinary `blocked` or
`missing` row.

**Absence requires a complete enumeration.** `missing` is yielded ONLY by the
comparison itself: an ID absent from the current **complete** enumeration
versus the prior baseline (§3.2) — never by a row-level reason. Of the two
absence codes, only `dependency_missing` (line 218, status `blocked` — the
enumerated profile exists but a named dependency file is absent) retains a
present, determinate `blocked` profile row; `profile_missing` does not.

### 3.4 Shared-ID precedence (deterministic, exhaustive)

For an ID present in both snapshots, classify by the first differing group in
this fixed order, and **always list every differing field** in the sorted
`changed_fields` regardless of the primary classification:

1. `profile_sha256` differs → `changed_profile`
2. `status` differs → `changed_status`
3. dependency fingerprints differ → `changed_dependencies`
4. `reasons` or `credential_requirement` differ → `changed_reasons`
5. otherwise → `unchanged`

`region` differences are recorded in `changed_fields` but do not form a
primary class (IDs embed the region; a region change implies a different ID
and thus `missing`+`added`). The combined case — **status and dependencies
both changed with an identical profile hash** — is recorded as a future
discriminator: it is currently classified `changed_status` by precedence with
`changed_dependencies` fully listed in `changed_fields`; a dedicated combined
class may be added later without breaking determinism.

Compared fields: `region`, `status`, `profile_sha256`, sorted
`DependencyFingerprint(relative_path, sha256)` tuple (committed dataclass,
blob `359ee8b7`), `reasons`, `credential_requirement`. Excluded from diff:
`checked_at` (time-derived) and `evidence_sha256` as a per-row key (see
§3.5).

Identity rules: IDs are `region:filename-stem` from the literal directory name
(`vpn_registry._load_endpoints`); canonicalisation applies only to port-map/
role aliasing, never IDs — renamed/case-changed regions yield `missing` +
`added`, never a merge. Equality is over exact `endpoint_id` **sets**, not
counts (same-count swap ⇒ loss + addition).

### 3.5 Policy gate: scanner constants, not per-row derived policy

The gate compares the **scanner configuration pair**, stored in the baseline
record at capture:

- the module policy-constant pair `_POLICY` (`nexus-static-profile-v1`) and
  `_MANAGED_AUTH_POLICY` (`nexus-static-profile-managed-auth-v1`)
  (blob `359ee8b7`);
- the `allow_managed_auth` mode (`True` in both production callers);
- the `max_file_bytes` byte limit.

Any mismatch → fixed 409 `inventory_scan_policy_changed`, no classification.
The gate does **not** compare the per-row derived policy: `profile_inventory.py:153`
(`_result`) chooses the row policy string from `credential_requirement`, so a
content toggle (a profile gaining/losing `auth-user-pass`) changes that string
by design. Such toggles are compared as the ordinary `credential_requirement`
field under §3.4 precedence rule 4, not as a policy mismatch.

## 4. Enumeration, completeness and the scanner seam

### 4.1 Registry error wording (corrected)

From blob `47f792c5` `_load_endpoints`:

- A **missing** `regions_dir` logs a warning and yields an empty population —
  no error raised.
- The **top-level `iterdir()` over `regions_dir` can itself raise** (e.g.
  PermissionError) — that failure is NOT swallowed; it propagates out of
  registry construction.
- Per-region `glob("*.ovpn")` and non-directory skipping **are** silently
  lossy: an unreadable region directory contributes nothing with no signal,
  and region directories without `.ovpn` files are not registered (no alias).
- Directory symlinks/junctions are followed during enumeration; only
  per-file `ProfileInventory._read` rejects linked paths.

### 4.2 Completeness probe (single bounded walk, new module)

Verdict `complete` only when ALL hold, else `incomplete` with fixed reason
codes: `regions_dir` exists, is a real directory (`lstat`, no link following),
and is listable via `os.scandir` with **errors surfaced**; every region entry
is a real directory (no symlink/junction traversal); every `.ovpn` candidate
is enumerated without error; and all §5 aggregate caps are satisfied (overflow
⇒ `scan_incomplete_cap_reached`). One walk serves capture and report; there is
no second enumeration path.

### 4.3 Scanner seam: verified nonenumerating adapter (minimal, no registry construction)

Verified from blob `359ee8b7`: `ProfileInventory.__init__` reads only
`registry.regions_dir` (line 95); `inspect()` uses only the passed
`EndpointInfo` fields plus `self._root`/`max_file_bytes`/`allow_managed_auth`
and touches **no** registry method. `registry.get_endpoints` is used only by
`snapshot()` and `resolve_selected_endpoints` only by `is_current()` — neither
is needed here.

**Chosen seam**: the new module defines a minimal nonenumerating root adapter
— an object exposing only `regions_dir: Path` — and constructs
`ProfileInventory(adapter, allow_managed_auth=True)`; the bounded walk (§4.2)
constructs `EndpointInfo` objects with the identical `region:stem` rule and
calls the existing committed `inspect()` per file. No `VPNRegistry` is
constructed in production code paths (its constructor performs unbounded
sort/glob enumeration), and no runtime registry cross-check exists.
**Identity parity is proven by scoped future tests** (§8): the walk's ID set
vs `VPNRegistry.get_endpoints("*", ordered=False)` on synthetic libraries,
including case/alias/empty-region edge cases. Rejected alternative: a capped
enumeration parameter on `VPNRegistry` (modifies qualified runtime code).

### 4.4 Stability limitation (declared)

No whole-library atomic snapshot exists; `ProfileInventory._read` detects
change within a single file only. A concurrent external writer between files
can produce a torn view. Reports state `consistency: "per_file_only"` and make
no cross-file consistency or external-writer detection claims.

## 5. Numeric caps (aggregate, enforced before sorting/reading)

| Bound | Value | Enforcement |
|---|---|---|
| Instance baseline slots | 8 | live-slot check at capture (§2.3); refusal `inventory_baseline_slots_full`; never evict live other owners |
| Total scanned entries (ALL: ignored files, empty region dirs, non-`.ovpn` files included) | 4096 | counted incrementally during `os.scandir`, **before any sorting or file reads** |
| Region directories | 256 | same incremental counting |
| Qualifying endpoint rows (stored baseline rows) | 1024 | walk stops qualifying beyond cap → incomplete |
| Dependencies per profile | ≤6 (grammar-proven: `_FILES` = ca, cert, key, tls-auth, tls-crypt, crl-verify; `seen` blocks duplicates in `_parse`) | existing committed parser; not a new limit |
| Saved-impact rows | 64 | explicit `impact_truncated: true` + total count; never silent |
| Response bytes | 64 KiB | explicit `detail_truncated: true`; counts-only fallback |

**Exact-cap vs overflow**: a count exactly equal to a cap with no further
entry is `complete`; the first entry beyond any cap forces `incomplete`
(`scan_incomplete_cap_reached`) — caps are inclusive limits, overflow is
failure, never silent truncation. All counting happens during the walk, before
sorting or reading file contents, so no unbounded work precedes a cap check.

## 6. Response schema (public)

Fixed keys: `contract`, `baseline_id` (exact stored opaque id echoed),
`captured_at`, `scan_complete`, `scan_reasons` (fixed codes), `consistency`,
`changes` (sorted by endpoint ID: `endpoint_id`, `classification`,
`changed_fields`, `current_status`, `reasons`, `changed_dependency_count`,
`affected_services`), `counts`, `impact_truncated`, `detail_truncated`.
**`evicted_count` removed.** No absolute paths, file contents, inline
certificate/key material, credentials, raw exception text or caller echoes.
Identifiers are endpoint IDs (`region:stem`) and saved service IDs only.

## 7. Saved-impact truthfulness (closed schema, unchanged from v2)

Committed service row keys (blob `5eec75d4`, configuration.py:160–171):
`port`, `region`, `service_id`, `endpoint_ids` (`None` legacy / explicit
list), `desired_revision`, `recorded_applied_revision` (saved claim, not
proof), `configured_address`. Explicit-membership services intersecting
changed/lost/blocked IDs are listed with the exact intersection; legacy rows
(`endpoint_ids is None`, incl. port-only listeners with `service_id: None`)
are `affected: "unknown"` — no region inference (endpoint-selection-v03.md:18;
configuration.py:216 alias ambiguity). `recorded_applied_revision` is never
presented as runtime proof.

## 8. Future write boundary and provability

### 8.1 Smallest necessary source change (when authorized)

1. NEW `src/nexus/management/inventory_report.py` — root adapter, bounded
   walk/probe, session-digest-keyed slot store with lifecycle purge hooks,
   expected-id protocol, diff, fixed reason codes.
2. EDIT `src/nexus/management/server.py` — two POST handlers, route
   registrations, purge hooks at the existing `sessions.clear()`/logout/revoke
   sites. No existing handler or route semantics change.
3. NEW `tests/test_inventory_report.py` — synthetic tmp fixtures only,
   including the §4.3 walk-vs-registry identity-parity tests.
4. Mirror parity. NOT touched: `profile_inventory.py`, `vpn_registry.py`,
   `configuration.py`, `accounts.py`, `qualification_fence.py`, assets.

### 8.2 Precise unproven gaps recorded (no blind spots)

- **Adapter coupling**: `ProfileInventory.__init__` reading only
  `regions_dir` is proven from the committed blob, but it is an implicit
  contract; a future refactor of `__init__` to touch more registry surface
  would silently break the adapter. Scoped tests must pin this (constructing
  the adapter against the real class and asserting `inspect` works with no
  registry methods callable).
- **Walk/registry parity**: parity is NOT yet proven anywhere. The scoped
  synthetic-library tests in §8.1 item 3 are future obligations; real-host
  parity cannot be proven without enumerating the live library, which this
  slice forbids. No parity claim — synthetic or live — is made in this
  contract.
- **Purge-hook coverage**: purge correctness depends on every session-invalidating
  site being hooked (currently server.py:578, 639, 669ff plus revoke-others);
  any future site added without a hook leaves a stale slot until lazy expiry
  purge. Scoped tests must enumerate hook sites.

Beyond these three recorded items, no other change is known to be unprovable,
but no claim is made that §2–§6 semantics are already proven or statically
decidable; all such semantics are future proof obligations only.

## 9. Gates and implementation permission (v3.1 erratum)

Implementation is NOT authorized now, and this contract grants no implementation
release. Only ONE permission is required before any source change:

1. **An explicit integrator test-first release**, granted after the ACR
   checkpoint. This is the sole pre-build condition. No acceptance proof may
   be required before the build — no proof of the conditions below can be
   produced without the unbuilt code, so requiring proofs pre-build is
   circular and is not imposed.

The proof list below is **post-implementation, pre-acceptance**: it gates
acceptance of the built code, not the build itself. Authorization of the
build requires nothing beyond the explicit test-first release.

Acceptance proof conditions (demonstrated by the new tests):

- every §3 classification (absence-only `missing`/`added`, deferred labels
  absent, shared-ID precedence §3.4 including the same-hash status+dependency
  case) and the §3.5 scanner-constant policy gate; §3 set-equality swap
  detection; §2.2 create/replace conflict semantics at both check points; §2.4
  recovery without content leak; §2.3 purge/revocation/bootstrap-clear with no
  live-owner eviction; §4.2 probe distinguishability (missing dir, raising
  top-level iterdir, swallowed per-region glob caught by the walk, link
  rejection, cap overflow); §5 inclusive-cap semantics; §2.5 recheck points;
  zero side effects; `GET /api/inventory` byte-shape unchanged; mirror parity;
  supported-interpreter replay.

No installed/live/human/native/Q01/G17 acceptance; H12 stays held; viewer STOP
absolute. No test is claimed to exist or pass; §8/§9 conditions are future
obligations only.