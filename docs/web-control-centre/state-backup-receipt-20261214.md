# Offline critical-state backup and verification receipt — 2026-12-14

## Scope

Batch A strict-mode corrections plus Batch B offline critical-state backup, on
the feature branch only. No deployment, restore, H02, normal-GUI or live hold
is closed by this receipt. The Batch B implementation was rejected by the
coordinator and superseded by Batch B-C (corrective) in this session; both are
recorded below so the rejected run stays auditable and the settled contract is
unambiguous.

### Batch A (landed earlier this session)

- `instance_lock` borrow path in `src/nexus/management/bootstrap.py` (and mirror)
  now uses `callable(getattr(Path, "is_junction", None))` instead of an
  unconditional probe, and `_borrowed_lock_requirements(info)` re-validates the
  borrowed lock shape/identity before use.
- Two regressions in `tests/test_management_bootstrap.py`:
  `test_existing_only_nt_junction_probe_must_be_callable` and
  `test_existing_only_rechecks_shape_and_identity_on_opened_fd`. File result at
  landing: 18 passed / 1 skipped, exit 0. Batch-A pair unchanged since
  (file now collects 19 items).

### Batch B (ORIGINAL — SUPERSEDED, REJECTED)

The original Batch B (module `state_backup.py`, 11 tests, campaign result
**101 passed / 1 skipped**) was rejected by the coordinator: it tested the
wrong contract. Every green result it produced is invalid as evidence for the
settled contract. The full capture of the rejected run remains at
`docs/web-control-centre/evidence/state-backup-20261214/combined-campaign.txt`.
Specific rejections:

1. Contract string was `"nexus-management-backup/v1"`; the settled contract is
   `"nexus.management.backup/v1"` (the rejected string appears nowhere in the
   repository).
2. Administrator authentication was optional (both-or-neither). It is
   **mandatory**: the pair must exist, the marker must be exactly
   `b"password-v1\n"`, and `AdminAuthentication(...).load()` must succeed.
3. The instance lock was copied into the manifest/payload. The lock is kernel
   lease metadata: it is required and borrow-validated at the source but is
   **never copied** into the payload or listed in the manifest.
4. All markers (including both `.recreation-incomplete`) were removed on
   success. Settled: only `.backup-incomplete` is removed; **both permanent
   `.recreation-incomplete` markers are retained**, so a completed backup
   directory stays permanently blocked from management startup. Verification
   requires both markers present with canonical bytes and rejects any
   remaining `.backup-incomplete`.
5. The snapshot replicated profile copying with the static-validity gate
   removed. Settled: `state_recreation._snapshot` (static-validity gated via
   `ProfileLibrary(..., allow_managed_auth=True)`) is imported and reused
   verbatim; backup derives `profile_directories`/`source_key_binding` around
   it.
6. Verification was hash/layout-only. Settled: after raw hash + layout checks,
   the **semantic pipeline** runs (UUID identity, Fernet key,
   `AdminAuthentication.load()`, `ConfigurationStore.snapshot()`,
   `AccountStore` snapshot managed/unconfigured-only) with an in-memory rebind
   of the recorded credential binding to the canonical payload key path; the
   raw original binding must equal the manifest. Creation also runs the same
   semantic pipeline over the written payload — never hash-only.
7. NT junction-capability gating was absent/weak. Settled: the
   `callable(getattr(Path, "is_junction", None))` gate (Batch A pattern) runs
   **before any `_unlinked` link probe** in both create and verify, and fails
   closed on Windows when `Path.is_junction` is missing or non-callable.
8. POSIX directory fsync errors were best-effort. Settled: POSIX directory
   fsync errors are **raised, never swallowed**; Windows receives no
   power-loss durability claim.
9. Hardlink/NT capability tests hid behind symlink-availability skips.
   Settled: hardlink and NT-capability tests run independently and report the
   actual skip node/reason via `-rs`.

### Batch B-C (CORRECTIVE — settled contract, this receipt's current state)

Module `src/nexus/management/state_backup.py` (+ mirror, byte-identical):

- `CONTRACT = "nexus.management.backup/v1"` (exact; the rejected string appears
  nowhere). `create_backup(source, destination)` and
  `verify_backup(backup, expected_manifest_sha256)` wrap internal helpers in a
  fixed-code `_safe` gate; `BackupError` never carries paths or secret material.
- Destination is reserved by `mkdir(mode=0o700, exist_ok=False)`; existing
  destinations are refused without modification. `_private_permissions` applied
  to root, payload and every profile directory before any secret byte.
- NT junction-capability gate (`_nt_link_capability`) precedes every link probe
  in both operations (Batch A pattern; Python 3.11 Windows cannot verify
  junctions, so backup refuses instead of probing blindly).
- Source whitelist: **required** `instance-id`, `credential.key`,
  `configuration.json`, `.management.lock`, `profiles/`, `admin-auth.json`,
  `admin-password-required`; explicitly excluded `nexus_info.log`,
  `nexus_debug.log`, `diagnostic-history`; every other root (including legacy
  `bootstrap-token`/`bootstrap-auth.json`) is rejected, never silently omitted.
- Canonical, password-first shape preflight runs before any lock borrow. Lock is
  borrowed via `instance_lock(source, existing_only=True)` (canonical shape,
  bounded `MAX_LOCK_BYTES`) and is never copied.
- Snapshot: `state_recreation._snapshot` imported and reused verbatim
  (static-validity gated, `ProfileLibrary(..., allow_managed_auth=True)`);
  backup adds the mandatory admin-auth pair and derives `profile_directories`
  (bounded, `_component(name, 80)`, casefold-deduped, empty regions declared)
  and `source_key_binding` (verbatim `credentials.fernet_key_file` string or
  null; never resolved). Caps: 1 MiB per profile, 128 profiles, manifest
  ≤ 256 KiB / ≤ 256 files, identity/key ≤ 128 B.
- Manifest: exact keys `contract`, `instance_id`, `source_key_binding`,
  `profile_directories`, `files` (required 5 files + `profiles/<region>/
  <name>.ovpn` paths only, declared regions only). Serialized `sort_keys=True`,
  `allow_nan=False`, UTF-8. Strict parse: unique keys (`_unique_object`),
  `parse_constant=reject_constant`, exact key sets, UUID identity, bounded
  region names.
- Marker protocol: `.recreation-incomplete` in destination root and `payload/`,
  plus `.backup-incomplete` in root — all written BEFORE any secret byte. On
  success only `.backup-incomplete` is removed; both recreation markers are
  permanent (the backup directory is startup-blocked forever; `prepare_state`
  refuses it). Any failure retains the private, blocked destination: no
  cleanup, no resume.
- Creation completion gate: manifest re-read byte-compare, per-file hash
  comparison of the written payload, the full semantic pipeline over the
  written payload (`rebind=True`), and a source-stability re-check
  (`_snapshot_source(source) != snapshot` ⇒ refuse).
- Verification: NT capability gate → root layout whitelist (manifest, payload,
  both markers; any `.backup-incomplete` refused) → **external pin checked
  before the manifest is parsed** → strict manifest parse → payload layout
  (both permanent markers canonical, `payload/profiles` and every declared
  region materialized even when empty, no stray entries) → per-file raw hash +
  byte-length comparison → same semantic pipeline (`rebind=True`).
- Semantic pipeline (`_semantic_validation`): UUID identity, Fernet instance
  key, `AdminAuthentication(...).load()`, `ConfigurationStore.snapshot()`,
  `AccountStore` snapshot managed/unconfigured-only (legacy account state is
  refused: "requires a separate migration"). `rebind=False` on the creation
  source (native fail-closed classification of the recorded binding);
  `rebind=True` on any payload (in-memory rebind of the recorded binding to
  the canonical payload key path so `_section` classifies natively; the raw
  original binding is compared against the manifest; payload bytes and the
  manifest are never rewritten).
- POSIX directory fsync (`_sync_directory`) errors are raised, never swallowed;
  Windows receives no durability claim.
- CLI (`src/nexus/utilities/config_tools.py`, + mirror) is **unchanged** by the
  corrective batch — its existing surface already matches:
  `backup-state` prints `backup-complete manifest_sha256=<64hex> files=<n>
  profiles=<n>`; `verify-state-backup` prints `verify-complete`; `BackupError`
  prints its fixed message and exits 1; any other exception prints
  `backup-failed` and exits 1; no exception text is ever echoed. CRLF at HEAD
  preserved; mirror byte-identical.

## Test result (exact, corrective campaign)

Canonical runner, Python 3.12.10, pytest 9.2.0, packaged-src import check,
offline guard; `-v -rs` so the explicit count line and every skip reason are
captured:

```
py -3.12 scripts/safe_pytest.py tests/test_state_backup.py tests/test_config_tools.py \
  tests/test_management_bootstrap.py tests/test_state_recreation.py tests/test_admin_password_auth.py -v -rs
```

Result: **collected 114; 113 passed, 1 skipped, 0 failed; exit 0. Offline guard
blocked events: [].** Per file (collected items, confirmed by
`--collect-only -q`): `test_state_backup.py` 23 passed (11 → 23 with settled
oracles), `test_config_tools.py` 9 passed, `test_management_bootstrap.py` 18
passed / 1 skipped (19 collected), `test_state_recreation.py` 37 passed,
`test_admin_password_auth.py` 26 passed. The single skip is pre-existing and
unrelated to this batch: `test_management_bootstrap.py:85` — "POSIX mode bits
do not prove Windows DACL protection" (reported via `-rs`). Full capture:
`docs/web-control-centre/evidence/state-backup-20261214/corrective-campaign.txt`.
The rejected-run capture remains at
`docs/web-control-centre/evidence/state-backup-20261214/combined-campaign.txt`.

`tests/test_state_backup.py` (23 tests) now encodes the settled oracles:
round-trip byte preservation with both permanent markers retained and
`.backup-incomplete` absent; exact manifest keys with the lock absent from
manifest and payload; external pin enforced before parse (corrupted manifest
reports the pin error, never the parse error); payload tamper detection;
semantic pipeline on verification (invalid key re-pinned so raw hashes still
match — only the pipeline catches it) and on creation (invalid key/identity
refused before any copy); pending-marker and missing/wrong-marker rejection;
existing-destination refusal with content preservation; unknown-root rejection
with excluded logs skipped; recreation-marker source refusal; mandatory
admin-pair (absent, half, wrong marker all refused); missing-lock refusal;
empty `profiles/` and declared-but-empty region materialization; non-static
profile refused (static-validity gate proven); hardlink refusal with the
twin's bytes asserted unchanged and an explicit skip reason when hard links
are unavailable; NT junction-capability fail-closed (missing and non-callable
`Path.is_junction` both refused before any link probe; real probe still works
after unpatching); symlinked-source refusal without touching the target;
managed-account round-trip with the raw source binding preserved in the
manifest and payload config bytes never rewritten; legacy and foreign account
state refused; failure-retains-blocked-destination (markers precede secret
bytes; `prepare_state` still refuses the partial destination); POSIX directory
fsync errors raised through synthetic POSIX identity; strict-manifest shape
violations (wrong contract, extra key, lock listed, undeclared region, missing
required file).

## Mirror integrity (SHA-256, verified after final edits; all pairs identical)

- `state_backup.py` (`src/nexus/management/` == `nexus/management/`),
  corrected hash (supersedes the rejected `C1E82945...`):
  `384FD993C5E342B9D37B10F1247B9D3E122059C388A7CEE79EC25080876E6348`
- `config_tools.py` (`src/nexus/utilities/` == `nexus/utilities/`), unchanged
  by the corrective batch:
  `E801039B5F22E83C513C4DF1832A3C1A6D935C9A40A756AD07D93A7ED84331B0`
- `bootstrap.py` Batch-A pair (`src/nexus/management/` == `nexus/management/`),
  unchanged since Batch A:
  `AF0305778D5FB23BA36D481608AF7BDEDBBF3CCBCDA9EAD4FE76799F57B37C31`

## Holds and limitations

- Verification success is **consistency only**: not restore approval, not
  instance-authority approval, not a deployment/GUI/live clearance. H02,
  restore flow, normal-GUI and deployment holds remain open.
- Canonical locking cannot exclude a privileged external filesystem writer.
- Windows: no power-loss durability claim; NT byte-range locks block foreign
  reads while held, hence the lock is borrowed only for the snapshot window.
  POSIX directory fsync errors are raised, never swallowed.
- `existing_only=True` is fail-closed: a prepared-but-never-locked state
  directory is refused as a backup source.
- Administrator authentication is mandatory for backup: a state without the
  admin pair cannot be backed up at all (no "consistency-only" escape hatch).

## Not done (deliberately)

- No full-suite/venv/wheel runs; no wheel build.
- No commit/stage/merge of any kind in the corrective batch; the many
  intervening uncommitted changes (bootstrap.py, config_tools.py, tests,
  native-replace receipts, docs) are left untouched.
- No merge to main, no deployment provisioning, no live operation.
- Original `recreate_state` and admin-auth behaviour unchanged; their test
  files stayed green inside the corrective campaign.

## Addendum — bounded verification corrections (2026-12-14, same uncommitted unit)

Bounded repair within the existing uncommitted backup unit; no new feature, no
commit, no staging. Changes to `src/nexus/management/state_backup.py` (mirror
kept byte-identical):

1. **Bounded enumeration**: a lazy `_bounded_entries` helper over `os.scandir`
   replaces every unbounded `iterdir()` in this module — backup-root
   preflight/whitelist (cap `len(whitelist)+1`), snapshot region enumeration
   (cap `MAX_PROFILES`), verify root whitelist (cap `len(allowed_roots)+1`),
   payload enumeration (generous structural cap `MAX_MANIFEST_FILES + 4`, so
   strays are classified by the whitelist oracle rather than by the cap),
   region enumeration (cap `MAX_PROFILES`) and leaf enumeration (cap
   `MAX_PROFILES`). No unbounded `sorted(iterdir())` materialization remains.
2. **Exact region matching**: verification now matches region directories by
   EXACT declared name (previously casefold-only); casefold-uniqueness is
   enforced separately (both in manifest parse and payload layout). `_strict_manifest`
   requires profile file keys to name declared regions exactly (previously
   casefold-insensitive). `_snapshot_source` continues to preserve exact names.
3. **Aggregate/per-field bounds in `_strict_manifest`**: per-file declared-size
   caps by kind (`_FILE_SIZE_LIMITS`: identity/key ≤ 128 B, configuration/admin-auth
   ≤ 1 MiB, admin marker ≤ 64 B, profiles ≤ 1 MiB each), profile aggregate
   ≤ `MAX_PROFILE_TOTAL_BYTES` (16 MiB, mirroring the canonical recreation
   population), file count capped at `5 + MAX_PROFILES` = 133 (structural
   production ceiling; SUPERSEDES the earlier "≤ 256 files" cap recorded above
   — creation can never produce more than 133 files, so this is a tightening,
   not a weakening). `type(record["bytes"]) is not int` rejects bool; NaN and
   Infinity are rejected by `parse_constant`; unknown record keys by exact key
   sets.
4. **UUID comparison**: verification now compares the manifest `instance_id`
   against the payload `instance-id` bytes, value-normalized (strip), after
   raw hash/length comparison and before the semantic pipeline.
5. **NT junction guard**: unchanged — `_nt_link_capability()` remains the first
   statement of both `_create_backup` and `_verify_backup`, before any
   `_unlinked` link probe. No NT ownership or durability proof is invented;
   Windows still receives no power-loss durability claim.
6. **API unchanged**: `create_backup(source, destination)` and
   `verify_backup(backup, expected_manifest_sha256)` signatures are untouched;
   `_strict_manifest` remains module-private for verification/creator-side
   validation; no CLI bypass exists (`config_tools.py` untouched; its surface
   uses only the two public functions and `BackupError`).

### Contract-literal discrepancy (flagged, not silently changed)

The session checkpoint asserted the contract literal must be
`nexus.management-backup/1`. This contradicts the settled receipt above and
every artifact in the repository: the settled contract is
`"nexus.management.backup/v1"` (receipt Batch-B rejection item 1 and Batch B-C
bullet 1), the rejected variant `"nexus-management-backup/v1"` appears nowhere
except as the negative oracle, and `tests/test_state_backup.py` already asserts
the literal (`assert manifest["contract"] == CONTRACT == "nexus.management.backup/v1"`).
The literal was therefore PRESERVED, not changed; the discrepancy is recorded
here for coordinator adjudication. Changing it would break the settled record
and the existing literal oracle.

### Test result (exact, focused campaign)

```
py -3.12 scripts/safe_pytest.py tests/test_state_backup.py -rs
```

Result: **collected 31; 31 passed, 0 failed, 0 skipped; exit 0. Offline guard
blocked events: [].** Python 3.12.10, pytest 9.2.0, packaged-src import check
(`<repo>/src/nexus`). This extends the prior 23-test population (all 23 still
pass unchanged) with 8 new bounded-verification oracles: manifest-vs-payload
identity comparison (re-pinned, different valid UUID); exact region matching
(casefold alias refused for an empty region and for manifest profile keys,
exact name preserved at creation); traversal/backslash/nested/reserved name
rejection in file keys and region names; aggregate and per-field manifest
bounds (per-kind caps, 17×1 MiB aggregate over 16 MiB, 134-file count over
133, bool bytes, NaN constant, unknown record key); verification with the
source directory renamed away (source untouched, byte-identical); stray root
and payload entries refused with the whitelist oracles; missing
`payload/profiles` root refused; completed backup remains startup-blocked
(`prepare_state` refuses via the permanent recreation marker). The prior
5-file campaign (113 passed / 1 skipped) is NOT re-run here per scope; its
record above stands as history. Full capture:
`docs/web-control-centre/evidence/state-backup-20261214/bounded-verification-campaign.txt`.

### Mirror integrity after addendum (SHA-256)

- `state_backup.py` (`src/nexus/management/` == `nexus/management/`):
  `ADCB07BAFAEB6B83E22CA7E278B75FCF8D7C340207E9E5E3D7A169419359E8DB`
  (supersedes `384FD993...` above; mirror byte-identical)
- `tests/test_state_backup.py`:
  `4CE49F3558D4B45021001C11447695338892ED535685886F48DF5A85BB269C80`
- `config_tools.py` and `bootstrap.py`: untouched by this addendum.

### Holds (unchanged)

No commit/stage/merge; no deployment, restore, H02, normal-GUI or live hold
closed; verification remains consistency-only; canonical locking cannot exclude
a privileged local writer; Windows receives no durability claim.

## Addendum 2 — bounded verifier boundary (coordinator-assigned, 2026-12-14)

Coordinator reviewed the shared verifier boundary and assigned a bounded
correction. This addendum SUPERSEDES the prior "Contract-literal discrepancy"
section: the discrepancy is now SETTLED by the coordinator, not left for
adjudication.

### Contract literal (settled)

The contract literal is **`nexus.management-backup/1`** (`CONTRACT`, line 47).
The previous literal `nexus.management.backup/v1` is recorded as a REJECTED
implementation, not settled authority. The prior addendum's preservation
decision is reversed by explicit coordinator instruction ("change line47"); the
test oracle now asserts `CONTRACT == "nexus.management-backup/1"`, and the
generic wrong-contract oracle in
`test_strict_manifest_rejects_contract_and_layout_violations` uses the previous
literal as the rejected variant.

### Changes to `src/nexus/management/state_backup.py` (mirror byte-identical)

1. **`_strict_manifest` casefold-duplicate file keys**: a new oracle rejects any
   two manifest file keys that differ only by case (`len({name.casefold() ...})
   != len(files)`), across ALL keys (required and profile paths). This runs at
   the manifest oracle, before any filesystem read. Exact duplicates were
   already refused by the unique-object parser; casefold ambiguity is now also
   refused.
2. **`_strict_manifest` opaque binding bound**: `source_key_binding` must be
   `null` or a nonempty `str` of at most `MAX_BINDING_CHARS` (4096) characters.
   The prior check rejected non-str/empty but did not cap length; the cap is
   now enforced (`len(binding) > MAX_BINDING_CHARS` refused).
3. **`_semantic_validation` canonical snapshot gate**: the canonical
   `state_recreation._snapshot(BootstrapState(root))` is compared byte-for-byte
   with the supplied files excluding the mandatory admin-auth pair. This
   enforces statically valid profiles and casefold-unique payload keys at the
   semantic layer (the manifest oracle already enforces casefold uniqueness; the
   canonical gate adds the static-validity gate). The raw recorded binding is
   compared against the manifest BEFORE any section mutation or account
   validator runs. `AdminAuthentication.load` and the existing accounts
   validators are retained; neither form reads the original source path nor
   rewrites the payload.
   - **Ordering note**: the UUID identity and Fernet key checks run BEFORE the
     canonical snapshot gate. `_critical_snapshot` internally calls
     `uuid.UUID`/`Fernet`, so an invalid identity/key would otherwise raise a
     raw `ValueError` (mapped to the generic FAILURE by `_safe`) before the
     friendly fixed-code message. Pre-validating identity preserves the
     "instance identity is invalid" / "instance key is invalid" oracles while
     still enforcing the canonical static-validity gate (which then only raises
     `BootstrapError` for profile layout/validity failures).
4. **`_verify_backup` UUID comparison as values**: the manifest identity is
   compared to the payload identity as `uuid.UUID` values
   (`uuid.UUID(manifest["instance_id"].strip()) != uuid.UUID(restored[
   "instance-id"].decode().strip())`), not as raw stripped strings. An
   equivalent representation (e.g. uppercase canonical form) is accepted; a
   genuinely different identity is refused.
5. **`_verify_backup` private `allow_pending` keyword**: new private keyword
   `allow_pending=False`. With `False` (default) the in-progress
   `.backup-incomplete` marker is refused (unchanged strict behaviour). With
   `True` the marker is REQUIRED to be present as an exact ordinary file with
   `MARKER_BYTES` and is allowed; a wrong-marker or missing-marker case is
   refused even in pending mode. Both permanent recreation markers remain
   required in every mode, and the full tree/hash/semantic pipeline is identical
   for pending and complete. The PUBLIC `verify_backup` does NOT expose
   `allow_pending` and is always strict; `_verify_backup` is the only entry that
   accepts the keyword.
6. **API unchanged**: `create_backup(source, destination)` and
   `verify_backup(backup, expected_manifest_sha256)` signatures are untouched;
   `_strict_manifest` and `_semantic_validation` remain module-private;
   `config_tools.py`, `bootstrap.py` and defaults untouched. No creation-function
   or snapshot-source changes beyond the shared `_semantic_validation` gate the
   coordinator assigned. Creation integration remains a separate later packet.

### Test result (exact, focused campaign)

```
py -3.12 scripts/safe_pytest.py tests/test_state_backup.py -rs
```

Result: **collected 37; 37 passed, 0 failed, 0 skipped; exit 0. Offline guard
blocked events: [].** Python 3.12.10, pytest 9.2.0, packaged-src import check
(`<repo>/src/nexus`). This extends the prior 31-test population (all 31 still
pass, including the previously broken
`test_verify_runs_semantic_pipeline_not_just_hashes`, now fixed by the ordering
note above) with 6 new bounded-verifier-boundary oracles: exact contract literal
plus previous-literal rejection; re-pinned malformed `.ovpn` refused by the
canonical static-profile gate; casefold duplicate leaf refused before filesystem
read; binding mismatch refused BEFORE `AccountStore._snapshot` is invoked (spy
proves zero calls); pending-marker private-only (public refused, private pending
accepted, wrong/missing pending refused, recreation markers always required);
UUID value-normalized comparison (equivalent uppercase representation accepted,
different identity refused). The prior 5-file campaign (113 passed / 1 skipped)
is NOT re-run here per scope; its record stands as history. Full capture:
`docs/web-control-centre/evidence/state-backup-20261214/bounded-verifier-boundary.txt`.

### Mirror integrity after addendum 2 (SHA-256)

- `state_backup.py` (`src/nexus/management/` == `nexus/management/`):
  `701AD5DD959D0807FD940A7F62F6874B024E42279AFA8AE80E5A5A06E414EFD2`
  (supersedes `ADCB07BA...` above; mirror byte-identical)
- `tests/test_state_backup.py`:
  `E1316799C6EF42467C7346290C43BD0C82139D95BE46382F3DFC37593BAA4BB5`
- `config_tools.py`, `bootstrap.py`, defaults: untouched by this addendum.

### Holds (unchanged)

No commit/stage/merge/build; no deployment, restore, H02, normal-GUI or live
hold closed; verification remains consistency-only; canonical locking cannot
exclude a privileged local writer; Windows receives no durability claim.
Creation-function integration and snapshot-source changes remain a separate
later bounded packet; this addendum owns only the shared verifier boundary.

## Addendum 3 — creation-function integration (coordinator packet, 2026-12-14)

This addendum lands the creation-function integration and snapshot-source
changes that addendum 2 deferred. All work stays inside the existing
uncommitted unit; nothing is committed, staged, or merged.

### Changes to `src/nexus/management/state_backup.py` (mirror byte-identical)

1. **Bounded source-tree gate (`_source_tree_gate`)**: a new lstat-only gate
   enforcing the root whitelist (required set + explicitly excluded
   diagnostics), exact ordinary regular-file/directory types with
   `st_nlink == 1`, per-file size caps, recreation-marker absence, and a
   POSIX-only private owner/mode check (current-user ownership, 0700
   directories / 0600 files) via `lstat` ONLY — the source is never chmod'ed,
   chown'ed, or DACL'd by the backup. The profile tree is bounded here
   (≤ `MAX_PROFILES` region directories, casefold-unique, `_component`-valid
   names; ≤ `MAX_PROFILES` leaves, `.ovpn` only). Excluded log contents are
   never read; `diagnostic-history` contents are never traversed; lock bytes
   are never read (the borrow preflight owns the lock's canonical shape). The
   gate returns an exact `root_signature` and `profile_directories` for the
   prelease/under-lease equality comparison, and runs on EVERY
   `_snapshot_source` call — both prelease and under-lease.
2. **Rewritten `_snapshot_source`**: gate → canonical
   `state_recreation._snapshot` (static-validity gated, reused verbatim) →
   mandatory admin-auth pair (marker must be exactly `password-v1\n`) → raw
   recorded binding → canonical semantic validation of the SOURCE bytes with
   `rebind=False` (native classification fail-closed) BEFORE any destination
   exists. Returns `{files, profile_directories, source_key_binding,
   root_signature}`.
3. **Rewritten `_create_backup` pipeline** (fixed order): NT junction guard and
   disjoint-path checks → existing-destination refusal → prelease bounded gate
   + `AdminAuthentication(source).load()` BEFORE any lock borrow →
   `instance_lock(source, existing_only=True)` lease → under-lease
   `_snapshot_source` with exact gate-equality against the prelease signature
   (mismatch ⇒ "source changed during copying") → manifest construction →
   private destination creation (0o700) with BOTH permanent
   `.recreation-incomplete` markers and the pending `.backup-incomplete`
   marker written before any secret byte → `payload/profiles` and every
   declared region materialized even when empty → all payload files + manifest →
   the SHARED `_verify_backup(destination, digest, allow_pending=True)`
   (pending mode: pending marker required with canonical bytes; full
   tree/hash/semantic pipeline — no weaker validation path) → source-stability
   recheck (`_snapshot_source(source) != snapshot` ⇒ refuse) → POSIX directory
   fsyncs for region dirs, profiles root, payload, destination, and the
   destination parent (errors raised, never swallowed; Windows receives no
   durability claim) → ONLY the pending marker is removed → final strict
   `_verify_backup(destination, digest)`. Any failure retains the private,
   blocked destination: no cleanup, no resume.
4. **Module docstring** rewritten to describe exactly this pipeline (it
   previously described the pre-integration flow).
5. **Public API unchanged**: `create_backup(source, destination)` and
   `verify_backup(backup, expected_manifest_sha256)` signatures are untouched;
   `config_tools.py`, `bootstrap.py`, defaults, and the historical `nexus/`
   mirror semantics are untouched (mirror file is a byte-identical copy).

### New test oracles in `tests/test_state_backup.py` (7 added; 37 → 44 collected)

- Shared-verifier spy proves creation calls `_verify_backup` pending-then-strict
  (`[True, False]`) — completion is declared only through the same verifier the
  public verify uses.
- Invalid written payload injected before pending validation ⇒ creation fails
  and every marker is retained; public strict verify reports "incomplete" and
  pending mode reports the manifest mismatch.
- Source changed during copy (new region mid-validation) ⇒ refused; backup stays
  pending; the late region is absent from the payload.
- Excluded-root wrong-type (log as directory, diagnostic-history as file) and
  hardlinked log (nlink ≠ 1) refused without touching the twin's bytes; a valid
  excluded set still backs up afterwards.
- Oversized tree (per-file cap and 129-region enumeration) refused BEFORE the
  `_critical_snapshot` spy is ever invoked; no destination is created.
- Full success parity: raw managed-account binding preserved in manifest and
  payload config bytes; admin-auth document byte-identical with the live session;
  offline verification with the source renamed away; both startup blockers
  (`prepare_state` refuses) after completion.
- POSIX private owner/mode refusal (0644 file, 0755 dir, simulated owner
  mismatch) with modes proven unaltered afterwards; honest skip on Windows with
  the explicit reason.

### Test result (exact, canonical 5-file campaign)

```
py -3.12 scripts/safe_pytest.py tests/test_state_backup.py tests/test_config_tools.py \
  tests/test_management_bootstrap.py tests/test_state_recreation.py \
  tests/test_admin_password_auth.py -v -rs
```

Result: **collected 135; 133 passed, 2 skipped, 0 failed; native exit 0.
Offline guard blocked events: [].** Python 3.12.10, pytest 9.2.0, packaged-src
import check (`<repo>/src/nexus`). Per file: `test_state_backup.py` 44 collected
(43 passed, 1 skipped), `test_config_tools.py` 9 passed,
`test_management_bootstrap.py` 19 collected (18 passed, 1 skipped),
`test_state_recreation.py` 37 passed, `test_admin_password_auth.py` 26 passed.
Skip reasons (via `-rs`): `test_state_backup.py:1068` — "POSIX private owner/mode
gates do not apply on Windows" (new, honest platform skip);
`test_management_bootstrap.py:85` — "POSIX mode bits do not prove Windows DACL
protection" (pre-existing). One pre-existing unrelated warning appears in
`test_state_recreation.py` (aiohttp `NotAppKeyWarning`). Note: an initial
4-file dev capture under the same evidence filename was superseded by this
canonical 5-file run; only the canonical run is recorded. Full capture:
`docs/web-control-centre/evidence/state-backup-20261214/creation-integration-campaign-20261214.txt`
(UTF-8, native exit captured before the pipeline command).

### UTF-8 derivative of the prior bounded-verifier-boundary capture

The prior capture `bounded-verifier-boundary.txt` is UTF-16LE with BOM. A UTF-8
derivative was created WITHOUT modifying the original:

- Original `bounded-verifier-boundary.txt` SHA-256:
  `0A80DDAA8EF3FFBCDBEED0CCCEC15C842B1FEAF489FF09BCA6AE33DDADDC926C`
  (unchanged; re-verified after the derivative was written)
- Derivative `bounded-verifier-boundary-utf8.txt` SHA-256:
  `60B7A2B0C2247B6754C065E83913813C17576B0BC3BB4244BDAB60A0480890B5`
  (UTF-8 without BOM; header records the original's byte hash)

### Mirror integrity after addendum 3 (SHA-256)

- `state_backup.py` (`src/nexus/management/` == `nexus/management/`):
  `8108B25D6C4B2E4D2465C10B951FDE7FC17D53C96044A42DC024E6CBA7FA7F44`
  (supersedes addendum 2's `701AD5DD…` and the pre-edit `3CFD1956…`)
- `tests/test_state_backup.py`:
  `F1742FC18CFBFCC168143DC3C65C9D41510846D2BE693024A4E99EA0872409F5`
- `config_tools.py`, `bootstrap.py`, defaults: untouched by this addendum.

### Holds (unchanged)

No commit/stage/merge/build; no deployment, restore, H02, normal-GUI or live
hold closed; verification remains consistency-only; canonical locking cannot
exclude a privileged local writer; Windows receives no durability claim.

## Addendum 4 — Borrowed-FD privacy recheck (bootstrap.py only)

### Contract fix

`instance_lock(existing_only=True)` previously enforced the canonical POSIX
current-user-owned 0600 lock gate only on the lstat preflight. It now
re-checks the same gate on the OPENED FD via the shared validator
`_borrowed_lock_privacy`, so a post-open owner/mode drift fails closed before
any OS lock acquisition, with the descriptor closed and no bytes/mode/ACL
write. The NT path is unchanged (gate is a no-op; no ACL mutation); the
default `existing_only=False` path is unchanged.

### Focused verification (post-fix, this fix only)

- Runner `py -3.12 scripts/safe_pytest.py`, 10 focused nodes (3 new
  regressions + 7 existing strict-borrow): 10 passed, native exit 0, offline
  guard blocked events `[]`. Raw capture, real diffs against a verified
  pre-edit reconstruction, and pins:
  `docs/web-control-centre/evidence/state-backup-20261214/borrow-fd-privacy-recheck-20261214.txt`.
- POSIX gates are simulated with synthetic stat views on a module-scoped os
  proxy (pathlib stays intact); the Windows filesystem is never modified and
  negative cases fail before `import fcntl`, so no POSIX lock syscall is needed.

### Independent review evidence (cited, not re-run)

Review: `C:\Users\giaco\AppData\Local\Temp\opencode\state-backup-independent-20261214\review-findings-20261214.md`
(pre-fix tree): single canonical campaign 135 collected / 133 passed /
2 skipped, native exit 0 (16.52s); probe suite v2 32/32 pass, exit 0.
Correction: the review labels both skips "pre-existing platform gates", but
the `test_state_backup.py:1068` skip is inside
`test_posix_private_source_gates_refuse_world_readable_state`, a NEW test in
this untracked working-tree file (mislabeled by the review); only the
`test_management_bootstrap.py` POSIX mode-bit skip is pre-existing. The
review ran against the pre-fix tree; no full campaign was re-run for the
post-fix state.

### Diagnostic-log residue (unstaged, unreverted)

Per the review's own disclosure, the mandated campaign and first probe runs
(CWD = repo) appended 80 timestamped lines to the tracked diagnostic logs
`nexus_debug.log` / `nexus_info.log`; the logs were already modified before
the review began. Current working-tree delta vs HEAD: +93 lines
(`nexus_debug.log`), +66 lines (`nexus_info.log`), append-only. All remain
unstaged and unreverted; this work unit neither commits nor reverts them.

### Pins (post-fix)

- `bootstrap.py` (`src/nexus/management/` == `nexus/management/`,
  byte-identical):
  `DC412D5C1F982FAD912A061697A3E252D5903D34DDF15DB9D7521ADAA40B7E0B`
  (supersedes the Batch-A pin `AF030577…`; the pre-edit reconstruction was
  verified byte-equal to that pin and matches the review's recorded
  `AF0305…7B37C31`).
- `tests/test_management_bootstrap.py`:
  `824F6001AE182090FE3D54A7C9BC5FDB88D2F6BD712FA1EAA47400B3761D2340`
- `state_backup.py`, `config_tools.py`, defaults: untouched by this addendum.

### Holds (unchanged)

No commit/stage/merge/build; no deployment, restore, H02, normal-GUI or live
hold closed; verification remains consistency-only; Windows-only evidence —
no Linux acceptance; the canonical-lock privileged-writer limitation stands.

### Staged-checkpoint corrections (append-only, 2026-12-14; earlier text preserved)

- Attribution correction: the "80 review log lines" above, attributed to "the
  mandated campaign and first probe runs", came from the three un-isolated
  16:34 probe runs only (probe-results.txt timestamps begin
  2026-12-14T16:34:00). The canonical campaign appended zero lines to
  `nexus_debug.log` / `nexus_info.log`, and the focused final delta appended
  zero (log sizes/mtimes identical before and after: debug 9492681 B, info
  29534695 B, mtime 12/14/2026 16:34:23 on both sides). The tracked logs
  remain unstaged and unreverted.
- Campaign skips recorded: 135 collected / 133 passed / 2 skipped, native
  exit 0, guard `[]`. Skip 1 (`tests/test_state_backup.py:1068`, POSIX
  private owner/mode gates) sits inside a NEW test in the untracked
  working-tree file; skip 2 (`tests/test_management_bootstrap.py:85`, POSIX
  mode bits) is pre-existing. Windows-only; no Linux qualification.
- Probe disclosure: v1 suite 30 checks / FAIL 2 / exit 1 — the two failures
  are probe-oracle defects, corrected in v2; v2 suite 32 checks / FAIL 0 /
  exit 0. Probes do not qualify deployment or packaging.
- Full-suite recorded state unchanged: 11 failed / 4979 passed / 8 skipped /
  4 deselected (collected 5002) at `b5d39897`; the narrow 4-node LF repair
  qualification is not a full-green claim. H02/live/normal-GUI and deployment
  holds remain open.
- Evidence derivatives persisted under
  `docs/web-control-centre/evidence/state-backup-20261214/`:
  `finaldelta-3node-run-utf8-20261214.txt`,
  `campaign-derivative-utf8-20261214.txt`,
  `probe-suite-derivative-utf8-20261214.txt` — UTF-8 derivatives of
  UTF-16LE tool-binary captures (original encodings and SHA-256 recorded in
  each derivative; originals in the review temp dir preserved, never
  overwritten; no reruns in this work unit).

### Publication-derivative mapping and STOP resolution (append-only, 2026-12-14, coordinator-authorized)

- Historical record (preserved, not erased): the first staging attempt reached
  `git diff --cached --check` exit 2 — trailing whitespace in
  `borrow-fd-privacy-recheck-20261214.txt` (lines 58, 59, 76, 85, 86),
  `bounded-verifier-boundary-utf8.txt` (lines 6, 13, 14, 15, 16) plus a new
  blank line at EOF (line 24), and `combined-campaign.txt` (lines 1, 8, 9,
  10, 11). Hard STOP was honored: no normalization, no autofix, no tolerance,
  no commit. The machine JSON `blocked-report.json` is authoritative; an
  earlier chat transcription of the diagnostic list was imprecise (it omitted
  line 16 and misattributed the EOF line) and is corrected by this append.
  The pre-stage `git diff --check` was exit 0. The first planned-paths JSON
  write failed because the temp directory did not yet exist; that failure
  remains on record as historical.
- Coordinator decision: preserve the originals byte-identical; replace the
  three offending index entries with explicit PUBLICATION DERIVATIVES; no
  gate waiver; no `.gitattributes`/gitconfig whitespace exception.
- Mapping (old logical reference -> publication derivative). The originals
  remain byte-identical on disk (untracked, NOT part of this checkpoint) with
  custody copies under `<temp>\state-backup-stage-20261214\raw-preserved\`:
  - `borrow-fd-privacy-recheck-20261214.txt` (SHA-256
    `5B8D83F3FCB30E136AC046AE749379998BE5E52FB5A639B9D9314E604F2F14DB`) ->
    `borrow-fd-privacy-recheck-20261214-publication.txt`
  - `bounded-verifier-boundary-utf8.txt` (SHA-256
    `60B7A2B0C2247B6754C065E83913813C17576B0BC3BB4244BDAB60A0480890B5`) ->
    `bounded-verifier-boundary-utf8-publication.txt`
  - `combined-campaign.txt` (SHA-256
    `F2A0A0F00459D5A5AFA10A8DAE1A8976A0C05595EC2A423B973C4C3651F7A488`) ->
    `combined-campaign-publication.txt`
- Alias table used in the derivatives: `<python>` = operator Python install
  prefix; `<temp>` = operator user temp prefix; `<home>` = any remaining user
  home prefix; `<repo>` = workspace repository root.
- Transformations (derivatives only): path aliasing; trailing horizontal
  whitespace removed on the flagged lines only; excess EOF blank lines
  removed with exactly one terminal newline; LF endings, UTF-8 without BOM.
  All substantive output — counts, failures, warnings, NativeCommandError
  wrapper text, guard lines, rejected-prototype disclosures — is preserved
  verbatim; no status, count, or exit value was reinterpreted.
- Index operations: path-scoped `git restore --staged` on exactly the three
  original paths (they were new A entries with no HEAD blob); the receipt and
  the three derivatives were then re-staged explicitly. New index = previous
  22 paths minus the 3 raw originals plus the 3 publication derivatives (22
  paths). Source/test pins unchanged; both gate commands re-run with native
  exits and raw output recorded in the stage report. No commit/push/merge.
