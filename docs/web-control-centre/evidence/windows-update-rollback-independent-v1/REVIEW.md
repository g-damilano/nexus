# Independent paired DEP-U-W / DEP-R-W driver/evidence review

**Verdict: ACCEPT_SCOPED.** The accompanying read-only consistency verifier
completed successfully (exit0). Candidate
`aa25d74b56037834e982964bc029425a0d58676a`; exact base
`b004acba5fb64a0d5e35b3d6ad78ce8af4bdc2c3`. Reviewer is a separately spawned
agent in fresh `windows-update-rollback-independent-v1`; not the producer.
This is independent **driver and public-evidence review**, not independent
execution of the three-server experiment, OS/process inspection, or human acceptance.

## Accepted obligation and evidence boundary

Accept the producer's ONE Windows expert A→B→A compatible-state artifact-revision
qualification: one existing artifact pair, one canonical seed/state, one protected
critical backup and three sequential fresh processes. Both packages are 0.1.0.
Forward and reverse outcomes remain separately `PASS_SCOPED`, not generic
DEP-U/DEP-R product completion. No runtime/source/test/default/guard repair is
introduced or requested by this review.

Public evidence paths below are under
`docs/web-control-centre/evidence/windows-update-rollback-v1/` at the candidate:

| Review target | Source/evidence | Assessment |
|---|---|---|
| Custody/representation | `replay-v2.py`, `materialization-v2.json`, original helper pins | Exactly three explicit Git blob reads materialize exact raw code before pure or server execution. Subsequent wrapper loads hash-check three read-only inputs. No helper newline normalization, pin relaxation, hidden child Git or build/install. |
| Version header | `replay-v3.py:22–35`, `metadata-controls-v3.json`, `preflight-v3.json` | Standard strict BytesParser, exactly one Version header equal to 0.1.0, defects rejected. Legitimate CRLF/LF allowed; body cannot supply/override a header. Full wheel/code custody remains mandatory. Three positive/eleven negative controls are producer facts, not new reviewer runs. |
| Namespace correction | `replay-v4.py`, `binding-proof-v4.json` | Three count-one substitutions: fresh fixture path, accepted adapted-helper initialization and one environment locator. Exact inserted statements/two restored nodes prove the remaining v3 AST equal. Initialization binds SCRIPT/ROOT/target/hash/role before fixture/import. No state/server entry invoked by the prerequisite. |
| Role/launch guard | `replay.py:95–113,214–245`, accepted `restart-replay-v2.py`, `controls-v2.json` | Known ordered A/B/C list2cmdline only; parent bool, count integer 0..2, executable/cwd None, identical environment-dict object, trusted command context reset finally. Fourth/repeated/premature/extra/copied-env/override/child/negative-count cases covered by producer thirteen controls. Not arbitrary Popen authorization or environment immutability. |
| Artifact identity | `replay.py:50–92,216–222`, `preflight-v3.json`, `results-v4.json.artifacts` | Whole94 installed/wheel maps, custody, source/server and wheel digests, five entry points; same paths/other93 exact. Each child repeats its artifact oracle and actual import ownership. Reviewer independently compares reported maps to all94 exact Git source blobs for each source, not private installed targets. |
| Native prerequisite | `replay-v3.py:137–232`, corrected v4 namespace, `native-prerequisite-v4.json` | Exact original SDDL assertion slice: two positives/six negatives; actual installed canonical bootstrap protected directory/file/readback. No negative ACL applied to real objects. This is prerequisite evidence, not update success or security certification. |
| Journey/lifecycle | original accepted `restart-replay.py:126–205,245–318,367–482`, paired substitutions; `results-v4.json` | Real instance_lock spans prepare_state, AppRunner/SockSite startup and cleanup; numeric loopback reserved once per child. Fresh child environment before Nexus import; no Nexus module-cache carry. Default management app; no engine/probe/action/VPN. Exit-before-next-launch enforced, three distinct process identities reduced to boolean. |
| Request/auth state | accepted helper request/login/transition; paired C extension; `results-v4.json.http` | Exactly A14+B7+C7, finite five-second requests, redirects/retry/proxy trust disabled, DummyCookieJar, active numeric Host/Origin. B/C reject prior session and token401; fresh distinct login200 consumes one-time files. Parent-only memory comparisons; no auth in child argv/env/URL/ready-stop IPC. |
| State/decrypt/member oracles | `state_bytes`, configuration/accounts/inventory helpers, paired C extension; `results-v4.json` | Identity/key/config/profile/ciphertext equality, desired rev1/applied None/runtime false, exact mixed2-of3 subset and account metadata plus stable six-field inventory. `/api/accounts` calls AccountStore.snapshot; managed _snapshot necessarily decrypts using the same canonical key and fails closed on error. No manual state writer, key transform or fake decryption flag alone supplies this result. |
| Backup | `replay.py:162–191,246–249,255–257,295–299`; backup result objects | Created only after A verified clean exit; six files cover identity/key/config with ciphertext and three profiles (five logical groups). Canonical protected-directory/private_write(create_only), unlinked-path check, owner/protected current-user+SYSTEM-only DACL readback and exact file set/bytes. Unchanged across cuts. Excludes volatile auth/incarnations/history/logs; no restore was performed. |
| Code boundary | paired route assertions, exact A/B source server blobs | Authenticated A404/B503/C404 confirms introduced export route in B with no configured source, not a working log backend, healthy routing or a successful release/installer upgrade. |
| Cleanup | helper server cleanup, paired fixed-stop changes; A/B/C public facts | All three producer exits0, clients closed, native locks exited, sites empty/server None, exact listener fileno−1 before defensive close, no forced termination, diagnostic marker counts0. This is producer observation reviewed for source correspondence, not fresh process enumeration/listener probing. |

Source-grounded native reader uses actual owner SID and protected DACL, exact
two allow ACEs with full rights and inheritance expectations; no SID/SDDL is
included here. Canonical `bootstrap.private_write` applies private permissions
before writing content; backup directories are protected before secret files.
The unchanged account and bootstrap source hashes are bound by both public maps
and independent Git-source hashing.

## Difference/custody proof and preserved failures

`verify_review.py` reads immutable Git objects, never checkout-normalizes code.
It verifies:

* Entire base→candidate delta is contract/receipt/Windows qualification evidence;
  whole `src/nexus`, historical `nexus`, `tests` and `scripts` Git maps unchanged.
  All94 packaged files equal their historical mirrors. Script population includes
  PowerShell; no production or test-cohort change.
* Every pre-existing evidence file from each of
  `8c3ae9179eeb82b90dc6f1172d4c662350dc0e85`,
  `7ac0f12401ed7d418aff3d75b9ee7acc26062d23` and
  `19a5f29022c80d84a52f009b462c9cfcd01de48d` remains exact at final.
  Original helper-CRLF HOLD, metadata LF-substring HOLD and native environment
  KeyError HOLD remain failures/NOT_RUN prefixes, each before servers/state/backup.
  No retrospective passing of unexecuted suffixes.
* Raw driver649f…, accepted restart v1 f396…/v2 49ed…, custody wrapper51e3…,
  format wrapper22aa… and final wrapper
  `8959448d90a9dc510c74e54a13f9e8c65f4a84292011d78ebdbfb4facefea89f`.
* In-memory literal/AST reconstruction only: accepted-helper three substitutions,
  paired-driver fifteen substitutions and fixture proof; custody HELPERS-only
  change, format one-Assert change with narrow two-node restore, namespace exact
  insertion/node restore. No old controls, main, native fixture or journey executes.
  Original paired AST proof masks four explicitly changed functions; independent
  line-by-line review above covers those actual changes instead of treating that
  coarse proof as evidence their internals are unchanged.
* Reported pair maps equal preflight maps and both exact94 Git-source maps;
  serialized map digests reproduce; only server differs. Private wheel/installed
  hashes and entry-file measurements are producer observations, not remeasured.
* Public actual result population/cut/backup/cleanup objects are internally
  consistent with the driver. JSON in Git may be LF despite Windows CRLF output;
  this does not authorize executable-source normalization.

`custody.json` records exact input SHA256/byte counts, difference populations,
historical preservation, and reviewer static checks. `manifest.json` hashes every
archive input; `SHA256SUMS.txt` hashes the ONE public-safe ZIP. The ZIP contains
only pinned already-public qualification documents/helpers/evidence and this
review. No private process logs/state/targets, actual SID/PID/port, credentials,
ciphertext values, private state hashes or private methodology source are copied.

## Non-blocking limitations / holds

No critical counterexample to this frozen narrow successful journey was found.
This is not a generic recovery guarantee:

* Stop sends one fixed owned command and awaits exit; failed stop is not retried
  and forced kill is removed. A hang may retain the owned context. Async timeout
  and finally cleanup are not a proven finite end-to-end failure-recovery guarantee;
  the success-path facts do not establish fault injection, arbitrary cleanup,
  crash recovery or complete rollback after failure.
* Native Windows ConnectEx audit visibility is explicitly limited; audit connect0
  is not absence of actual HTTP, proof of all native calls, or an OS sandbox.
* Critical byte equality covers named persistent files/profiles, not all state or
  unchanged volatile/history/log files. Decryption success plus exact same key
  and ciphertext is qualified; no schema migration or B configuration mutation.
  Returning to A on the same latest compatible state does not exercise restoration
  from the retained backup, atomic activation, installer or package manager.
* No ordinary clean-host install, protected first-access handoff/GUI, released
  semver upgrade, Docker recreate/update/release, full D02, security certification,
  human, live VPN/service, native method certification or whole-product acceptance.
  Prior accepted LOG-H/R/A/O/E/restart scopes carry without new runtime claims.
* AGENTS/handoff/goal/deployment §4 and bounded approach were read. Private pinned
  methodology/native source was not freshly recovered by this read-only reviewer;
  producer/parent authority custody is carried, not independently certified.
  G00/G17 and unresolved native gates stay HOLD. No inference of human acceptance.
* G12 actual active/wait/tokens/provider/compute costs UNKNOWN. Producer outer
 19.875 seconds is elapsed only, not measured savings. Shared one-seed/three-life
  setup is appropriate for these two dependent cuts; no comparison with duplicated
  four-life labs or general throughput superiority was measured.
* G16 remote publication/exact readback and default-branch documentation index
  remain parent-owned, not executed here. No canonical/main/index/push changes.

## Reviewer reproduction and population accounting

From this fresh review worktree, existing supported interpreter:

```text
F:/GitHub/nexus/.venv/Scripts/python.exe -B -P docs/web-control-centre/evidence/windows-update-rollback-independent-v1/verify_review.py
```

This invokes read-only Git commands, hashes public source/evidence and writes only
the review documentation packet. It performs no build/install/environment copy,
Nexus import, native ACL action, process-server launch, HTTP/DNS/socket/Docker,
VPN/GUI/viewer/handoff or private-lab read. Git subprocesses are custody reads,
not server children. No production/full/source/UI/old helper13/14/29/19 cohorts
were replayed; no new product test population is claimed.

The original producer reproduction sequence is retained in the frozen contract/
receipt inside the ZIP. It uses fixed fresh-only paths and private artifacts and
must **not** be blindly rerun: this review grants no such execution authority.
The verifier's static reconstruction is independent evidence about transformations
and public consistency only, never twenty-eight new product facts.

Reviewer execution prefix retained: the first verifier invocation exited1 at its
v2 reconstructed digest assertion because this review's expected literal was
mistyped/truncated (56 hex characters instead of the existing 64-character pin).
Raw source hashing and paired literal/AST reconstruction had passed; no native/
artifact/journey execution was reached or attempted. Corrected only the review
literal to the already frozen receipt/materialization digest
`025d488b2f7e8a4989c455ca5a26e95b3b9af92ff3d6f6722d5e5f4dfe27aa20`.
No producer code, artifact, semantic predicate, threshold or historical output
changed. This review-tool transcription correction grants no new product pass.
The corrected invocation completed exit0: unchanged packaged94/mirror94,
tests173/scripts67 Git blobs, both reported94-source maps, historical evidence,
literal/AST reconstruction and public result consistency passed. The packet has
27 members. New reviewer server/HTTP/native/product executions remain zero.
Packaging readback initially found Windows CRLF in generated review JSON versus
Git's LF index representation; generated review JSON/manifest/checksum outputs
were made explicitly UTF-8/LF, then the packet was repacked and staged bytes
checked. Immutable executable inputs were not normalized. This output-only change
does not repeat the qualification. Local commit attempt was blocked by missing
Git author identity; no identity/global configuration was invented or changed.
Parent receives the staged documentation packet for serialized integration.

Approach decision: selected read-only independent seam review over duplicate
resourceful triplet or broad unchanged regression. It closes the independent
driver/evidence review obligation only. Reopen for changed artifact, dependency,
oracle/guard/cleanup code, contradictory actual evidence or a broader acceptance
claim. Parent serializes integration/publication of the coherent unit, including
all historical failures; no subagents spawned by this reviewer.
