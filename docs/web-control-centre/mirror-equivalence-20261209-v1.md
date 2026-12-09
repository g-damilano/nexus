# Mirror equivalence validation — 2026-12-09 (L18)

Subunit receipt: MIRROR-EQUIVALENCE VALIDATE. Read-only validation; no tracked
file was created, modified or removed by this lane. Sole owned path: this file.
No credentials are reproduced.

## Pin

- Actual HEAD (`git rev-parse HEAD`): `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec`
  (matches the expected pin given to this subunit).
- `git status --porcelain -- src/nexus nexus` → empty (both trees clean; no
  staged, unstaged or untracked changes inside either tree).
- Repository-wide `git status --porcelain` shows exactly one untracked path:
  `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/`
  — owned by another lane under docs/, ignored per instruction.

Commits since the last verified baseline touched both trees symmetrically
(consistent with mirror equality being maintained):

- `74278053` "Add authenticated provider catalogue read seam over ProviderLibrary":
  `nexus/management/server.py` +17 and `src/nexus/management/server.py` +17 (plus
  docs receipt and `tests/test_provider_library_read.py`).
- `b49e9354` "feat(management): fail-closed applied-revision write boundary at
  managed success (L5)": `nexus/management/configuration.py` +40 and
  `src/nexus/management/configuration.py` +40; `nexus/runtime.py` and
  `src/nexus/runtime.py` each +11/−1 (plus docs receipt and
  `tests/test_applied_revision_boundary.py`).

## Method

1. HEAD blob comparison: `git ls-tree -r HEAD -- src/nexus` and
   `git ls-tree -r HEAD -- nexus`; for each entry, normalized the path prefix
   (`src/nexus/` and `nexus/` stripped) and compared the full
   (relative-path, mode, blob-hash) triples, including executable mode bits.
2. Working-tree drift: `git status --porcelain` on both directories (clean),
   plus an independent raw-byte SHA256 comparison (`Get-FileHash`) of every
   working-tree file under each tree against its counterpart.
3. Known-exception verification for the recorded bootstrap.py difference.
4. Import-resolution probe with interpreter
   `J:\GitHub\nexus\.venv\Scripts\python.exe`, `$env:PYTHONIOENCODING='utf-8'`,
   run from the repository root with `-B`.

## HEAD comparison results (verbatim)

- `src/nexus` file count at HEAD: **102**; `nexus` file count at HEAD: **102**.
- Files only in `src/nexus`: **none** (count 0).
- Files only in `nexus/`: **none** (count 0).
- Files in both with differing blob hashes: **none** (count 0).
- Files in both with differing mode bits: **none** (count 0; mode+hash triple
  diff = 0).

Complete identical (relative-path, mode, blob-hash) list at HEAD, sorted —
all 102 entries, verbatim output of the `git ls-tree` comparison (mode column
present; every entry is `100644` in both trees):

```
__init__.py 100644 086472a3ddeccc6f5af20285fea25b9ece78c43a
cli.py 100644 dc029597c578999501fde75b97b44ab5bdfc79b5
config.py 100644 cef37f973f68239feb5e9e75234191f51ab93938
connection_pool.py 100644 c38909c50d7c28cb9248dc710ed7d090281b6bab
controllers/__init__.py 100644 70f74a637d9613926b711c68f08a61e4077df443
controllers/base_controller.py 100644 66a5d021e38dd881c06c27fdccdd8a7753ce0e83
controllers/connection_controller.py 100644 b69a30de3788df7785da051ea241fce1c4fad7df
controllers/transaction_controller.py 100644 dc35b2033c799c2438a884ecf3c9dbb570fa254c
database/db_handler.py 100644 2d654a3e818afea7f03e41839081773e45c1aba1
debug/__init__.py 100644 fc05577d023ab722e4ca83dec2d6f7f608a1242f
debug/connection_flow_tracer.py 100644 e9807daf5d4a02ca756fc08415d03a824a391e54
executors/__init__.py 100644 50dd75ed4ea0e986ade943108ad4a877d020cf0a
executors/base_executor.py 100644 8f72d40b2cf369acfc734ba85a64034a13d0462a
executors/connection_executor.py 100644 3e0a2995748c9bd6964756beff3c15a4f82188bd
executors/transaction_executor.py 100644 3613e1c3163cef146e77c25505d89506a6bb1252
log_compat.py 100644 82a8d786bfc2ffd57b4f7f968a5c0fe03bb9a96a
logger.py 100644 5a96523cdaa2e7f0108862f52f76875fa65a8f2d
management/__init__.py 100644 41c4dd2eed76fd2aaad1cac4e7ea48b9adb9da93
management/accounts.py 100644 b46ec1e46e313ed1a59f1578e3affa3bc03a2862
management/admin_auth.py 100644 096a819d7d91970b23ee80fe2f981c559fa9e187
management/archive_custody.py 100644 7697a275bdfeb3e74258b1b11d8dc3105dd69195
management/bootstrap.py 100644 eb4d4f6095a17f8681b7b89568ddf01586741859
management/configuration.py 100644 ee393413d73b302baaec095e920283a1ae948538
management/container_transport.py 100644 2d783d9fad6a9f6c317a26c224dd52262fb9c3c6
management/diagnostic_history.py 100644 f9b0416dcb2ceda6f9efabe3a9c572dd72cec8e0
management/diagnostics.py 100644 958bc357d1899b5fe5d5f35f9e51e712b7402e21
management/events.py 100644 e780168f1f1c0ec31242288c2da1b40aa85622f1
management/history_recovery.py 100644 27d1f939e49c1328d2734e8fb1fe0187f37692c5
management/integration.py 100644 7be0d926461291a46f7c09dc827cb87303715f62
management/namespace_probe.py 100644 43ec4bc6dfa10495c96a37202b9aa5a801f9a5b8
management/namespace_worker.py 100644 ff736709ed0d18c2731535ec21b2f72246f48bd0
management/probe_broker.py 100644 17830ee1887f65c84489da35bc9ed60d329934c0
management/probe_custody.py 100644 4bed1d3cb97b325787c814019c83c1cdbd53949f
management/probe_service.py 100644 aa32fd3c18e5c000467d8da467270ac9a6112235
management/probe_socket.py 100644 b8f2e8106b20ccc9131124416e8131cd09827d91
management/probe_supervisor.py 100644 ff0677d3c406336655be4ea080feaaedfb6e211d
management/profile_library.py 100644 41871dccde313523f492e65dd1c64aa2dbf0cc9b
management/provider_setup.py 100644 8af801166a7e3875771020bdba9907173aea0a8f
management/qualification.py 100644 46e21629cc1aa4db3efcbbafb9b35852480cf971
management/runtime_adapter.py 100644 03e61f87116150016c548ca42c0406098cbdba12
management/server.py 100644 74fef880c62f729888448be9dc61d72f93d39767
management/service_assets/nexus.sysusers 100644 7795412d9783b196555e3e47a9fcbb32651eeb03
management/service_assets/nexus-management.service 100644 8b98be9a05ebaa3a7c04fb9fb4e3f490d41d7f56
management/service_assets/nexus-probe.service 100644 694af60919390eef3e1d1adf969bfbebed209a1f
management/service_assets/nexus-probe.socket 100644 eb4b8be0bd5962fa862374f83f43003a3ccb969a
management/service_assets/probe-policy.disabled.json 100644 4cba2500c7d7e76a8fa0aaaf7c84e6b86c6d5266
management/service_assets/service-contract.json 100644 e22ac16ce072c7b7681dc55d3427e1f24fe37051
management/service_control.py 100644 f270ffe88a9b07cacf078ab4e1bec4fec2143553
management/service_packaging.py 100644 b2512bf74f6207e2ebadcd3b6629be44a5c8fd64
management/state_recreation.py 100644 d724b5c9a3fa0205bbd1e7575f64a4fe6e56dad3
management/static/app.js 100644 18d99398096c3eceaa341682afb8be4c6249c63c
management/static/components.css 100644 cca6ffe49cbe588c63f1f9bdebcd7811e2f0d882
management/static/icons.svg 100644 9986cd8c5fd1d7c21e398ba4992d4a22f019848c
management/static/index.html 100644 3d53a3a0630b31ee8adf11a8c236267f16034ce4
management/static/nexus-mark.svg 100644 04ff014c96e38e0fcf5948eb193d769849ffb54a
management/static/style.css 100644 1f37d42cbe3d83dc374502494615662a5eee5b84
management/static/tokens.css 100644 b6857fdc7da4acc1f7a28007498404b3883b61ca
nexus_config.sample.json 100644 b5920d66e86cc680170fa29a95d2b5591dd435ca
observability/__init__.py 100644 ce585438ca2ca3f869d3ebd8dccac9b7714eea4b
observability/metrics_server.py 100644 a997c1a082dbe94f16f7a67672fb19cbd48bd3a4
observability/prometheus.py 100644 f911bf825ec344a1c9cd1d48ea1aa9ba38ed40b3
observability/runtime_logs.py 100644 5408f510ed24aa521fd3093bce7c4dab2c274ae6
providers/.gitattributes 100644 54cd3487b9f1d1cb62155df749d32fe86351e528
providers/__init__.py 100644 b1e9329f8b107777e66f6b3c7e515401b6720024
providers/index.json 100644 45896a2852107d7b41984d6826e2282d8e4dfaf6
providers/library.py 100644 ce7a3055c8302c8074c1465c1fcb9d53e04a3ae9
providers/README.md 100644 ba54d2eb2fdfacb7f471fb865e53ec9ec28e5023
proxy/__init__.py 100644 6376e87ee1dd3f0e63eee3a96d725f71fedf6398
proxy/proxy_controller.py 100644 7298185bf535a46194786295432d0fc8f5543a68
proxy/proxy_executor.py 100644 542b7ab57961412d6849d7654884e93240209d07
proxy/proxy_listener.py 100644 69dcd8533fceed2758dfbe9b35d6ca682cdcc2e5
runtime.py 100644 dc9af70cbae04f4dfc76bda315511b09f0a5a438
runtime_config.py 100644 1446fea3dab64fa90a578af21d112d198316d829
runtime_service.py 100644 6aeb027887399a50020b41050134f1858f6285a2
testing_cli.py 100644 976c85cedc41b7e15f3cfc6368ff5f5feb563780
tracers/__init__.py 100644 fcac9ae490c1cef7f6d71214e5a5374de7e4df9e
tracers/base_tracer.py 100644 48753875f0c2dd092e3d69a5b821d3a448c4f250
tracers/connection_tracer.py 100644 3ec6021339051b0cdc4fc68b9dce329d129b0537
tracers/transaction_tracer.py 100644 40ebe1125925d84ba69eee1f3441373e01cf7185
utilities/__init__.py 100644 d88c2e0ee2fd2f87a0ec87784d89a6c7c0a8e512
utilities/config_tools.py 100644 1084570213fc98fe402b185acc5e8481efc717d5
utilities/credentials_store.py 100644 e07d396d4107887e9a0128d6d7faa25df2d97fa6
utilities/endpoint_selection.py 100644 b8fe9a7fd5d5cf79faa620443f08d970537936ec
utilities/logger.py 100644 840e8784bfa9e60ff17204169ffcdd73decdb515
utilities/profile_inventory.py 100644 359ee8b7a85f16aae5625ae7270853970bbe0472
utilities/secret_tools.py 100644 92cd996600d874e4b74ef7bb3041a7fd15389d04
utilities/secrets.py 100644 4231d416c9a4727d188e829eb8e04e00dde16195
utilities/vpn_populator.py 100644 452be28d923ae50b519ac86b14dec62949cfef7f
utilities/vpn_registry.py 100644 47f792c5726adabc155b19799327b4b15024bd8d
utils/__init__.py 100644 2b716f8635edffe40a90bd94c0cd952525c4c9aa
utils/async_tools.py 100644 2b08f88a401c87feee66a6de93c017b8a688ca9c
utils/credentials_store.py 100644 34f404288017cfe4192b04676c66a4700e5e3fab
utils/policies.py 100644 ee63086d9fee9867c23e5821e82713625a6a0edd
utils/structured_error.py 100644 c81fe2b6f834f1dbd91bc84dbe998fe29f7b09d3
utils/vpn_populator.py 100644 5eea2e076930663b49af7dc04e43c62d92d85407
utils/vpn_registry.py 100644 4ec327fe9560f6df590b7336cb65b4f8cf5a0e02
utils/vpn_scoring.py 100644 664e1cb0cdc97cf93e080346670a5daf0d04cc3c
vpn_loader.py 100644 4df82bd04a8e436090d90692d40dc321ef4169b3
wrappers/__init__.py 100644 ccea589ddea73b76fce6245e2abed7e6b01db9ff
wrappers/base_wrapper.py 100644 a945352de44f2331c9e5688c27a10861b1273840
wrappers/http_wrapper.py 100644 9e4c491006c33c477a083e11da9748ab2e51b8ca
wrappers/https_wrapper.py 100644 9c3148279712d4d2fef986469dc237fafab148e2
```

The comparison was programmatic: sorted (relative-path, mode, blob) triple
lists for both trees were diffed with `Compare-Object`; the differing-entry
set is empty in both directions (`counts: 102 vs 102; diffs: 0`), and the mode
set is exactly `100644` in both trees. Notable pins explicitly verified equal:
`management/bootstrap.py` `eb4d4f6095a17f8681b7b89568ddf01586741859`,
`management/server.py` `74fef880c62f729888448be9dc61d72f93d39767`,
`management/configuration.py` `ee393413d73b302baaec095e920283a1ae948538`,
`runtime.py` `dc9af70cbae04f4dfc76bda315511b09f0a5a438`.

## Working-tree comparison results (verbatim)

- `git status --porcelain -- src/nexus nexus` → empty output (clean).
- Independent raw-byte SHA256 comparison of all 102 working-tree files:
  `worktree raw-byte mismatches: 0 over 102 files`.
- Only untracked path in the whole repository:
  `?? docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/`
  (docs/, another lane's evidence dir; ignored per instruction).

## Known exception: bootstrap.py

The task brief referenced "scripts/bootstrap.py" with a one-byte mirror
difference. Verbatim checks:

- `git ls-files scripts/bootstrap.py` → **no output** (not a tracked file).
  No `nexus/scripts/bootstrap.py` or `src/nexus/scripts/bootstrap.py` exists
  either. The repo-root `scripts/` directory contains no `bootstrap.py`.
- The documented known difference is in **`management/bootstrap.py`** (packaged
  `src/nexus/management/bootstrap.py` vs root-mirror
  `nexus/management/bootstrap.py`). Recorded verbatim in
  `docs/web-control-centre/provider-setup-state-v1.md`: "Whole-tree audit: 101
  files are raw-byte equal; unchanged `management/bootstrap.py` has an existing
  one-byte newline-encoding difference. Both committed blobs are identical
  (SHA256 `f47515aa075490b1d9a3aea1123ab4c57bb73b962d436041cf935f31c90c8e3b`)
  and both workspace files equal that blob after CRLF normalization. Preserve
  this unrelated checkout detail; do not silently rewrite it as part of
  provider work." Corroborated by
  `docs/web-control-centre/evidence/recovery-incomplete-v1/independent/INITIAL-HOLD.md`:
  "Bootstrap raw-byte difference is newline encoding only."

Verification at current HEAD and current working tree:

- Both committed blobs are identical: `100644 blob
  eb4d4f6095a17f8681b7b89568ddf01586741859` for both paths.
- Blob content SHA256 (computed via `git cat-file blob` + SHA256): length
  **15370**, SHA256
  `f47515aa075490b1d9a3aea1123ab4c57bb73b962d436041cf935f31c90c8e3b` —
  **exactly the recorded pin still matches**.
- The working-tree one-byte raw difference **no longer exists**: both working
  copies are byte-equal — length **15701** each, SHA256
  `42820EB849482CD60ABF6B6F7029821AB9370ED4A79EE997009F8C921662DE64` each,
  byte-by-byte comparison `raw byte equal: True` (first-difference scan found
  no differing offset). Both are CRLF-normalized working copies (15701 =
  blob length 15370 + 331 newline expansions), i.e. both workspace files equal
  the committed blob after CRLF normalization, exactly as the record describes.
- Nothing was fixed or rewritten; the recorded state is preserved. The delta
  recorded at the earlier audit (one side CRLF, the other LF in the working
  tree) has been resolved by the current checkout state: both sides now carry
  identical raw bytes. This is recorded, not silently altered.

## Import-resolution probe (verbatim)

Interpreter: `J:\GitHub\nexus\.venv\Scripts\python.exe`,
`$env:PYTHONIOENCODING='utf-8'`, run with `-B` from repo root
`H:\nexus-wcc-v01`:

```
$ python -B -c "import nexus; print(nexus.__file__)"
H:\nexus-wcc-v01\nexus\__init__.py
$ python -B -c "import nexus.management; print(nexus.management.__file__)"
H:\nexus-wcc-v01\nexus\management\__init__.py
$ python -B -c "import nexus.management.bootstrap; print(nexus.management.bootstrap.__file__)"
H:\nexus-wcc-v01\nexus\management\bootstrap.py
$ python -B -c "import nexus.management.configuration; print(nexus.management.configuration.__file__)"
H:\nexus-wcc-v01\nexus\management\configuration.py
$ python -B -c "import nexus.management.server; print(nexus.management.server.__file__)"
H:\nexus-wcc-v01\nexus\management\server.py
$ python -B -c "import nexus.runtime; print(nexus.runtime.__file__)"
H:\nexus-wcc-v01\nexus\runtime.py
```

All probes exited cleanly (no import errors). Bare `import nexus` resolves to
the **root mirror** (`nexus/`), confirming the invariant that unqualified
imports resolve through the historical root mirror; the packaged `src/nexus`
is the source-of-truth tree that the mirror must track.

## Verdict

**MIRROR-EQUAL**

- At pin `eb9e7fdadfe19708498da53fe7c2ea782ba6d0ec`, `src/nexus/` and `nexus/`
  are byte-equal: identical 102-entry (path, mode, blob) sets, zero
  one-sided files, zero differing blobs, zero differing modes.
- Working trees are clean and raw-byte-equal (0/102 mismatches), with the only
  untracked path under docs/ belonging to another lane.
- The recorded bootstrap.py committed-blob pin
  (`f47515aa…c8e3b`, git blob `eb4d4f60…1859`) still matches exactly; the
  historical one-byte working-tree newline difference is no longer present —
  both working copies are now byte-identical CRLF-normalized files. Recorded
  verbatim above; nothing rewritten.
- Bare `import nexus` resolves to the root mirror `nexus\__init__.py`; seam
  modules (`nexus.management.bootstrap`, `nexus.management.configuration`,
  `nexus.management.server`, `nexus.runtime`) import cleanly from the mirror.
- No mismatch requiring BUILD-line input was found. Mirror retirement remains
  separately qualified per AGENTS.md; this receipt does not authorize it.
