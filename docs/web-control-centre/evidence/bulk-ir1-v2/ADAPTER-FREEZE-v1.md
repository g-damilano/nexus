# Adapter/evaluator freeze v1 — before candidate execution

Original FREEZE-v1.md remains unchanged, SHA-256 87f5df9c05c52235deaf1c9e666b1f7db8f5478e8fee11d0c01a467eec989f66.

Candidate: g-damilano/nexus commit a14c621edae943ea5305a385434abf9e2618ccf7. Exact full archive materialization at source-a14 (3227/3227 Git files, no exclusions), both core.autocrlf=false and core.eol=lf on archive command. All materialized bytes individually checked against ls-tree raw blob identities; 93 package/root mirror pairs identical. Full source-manifest.json SHA-256 5033d219423d2390deee75cdf46a6aae86999fb2ecf11a413242271c9985e536. Archive SHA-256 05c6d26bff1293e252539b4b6347356837599b13c268200aa421aa3b0636a365. No edits or test artifacts may enter source-a14.

Frozen evaluator.py SHA-256 8c15b0dbde0908f8b426da64ed7ad71fde6de73160169bce4e95e48859853be9.
Frozen test_independent_contract.py SHA-256 42abfa3a59be1e90a1e0f8b0ee8d45b60220003db4afae1d324520715a76fe95.

Candidate key raw hashes match parent-supplied identities:
- src/nexus/management/profile_library.py and root mirror: blob41871dccde313523f492e65dd1c64aa2dbf0cc9b, SHA256265e5ad9c35beb22eb463d68bda50c96a5895d3c84c9857bb6a6d2f6dcfcebf2.
- src/nexus/management/server.py and root mirror: blob63a2ff3224ea52d985bc14442996c9e53a7684c5, SHA256ffaa509750be3fc417d55f6d53442072b264a7566b400d494c6eb40643585016.

## Minimal semantic mapping and fixed population

37 independent cases intended, fixed before execution:
- test_B01_B02_B08_order_mixed_existing_and_state (1): ordered mixed locations, new/import-held/same-target/preexisting duplicates and later valid success; exact full profile bytes and unrelated root state bytes; bounded old single accepted/conflict/hold. Exact config-byte preservation is the membership/account/credential/revision oracle, not a new runtime test.
- test_B03_preflight (17 named variants): count/shape/keys/late-invalid/JSON/duplicate/nonfinite/media/encoding/item+total overflows; empty ledger, no importer call and no published files.
- test_B04_decoded_boundaries (4): 1MiB-1,1MiB,2MiB total,32 entries at2MiB total.
- test_B04_raw_utf8_and_legacy_caps (3): actual UTF8 bytes at3MiB-1/exact/+1; canonical non-ASCII location refusal after valid shape; old route/default caps unchanged.
- test_B05_B07_single_file_parity (6): canonical valid/invalid filename/location/unsupported/unsafe/missing dependency; expert canonical import and HTTP single route comparisons; no target publication/stage retention on hold.
- test_B06_B07_uncertainty (5): controlled before/after canonical exceptions, invalid postwrite projection, unknown postwrite reason, canonical second sync-directory fault after publication. Accepted prefix retained, exact call count, unconfirmed second row and unattempted suffix, safe fields/canaries.
- test_B09_controlled_lost_delivery (1): fixture raises only AFTER socket-free handler completion; verifies files and exact calls, no retry. This is NOT real network loss or network-cancellation evidence.

All names map to original B01–B09, not additional framework/product requirements. No producer test functions will execute. Only existing Requests transport fixture is reused. test_B01 config state setup uses existing synthetic service-create route, never runtime action. Snapshot bytes remain private in memory, are never printed or published. Evaluator requires exact ordered rows/files/call trace and prohibits claim flags; nine controls plus positive run independently before any candidate tests. Snapshot equality supplements evaluator for unrelated state. B05 compares canonical outcomes directly rather than duplicating parser policy.

## Side-effect/guard review and execution ceiling

Reviewed scripts/safe_pytest.py in full, Requests fixture, synthetic PROFILE, candidate importer/route/JSON helper and bootstrap prepare_state/private_write/_private_permissions. Existing fixture prepares only newly owned synthetic state; its intrinsic Windows ACL initialization is existing product fixture behavior, not a host permission repair or privilege change. No ACL overrides, permission bypass, real profiles, credentials or tokens will be exported. Requests.login is routine fixture initialization only; no auth/security negatives, session transitions, expiry/viewer tasks or token extraction assignment. No producer security/symlink/cancellation tests selected.

Existing launcher puts src/nexus first, disables plugin autoload, removes Nexus/VPN ambient configuration, creates disposable state, forbids application bind/connect/DNS/process operations and checks imports. Its guard self-check intentionally verifies prohibited calls are blocked before execution (stdlib asyncio self-pipe exception only). No listener starts. It is not an OS sandbox. New tests use only own files, canonical importer, same parser, in-process fixture requests and narrow monkeypatches. No subprocess in tests. Any unexpected guard event or tooling block stops task; do not adapt around it.

Commands use F:/GitHub/nexus/.venv/Scripts/python.exe -B, PYTHONDONTWRITEBYTECODE=1, LOCALAPPDATA=<owned>/appdata and TEMP/TMP=<owned>/temp. Existing safe_pytest thereby keeps its own TemporaryDirectory/basetemp on G:. pytest cache and all logs/XML/collection output go to owned results/cache outside source. No global environment/dependency changes.

Sequence: (1) evaluator.py positive+9 controls; (2) existing safe_pytest --check-guard; (3) safe_pytest external test_independent_contract.py --collect-only with external cache; save exact nodes; (4) same37 population with -x and JUnit/log; (5) post-source hashes/custody and compact sanitized outcome. Freeze population does not grant permission to ignore collection mismatch. Any first critical application counterexample: stop, preserve root cause/evidence and remaining NOT_RUN; no production repair/oracle weakening or expansion. Fixture/infrastructure failure also remains explicit and cannot be relabelled application failure.

No broad population, browser, wheel/install, listener, Docker/native/VPN/live, release, branch/main/index mutation or push. B09 claim inspection observes candidate contract explicitly disclaiming retry/rollback/atomicity/exactly-once/interprocess and network-cancellation guarantees. Installed transport, browser recovery/expiry/drafts, L03 UI and human/full-product acceptance remain HOLD. Native-method and viewer holds unchanged. Candidate execution still NOT_RUN at this freeze.
