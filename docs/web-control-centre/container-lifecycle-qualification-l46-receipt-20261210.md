# Receipt — container lifecycle qualification (lane L46, VALIDATE)

Date: 2026-12-10.
Branch: `feature/web-control-centre-v01`.
HEAD pin at receipt time: `90f56d3f8117bb5d8df3132f3c2a154556751ef2`.
Session-start HEAD was `ae2fb7c345ba69417506a6c63bec2cdb3aed25ec`; four intervening docs-only
commits by other lanes (9ada5bf1, 0ba68447, a8b2d9a5, 90f56d3f) landed during the run and are
preserved. This lane made no source/test/doc changes outside its boundary and committed nothing.

Evidence file: `docs/web-control-centre/evidence/container-lifecycle-qualification-l46-20261210/case-log.md`
(this receipt summarizes it; exact redacted outputs are in the case log).

## Scope and register mapping

Subset of register cases H01/H02 (`docs/web-control-centre/design-system/UX-ACCEPTANCE-REGISTER-v1.json`)
qualified on local Docker (host Docker 29.10.1). This does NOT close H01/H02 in the register:
- H01 also covers non-Docker/native paths, first-run guided flow acceptance and human acceptance — not exercised here.
- H02's upgrade/rollback/uninstall cases were not attempted.
Register files were not modified.

Isolation honored: only `nexus-l46-*` containers, volume `nexus-l46-state`, loopback binds on
127.0.0.1:18765. Owner preview (`nexus-preview`, `nexus-state`, host 8765) never touched —
verified still `Up 2 hours` after cleanup. Image retained. Bootstrap token/session values never
printed or persisted; referenced only as "token (redacted)". No brute force on the login endpoint.

## Dispositions

| # | Case | Disposition | One-line result |
|---|------|-------------|-----------------|
| 1 | Fresh start, bootstrap surface, state creation | PASS (observed) | `/` 200, `/health` 200, `/api/auth` 200 bootstrap mode; unauthenticated API 401; state files created 0600 nexus-owned; no token in served HTML (checked in-memory) |
| 2 | Foreign / valid / replayed / expired token | PASS (observed; expiry via controlled simulation) | foreign 401, valid 200, replay 401, missing-token 401; past-dated `expires_at` → 401. Lockout (429) path NOT exercised |
| 3 | Restart persistence + session invalidation + token reissue | PASS (observed) | instance-id hash identical across restart; old session → 401 after restart; new bootstrap-token issued; `/health` 200 |
| 4 | Occupied published port | PASS (observed) | daemon error "port is already allocated", exit 125; stray Created container removed; case1 stayed healthy |
| 5 | Read-only root filesystem | PASS (observed) | writes to `/` fail EROFS; only `/tmp` tmpfs and state volume writable |
| 6 | Wrong container UID vs owned volume | PASS (observed, generic branch) | uid 10002 container exits 1 with generic OSError message; specific ownership BootstrapError text not reached from the container surface (honest note in case log) |

Observation vs inference discipline: the case log labels each claim. Notable inferences (not proven
observations): no direct token leakage via served HTML; natural 900 s expiry (simulated, not waited
out); case6's internal failure cause (OSError branch inferred; the precise cause was not proven from
the container surface).

Deviations recorded: case6 ran ~15 s concurrently with the live case1 against the SAME owned volume
before exiting (a private volume would have been cleaner); exploratory Cookie-based session probe
returned 401 due to a probe bug — sessions ride the `X-Nexus-Session` header; middleware 403s
during exploration charged no login-failure count (verified by subsequent successful login).

## NOT_RUN

- 5-failure lockout / 429 on `/api/login` (would risk tripping the guard mid-evidence).
- Natural 900 s token expiry (controlled simulation used instead).
- H02 interrupted upgrade / rollback / uninstall.
- Non-Docker clean-host installation journey (out of this lane's scope).

## Cleanup performed (observed)

```
docker rm -f nexus-l46-case1 nexus-l46-case6     (case4 stray removed during Case 4)
docker volume rm nexus-l46-state
Post-check: no nexus-l46-* containers or volumes remain;
nexus-preview Up 2 hours (untouched);
nexus-management:development image retained (sha256:c5796335857b…).
```

## Constraints honored

No commits, no pushes. No changes to source, tests, or docs outside the two boundary paths
(this receipt and the evidence directory). The pre-existing modification to
`docs/web-control-centre/remaining-slice-ledger-20261209.md` was left alone (outside boundary).