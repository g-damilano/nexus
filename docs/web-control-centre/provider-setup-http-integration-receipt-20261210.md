# Receipt — provider-setup HTTP integration (slice R3, lane L36, 2026-12-10)

Basis: [remaining-slice-ledger-20261209.md §3 R3](remaining-slice-ledger-20261209.md) —
provider setup state machine driven through the existing management-server request
harness in **local test scope only**. Single-agent lane (BUILD); no independent-agent
review is claimed. Nothing committed, pushed or merged by this lane.

## HEAD chain

| HEAD | Role |
|---|---|
| `1702efa426ced44e7495190f6eae11c7081ba7d8` | basis |
| `4067e09b52dda0f3928d5cf0aa8f5d5083d67e41` | intermediate (docs-only vs basis); first RED/GREEN captures |
| `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` | L19 ND-05 fence committed; RED recaptured, GREEN/siblings re-captured |
| `bd19ecca56f1044a7053cac21899fc8b0398df7c` | final / evidence seal; GREEN + both siblings re-run here |

Between `716aacb4` and `bd19ecca` only L38 (provider-settings integration) and L40
(legacy-path separation) landed; no file in the oracle import graph was touched — all
dependency blob hashes verified identical between the working tree and `bd19ecca`
(see sealed `mirror-hashes.txt`).

## Deliverable and source-of-truth status

- **New file (deliverable):** `tests/test_provider_setup_http_integration.py` — 6 oracle
  nodes, blob `1ab559aee8544579f5a29421641a04931e060535`, left untracked for the
  orchestrator to replay against fresh HEAD.
- **No source change was needed.** `src/nexus/management/provider_setup.py` and its
  mirror `nexus/management/provider_setup.py` were never modified by this lane; both
  hash to `8af801166a7e3875771020bdba9907173aea0a8f`, git-clean vs HEAD, last commit
  touching either `d7825bd4`. Mirror equality is verified, not produced; no mirror
  hashes-for-change were created. No changes were invented.

## Oracle node ids (frozen)

1. `test_credentials_and_sample_through_harness_reach_pending_request_state`
2. `test_cancel_through_harness_fences_late_success_without_promotion`
3. `test_stale_revision_after_completion_is_rejected_fail_closed`
4. `test_other_owner_cannot_consume_first_owner_draft_through_harness`
5. `test_unclean_sample_result_never_promotes_to_verified`
6. `test_verifier_exception_never_promotes_to_verified`

Oracle coverage vs the frozen requirements: (a) node 1 — setup request through harness
reaches pending-request state; (b) node 2 — cancel fences late success; (c) node 3 —
stale revision after completion rejected fail-closed `provider_setup_changed` (409);
(d) node 4 — owner isolation, other owner cannot consume; (e) nodes 5–6 — unclean
outcome and verifier exception never promote to verified.

## Mandated test command

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE PATH>
```

Transcripts captured via `cmd /c "... > out.txt 2>&1"` + `$LASTEXITCODE` (PowerShell
`*>` yields UTF-16LE; `%ERRORLEVEL%` expands pre-run). Full verbatim transcripts are
sealed in the evidence dir; the lines below are quoted verbatim from them.

## RED (captured before any source change)

Run at HEAD `716aacb4` with the oracle in its genuine pre-fix bootstrap-mode form
(see Disclosure 1). Sealed: `red-transcript.txt`.

- Exit code: **1**
- Result line: `5 failed, 1 passed in 1.02s`
- Failure mode: all five failures are genuine test failures —
  `AssertionError: Invalid, used or expired token...` with `assert 401 == 200` at
  `Session.login`; **not** collection errors. Node 4 (owner isolation) passed in RED.
- Guard lines verbatim:
  - `Packaged imports: <repo>/src/nexus; offline guard active`
  - `Offline guard blocked events: []`
- An earlier identical RED (`5 failed, 1 passed in 1.11s`, exit 1) was captured twice at
  HEAD `4067e09b` before the oracle edits; superseded by the recapture above.

## GREEN

Run at HEAD `bd19ecca` with the final admin-mode oracle (blob `1ab559ae...`).
Sealed: `green-transcript.txt`.

- Exit code: **0**
- Result line: `6 passed in 1.65s`
- Guard lines verbatim:
  - `Packaged imports: <repo>/src/nexus; offline guard active`
  - `Offline guard blocked events: []`
- Intermediate GREEN at `716aacb4`: `6 passed in 1.81s`, exit **0** (same guard state).

## Sibling replays (unchanged populations, at HEAD `bd19ecca`)

| Population | Result | Exit code | Sealed transcript |
|---|---|---|---|
| `tests/test_provider_setup.py` | `32 passed in 1.27s` | **0** | `sibling-provider-setup-transcript.txt` |
| `tests/test_provider_setup_obligations.py` | `23 passed in 0.99s` | **0** | `sibling-provider-setup-obligations-transcript.txt` |

Both transcripts carry the two guard lines verbatim with `Offline guard blocked events: []`.
Intermediate results at `716aacb4` (`32 passed in 1.52s` / `23 passed in 1.12s`, both
exit 0) matched.

## Sealed evidence — `docs/web-control-centre/evidence/provider-setup-http-20261210/`

`MANIFEST.sha256` (SHA-256, lowercase) over every sealed file:

```
14062e089d860a067c3e84ef03d7a4b2ca6f6f13e832ca4ba937f983a026a855  green-transcript.txt
9568ea6f354121f44265da97ef02cb0d60ee57d0dcdb7ac2234d820d2e49b91c  mirror-hashes.txt
8b28e90856b1e5608fa3d0534912e2fdf227647035effb5fc5fb28a2302ddd79  red-transcript.txt
6890a5353685288b189abf2fb7dc778be82d47c966b9cd60198f8c94d0f0d98a  run-log.md
118d20c2b1b7305074b5d41b225898026ae8e81fe73f7cc2b62bb057cbc77f77  sibling-provider-setup-obligations-transcript.txt
7081e2e90d838bc802f63957ee721d5f6bf5f27a9d1bd10dd4ce0fa4cf36e4fc  sibling-provider-setup-transcript.txt
```

## Disclosures

1. **RED recapture mechanics.** RED was captured before any source change, and the
   source was never changed. To keep the whole evidence chain against a single late
   HEAD, the oracle was temporarily reverted to its pre-fix bootstrap-mode form at
   `716aacb4`, run, and restored byte-identical (blob `1ab559ae...` verified in both
   directions). The sealed RED transcript therefore reflects the genuine pre-fix state.
2. **Test-side harness adjustment (not a source gap).** The initial oracle constructed
   the harness via `Requests(prepare_state(tmp_path), ...)` (bootstrap/token mode); the
   harness default token mode returned HTTP 401 at `Session.login`. The fix was applied
   to the oracle only: five constructions switched to `admin_browser(tmp_path)` /
   `admin_browser(tmp_path, factory=factory)`. No source file changed; nothing invented.
3. **Credentials.** Synthetic values only (`"synthetic-provider-user"`,
   `"synthetic-provider-password"`, synthetic admin password). No credential literals
   were encountered anywhere in the run; no wrong-password lockout probe was issued.
4. **Write boundary respected.** Created: the oracle test file, the evidence dir
   (6 files + manifest). Modified: nothing else. `CURRENT-STATUS.md` and
   `UX-ACCEPTANCE-REGISTER-v1.json` untouched. Other lanes' in-flight files
   (`server.py` pair, `test_management_server.py`, qualification-fence pair,
   `test_server_qualification_fence.py`, L33/L35 script+test pairs,
   `test_managed_credential_profiles.py`) and all sealed evidence dirs of other lanes
   untouched.
5. **No commit/push/merge.** The deliverable remains an untracked working-tree file
   for the orchestrator; it is self-contained (imports only repo modules and
   `tests/provider_setup_fixtures.py`) and reproducible with the mandated command.

## HOLD restatements

- **HOLD — no live routing:** this slice exercised the state machine over the local
  test harness only. No live routing change, no live gateway, no traffic touched.
- **HOLD — no live verifier:** sample testing used the synthetic fixture verifier;
  no external provider verification, no PIA catalogue interaction.
- **HOLD — no deployment/live gates qualified:** no host provisioning, no Docker
  operations, no network beyond the loopback/mocked test server, no release steps.

## Fixture-evidence qualification statement (§4-style)

The evidence in this receipt qualifies **no live gate**. All results derive from
synthetic fixtures (mocked provider factory, loopback test server) executed under the
offline guard; passing them demonstrates only that the provider-setup HTTP surface
behaves as the frozen oracle requires in local test scope. Live routing, live
verification and deployment acceptance remain separately gated and unqualified.