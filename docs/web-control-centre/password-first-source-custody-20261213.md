# Password-first source custody receipt — 2026-12-13

Bounded slice: finalize the user-facing password text on the **verified working-tree
candidate** and record a truthful reconstructed-source receipt. No additional auth
design, no new oracle, no harness. This receipt does not certify deployment, browser
journey, H9, or release; those holds are unchanged.

## The change (exact, one line)

The single negative-concept sentence — *"No installation code or one-time token is
needed."* — was removed from the sign-in guidance at `app.js:122`, leaving
straightforward password guidance. Identical edit applied to the packaged source
`src/nexus/management/static/app.js` and the root mirror
`nexus/management/static/app.js`. Exact before/after preserved in
`evidence/password-first-source-custody-20261213/one-line-signin-text-diff.txt`.

- Internal token IDs (e.g. `input id="token"`), CSRF handling and process tokens
  were **not** renamed or touched.
- The initialisation-mode guidance (line 116) is unchanged.
- No other line of any file changed in this slice.

## Source custody — five frozen files, reconciled

Pre-edit working-tree hashes were byte-identical to the frozen five recorded by
`password-first-independent-20261213` (evidence `source-hash-drift-check.txt`).
Post-edit (measured, `evidence/.../source-hash-drift-check.txt`):

| File | State | SHA-256 |
|---|---|---|
| `src/nexus/management/bootstrap.py` | unchanged | `48A3D69E…ECA47FE9B` |
| `src/nexus/management/container_transport.py` | unchanged | `AAE81EFC…48FE79` |
| `src/nexus/management/server.py` | unchanged | `F154184A…D9CDF02AA` |
| `src/nexus/management/static/app.js` | **changed, one text line** | `91792E1AC4081B3CBC25C8F0667F31EAD4C451499FC3E11ECF6449299B763364` |
| `src/nexus/management/static/index.html` | unchanged | `E3E6C3A8…AC1193CF` |

Root mirror `nexus/management/static/app.js`: post-edit
`91792E1A…B763364`, **byte-equal to src** (mirror equality preserved; the
byte-equality contract in `tests/test_inventory_review_ui_contract.py` still holds).
Full hashes for all entries are in the evidence file.

## Authorship and producer status (truthful, no invention)

- **Original source author: UNKNOWN.** No producer receipt exists for the src auth
  work (`password-first-independent-20261213.md` records "Producer receipt:
  MISSING" and "Implementation authorship: not established"). This receipt does not
  assign producer ownership or conformance to anyone.
- The coordinator adopts the **verified working tree** as it stands; the verification
  basis is the independent source-qualified review, not claimed authorship.
- The coordinator reference **"test migration 7F4715P producer floor"** could not be
  resolved to any commit, artifact or receipt in this repository or git history
  (searched repo docs and `git log --all`). It is recorded here as an unresolved
  reference, not fabricated into a meaning. The verified test-migration floor that
  does exist: the independent review's scoped run — **101 passed, 1 platform-skipped,
  0 failed, native guard `[]`** over the frozen five files — plus the disclosed
  holdout-oracle correction, all preserved in that receipt's evidence directory.

## Verification performed in this slice

1. **Static first-screen check (no browser):** human-visible first-screen labels in
   `index.html` (login section, lines 27–37) and the runtime guidance strings in
   `app.js` contain no access-code/token concept after the edit; grep for
   "installation code|one-time|access code" over both app.js copies: 0 hits. The
   internal `id="token"` element ID remains (required: no rename).
2. **Node:** `node --check` syntax-only pass on both app.js copies (node v24.22.3,
   exit 0 each). **No node first-screen UI harness exists in the repo test
   population**, so none was run and none was added.
3. **Minimal pytest (canonical harness `scripts/safe_pytest.py`, offline guard
   active, packaged `<repo>/src/nexus` imports):**
   `python -B -P scripts/safe_pytest.py -q -rs -o addopts= -p zt_real_loguru
   tests/test_password_first_setup.py tests/test_admin_password_auth.py`
   → **53 passed, 0 skipped, 0 failed, exit 0; guard blocked events `[]`**
   (evidence `minimal-scoped-run.txt`). Python 3.12.10, same interpreter class as
   the prior scoped runs.
4. **Backend 101 scope NOT repeated:** the backend population contains no check over
   the sign-in guidance text (grep-verified), so a source-text-only edit cannot alter
   backend outcomes; no full-suite repetition was performed. The known 7
   AMBIGUOUS-H12 static-asset HOLD floor is untouched and was not re-run.

## Preserved (untouched)

- Inventory/log code and the D1 truncation-fix tests.
- Canonical CLI/container prepare path (token-free source already verified by the
  independent review); no token issuance semantics changed.
- All historic evidence directories remain as-is.
- Other current active scripts: untouched.

## Not done (by scope)

No commit/stage/push; no browser; no current-container restart; no server install;
no network provisioning; no real credentials; no deployment or release proof beyond
this source-level receipt.

## Freeze

After this scope, all sources are frozen for combined integration and checkpoint
user approval. Any further edit requires a new bounded authorization.

## Evidence index

- `evidence/password-first-source-custody-20261213/source-hash-drift-check.txt` —
  five-file pre/post hashes, mirror equality, drift verdict.
- `evidence/password-first-source-custody-20261213/one-line-signin-text-diff.txt` —
  exact before/after of the only changed line.
- `evidence/password-first-source-custody-20261213/minimal-scoped-run.txt` — minimal
  pytest command, counts, guard result, scope note.