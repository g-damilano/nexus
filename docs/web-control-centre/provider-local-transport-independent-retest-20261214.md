# Provider local-transport independent RETEST — correction v2 (W1–W6) — 2026-12-14

Independent retest of the producer's correction v2 appended to
`provider-local-transport-receipt-20261214.md` §"Correction v2", at unchanged HEAD
`0ca1637ca510d0dfc1c8d67ebe8ffbed7e272879` (the slice is identified by the post-correction file
hashes; the three files remain untracked). This validation created only this document and
`evidence/provider-local-transport-independent-retest-20261214/`. No source, test, old-record,
status or register edits; no staging/commit; no network, browser, Docker, SSH; no real provider
files or credentials; owned synthetic temp fixtures only. Full platform re-evaluation and
constructor-workflow re-audit were not required and were not performed.

## Verdict

**PASS_SCOPED_SOURCE_ONLY** — W1 and W2 are genuinely fixed and discriminatingly tested; W3–W6
wording corrections are present in the actual source. Slice-level source quality only: no default
wiring, no enablement, no downstream qualification of the composed package, no live authority.

## 1. Subject identity (computed, not transcribed)

| Path | SHA256 | Bytes | State |
|---|---|---|---|
| `src/nexus/providers/local_transport.py` | `f4c14499ca09dd9840927abc0b54290287049886a65eebc86db5b05ccc005fbb` | 8831 | untracked, matches slice |
| `nexus/providers/local_transport.py` | same, byte-equal | 8831 | untracked, mirror equal |
| `tests/test_provider_local_transport.py` | `715ca650bd73a3eb3788bcc67a17117765a0c53314afcf75cb8a360051a7eea9` | 15788 | untracked, 23 tests |

All match the producer receipt's v2 hashes exactly. Unchanged and re-verified byte-identical to the
prior slice: `acquisition.py` `4109ca30…eaa85`, `library.py` `7cc1d04a…8e505`, `public_data.py`
`ff1ff5a0…bbb1`, `__init__.py` `192b864c…ab2f4`; all four `nexus/providers` mirrors equal their
`src` counterparts (machine-asserted), and the seven static mirrors are untouched per `git status`
(no modified entries under `src/`, `nexus/`, `tests/`). `tests/test_provider_inactive_acquisition.py`
(`d7e525e3…f917`) unmodified. Inertness re-confirmed: no `src/nexus` module imports `local_transport`
(grep: no matches); `requires-python` still `>=3.11` — **no floor change**, W2 handled by capability
seam, not by raising the package floor.

## 2. Fresh scoped replay — 101P once, supported interpreter

`J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py
tests/test_provider_local_transport.py tests/test_provider_inactive_acquisition.py -o addopts=
-q -ra --tb=short` (Python 3.12.10): **101 passed** (23 new + 78 unmodified existing), 1
pre-existing warning (zipfile duplicate-name, existing suite), `Offline guard blocked events: []`,
EXIT=0. Log: `evidence/.../scoped-101p-independent-run.log` (`3af5b97f…b14fd`). No full suite, no
cohort repeat, no H12 refreeze. This single run covers the unchanged end-to-end/downstream
proofs (byte-exact profile, matching descriptor, inert READY markers, FD parity, untouched
sources, oracle reasons) through the corrected module — the v1 probe suite was therefore not
rerun (see §4).

## 3. Fresh W1/W2 probes (4/4, guard `[]`, EXIT=0)

Script `evidence/.../w1w2-retest-probes.py` (`9f570e0d…6896`), log `w1w2-retest-probes-run.log`
(`4451515c…4f6ace`). These are **fresh targeted probes, not the frozen v1 oracles**; all probes are
synchronous, so the guard blocks all network/exec events with zero allowances. Synthetic fixtures
via the suite's own `local_fixture` helper; owned temp only.

- **R1 (W1 — ancestor stat failure → fixed refusal):** with `Path.is_symlink` raising
  `OSError("private-canary-path-detail")`, the constructor raises `LocalTransportError`:
  not an `OSError` subclass; `str(exc)==""`; str+repr contain neither the canary, the filename nor
  the temp path; `raise ... from None` verified (`__suppress_context__=True`, no context chain).
  **This is the adapted expectation for the v1 P5 observation** (raw path-bearing `PermissionError`
  escape): now a fixed, content-free refusal. The module's `_link_free` wraps `OSError` in
  `LocalTransportError from None` (source line 82–83); `_regular` and open/read paths wrap likewise.
- **R2 (W2 — Windows capability seam fails closed, discriminating):** with the module-level
  `_JUNCTION_CHECK` set to `None` on `os.name=="nt"`, both `_link_free` and the constructor refuse
  with content-free `LocalTransportError` — and the positive control shows the same inputs are
  accepted with the detector present, so the probe discriminates the seam rather than merely
  observing refusal. Source fact captured at import (`_JUNCTION_CHECK = getattr(Path,
  "is_junction", None)`, line 55); fail-closed branch lines 75–76.
- **R3 (W2 — POSIX absence is not a gap):** simulating `os.name=="posix"` with `_JUNCTION_CHECK`
  `None`, a regular node is **not** refused (symlink remains the link concept), and a symlink node
  still refuses. The permissive `lambda: False` fallback that v1 had is gone; POSIX behavior is
  correct by construction, not by silent fallback.
- **Capability-seam hygiene:** the W2 test (`test_windows_without_junction_detector_fails_closed`)
  monkeypatches the module attribute `_JUNCTION_CHECK` only — no fake OS global, no patched
  `Path.is_junction`, no `os.name` spoofing; the W1 test patches `Path.is_symlink` (deterministic
  simulation, repo precedent) and restores it. Both assert content-freedom of the refusal.

## 4. v1 probe non-rerun rationale

The v1 suite's only affected observation was P5 (raw `PermissionError` escaping `_absolute_local`),
whose expectation W1 changes. R1 above is the adapted fresh probe; every other v1 probe targets
behavior that the correction did not touch (bounded reads, cancellation, refusal invariance,
samestat semantics, end-to-end, inertness), and the 101P replay covers those paths through the
real consumer with the corrected module. No frozen oracle was rerun against changed code.

## 5. RED discrimination

The original v1 RED (module renamed away → collection `ImportError`) remains non-discriminating.
The producer's v2 RED (`w1w2-red-green.log`, `2e84c785…c91`) restores the pre-fix module and shows
the two new tests failing against **actual code**: `test_windows_without_junction_detector_fails_closed`
DID NOT RAISE, and `test_ancestor_stat_failure_is_fixed_refusal_without_details` surfaces the raw
`OSError("private-canary-path-detail")` — 2 failed / 21 deselected, exit 1, guard `[]`. That is a
discriminating safety oracle for W1/W2 (it fails on the unsafe-but-importable old behavior). The
GREEN leg (101 passed) matches my independent replay.

## 6. Wording corrections verified in actual source

- **W3** (lines 6–9, 130–131): docstrings state exact per-call envelope identity comparison and
  that frozen dataclasses are **not** immutable objects (a caller retaining the envelope can alter
  it, e.g. via `object.__setattr__`). Binding is trusted-caller exact identity; no security-grade
  immutability claim. Per the retest guidance, no author-injected immutability enforcement against
  an `object.__setattr__` attack outside the trusted boundary is required; the frozen-identity
  envelopes plus the downstream oracle are the correct contract here.
- **W4** (lines 24–28, 132–134, 176–177): ancestor checks construction-time; open-time lstat→fstat
  `samestat` is a limited identity guard; Windows `O_NOFOLLOW` unavailable (flag 0) stated
  explicitly; no general root-filesystem-security claim.
- **W5** (lines 17–22): bounded SYNCHRONOUS `os.read` ≤ 65536; no responsiveness/latency guarantee;
  slow disk can block the event loop during one read; `sleep(0)` only yields and checks cancellation.
- **W6** (lines 9–15): "local" means explicitly injected local paths only, not proof of an offline
  filesystem; mapped/network-backed mounts are the caller's responsibility, never inspected online;
  no lookup from provider ids, environment, URLs or network.

## 7. Held drift and preserved state

- The 94-member composition inventory drift from the new package member remains **held** (expected
  consequence of the authorization); the inventory test was not run and no H12 refreeze occurred.
- `stash@{0}` and the parked native-replace/option-b files untouched. The parallel lane's
  `CURRENT-STATUS.md` modification and reconciliation/runner-contract documents untouched.
- This retest created only: `docs/web-control-centre/provider-local-transport-independent-retest-20261214.md`
  and `docs/web-control-centre/evidence/provider-local-transport-independent-retest-20261214/`
  (artifacts.json, run log, probe script, probe log).

**Status: PASS_SCOPED_SOURCE_ONLY** — hashes/mirror equality machine-verified; 101P replayed once
(23 new + 78 existing, guard `[]`, EXIT=0); 4/4 fresh W1/W2 probes discriminating (guard `[]`,
EXIT=0); v2 RED discriminating; W1–W6 confirmed in source; inert, unwired, no floor change.
Enablement, composed-package qualification, deployment and live authority remain separately held.