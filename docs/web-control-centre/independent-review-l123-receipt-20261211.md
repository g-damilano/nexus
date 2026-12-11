# Independent review L123 — server-install contract receipt (S3, 2026-12-10)

Lane: VALIDATE lane L123. Independent soundness review (single reviewer). Not the
committer; orchestrator is sole committer. No commits, pushes, register edits,
test runs, docker, network or container contact performed. Findings are
advisory to the orchestrator.

Subject: `docs/web-control-centre/server-install-contract-receipt-20261210.md`
(BUILD lane L33, slice S3) + evidence dir
`docs/web-control-centre/evidence/server-install-contract-20261210/` (4 files,
all enumerated and read).

HEAD pinned by this review: `a27df84f48e848d8d344661fd0c685cf7279f913`
(branch `feature/web-control-centre-v01`). Subject landed in commit
`a6009c086392bbf070fa488aa1a401670e03e634` (2026-12-10 06:31 +0100, 7 files,
+1200).

Evidence of this review:
`docs/web-control-centre/evidence/independent-review-l123-20261211/`
(`head-pin-and-custody.txt`, `claim-backing-verification.txt`, `hygiene-scan.txt`).

## Per-question verdicts

| # | Question | Verdict |
|---|---|---|
| 1 | Claim backing | **SOUND** — every substantive claim verified against cited evidence or HEAD source; zero unsupported claims |
| 2 | Source verification | **SOUND** — described contract/wiring exists as stated at HEAD; check-target files byte-unchanged since landing; post-landing management-server drift classified as evolution, not contradiction |
| 3 | No-closure framing | **SOUND** — no register change, gate closure or acceptance by inference claimed; ND-06 explicitly stays HOLD; replay exclusion recorded as not-run, not pass |
| 4 | Hygiene + custody | **SOUND** — all 6 blob SHAs match re-derivation exactly; byte-identity landing..HEAD; credential scan clean (all hash-like content = verified git SHAs) |

## Q1 — Claim-backing table

| Claim (receipt) | Verification | Result |
|---|---|---|
| Scope: static checker over `scripts/server-install-v1/` vs `service-contract.json` + `package_linux_server.py`; no live/docker/network | Checker imports limited to `json`, `re`, `pathlib.Path`; banned-substring grep zero matches at HEAD; all target files exist | Supported |
| 6 deliverable blob hashes | `git hash-object` re-derived all 6 — exact match | Supported |
| RED: ModuleNotFoundError, exit 2, guard line, checker intact 31516 bytes | `red-module-missing.txt` shows all; current checker file is 31516 bytes | Supported |
| GREEN oracle: 8 passed in 0.07s, exit 0 | `green-oracle.txt` shows it; oracle test file has exactly 8 `def test_*` | Supported |
| Sibling table 28/3/7/30 passed, all exit 0; total 68 | `green-siblings.txt` four blocks match row-for-row; 28+3+7+30=68 | Supported |
| Guard line + empty blocked-events in every run | Present in all 5 captured runs | Supported |
| Direct run: exit 0, 11 named checks satisfied, findings with needles | `findings.json` = 11 entries all "satisfied" with needles; checker defines exactly those 11 names (1:1) | Supported (static verification; re-run not performed per L123 boundary) |
| Findings summary: 0 violations, 0 unknowns, 11 satisfied; two checker-side bugs fixed, not install-script gaps | Consistent with findings.json and oracle-discipline narrative; honest RED-before-fix recorded | Supported |
| Determinism: imports limited; banned-substring grep zero | Re-ran the grep statically at HEAD: zero matches | Supported |
| Mirror equality 6/6 byte-identical | Independently re-verified at HEAD via hash comparison: 6/6 identical | Supported |
| ND-06 HOLD stays; replay script not-run with reason | Stated as limits, no closure claimed | Supported |
| HEAD chain a494b45a → d354dfe7 → aa88638a; two orchestrator moves | All three commits exist, are ancestors of review HEAD, ordering consistent | Supported |

Unsupported claims: **none**.

## Q2 — Source verification (read-only spot-checks at HEAD)

Every findings.json needle was checked against the actual source files; all
present as stated (full list in evidence `claim-backing-verification.txt`):
sysusers identity + getent guard (preinst), UMask=0077 / StateDirectoryMode=0700
(unit), SocketMode=0660 / SocketGroup (socket), `default_helper_enabled:false`
(contract), `{"version":1,"enabled":false}` (probe policy), builder keys
`usr/lib/sysusers.d/nexus.conf` / `usr/lib/systemd/system/nexus-management.service`
with 0o644 (packaging), `pip --isolated --no-index --no-deps --ignore-installed`
and `systemctl enable --now` (postinst), `env -i ... systemctl stop/disable`
(prerm), helper `UNIT`/`PORT = 8765`/bootstrap-token message (status helper).

Drift since landing `a6009c08..HEAD`:
- Contract-check target set (`service_assets/` both mirrors, `scripts/server-install-v1/`,
  `scripts/package_linux_server.py`): **byte-unchanged** → all receipt findings remain
  valid at review HEAD. No contradiction.
- Changed files: `src/nexus/management/{provider_settings_integration.py, server.py,
  status_projection.py, static/index.html}` + `nexus/management` mirror — management-server
  work landed after the receipt. **Classified: post-landing evolution**, outside the
  receipt's qualified scope; does not invalidate any claim.

## Q3 — No-closure framing

The receipt claims no register change, no gate closure, no acceptance. It states
"ND-06 live gate stays HOLD", explicitly refuses fixture evidence as HOLD
substitute, and records the container replay script as not-run with reason.
Landing commit message is consistent ("ND-06 stays HOLD"). No closure-by-inference
anywhere. **SOUND.**

## Q4 — Hygiene + custody

- Custody: all 7 subject files entered history in exactly one commit (`a6009c08`);
  `git diff --stat a6009c08..HEAD` over receipt+checker+oracle+evidence is empty;
  all 6 blob SHAs match the receipt table exactly.
- Credential scan (receipt + 4 evidence files): 8 high-entropy runs in the receipt,
  all classified as git object identifiers (2 commit SHAs, 6 blob SHAs) — verified
  real, not echoed. Evidence dir: zero high-entropy runs; only "passwd"/"token"
  keyword hits are quoted install-script/helper lines (getent guard, bootstrap-token
  path reference), not credential material. **Clean.**

## Boundary confirmation

This lane wrote exactly two paths:
1. `docs/web-control-centre/independent-review-l123-receipt-20261211.md` (this file)
2. `docs/web-control-centre/evidence/independent-review-l123-20261211/` (3 files)

Nothing else touched: no source/test/doc edits, no CURRENT-STATUS/ledger/register
edits, no L118/L120/L121/L122 artifacts created or touched (pre-existing untracked
L118 files and modified CURRENT-STATUS.md in the working tree were left as-is),
no commits/pushes, no test runs, no docker, no network, nexus-preview container
untouched.

## Non-claims

Single-reviewer audit (L123); not an independent-agent panel; no register change;
no closure claims; all findings advisory to the orchestrator. Methodology
certification and human acceptance are out of scope and not inferred.
