# Independent pre-execution recipe review

Verdict: **HOLD** (recipe instrumentation only; no production change requested).

Date: 2026-12-05. Assigned base: `70f0fbb6ce38c68009cd8fdceec3cb75efdb7ae8`; assigned main README identity: `ed42a9337396f30666db23b444710826cb5c6518`. These remote identities were supplied, not independently fetched in this network-prohibited review.

## Blocking findings

1. `replay.py:44` does not implement the requested denial of all Python-audited process-launch paths. It denies `subprocess.Popen`, `os.system`, and `os.posix_spawn`, but omits `os.spawn` and Windows `os.startfile` / `os.startfile/2`; `os.exec`, `os.fork`, and `os.forkpty` should also be covered for an unambiguous process-denial contract. Repair this recipe guard, not application source. Native calls that do not emit these events remain outside Python-audit assurance.
2. `replay.py:54-55` silently excludes write-opens outside ROOT during actual `main` calls. Consequently line 107 establishes only “captured in-root pathname write-opens have a lock basename,” not the requested “only lockfile write-opens.” Record all armed pathname write-opens and check exact expected lock paths for each case (not merely the basename); fail on any other path. Preserve appropriate handling of integer-fd reopen events without publishing private paths/content. This is an observer gap, not evidence that the installed application performed an external write.

Neither issue justifies source churn, a wheel rebuild, more wrappers, or running the application before re-review.

## Independently verified, without application execution

- Read public custody and private shipping custody: parsed documents equal.
- Hashed all 95 retained installed package files: exact match to public custody, no added package files.
- Retained wheel SHA-256 equals `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`.
- Parsed recipe with `ast.parse` under `F:/GitHub/nexus/.venv/Scripts/python.exe -B -I`; syntax PASS, recipe not imported or executed.
- Read actual installed bootstrap. Complete/partial marked startup calls acquire the native instance lock, then `prepare_state` rejects the marker before identity/key validation, token issuance, app creation, or listener startup. Exact expected stderr and return 1 match `BootstrapError` handling.
- Marked-source recreation validates canonical source file metadata and profiles directory, acquires source lock, then rejects the marker before `_snapshot` reads critical bytes or creates destination. The complete fixture satisfies those prerequisite shape checks; the partial fixture is used only for startup.
- Actual installed `main(argv)` uses its real parser/imports/native lock implementation; no `create_app` or `web.run_app` replacement. Aiohttp/server imports occur before startup marker rejection; origin checks and denied-operation monitoring therefore matter.
- ROOT creation uses `exist_ok=False`, not deletion or reuse. Fixtures use new paths and create-only writes. Snapshot logic excludes only lockfiles, hashes fresh fixture file contents (including its newly generated key), records token inode/size/mtime without token contents, and includes directory names. No key hash enters public report.
- Reacquiring the native lock after each refusal is a relevant release check. ACL changes are real native ctypes operations and are not byte-write evidence; do not claim all metadata globally unchanged.

## Source identities (SHA-256)

| Input | SHA-256 |
|---|---|
| Reviewed `docs/web-control-centre/evidence/recovery-incomplete-v1/replay.py` | `f1aaef0a2f9256b648b051db73d28d04e1bd76911f406f40bebcb53f48f2e64a` |
| Public `installed-v2-custody.json` | `6a2d82f503a3a7debf1af967f5df62266561eb70c047959fd3975bbd9f8965e4` |
| Installed `nexus/management/bootstrap.py` | `0b123a27221feb8d8243084df69716ecfbe438aefe9cde817665df7cdc191d5c` |
| Working source `src/nexus/management/bootstrap.py` | `f5dd06231729a3cb456035ed3ac240296fc2e2db592a2167fa54cdd38e500509` |
| Installed and source `management/state_recreation.py` | `e9a7fc9b2a71e4a2055a32d09d5b1a902f01d78abac7e19a4f56a08c78110301` |

Bootstrap raw-byte difference is newline encoding only: independent CRLF-to-LF normalization comparison was equal. The installed custody hash, not working-source raw hash, is the execution pin.

## Scope, selection, and handoff

Qualification-only acceptance work is preferable here to extra wrappers/source changes: the missing evidence is actual installed refusal, not a demonstrated runtime defect. Selected independent action was static call-order/custody/oracle review; application replay is NOT_RUN. Existing reported two-test result and initial selection failure were not rerun, replaced, or counted as independent evidence.

No application module import, fixture creation/read, existing application state read, token/key read, network, Docker, desktop, service, VPN, subprocess application runner, source edit, or delegated reviewer was used. Only this external review artifact was written. Shell-launched Python performed standard-library static parsing and package/custody hashing.

Read handoff, authority recovery receipt, and bounded execution-approach instructions. Exact private directive/native originals were not recovered in this network-prohibited review; substitute is explicitly scoped independent source review, not native-method certification. Full native G00–G17, human, desktop/viewer, actual fault/interruption restore, ordinary installation, security/accessibility, integrated/end-to-end, protected handoff and automatic-repair acceptance remain held. A controlled marker fixture represents interruption; it is not real power-loss evidence. Python audit is not an OS sandbox.

Next: repair only the two recipe instrumentation gaps, return the new recipe hash for focused re-review, then execute only after scoped acceptance. Do not rebuild retained95. Actual time/provider cost unavailable; no efficiency or convergence claim. No commit, publication, remote readback, or index change performed by this reviewer.
