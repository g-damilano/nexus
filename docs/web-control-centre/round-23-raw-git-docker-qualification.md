# Round 23 follow-up — exact raw-Git Docker qualification

Source qualified: `d93fd7dd56b82c2c13d4f9f493ecc65d4aeec707`.
This is an evidence/harness follow-up, with **no production or test-oracle
changes**. Earlier CRLF evidence, nine collection errors and provenance
clarification remain intact.

## Exact artifact custody

A new isolated G-drive source context was materialized using:

```text
git -c core.autocrlf=false -c core.eol=lf archive --format=tar d93fd7dd56b82c2c13d4f9f493ecc65d4aeec707
```

Every one of **1,393 extracted files** was checked against its raw Git blob
identity using the Git blob header and SHA-1, plus independently recorded SHA-256.
Both source mirrors were checked exactly. This includes normative design assets,
packaging fixtures, source, scripts and tests. The release build used the existing
Dockerfile-specific allowlist. No earlier context was overwritten.

Runtime image:
`sha256:c717a4caa281974c6363e74dd7578c957e9b128b1ac00ad1e0b911664cf4b5c1`.

A read-only inspection in the actual running candidate proves **78/78 installed
Python files and all 92 installed package files exactly equal raw Git bytes**.
All have zero CRLF sequences. No newline normalization is used as an acceptance
oracle in this replay.

- [Installed raw-byte proof](evidence/round23/raw-git-installed-source-proof.json)
- [Source/input hashes](evidence/round23/raw-git-input-manifest.json)
- [Actual HTTP/persistence result](evidence/round23/raw-git-management-after.json)

The exact-source management replay on host loopback port **18766** passes
protected first access, authentication/origin/forwarding rejection, synthetic
desired-state save, non-root permissions, restart, recreate and idle SIGKILL.
State/identity/key/profile persistence and session revocation pass. No private
state digests or tokens are published. No live routing, OpenVPN, TUN, service
port publication or browser acceptance is claimed.

The parent's preview on 18765 was not restarted/stopped or otherwise changed.

## Installed Linux tests

A **separate development image**, based on the verified runtime image, adds the
test requirements pytest **9.2.0** and pytest-asyncio **1.5.0**, with their
dependencies. Runtime dependencies were not changed.
It contains the complete public source fixture archive; it does not acquire
private qualification data. The application import authority is installed
site-packages, checked by the existing installed-test adapter.
The [actual environment](evidence/round23/raw-git-environment.json) records Python
3.12.10 and every installed distribution/version in that development image.

Final development image:
`sha256:f4742746ed8fe4e95d1dd9145db3ae40d27b2ac3bf5a96f5a32fe760566fe7a1`.

The final fixture payload was created by enumerating raw Git manifest entries,
not copying a working directory. Read-only extraction from the stopped actual
test container verified **all 1,393 fixture files against raw Git bytes**, with no
extra files. See [fixture/hardening proof](evidence/round23/raw-git-test-fixture-proof.json).
The original `scripts/safe_pytest.py` is included unchanged. The existing adapter
only selects installed site-packages and changes its descriptive import message;
network/process restrictions and four deselections remain unchanged.

Containers use UID/GID 10001, network `none`, read-only root, all capabilities
dropped, no-new-privileges, 128 PIDs, 1 GiB memory, two CPUs and a bounded 512 MiB
`/tmp` tmpfs.

| Population | Actual final result |
|---|---|
| Same seven-module Docker/bootstrap/security scope | **73 passed, 1 skipped**, 1.36s; exit 0; no blocked events |
| Complete 84-module tracked test population | **1,899 passed, 5 failed, 4 skipped, 4 deselected**, 24.17s; exit 1 |
| Broad collection | 1,912 collected; 1,908 selected; **no collection errors** |

The scoped skip is Windows-only DACL metadata. Broad skips are that test and the
three existing explicitly deferred failure simulations. The four unchanged
deselections are the metrics listener, runtime upstream proxy and two synchronous
OpenVPN-help probe tests.

Evidence:
[scope output](evidence/round23/raw-git-scoped-linux.log),
[full sanitized output](evidence/round23/raw-git-full-linux-sanitized.log),
[exact selected nodeids/outcomes and deselections](evidence/round23/raw-git-full-nodeids.json).
Original stdout/stderr and build logs remain privately on the approved G drive;
the public full output elides generated encrypted backup material and isolated
temporary paths.

### Five failures: retained, not suppressed

1. `test_history_recovery.py::test_encrypted_backup_preview_corrupt_repair_and_historical_projection`:
   the fixture creates an interrupted-history file with `Path.write_bytes`,
   obtaining POSIX mode **0644** under the test image's default umask. A read-only
   Python exception trace reproduces `HistoryError("history_file_rejected")` with
   mode 0644 at the existing private-file validation boundary. This is a fixture
   versus POSIX security-contract mismatch; it does not justify weakening the
   security check. The failure remains. See
   [layer diagnosis](evidence/round23/raw-git-history-layer-diagnosis.log).
2. `test_testing_cli.py::test_gather_environment_snapshot_contains_expected_keys`
3. `test_testing_cli.py::test_format_functions_produce_text`
4. `test_testing_cli.py::test_cli_main_diagnostics_json`:
   these three enter stdlib `platform.platform()`, which attempts `uname -p`.
   The unchanged audit guard blocks `subprocess.Popen` **before execution**.
   The broad run reports exactly three blocked events and therefore cannot pass.
   These are Linux/stdlib environmental-query seams in diagnostic tests, not VPN
   execution or permission to allow subprocesses.
5. `test_testing_cli.py::test_cli_container_invokes_docker`:
   the test stubs Docker execution, but installed `nexus.testing_cli` resolves
   its developer Dockerfile relative to site-packages, where that checkout-only
   file is absent. It returns 1 before the stub is called. This is an installed
   expert-CLI packaging/path assumption, not missing test-image fixtures.

No tests were edited, xfailed, deselected additionally or given an expanded
audit allowlist. No umask workaround, root application or production change was
introduced to obtain a greener result.

## Fixture failures and boundaries

The earlier nine collection errors remain in the original evidence. Eight
concern helper scripts now present in the exact public fixture archive. The old
ninth, `test_ci_management_probe.py`, came from the original working-tree bundle
and is **not tracked at the qualified source commit**. The previous fixture had
85 modules; this exact Git population has 84. That unrelated file was neither
deleted nor silently added to the qualified commit. Thus this is not a claim
that the old 85-module population was replayed unchanged.

An initial development bundle copied after the host runner's private-token
export contained host-generated source `.pyc` files. Its scoped and broad results
were identical, but a fixture audit correctly refused to call the payload exact.
It is retained privately. The final development image above was rebuilt from
manifest-enumerated files and both populations were rerun. The production image
was built before that host import and is unaffected. An initial single-node
diagnostic invocation also found the existing launcher's relative node-ID path
limitation; the corrected diagnosis uses the test module plus `-k`, without
changing the launcher or tests.

## Gate boundary

**PASS:** exact raw-Git artifact custody and bounded Docker management/73-test
installed-Linux qualification for source `d93fd7dd`.
**HOLD:** full installed Linux regression, with the five failures above.
An integrated UX/runtime source newer than `d93fd7dd` is a distinct artifact and
requires coordinator comparison/replay; this receipt does not automatically
qualify it. Browser UX acceptance, ordinary installation/release distribution,
live VPN/service routing, Linux-native installation and native G00/full G17
remain separate holds. No deployment/release publication or remote push occurred.
