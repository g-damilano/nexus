# L66 teardown record — 2026-12-11

All steps verified in order:

1. **Browser tab closed**: `tabs close` on the single agent tab `1092376084` →
   `{"closed":[1092376084]}`. No other tabs touched (the `l45c-replay` tab on
   port 8765 belongs to another lane and was not used or closed).
2. **App process killed**: listener on 18775 was PID **16248** (python, launched by
   the lane's background shell); `Stop-Process -Force`; then confirmed
   "PID 16248 not alive". Background shell exited with code 1 (kill artifact,
   same pattern as L52c/L61 teardowns).
3. **Port 18775 free**: `Get-NetTCPConnection -LocalPort 18775 -State Listen` →
   empty after kill ("PORT 18775 FREE after kill"). No listener residue.
4. **Zero logs in the worktree**: `Get-ChildItem -Recurse -Filter *.log` under
   `H:\nexus-l66-wt\src` and `...\nexus` → **0 files**. Runtime logs
   (`nexus_debug.log`, `nexus_info.log`) existed only inside the temp
   `NEXUS_LOG_DIR` and were deleted with it.
5. **Zero bytecode in the worktree**: `*.pyc` under `H:\nexus-l66-wt\src` → **0**
   (`-B` on every invocation).
6. **Temp dirs removed**: `nexus-l66-state`, `nexus-l66-logs`, and the screenshot
   staging dir `l66-shots` — all `Test-Path` false after removal. Bootstrap token
   file was inside the state dir; deleted unconsumed, value never read or recorded.
7. **Worktree removed**: `git worktree remove --force H:\nexus-l66-wt` → exit 0;
   worktree gone. No commits or pushes were made by this lane (orchestrator is
   sole committer).
8. **Main tree unchanged by this lane's actions**: `git status --porcelain` at close
   shows the concurrent lanes' entries (2 modified `scripts/`+`tests/` files, other
   lanes' untracked evidence dirs/receipts) PLUS this lane's own writes only:
   `docs/web-control-centre/evidence/rendered-ui-recheck-l66-20261211/` and (to be
   written) the L66 receipt. No pre-existing file was modified, staged or deleted.
9. **Docker**: never invoked; `nexus-preview` container and `nexus-state` volume
   untouched throughout.
