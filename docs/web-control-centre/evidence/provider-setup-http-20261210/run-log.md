# Provider-setup HTTP integration — run log (slice R3, lane L36, 2026-12-10)

## Mandated command form

```
$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin <ABSOLUTE PATH>
```

Transcript capture used `cmd /c "...python.exe ... <file> > out.txt 2>&1"` followed by
`$LASTEXITCODE`, because PowerShell `*>` redirection yields unreadable UTF-16LE and
`%ERRORLEVEL%` expands before the command runs. Exit codes below are taken from the
`EXIT_CODE=` line emitted after each cmd invocation.

## Repository state and HEAD chain

Branch `feature/web-control-centre-v01`. HEADs recorded during this lane:

| HEAD | Role |
|---|---|
| `1702efa426ced44e7495190f6eae11c7081ba7d8` | basis (remaining-slice-ledger-20261209.md §3 R3) |
| `4067e09b52dda0f3928d5cf0aa8f5d5083d67e41` | intermediate, docs-only vs basis; first RED/GREEN captures |
| `716aacb4a3cbc4f9cdfd161a4d7c5b1963100b9d` | L19 ND-05 fence committed (server.py +12 both mirrors, harness seam +2); RED recaptured, GREEN/siblings re-captured |
| `bd19ecca56f1044a7053cac21899fc8b0398df7c` | final; L38 provider-settings integration + L40 legacy-path separation. No file in the oracle import graph touched (dependency hashes verified identical — see mirror-hashes.txt). GREEN + both siblings re-run at this HEAD. |

Source under test: `src/nexus/management/provider_setup.py` and mirror
`nexus/management/provider_setup.py` — **unmodified throughout this lane**, both blob
`8af801166a7e3875771020bdba9907173aea0a8f`, last commit touching either: `d7825bd4`.
No mirror work was performed because no source change was needed.

Oracle: `tests/test_provider_setup_http_integration.py`, 6 nodes, final blob
`1ab559aee8544579f5a29421641a04931e060535`. Left untracked (no commit in this lane).

## Run sequence

1. **RED (pre-fix oracle)** at HEAD `4067e09b`, captured twice against the identical
   unmodified tree: exit code **1**, `5 failed, 1 passed` (`FFF.FF`). All five failures
   are genuine test failures (`AssertionError: Invalid, used or expired token ...` /
   `assert 401 == 200` at `Session.login`), not collection errors. Node (d)
   (owner isolation, admin construction) passed. Superseded by the recapture below.
2. **RED recapture** at HEAD `716aacb4`: the oracle was temporarily reverted to its
   pre-fix bootstrap-mode construction (external copy preserved; final file restored
   byte-identical, hash `1ab559ae...` verified in both directions). Result: exit code
   **1**, `5 failed, 1 passed in 1.02s`, same five node ids, same 401 failure mode.
   Sealed as `red-transcript.txt`.
3. **GREEN** at HEAD `716aacb4`: exit code **0**, `6 passed in 1.81s`.
4. **Sibling replays** at HEAD `716aacb4`: `tests/test_provider_setup.py` → `32 passed
   in 1.52s`, exit **0**; `tests/test_provider_setup_obligations.py` → `23 passed in
   1.12s`, exit **0**.
5. **Final re-runs** at HEAD `bd19ecca` (after the HEAD moved again; dependency hashes
   re-verified identical first):
   - GREEN oracle: exit code **0**, `6 passed in 1.65s` → `green-transcript.txt`
   - `tests/test_provider_setup.py`: exit code **0**, `32 passed in 1.27s` → `sibling-provider-setup-transcript.txt`
   - `tests/test_provider_setup_obligations.py`: exit code **0**, `23 passed in 0.99s` → `sibling-provider-setup-obligations-transcript.txt`

## Guard lines (verbatim, present in every sealed transcript)

- `Packaged imports: <repo>/src/nexus; offline guard active`
- `Offline guard blocked events: []`

Guard blocked events were empty in every run; no stop-and-report condition was hit.

## Disclosures

- **RED-before-source-change:** RED was captured before any source change and the source
  was never changed. The recapture at `716aacb4` temporarily reverted the oracle file to
  its pre-fix construction form; the final oracle was restored byte-identical
  (hash-verified), so the sealed RED transcript reflects the genuine pre-fix state.
- **Test-side harness mismatch (not a source gap):** the initial oracle constructed the
  harness via `Requests(prepare_state(tmp_path), ...)` (bootstrap/token mode); the
  harness's default token mode returned HTTP 401 at `Session.login`. Fixed **only inside
  the oracle**: five constructions switched to `admin_browser(tmp_path)` /
  `admin_browser(tmp_path, factory=factory)` (sets an admin password and authenticates
  through `/api/login`). No source file was edited; no changes were invented.
- **Credentials:** synthetic values only (`USER="synthetic-provider-user"`,
  `PASSWORD="synthetic-provider-password"`, `ADMIN_PASSWORD` synthetic). No credential
  literals encountered; no wrong-password lockout probe was executed.
- **Review posture:** single-agent review only; no independent-agent review is claimed.
- **Lane discipline:** no commit/push/merge performed. `CURRENT-STATUS.md` and
  `UX-ACCEPTANCE-REGISTER-v1.json` untouched. Other lanes' in-flight and committed files
  preserved; sealed evidence dirs of other lanes untouched.