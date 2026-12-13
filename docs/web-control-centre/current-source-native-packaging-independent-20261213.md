# Current-Source Native Packaging — Independent Review Receipt, 2026-12-13

Reviewer: independent subagent (review/replay only). Reviewed the additive native-builder
increment recorded in
[current-source-native-packaging-receipt-20261213.md](current-source-native-packaging-receipt-20261213.md)
at HEAD `945d80bc0ffd80de34d186d5368508f900b0f433`. **No stage, commit, push, server, container,
network, browser or live-credential action was performed.** Files owned by this review: this
document and `evidence/current-source-native-packaging-independent-20261213/` only.

## Verdict: DONE — no material defect

The additive builder, its 35-test population, the retained 28-test population, the replay helper
(code review only) and the read-only real-wheel checks all reproduce. Findings F1–F5 below are
low-severity/informational; none blocks the increment or confers deployment qualification.

## Reproduced (exact)

| Check | Result |
|---|---|
| Custody hashes (10 protected + 3 new + pins/service_packaging/pyproject) pre-review | 14/14 match `file-custody.json` |
| Custody hashes post-review | 14/14 unchanged; foreign auth-worktree edits preserved untouched |
| `safe_pytest.py --check-guard` | PASS (socketpair allowed; bind/connect/DNS/process blocked) |
| `safe_pytest.py tests/test_linux_server_package.py tests/test_linux_server_package_current.py -q` | **63/63 passed, exit 0**, `Offline guard blocked events: []`, one expected duplicate-member UserWarning |
| Collect-only split | 28 (retained v1) + 35 (new v2) = 63 |
| CLI smoke replication (synthetic fixture, port 8766, `c`×40 commit) | exit 0; `nexus-server_0.1.0+candidate.342eb06b270c_all.deb`, SHA `a4d109a1…5630` — **byte-equal to the receipt's disclosed SHA**; deterministic across fresh outputs; mismatched `--source-commit` → exit 1 `source_commit_proof_mismatch`, no output |
| Real 945 wheel (read-only, private temp, path withheld) | SHA `2b9d93a1…70ffe` confirmed; 113 unique members = 108 package + 5 dist-info, none other; freshly derived proof → `inspect_current_wheel` PASS (`package_count=108`, 5 console targets, management entry bound); wheel not in retained 93/95 pins; canonical validator packaging-mode PASS |
| Replay helper | `py_compile` + read-only import pass; **not executed** (container authority is separate) |

## Independent counterexamples (gaps not covered by the 35 producer tests)

All synthetic; all rejected fail-closed with **no output created**:

1. Proof with duplicate JSON keys → `proof_json_rejected`.
2. Proof containing `Infinity` → `proof_json_rejected` (parse_constant hook works).
3. Proof as a JSON list → `proof_json_rejected`.
4. Proof `entries` value non-string → `proof_entries_required`.
5. Wheel with an out-of-prefix extra member (`evil/…`) and an otherwise fully consistent v2 proof → rejected by the canonical validator (`candidate_wheel_content_rejected`), proving the two-layer chain catches prefix-foreign members even when the v2 proof is internally consistent.
6. Wheel with a traversal member name (`nexus/../…`) and consistent proof → `candidate_wheel_rejected`.

## Findings

- **F1 (low, version binding):** the candidate version digest covers purpose + wheel SHA +
  proof source commit + builder/maintainer bytes + port, but **not `proof_sha256` directly**.
  Two proofs over the same wheel differing only in unbound metadata yield the *same version*
  with *different package bytes* (manifest `proof_sha256` differs). Semantically-bound proof
  fields are fully determined by wheel+commit, so nothing is silently misrepresented; the
  receipt's own binding claim is accurate. Worth tightening if proof diversity is ever expected.
- **F2 (low, receipt accuracy):** the prior receipt attributes the default-mode
  `candidate_assets_mismatch` FAIL to in-progress UI edits. Measured cause on this Windows
  worktree: wheel `service_assets` members are **byte-equal to HEAD blobs**, while worktree
  copies differ only by CRLF checkout normalization (`match_current_assets` compares
  `service_assets` only; the in-progress edits are in `static/`/`bootstrap.py`). The FAIL
  conclusion and the packaging-mode PASS are unchanged; the stated cause is imprecise.
- **F3 (informational, coupling):** the builder transitively imports `nexus.management.bootstrap`
  (via unchanged `service_packaging`), which the parallel auth worker is actively editing.
  Current modified state is import-safe (proven by the 63-test run), but builder/test behaviour
  is coupled to uncommitted runtime edits until they land.
- **F4 (informational, TOCTOU scope):** wheel and proof are genuinely single-read (claimed
  property holds). Maintainer scripts are read twice (version digests vs control rendering) —
  a developer-machine-local window only, outside the claimed wheel/proof custody guarantee.
- **F5 (informational, unreachable guard):** `tar_members`' `unsafe_package_member` check is
  unreachable from `build_current` (all member names are controlled); defence-in-depth only.

## Proof-forgery posture (confirmed)

The v2 proof is explicitly self-reported custody, not attestation: `PROOF_SCOPE` text, manifest
`proof_scope`, and `publisher_authenticated/vpn_started/upgrades_qualified` all false; the
manifest records the measured `proof_sha256` and `package_count`. Malformed-proof shapes fail
closed (counterexamples above). The builder refuses retained 93/95 pin wheels even with a
well-formed v2 proof (producer test + real-wheel pin check).

## Gates not closed by this review (unchanged)

1. Installed container replay — separate authority; helper reviewed, not run.
2. Firsttimepassword auth pending → the 945-source candidate is **not deployable**; a fresh
   wheel/candidate is required once committed. No real-wheel candidate was rebuilt here.
3. Target/deployment qualification (Debian 12/13, apt/systemd, first-access journey) — separate.
4. Proof remains self-reported custody; no publisher authentication.

## Evidence

`evidence/current-source-native-packaging-independent-20261213/independent-checks.json` —
full command-level results, probe outputs, real-wheel read-only measurements, custody
pre/post hashes. Private wheel path withheld (referenced by SHA-256 only, consistent with the
prior receipt's disclosure policy).