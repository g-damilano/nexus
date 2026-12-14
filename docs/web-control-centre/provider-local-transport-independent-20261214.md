# Provider local-transport independent validation — 2026-12-14

Independent subagent validation of the producer slice `provider-local-transport-receipt-20261214.md`
at HEAD `0ca1637ca510d0dfc1c8d67ebe8ffbed7e272879`. This validation created only this document and
`evidence/provider-local-transport-independent-20261214/`. No source, test, old-record, status or
register edits; no staging/commit; no network, Docker, SSH, browser; no real provider files or
credentials; only owned synthetic temp fixtures. Driver and acquisition code were not modified and
were not re-qualified beyond this scoped surface.

## Verdict

**PASS_SCOPED** — with the mandatory wording corrections in §6 required before any staging, merge,
default wiring or enablement step (this validation holds no authority to edit source itself).
Functional behavior verified; the defects found are contract-wording inaccuracies plus one narrow
robustness inconsistency, none of which break the inert-scope safety contract because downstream
`InactiveAcquisition` remains authoritative.

## 1. Subject identity and mirror state (verified, not assumed)

| Path | SHA256 | Bytes | State |
|---|---|---|---|
| `src/nexus/providers/local_transport.py` | `81b20ffe3b95ae744342defbbbabf064331a55cc54526ad8645a814ec7f99757` | 6557 | new, untracked |
| `nexus/providers/local_transport.py` | same (byte-equal mirror) | 6557 | new, untracked |
| `tests/test_provider_local_transport.py` | `05bf2307a3eab1e29ea7c1188a71ba55e8c49cd26dcbf7ad5d30d1c1a2b900b2` | 14032 | new, untracked |

All hashes match the producer receipt exactly. The other provider modules are byte-equal between
`src/nexus/providers` and `nexus/providers` and unmodified per `git status` (no ` M ` entries under
`src/`, `nexus/`, `tests/`): `acquisition.py` `4109ca30…eaa85`, `library.py` `7cc1d04a…8e505`,
`public_data.py` `ff1ff5a0…bbb1`, `__init__.py` `192b864c…b2f4`. The new pair is the only addition
to the package trees. `nexus/providers/__init__.py` does not import `local_transport`, and no module
under `src/nexus` imports it (probe P8) — inert, no default wiring.

Working-tree note: `docs/web-control-centre/CURRENT-STATUS.md` is modified and
`requirement-reconciliation-20261214.md` is untracked by the **parallel reconciliation lane**; this
validation did not touch them. `stash@{0}` (parked native/probe WIP) and the 22 parked
native-replace files are untouched.

## 2. Scoped replay — 99P once, supported interpreter

Command: `J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py
tests/test_provider_local_transport.py tests/test_provider_inactive_acquisition.py -o addopts=
-q -ra --tb=short` (Python 3.12.10). Result: **99 passed** (21 new + 78 unmodified existing),
1 pre-existing warning (zipfile duplicate-name from the existing suite), `Offline guard blocked
events: []`, EXIT=0. Full log: `evidence/provider-local-transport-independent-20261214/
scoped-99p-independent-run.log` (SHA256 `5db1cb32…158114`). Matches the producer's log. No full
suite, no cohort repeat, no H12 oracle re-freeze was run.

**RED reclassification (no false functional RED claim):** the producer's RED step renamed the module
away and observed a collection `ImportError` (exit 2). That is a missing-module import failure, not
a discriminating safety oracle — it cannot distinguish a subtly unsafe but importable implementation.
It was not reproduced here (reproduction would require a source rename). Functional confidence rests
on the GREEN replay plus the independent probes below, not on the RED.

## 3. Independent probes (11/11, guard blocked `[]`, EXIT=0)

Script `evidence/provider-local-transport-independent-20261214/independent-probes.py`
(SHA256 `93e2570e…cde639`), run under its own audit guard mirroring `safe_pytest.py`
(narrow asyncio loopback allowance; application bind/connect/DNS/process blocked): log
`independent-probes-run.log` (SHA256 `39678c21…3378`). Synthetic temp fixtures only.

- **P1 platform**: 3.12.10/nt; `Path.is_junction` present (junction gate active on the supported
  interpreter); `os.O_NOFOLLOW` absent on Windows (getattr→0), so open-time final-component symlink
  protection is Unix-only here.
- **P2 declared+1 bound** (transport level, counting `os.read`): file exactly `declared` → 100 bytes
  streamed; `declared+1` → 101 streamed; `declared+10` → **101 streamed and 101 OS bytes read** —
  the reader never slurps beyond `declared+1`; FD parity 1:1 in all three.
- **P3 release_chunks cancellation**: cancel-before-open → `AcquisitionError("cancelled")`, 0 opens;
  cancel-mid-stream → cancelled, 1 open / 1 close, first chunk ≤ 65536.
- **P4 refusal invariance**: relative/UNC/device/traversal-directory/integer/bytes/directory inputs
  all refused with empty message and repr — no path, filename or OS text; `str(LocalTransportError())==''`.
- **P5 stat-OSError escape (observation)**: with `Path.is_symlink` raising `OSError`, the constructor
  lets a raw `PermissionError` (path-bearing message) escape instead of `LocalTransportError`. See §5–§6.
- **P6 samestat semantics**: Windows `samestat` is the C builtin ("Test whether two stat buffers
  reference the same file"); empirically True for stat tuples differing **only** in `st_nlink` —
  confirming no post-open nlink recheck (see §5).
- **P7 end-to-end integration** (the required real-consumer check, not a reader unittest): own
  synthetic collection + generated ZIP → `LocalFileTransport` → `InactiveAcquisition`:
  `sample()` returns the exact profile bytes; `download()` descriptor `manifest_sha256` matches the
  release; `publish()` + `read_candidate()` pass; READY marker inert (`applied=false`,
  `runtime_applied=false`, `live_verification="not_run"`, `profiles_imported=false`); OWNERSHIP
  present; transport FD parity 2 opens / 2 closes; source tree and archive byte-identical before/after.
- **P8 inertness**: no `src/nexus` module imports `local_transport` besides the module itself.

Binding-before-open was verified both by inspection (`sample_chunks`/`release_chunks` perform type and
exact-equality checks against the bound envelopes before returning the stream; `_stream` checks
`cancelled`, declared type/range and `_regular` before `os.open`) and by the suite's
`calls["open"] == []` assertions plus P2/P3 open-count spies.

## 4. Downstream authority confirmed

The suite's oracle cases (truncated→`release_invalid`, wrong_hash→`release_invalid`,
grown→`archive_limit`, post-binding identity change→`release_invalid`, guard failure leaves no open
descriptor) all replayed green. P2 shows a grown source is bounded at `declared+1` bytes at the
reader, so the downstream `_stream` size cap (`total > size` → `archive_limit`) fails closed rather
than the reader streaming unbounded data. Hash, size, public-profile, ZIP and readback authority
remains with `InactiveAcquisition`/`read_candidate`; the transport asserts no trust.

## 5. Source-review concern evaluation (each checked against code + probes)

1. **Ancestor links checked only at constructor, not at stream open** — confirmed by inspection. At
   open: `_regular` lstat, `O_NOFOLLOW` (0 on Windows, P1) and `samestat(lstat, fstat)`. An ancestor
   replaced by symlink/junction between bind and stream would be traversed at open. Containment:
   downstream hash/size oracle — substituted content → `release_invalid`; identical content → benign.
   The receipt's "obvious TOCTOU … does NOT claim general root-filesystem security" disclosure is
   honest; the module docstring's "reject obvious symlink/junction replacement" is acceptable only
   with the Windows `O_NOFOLLOW=0` caveat recorded (wording note W4).
2. **No final nlink recheck** — confirmed; P6 proves `samestat` ignores `st_nlink`. A file gaining
   hard links after open cannot alter bytes read through the bound FD; downstream hash is
   authoritative. Accepted limitation, no correction required beyond honest disclosure (already present).
3. **"Source immutable" vs plain attributes** — envelopes are `@dataclass(frozen=True)` (verified in
   `acquisition.py`); binding equality is exact dataclass equality. The transport object itself is
   not frozen/slated, but nothing in the module reassigns the bound attributes and the downstream
   oracle is authoritative. Wording note W3: "bound immutably" refers to envelope identity binding,
   not object immutability.
4. **`_absolute_local` OSError path-leak potential** — confirmed by P5: ancestor stat failures escape
   as raw OS errors (path-bearing) while `_regular` wraps `OSError`→`LocalTransportError`. The
   receipt's unqualified "Any refusal raises `LocalTransportError` (never paths … or OS error text)"
   is therefore inaccurate for stat-derived errors. Severity low (caller-supplied paths, inert
   module, no live wiring), but it is an internal inconsistency — correction W1 below.
5. **Python 3.11 junction degradation** — `requires-python >= 3.11` (pyproject), `Path.is_junction`
   added in 3.12; on 3.11 `getattr(node, "is_junction", lambda: False)()` silently returns False and
   unknown junctions pass the constructor gate. Same pattern exists in the pre-existing
   `acquisition._directory`, so this is repo-consistent, not a new regression; on the supported 3.12
   interpreter the gate is active (P1). Correction W2 (disclose or floor at 3.12 for this module).
   **Junction qualification note:** the suite's junction tests are deterministic `is_junction`
   simulations (repo precedent); no real junction was created. Platform-limited simulation only —
   not actual junction qualification.
6. **"Event loop stays responsive" (module docstring lines 12–14)** — overstatement: each `os.read`
   is synchronous; a slow local disk delays one chunk (≤65536 bytes). The receipt's limitations
   section states this correctly ("no async file I/O claim"); the docstring does not. Correction W5.
7. **"local" naming vs network-mapped filesystems** — the module performs no lookup from provider ids,
   env, URLs or network (verified: no such code path; P8), but a Windows drive letter or Unix mount
   can be network-backed (SMB/NFS). The module cannot prove the resolved filesystem is local.
   Correction W6: state explicit caller trust — no network lookup is performed by the module, but
   whether the supplied path resolves to a network-backed filesystem is the caller's responsibility;
   do not silently promise an offline filesystem.

## 6. Mandatory wording corrections (before any stage/merge/enablement; producer's next slice)

- **W1**: wrap ancestor stat `OSError` in `_absolute_local` to `LocalTransportError`, or qualify the
  receipt/docstring claim that *any* refusal is content-free.
- **W2**: disclose that on Python 3.11 the junction gate silently degrades to permissive
  (`is_junction` absent), or floor this module at 3.12.
- **W3**: clarify "bound immutably" = exact envelope identity binding (frozen dataclasses), not
  transport-object immutability.
- **W4**: note that on Windows `O_NOFOLLOW=0`, so open-time protection is identity-based
  (`lstat`/`fstat` `samestat`) only; ancestor-link protection is constructor-time.
- **W5**: align docstring lines 12–14 with the receipt: bounded synchronous chunk reads (≤65536 B);
  a slow disk delays one chunk; no async-I/O or responsiveness guarantee.
- **W6**: add the explicit caller-trust note that "local" describes caller-supplied paths only; no
  network lookup is performed, and network-backed mounts remain the caller's responsibility.

None of W1–W6 changes runtime behavior of the inert module; they are contract-accuracy corrections.
No future contract implementation, publish, or live-enablement is implied or authorized here.

## 7. Held drift and scope boundaries

- The new tracked package member (and mirror) necessarily drifts the frozen 94-member composition
  inventory (`test_all_94_composed_package_members_and_mirrors_are_closed`). That drift is the
  already-held consequence of the authorization; the test was not run here and no H12 oracle
  re-freeze was performed — expected inventory drift stands as held.
- Held and untouched: default acquisition enablement, production origin/signature/distribution, UI
  held-mode changes, catalogue rights, live verification, deployment, register edits. The producer's
  "DONE — real consumer integration with evidence" stands at slice level only; full provider
  onboarding, deployment and live qualification remain separately held.

## 8. Evidence inventory (this validation)

- `docs/web-control-centre/provider-local-transport-independent-20261214.md` (this receipt)
- `evidence/provider-local-transport-independent-20261214/artifacts.json` (hashes/commands/verdict)
- `evidence/provider-local-transport-independent-20261214/scoped-99p-independent-run.log`
  (SHA256 `5db1cb32f3d5a239fd7f522b1ec93e4407cabc4d5a06923b0d749cfc0f158114`)
- `evidence/provider-local-transport-independent-20261214/independent-probes.py`
  (SHA256 `93e2570e3d610df3e0cecdcfc146d420cfe4dd381f1c67fecb07296a83cde639`)
- `evidence/provider-local-transport-independent-20261214/independent-probes-run.log`
  (SHA256 `39678c214a9673c421571a47f22e2fd223f7784f88cea899af220fbfc7f33378`)

**Status: PASS_SCOPED — 99P replayed once (21 new + 78 existing, guard `[]`, EXIT=0) + 11/11
independent probes (guard `[]`, EXIT=0); subject hashes and mirror equality verified; integration
sample→download→publish→readback verified through the real consumer with inert markers and untouched
sources; six wording corrections (W1–W6) required before any stage/merge/enablement.**
