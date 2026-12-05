# Independent scoped wheel-preflight review

Verdict: **HOLD_CUSTODY_SNAPSHOT_BINDING**.

Reviewed baseline `710ffc59071a389827118699179aa5c241865c10` and frozen candidate:

- `scripts/management_compose_bundle.py` SHA256 `b232853a0717c034a49a91265515e604ef883d4bc955d14c789e663745a22b53`.
- `tests/test_management_compose_bundle.py` SHA256 `a88435aa2914ce5e8aebfacac50ff4e06aeb6080fafc63b23fc2ac2e3b5e88b4`.
- Producer replay source SHA256 `29eec927183e07a8caf2e20bbcd2fc369042f43b453fc07ec61bd71a54ab56de`.

## Blocking finding

`inspect_qualified_wheel`, lines 26–34, hashes `wheel.read_bytes()` but opens `ZipFile(wheel)` separately. A path replaced after hashing can supply different package/entry bytes while the return value attributes them to the original pinned wheel hash. The caller-controlled proof can match the replacement contents. This does not require breaking SHA256; it requires mutable input during inspection.

Independent deterministic reproduction: `test_adversarial.py::test_custody_hash_is_bound_to_inspected_bytes`. Two synthetic 95-member wheels contain different package bytes. Only the first wheel's hash is pinned. The ZipFile-open seam replaces it with the second wheel and supplies the second proof. Inspection incorrectly succeeds with the first hash and second package manifest. Fixture pin monkeypatch and seam injection are explicit; no actual retained/private wheel was read or modified.

This hash/reopen structure existed in the old generator. The newly extracted custody API and CLI expose an explicit custody PASS, so the scoped claim needs coherent snapshot binding before acceptance. Suggested smallest repair: open `zipfile.ZipFile(io.BytesIO(wheel_bytes))`. Parse/hash the same captured bytes; retain both population pins, the 95 generation hold and all existing oracles. Add a regression at this seam. No need to reopen unrelated runtime/UI work.

## Independent executions

Python: supported `F:/GitHub/nexus/.venv/Scripts/python.exe`, Python 3.12.10, `-B -P`. Harness `run_review.py`; runs use only owned review snapshots/temp/cache/logs and an audit guard rejecting sockets/process creation and writes outside the review directory. This guard is defensive Python auditing, not an OS sandbox. No application package import or private artifact access.

Commands: `python -B -P run_review.py baseline`, `candidate`, and `adversarial`.

| Population | Observed result | Pytest time | Guard |
|---|---|---|---|
| Baseline | 32 passed | 0.25s | [] |
| Candidate | 44 passed | 0.41s | [] |
| Additional adversarial | 10 passed, 1 failed | 0.22s | [] |

Exact collected node IDs, per-test outcomes, Python identity, elapsed harness times and snapshot hashes are retained in `baseline-results.json`, `candidate-results.json`, `adversarial-results.json`. Baseline snapshots were exported from the exact commit using Git and normalized to LF/UTF8-no-BOM; candidate snapshots preserve worktree bytes. All baseline tests remain present and pass; no weakened oracle found.

Initial harness setup runs each stopped with exit3/zero collected because pytest attempted to open its default Windows null log outside the owned directory. Those original results are preserved as `*-initial-harness-results.json`. The harness was repaired by directing pytest's log into its own directory, not relaxing the write guard. No target tests ran in those initial attempts. A first Git read needed command-local `safe.directory`; no global Git configuration changed.

Additional passing checks cover all remaining inspect-only forbidden creation options (including empty values), every missing required creation CLI option before input access, and rejection of 95 with an EF-shaped existing image before template reads or changes to an existing output sentinel.

## Static observations and boundaries

- Exact 95 pin is correct. No Docker/image allowlist, runtime package, manager, or UI edits are part of the reviewed source diff. Existing 93 manifest shape/compose hardening remain unchanged.
- 95 generation rejects after inspection but before template reads, directory creation or output writes; no 93-to-95 relabel found.
- Inspect-only branch accepts only wheel/artifact inputs, rejects bundle controls, emits custody-only status and explicit false image/installation qualification fields, and contains no write/process/network code.
- Unqualified hash rejects before proof read. Missing/changed/extra package proof and duplicate ZIP member checks fail closed. Malformed input may raise ordinary uncaught parsing exceptions rather than polished CLI errors; it does not earn PASS.
- Caller-supplied proof is local custody, not publisher authentication. No archive extraction is performed. Fixed full-wheel pins constrain arbitrary archive contents for stable inputs; resource exhaustion and external filesystem races are not an OS-isolated threat boundary.
- Producer `docs/web-control-centre/evidence/compose-wheel-preflight-v1/replay.py` was statically read only. It freezes producer source bytes, enforces `-B -P`, uses a no-socket/process/write/mutation audit guard, calls actual CLI `main` in process, compares input hashes before/after, and requires actual95 generation with the historical93 image to fail before output. Root resolution and scope wording are consistent. It does not build/run an image or grant installation authority.
- Parent reports actual retained93/95 CLI success with guard[]. Those runs and normalized95 proof construction remain **producer-attributed**, not independently replayed or accepted here. False image qualification fields mean this inspection grants no image authority, not revocation of historical93 evidence.

## Authority, decision and next action

Read AGENTS, handoff, goal, deployment specification and bounded approach-validation instructions. Private pinned directive/native authority recovery was prohibited in this review; no native-method certification is claimed. This is an independently scoped source/offline-test reviewer, not the producer reviewing itself.

Selected additional adversarial inspection over another unchanged broad suite because it tests the changed custody guarantee directly. It exposed a concrete input-binding defect while leaving the useful existing 32/44 test results intact. Actual token/cost telemetry and comparative efficiency are unavailable; no efficiency claim.

Do not count this review as `ACCEPT_SCOPED_WHEEL_PREFLIGHT` until snapshot binding is fixed and independently retested. Ordinary installation, protected handoff, latest native method/G00/G17, full regression, accessibility, image95 qualification and next image build remain separate/open. No Docker, VM, browser, desktop, network, private input, live state, deployment, publication, push, owner-worktree edit or subagent was used.
