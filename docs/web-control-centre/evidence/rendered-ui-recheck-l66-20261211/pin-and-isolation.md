# L66 pin and isolation record — 2026-12-11

## Pin

- Lane-start `git rev-parse HEAD`: `147923668f9ca32c94112780d7dec3f6349b0c1b`
  (matches the task brief's expected `14792366...`; the L61 ND-08 `/status` landing,
  "feat(status): ND-08 login-free /status route ...").
- Branch at lane start: `feature/web-control-centre-v01`.
- Main working tree at lane start: 8 dirty porcelain entries (concurrent lanes
  L62/L63/L64 editing `scripts/`, `tests/`). None were touched by this lane.

## Isolation (detached scratch worktree)

- Command: `git worktree add --detach H:\nexus-l66-wt 147923668f9ca32c94112780d7dec3f6349b0c1b`
  → "HEAD is now at 14792366". The app run therefore saw only committed bytes at
  the pin — never the concurrent lanes' uncommitted `scripts/`/`tests/` edits.
- Import-path qualification from a neutral cwd with `PYTHONPATH=H:\nexus-l66-wt\src`
  (interpreter `J:\GitHub\nexus\.venv\Scripts\python.exe`, Python 3.12.10 / aiohttp 3.14.5
  per served `Server:` header):
  - `nexus.__file__` → `H:\nexus-l66-wt\src\nexus\__init__.py`
  - `nexus.management.bootstrap.__file__` → `H:\nexus-l66-wt\src\nexus\management\bootstrap.py`
  - `nexus.management.server.__file__` → `H:\nexus-l66-wt\src\nexus\management\server.py`
  → packaged source of the worktree; not the repo-root mirror, not the venv's
  foreign editable install (L52c §2a caveat addressed).
- App launch (L52c/L61-style): neutral cwd `C:\Users\giaco\AppData\Local\Temp\opencode`,
  `NEXUS_LOG_DIR=C:\Users\giaco\AppData\Local\Temp\opencode\nexus-l66-logs`,
  `--state-dir ...\nexus-l66-state --port 18775`, `python -B -u -m nexus.management.bootstrap`.
  Port 18775 verified free before launch. No LAN flags → loopback-only bind.
  Ready banner observed: `Local management: http://127.0.0.1:18775/` (`launch-output.txt`).
  Bootstrap token issued as expected (44 B `bootstrap-token` + `bootstrap-auth.json`);
  value never read, used or recorded. No login performed — pre-login scope, as with L48.
- No docker anywhere in this lane. `nexus-preview` and all docker resources untouched.

## HEAD drift during the lane (recorded for honesty)

- At lane close, main-tree HEAD had moved `14792366` → `2b687921dd5c1d113494a6151e170d5a771f13ba`
  ("docs(status): fold L60 + L61 + L62 landings; ... dispatch L65/L66/L67"). Docs-only
  (single file `docs/web-control-centre/CURRENT-STATUS.md`, +58), orchestrator-committed,
  made while this lane was running. It does not invalidate the pin: `14792366` is an
  ancestor and both source fixes (L54 `3922ed75`, L57 `838163b8`) predate the pin.
  This lane committed nothing.
