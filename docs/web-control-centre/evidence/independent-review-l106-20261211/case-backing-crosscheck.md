# L106 review evidence — receipt-vs-case-log line crosscheck

Method: every disposition/reasoning line of the receipt (68 lines) compared against
case-log.md (184 lines), the sole cited evidence file. "CL" = case-log line numbers.

## Receipt disposition rows vs case log

| Receipt | Receipt claim | Case-log backing | Match |
| --- | --- | --- | --- |
| line 30 (Case 1) | `/` 200, `/health` 200, `/api/auth` 200 bootstrap; unauth API 401; state files 0600 nexus-owned; no token in served HTML (in-memory) | CL 36–40 (statuses verbatim), CL 44–54 (dir drwx------ nexus/nexus; files -rw------- with byte counts), CL 56–58 (leak check, labeled inference) | yes |
| line 31 (Case 2) | foreign 401, valid 200, replay 401, missing-token 401; past-dated expires_at → 401; lockout NOT exercised | CL 68–74 (A–E sequence verbatim), CL 80–87 (controlled simulation labeled), CL 77–78 ("429 lockout path was NOT exercised") | yes |
| line 32 (Case 3) | instance-id hash identical across restart; old session → 401; new token issued; /health 200 | CL 102/107 (same 64-hex sha256 both times — verified identical strings), CL 104–106 | yes |
| line 33 (Case 4) | daemon "port is already allocated", exit 125; stray removed; case1 healthy | CL 121–126 (error verbatim, exit=125), CL 128–129 | yes |
| line 34 (Case 5) | writes to / fail EROFS; only /tmp tmpfs and state volume writable | CL 135–140 ("Read-only file system" exit 1; /proc/mounts summary), CL 142. Note: receipt says "EROFS", case log records the strerror message, not the errno name — message↔errno equivalence ("Read-only file system" is EROFS's strerror); trivial transcription latitude, flagged as nit N-1 | yes (with nit) |
| line 35 (Case 6) | uid 10002 exits 1, generic OSError message; specific BootstrapError text not reached; honest note | CL 144–160 verbatim incl. the inference label and bootstrap.py:320–325 / :33 citations | yes |

## Receipt reasoning/deviation lines vs case log

| Receipt | Claim | Case-log backing | Match |
| --- | --- | --- | --- |
| lines 37–40 | observation-vs-inference discipline; three notable inferences listed | CL 56–58, 89–92, 155–160 — each labeled "Inference" in CL; receipt's list matches exactly, none presented as observation | yes |
| lines 42–43 | case6 ~15 s concurrent with case1 on SAME volume; deviation recorded | CL 162–166 verbatim incl. "recorded as a deviation, not hidden" | yes |
| lines 43–45 | Cookie probe bug; sessions ride X-Nexus-Session; middleware 403 charged no failure count | CL 113–115 (probe bug, server.py:37/141), CL 62–64 (403 not charged, confirmed by subsequent successful login) | yes |
| lines 47–52 | NOT_RUN: lockout/429; natural 900 s expiry; interrupted upgrade/rollback/uninstall; non-Docker clean-host journey | CL 177–184 — same four items; CL adds "failure counting confirmed only indirectly via source at server.py:414–431" (supplementary detail the receipt omits; no conflict) | yes |
| lines 54–62 | cleanup: rm -f case1/case6, volume removed, case4 stray removed during Case 4, no nexus-l46-* residue, preview Up 2 hours, image retained sha256:c5796335857b… | CL 168–175 verbatim; image id matches CL 14; independently re-verified against live read-only docker state at HEAD (zero l46 residue; preview Up) — see custody-and-hygiene.md §6 | yes |
| lines 21–24 | isolation: nexus-l46-* only, volume nexus-l46-state, 127.0.0.1:18765 binds, preview (nexus-preview/nexus-state/8765) untouched, tokens never printed/persisted, no brute force | CL 9–21 (isolation contract incl. run shape), CL 15–16 (token handling), CL 77–78 (threshold not tripped) | yes |
| line 16 | "host Docker 29.10.1" | NOT recorded in case-log.md. Corroborated only by contemporaneous preserved preflight evidence from other lanes on the same host/date (L51r 00-preflight.txt per its receipt line 13; L60/L65/L68/L73 receipts; deployment-entry-boundary-v1.md line 102). Classified as unbacked-by-cited-evidence environment claim → advisory A-1 | advisory |
| line 5 (HEAD pin 90f56d3f) / lines 6–8 (session start ae2fb7c3, four intervening docs commits) | — | Verified against git history: exactly those four commits in ae2fb7c3..90f56d3f; 90f56d3f is 62b8b9fb~1. See custody-and-hygiene.md §3 | yes |
| line 8 / line 66 | "committed nothing" / "No commits, no pushes" | Lane-scoped truth: the landing commit 62b8b9fb was made by the orchestrator identity (sole-committer rule), touching exactly the two boundary paths. The receipt text was authored pre-commit. Read literally ("no commits exist for this receipt") it would be false; read as lane-action scope (the natural reading given line 66's "outside the two boundary paths" framing) it is accurate. Noted as framing nuance N-2, not a defect | yes (framing nuance) |
| line 68 | pre-existing ledger modification "left alone" | Not retroactively verifiable; ledger clean at HEAD, last recorded change 9ada5bf1 (pre-pin, inside the intervening window); landing commit contains no ledger change. Advisory A-4 | unverifiable-consistent |

## Timestamp granularity

Case log header (CL 3): "2026-12-10 (UTC container timestamps 11:15–12:05 approx)" — an approx
range only. No per-case raw timestamps, no preserved raw command outputs with wall-clock stamps
(contrast: later lanes e.g. L51r/L88 preserve per-file raw outputs with sub-second stamps).
Timing-adjacent sub-claims ("preview Up 2 hours after cleanup", "probes run >10 min after
container start returned 401" CL 90–92, "case6 briefly ran ≈15 s" CL 162) are internally
consistent and plausible against the landing-commit time (13:22 +01:00 = 12:22 UTC, after the
stated window) but are NOT independently re-verifiable from the evidence directory. Advisory A-2.

## Case-2 internal sequencing nit

CL 76 says bootstrap-token and bootstrap-auth.json "were consumed" after probe B; CL 80–82 then
describe the expired-branch simulation rewriting expires_at in bootstrap-auth.json and posting "the
still-present valid-shape token". The file-state between consumption and the simulation (file
present-but-used vs rewritten) is not fully pinned in the log. The 401 outcome and the
server-side-expiry inference are unaffected; the simulation is labeled as such. Nit N-3.

## Case-5/6 register-mapping latitude

The receipt frames the whole set as "subset of register cases H01/H02" (line 15) without per-case
mapping. Cases 2–3 map to H01's token/reissue/restart scenario (register line 937); cases 4 and 6
map to H02's occupied-port / denied-permission scenarios (register line 951); case 5 (read-only
rootfs) is not among H01/H02's enumerated scenarios — a hardening observation that sits beside,
not inside, the register text. The receipt does not claim case-level register coverage, so this is
latitude, not over-claim. Nit N-4.