# Round 11 — verified publication

Date: 2026-12-03. Source custody and scoped offline execution, not live acceptance.

- Feature source: `48cf5cc946dfb9ec10222896965469f560eba8da`.
- Parent: `229fa22ccee99e48f6fb68ac5c61100d182909ff`.
- Tree: `8c4d083c04d09b709025d415e348e6b20896407d`.
- Exact GitHub readback: **57 changed paths PASS**, 50 unique blobs; commit,
  parent, tree and feature head matched. See `evidence/round11/source-readback.json`.
- Pre-commit checks matched all **150** frozen executable input blobs and **72**
  packaged/root mirror pairs. Frozen, raw Git, wheel and installed package bytes
  matched exactly using command-local LF archive settings.
- Main index: `c6bb6099c96ab9defa85cad80a962ec9dbd8395d`.
  Changed path: **README.md only**. Exact readback SHA-256:
  `98902139fe5261a6e224670d380765ecd35b181f840e3ba6d23ec5da74002628`.
  See `evidence/round11/main-index-readback.json`.

This completes the source increment's G16 custody obligation. Native-method
authority, complete G17 and whole-product gates are not upgraded.

Independent remote custody review verified **28 critical paths / 21 unique
blobs**, including implementation/mirrors, five tests, browser runners, receipt
and six manifests. **150/150** manifest Git identities matched the source commit;
**13 served-asset hashes** across three browser reports matched raw-LF Git bytes.
The reviewer independently confirmed the main README-only commit and its
immutable source link. This custody pass did not execute application tests.

Current checkout caveat: ten reviewed worktree files use CRLF while Git stores
LF; the reviewer verified newline-only differences. Do not claim every current
worktree file is raw-byte identical to Git. The separate exact raw-LF frozen
source, wheel and installed replay assertion above remains valid.

Delivered: guided browser account configuration, encrypted exact-endpoint
credentials in the existing canonical configuration using the instance key,
metadata-only HTTP responses, trusted canonical runtime construction, actual
settings/library/credential/DNS-state binding and process-local typed proof
custody. Saving accounts does not authenticate them, hot-apply credentials,
authorize execution or issue proof. Default bootstrap remains management-only.

Final frozen regression: **1093 passed, 1 retained Windows interface-binding
failure, 5 skipped, 4 reviewed capability deselections**; selected population
**1099**, zero audit-guard events. Installed wheel: **469 passed**, zero guard
events and observed installed imports. Installed browser: **7 account scenarios**
and **16 control scenarios**, nine actual account/Control/review render checks.
The unchanged prior import/editor recovery replay passed with twenty prior
render checks. Populations overlap and must not be summed.

Synthetic account HTTP → trusted factory → canonical runtime integration shows
desired credential rotation cannot masquerade as applied credentials: stale
reconnect is rejected while retained Stop still succeeds. Listeners/OpenVPN
processes and positive proof claims are faked; no live account/probe is qualified.
Independent review covered secret-free metadata, duplicate/unknown fields, CAS,
rollback/encryption failures, explicit credential scope, authorization, stale
proofs, constructor mismatch, instance DNS isolation and retained cleanup.

Actual authentication/tunnel/DNS/traffic acquisition, safe onboarding of blocked
credential profiles, default qualified runtime binding, supported installation/
recovery and full accessibility remain open. No live VPN operation, release,
deployment, infrastructure start, repository-setting change or runtime merge into
main occurred. Unrelated CI/probe files and tracked local log modifications were
preserved unstaged; private state/logs/keys were not published.

See [round 11](round-11-accounts-integration.md) and its manifests for exact
commands, source/dependency identities, scope, limitations and next frontier.
