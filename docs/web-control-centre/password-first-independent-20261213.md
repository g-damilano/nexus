# Password-First Independent Source Review — Receipt (2026-12-13)

**Scope:** independent, read-only source review of the password-first authentication
implementation (bootstrap / server / container transport / UI) and the 35-file test
migration, performed BEFORE any audit-image or server deployment. This receipt is a
source-qualified + scoped-runtime verification, not full acceptance, and does not
authorize deployment, merge, or release.

**State reviewed:** `feature/web-control-centre-v01` @ `945d80bc0ffd80de34d186d5368508f900b0f433`
(ahead 53), 66 porcelain entries, diff stat 48 files / +2519 / −671. Everything
uncommitted. No repository file was created or modified by this review; the only new
files are this receipt and the sanitized evidence directory
`docs/web-control-centre/evidence/password-first-independent-20261213/`.

## Custody record

- **Producer receipt: MISSING.** No src-specific producer receipt exists for the
  authentication source work. The full-suite receipt
  (`password-first-management-tests-fullsuite-receipt-20261213.md`) explicitly
  disclaims the src work; it certifies only the test-population floor.
- **Implementation authorship: not established.** The test-migration worker claims
  zero runtime-auth source authorship; the prior owner is unknown.
- This review therefore evaluates a **"reconstructed current candidate"**: the
  behavior of the code as it exists at the frozen hashes above, independent of who
  produced it. No inference is made about malicious or external origin, and no
  author is inferred from mtimes.
- Source freeze verified: all five auth source files carry mtimes 15:48–16:24,
  before the 17:36 full-suite run; SHA-256 identical pre/post all test executions
  (`source-hash-drift-check.txt`). **Drift check passed.**

## Source-qualified verification results

Each required property was traced to concrete code, not assumed from tests.

1. **No token anywhere in the fresh path.** `prepare_state` issues no token file
   (`state.token_path` / `state.auth_path` absent, idempotent across restarts).
   `/api/auth` reports `mode: "setup"` on a fresh instance and `"password"` once
   configured. Token issuance/consume endpoints removed from `server.py`.
2. **UI first-run flow.** `app.js` selects `initialisationMode` from
   `mode === "setup"`; the first-run screen collects password + confirmation only —
   no access-code or token field. Narrow finding recorded below (app.js:122).
3. **Configured-mode lifecycle.** Normal password login, remember-me (30 d) vs
   session (8 h), CSRF on every mutation, per-session revoke and revoke-others all
   delegate to `AdminAuthentication` (`admin_auth.py`: scrypt n=32768, r=8, p=1;
   43-char CSRF; digest-only sessions; MAX_SESSIONS 64).
4. **Fresh-claim admission is loopback-only and exact.** Middleware order verified
   (`server.py` ~420–490): peer non-loopback → 403 (unless in LAN network, and LAN
   fresh claims are rejected anyway at the `fresh_setup` gate); any
   Forwarded/X-Forwarded-* → 403; repeated Host/Origin/Sec-Fetch-Site/session/CSRF
   headers → 400; Host must equal the configured address (403 otherwise); non-
   loopback peer on the loopback host → 403; Origin, when present, must equal
   `http://{host}` exactly (403 otherwise); Sec-Fetch-Site must be absent, `same-origin`
   or `none` (403 otherwise). **A missing Origin on a fresh claim is rejected by the
   non-GET same-origin gate (403)** — confirmed at runtime by holdout (see below).
5. **Gateway ≠ relay.** An arbitrary gateway does not qualify for setup. The
   container relay opens `fresh_setup` only behind the explicit
   `--container-first-setup` assertion, and the CLI requires `--container-gateway`
   alongside it (`bootstrap.py`; `container_transport.py` `local_owner_setup`).
   Native mode cannot use the flag without a relay. Normal transports unchanged.
6. **Fail-closed state semantics.** `AdminAuthentication.load()` raises
   `BootstrapError` on missing/corrupt/unsupported marker or credential files —
   never a reset, never a bootstrap fallback. Marker is persisted **before**
   credentials (no-downgrade commit); corrupt or stateful markers are never
   discarded. Legacy bootstrap files are unlinked only after a successful commit.
7. **Initialise handler.** Single-flight (`initialisation_job`) with a second
   check after parse; `store.configured` re-checked immediately before commit;
   `manager.admin = store` promoted before `_commit_password(record,
   create_only=True)` so the final persisted-store gate is authoritative; cancel
   event set and transport-closing checked before commit; `asyncio.shield` around
   admission; `None` result → 409 "cancelled before saving"; `CancelledError`
   propagates after `cancelled.set()`. Race, cancel, and uncertain-commit paths all
   fail closed.
8. **CSRF exemption is exactly one route.** The only CSRF-exempt mutation is the
   fresh `/api/admin/initialise` claim while `manager.admin is None` and the auth
   store is unconfigured; every other mutation requires session + constant-time CSRF
   compare. No global exemption.
9. **`self.sessions` is write-orphaned.** The only references in production code
   are `manager.sessions.clear()` (server.py:684) and `.pop()` in the logout
   fallback; nothing ever inserts. The dict is consulted only when `manager.admin
   is None`, and in that state it is always empty, so a fabricated raw session can
   never authenticate. Confirmed at runtime by holdout on both fresh and configured
   instances. (A comment-only reference exists in `inventory_review.py:232`.)
10. **Stale-401 sign-out guard.** The UI binds a 401 sign-out to
    `session === sentSession`, so a late 401 from a superseded request cannot wipe a
    newer login.
11. **Rate-limit boundary unchanged.** `login_failures >= 5` → 60 s block; the
    token-shaped login rejection (401) does **not** increment the counter
    (documented at server.py ~623–628), so the migrated test's 4 token-shaped + 1
    wrong-password failures then 429 on the 6th preserves the old 5-failure
    boundary exactly.
12. **Test migration (35 files, ~3539-line diff, fully read).** All diffs are
    faithful fixture migrations (token fixture → password fixture) with
    explanatory comments; no hidden drops, skips, xfails, or relaxed oracles found.
    Three semantic adaptations, each justified:
    - restart-session 401 → 200: matches the persistent, revocable-session design;
    - `sessions.clear()` → `admin.revoke(session)`: follows the store migration;
    - no-save oracle relaxed to `changed <= {"admin-auth.json"}`: attributable to
      the test's own revoke seam, not a weakened product oracle.
    The pinned oracle in `test_state_recreation.py` leaves the oracle file
    unmodified via a `prepare_state` shim writing inert legacy stand-ins.

## Scoped runtime verification

- **Harness:** canonical `scripts/safe_pytest.py`; guard self-check passed
  ("asyncio internal socketpair allowed; application bind/connect/DNS/process
  blocked before execution"). Packaging assertion confirmed imports resolve to
  `<repo>/src/nexus` only.
- **Invocation:**
  `python -B -P scripts/safe_pytest.py -q -rs -o addopts= -p zt_real_loguru
  tests/test_password_first_setup.py tests/test_admin_password_auth.py
  tests/test_management_bootstrap.py tests/test_management_entry_boundary.py
  tests/test_management_container_review.py <holdout-temp-file>`
  with `PYTHONIOENCODING=utf-8` and `PYTHONPATH` including the qualified
  `zt_real_loguru.py` plugin directory. Interpreter: Python 3.12.10 at
  `C:\Users\giaco\AppData\Local\Programs\Python\Python312\python.exe`.
  (Campaign-pinned interpreter J is missing on this host — deviation already
  recorded in the prior receipt; same interpreter class.)
- **Result (final run):** **101 passed, 1 skipped, 0 failed, exit 0.**
  Guard blocked events: `[]`. The single skip is platform-attributable and
  pre-existing: `test_management_bootstrap.py:76` — "POSIX mode bits do not prove
  Windows DACL protection". No broad full-suite repetition performed.
- **First attempt (disclosed):** exit 1 with one holdout failure. The failure was
  an **oracle bug in the reviewer's own holdout**, not a product defect: the product
  assertions (403 rejection, nothing persisted) passed, but `verify()` on a fresh
  unconfigured store correctly raises `BootstrapError` (fail-closed `load()`)
  instead of returning `False`. The holdout was corrected to assert the stronger
  fail-closed oracle; the re-run is clean. Both run outputs are preserved in the
  evidence directory (`scoped-run-first-attempt.txt`, `scoped-run-final.txt`).

## Held-out security cases (temporary, not repo population)

Three cases genuinely missing from the migrated suite, run from a temp directory
(source preserved in `holdout-test-source.py`; synthetic values only):

1. **Forged `X-Nexus-Session` on a fresh unconfigured instance → 401**, and the
   attempt creates no credential state (directly exercises the write-orphaned
   `self.sessions` dict path). **PASS.**
2. **Fresh claim with the Origin header missing → 403**, nothing persisted, and the
   store remains fail-closed (`verify` raises `BootstrapError`). **PASS** (after the
   oracle correction above).
3. **Forged `X-Nexus-Session` on a configured instance → 401** (unknown digest
   rejected by the admin store, never mapped to a session). **PASS.**

## Narrow finding (no edit made)

- **`app.js:122`** — user-facing guidance text: *"Sign in to manage Nexus with your
  administrator password. No installation code or one-time token is needed."* This
  is a negative-concept statement (naming what is absent) in a user-facing string.
  Recorded as a narrow finding for the product/UX owner; not edited by this review.

## Separation notes

- **H9 remains separate.** The in-process defensive auth tests above do not touch
  or certify H9 (transport/deployment-level holds). No H9 closure is claimed here.
- **Full-suite floor unchanged.** The 7 AMBIGUOUS-H12 static-asset failures
  (`test_management_a02_projection`, `test_management_batch_composition`) are the
  known pre-existing HOLD floor from the full-suite receipt; they are unrelated to
  the auth migration and were **not** re-run.

## Verdict

The password-first flow is verified as a **source-qualified, scoped-runtime
candidate**: fresh instances genuinely create their administrator password in the
browser with no token issuance, no token acceptance, loopback-only exact admission,
relay-gated container setup, fail-closed state semantics, and a faithful test
migration. The user-first-password journey is demonstrated beyond health-200 by
direct initialise→login→protected-route→revoke evidence in the scoped suite plus
the three held-out cases.

**Not established / still held:** implementation authorship and producer receipt
(MISSING); any browser-level or real-socket journey; H9; deployment authority.
This receipt does not authorize audit-image creation, server deployment, merge, or
release. Those remain under their separate holds.

## Evidence index

- `source-hash-drift-check.txt` — frozen SHA-256s, pre/post identical, drift passed.
- `scoped-run-first-attempt.txt` — first run, exit 1, holdout oracle bug (product
  assertions passed), disclosed.
- `scoped-run-final.txt` — final run, 101 passed / 1 skipped / 0 failed, exit 0,
  guard events `[]`.
- `holdout-test-source.py` — the three held-out security cases (temp-only,
  synthetic values).