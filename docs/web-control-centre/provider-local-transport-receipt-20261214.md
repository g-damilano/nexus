# Provider local-transport receipt — 2026-12-14

Bounded slice under the coordinator authorization `provider-inactive-acquisition-contract20261211§7/8`.
HEAD `0ca1637ca510d0dfc1c8d67ebe8ffbed7e272879` (matches authorization). Parked stash
(`stash@0`, native/probe-debug WIP) preserved; no stage/commit, no register edit, no network,
no Docker/SSH, no live profiles or credentials.

## Scope actually delivered

Inert, explicitly injectable local-filesystem transport for the existing real
`InactiveAcquisition` consumer. It does NOT enable default acquisition, production
origin, signature, distribution, UI held-mode or live verification. No new trust
marker or permission claim is added.

New files only (read-only files untouched; `git status` shows no modified entries):

- `src/nexus/providers/local_transport.py` (SHA256 `81b20ffe…99757`, 6557 bytes, LF)
- `nexus/providers/local_transport.py` — byte-equal mirror (same SHA256, verified with `Get-FileHash`)
- `tests/test_provider_local_transport.py` (SHA256 `05bf2307…d1c1a2b900b2`, 14032 bytes)
- this receipt + `evidence/provider-local-transport-receipt-20261214/` (`artifacts.json`, `scoped-test-run.log`)

## Interface

`LocalFileTransport(sample_path, release_path, *, sample: SampleEnvelopeV1, release: SingleProviderReleaseV1)`

- Constructor binds immutable envelope identity (exact dataclass equality; `release.sample == sample`
  enforced) and gates both paths: absolute only, no `..`, no UNC (`\\`/`//`), no device/drive-share
  (plain drive letter required on Windows), every node and ancestor free of symlink/junction, final
  node a regular file with `st_nlink == 1`. Any refusal raises `LocalTransportError` (no message
  content — never paths, filenames or OS error text).
- `sample_chunks` / `release_chunks` refuse (`LocalTransportError`) before any `os.open` when the
  passed envelope is not identity-equal to the bound one.
- Streaming: async generator, bounded binary chunks ≤ 65536 (`CHUNK`), reads capped at
  `declared + 1` bytes so a grown source stays bounded and the downstream oracle fails closed;
  `cancelled` checked before open and between every chunk (raises `AcquisitionError("cancelled")`);
  `await asyncio.sleep(0)` between chunks for fair loop/cancel response; descriptor opened with
  `O_RDONLY|O_BINARY|O_NOFOLLOW|O_NONBLOCK`, `lstat`→`fstat` `samestat` identity check against
  replacement; FD deterministically closed in the generator `finally` (async-generator `aclose`,
  as `_stream` requires). No threads, processes, hidden workers or new dependencies.
- No lookup from provider id, environment, URL or network; no writes, copies or publication of
  source files.

## Limitations (stated, not claimed away)

- Local disk reads are synchronous per chunk (≤65536 bytes); bounded and loop-friendly, but a
  slow local disk can delay one chunk — no async file I/O claim.
- Identity checks avoid obvious TOCTOU path replacement; this does NOT claim general
  root-filesystem security.
- Caller is responsible for file rights and approved source provenance; no trust asserted.
- Downstream `InactiveAcquisition` remains authoritative for hash, size, public-profile, ZIP and
  readback validation.

## Oracle: RED then GREEN (supported interpreter, `scripts/safe_pytest.py`, packaged src imports, offline guard)

Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe` (`-B -P scripts/safe_pytest.py`).

1. **RED** — with `src/nexus/providers/local_transport.py` temporarily renamed away, the new test
   module failed collection: `ImportError: cannot import name 'local_transport' from
   'nexus.providers'`; exit 2; `Offline guard blocked events: []`.
2. **GREEN** — combined scoped population `tests/test_provider_local_transport.py`
   (21 new cases) + unmodified `tests/test_provider_inactive_acquisition.py` (78 cases):
   **99 passed**, 1 pre-existing warning (duplicate-name zip warning from the existing suite),
   exit 0, `Offline guard blocked events: []`. Full log: `evidence/provider-local-transport-receipt-20261214/scoped-test-run.log`.

New-test coverage (real synthetic temp files + generated synthetic ZIP via `collection`/
`build_data_archive`; no fabricated real profiles or provider credentials): end-to-end
sample→download→publish→read_candidate through `InactiveAcquisition` with FD open/close parity and
byte-identical untouched sources; multi-chunk ≤65536 bounding; binding mismatch (sample hash,
release hash, constructor binding) refusing before open; path negatives (relative, traversal, UNC,
device, directory, bytes, integer); missing-file refusal without path leakage; symlink and
junction ancestor refusal (deterministic `Path.is_symlink`/`is_junction` simulation, per existing
repo precedent); cancel-before-open (no descriptor opened) and cancel-mid-stream (FD closed via
`aclose`); downstream-authority refusals (truncated→`release_invalid`, wrong hash→`release_invalid`,
grown→`archive_limit`, post-binding source identity change→`release_invalid`); downstream guard
failure leaves no open descriptor.

## Held drift, explicitly not qualified

Adding the tracked package member `src/nexus/providers/local_transport.py` (with its mirror)
necessarily drifts the frozen 94-member composition inventory
(`tests/test_management_batch_composition.py::test_all_94_composed_package_members_and_mirrors_are_closed`).
This drift is the expected, already-held consequence of the authorization; that test was not run
in this slice and no whole-campaign qualification is implied. No full-suite/cohort repeat, no H12
refreeze, no default wiring, no additional store/keys, no UI enable, no publishing.

**Status: DONE — real consumer integration with evidence.** The runnable-SOURCE audit gap is
fulfilled at slice level; full provider onboarding, deployment and live qualification remain
separately held.

---

## Correction v2 (2026-12-14, independent review W1-W6)

Independent review returned PASS_SCOPED_CONDITIONAL. This correction changes
refusal behavior (contradicting the earlier reviewer note that no runtime
refusal behavior changed): ancestor filesystem `OSError` now becomes a fixed
`LocalTransportError from None` (W1), and Windows without a junction detector
now fails closed instead of a permissive fallback (W2). No default wiring,
enablement, trust rights, network, profile data or cleanup behavior changed.

### W1-W6 resolution (source fix, not claim-weakening)

- **W1 RESOLVED:** `_link_free` wraps `is_symlink`/junction-detector calls;
  `OSError` -> fixed `LocalTransportError from None` (no raw details, no
  path). Test `test_ancestor_stat_failure_is_fixed_refusal_without_details`
  uses a synthetic stat failure raising `OSError("private-canary-path-detail")`
  and asserts str/repr contain neither the canary, filename nor tmp path, and
  the error is not an `OSError`.
- **W2 RESOLVED:** module capability fact `_JUNCTION_CHECK =
  getattr(Path, "is_junction", None)`; on `os.name == "nt"` with detector
  `None` -> fail-closed `LocalTransportError`; permissive `lambda: False`
  fallback removed. Unix absence is not a gap (symlink is the link concept).
  No project `requires-python` change; `acquisition.py` untouched (its own
  permissive fallback is out of this slice's scope). Test
  `test_windows_without_junction_detector_fails_closed` monkeypatches the
  module-level `_JUNCTION_CHECK` (module-scoped source fact; no fake OS/Path
  global patch). Limitation stated: no real-junction qualification, deterministic
  fixture only.
- **W3 RESOLVED (wording):** docstrings state exact envelope identity comparison
  per call; frozen dataclasses are NOT immutable objects (a caller retaining the
  envelope can alter it, e.g. via `object.__setattr__`, and the comparison uses
  the altered values).
- **W4 RESOLVED (disclosure):** ancestor link checks are construction-time only;
  open-time lstat->fstat `samestat` identity is a limited guard; Windows
  `O_NOFOLLOW` is unavailable (flag value 0) � disclosed in docstring and inline
  comment.
- **W5 RESOLVED (wording):** reads are bounded SYNCHRONOUS `os.read` <= 65536;
  no responsiveness/latency guarantee; a slow disk can block the event loop during
  a read; `await asyncio.sleep(0)` between chunks only yields and checks
  cancellation � it is not async I/O.
- **W6 RESOLVED (disclosure):** caller is responsible for the filesystem backing
  each explicit path; mapped/network-backed mounts are never inspected online;
  "local" means explicitly injected local paths only, not proof of an offline
  filesystem.

### RED then GREEN (supported interpreter, safe_pytest, packaged src, offline guard)

- **RED** (pre-fix module restored from backup; fixed copy held in approved temp):
  both new tests fail � `test_windows_without_junction_detector_fails_closed`
  DID NOT RAISE (line 204); `test_ancestor_stat_failure_is_fixed_refusal_without_details`
  raw `OSError: private-canary-path-detail` (line 221). 2 failed, 21 deselected,
  exit 1, guard `[]`.
- **GREEN:** 101 passed (23 new + 78 existing unmodified), 1 pre-existing warning,
  exit 0, guard `[]`. No full-suite/cohort repeat, no H12 refreeze.
  Evidence: `evidence/provider-local-transport-receipt-20261214/w1w2-red-green.log`.

### Hashes (actual, post-correction, LF, no trailing whitespace)

- `src/nexus/providers/local_transport.py` = `nexus/providers/local_transport.py`:
  SHA256 `f4c14499ca09dd9840927abc0b54290287049886a65eebc86db5b05ccc005fbb`, 8831 bytes.
- `tests/test_provider_local_transport.py`: SHA256
  `715ca650bd73a3eb3788bcc67a17117765a0c53314afcf75cb8a360051a7eea9`, 15788 bytes.

Minimal diff: only the two authored files (source + mirror) and this receipt/evidence
append. No stage/commit; stash and parked native/probe-debug work untouched;
parallel reconciliation/runner docs (incl. externally modified
`docs/web-control-centre/CURRENT-STATUS.md`) untouched by this slice. The
membership-drift note above still holds and is not qualified.
