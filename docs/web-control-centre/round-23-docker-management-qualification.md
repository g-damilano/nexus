# Round 23 — actual Docker/Linux management qualification

Scope: isolated management-only candidate; **not** a release, native installer,
live routing qualification, UX acceptance or native-method certification.
Integration base: `1becb49c2b5b1259266e09a5772b172968476526`.
The original candidate was frozen from `81be752260105e318baf2a2e87b87d6dd71a54e3`
plus the bounded Docker changes. The intervening base update is documentation.
Coordinator retains Git integration/publication authority; this worktree does not
merge or publish runtime changes.

## Change and actual experiment

The application deliberately binds management to loopback. Ordinary Docker bridge
publication therefore could not reach that listener. The explicit
`--container-gateway` adapter now runs a bounded raw TCP relay on container port
8766 to the unchanged application on container loopback 8765. It is restricted to
non-root Docker Linux and never enabled by ordinary native startup. It does not
rewrite Host, Origin, authentication, CSRF or forwarding headers. One application,
one schema and one authority remain.

Compose publishes only host `127.0.0.1`, uses a dedicated default bridge, drops
capabilities, denies privilege escalation, uses a read-only root and persists the
same protected state volume. No Docker socket, OpenVPN or TUN is supplied.
The application still uses the advertised host port to validate browser origin.
The bridge permits ordinary egress; this is **not** a network-isolation claim.
No VPN or external probe was executed by the qualification.

`scripts/management_container_qualify.py` is an **expert qualification runner**,
not the normal-user installer. It checks the actual Windows known-folder location,
G: Docker storage, local named-pipe Linux engine and immutable image identity
before creating uniquely labelled resources. After an ambiguous run failure it
inspects ownership before stopping anything; absence, unowned resources and
unknown cleanup are distinguished. Seven new offline tests protect capture,
inspection and ambiguous-run cleanup. No unrelated resource is stopped or pruned.

## Replayed evidence

| Population / operation | Actual result |
|---|---|
| Previous Windows baseline | 50 passed, 1 skipped; original receipt retained |
| Existing corrected Windows scope | 66 passed, 1 skipped; original receipt retained |
| Isolated Windows scope, including seven runner tests | **73 passed, 1 skipped**, 5.42s; no blocked events |
| Actual Linux installed-package scope, same seven test modules | **73 passed, 1 skipped**, 0.82s; no blocked events |
| Empty-volume start and host HTTP access | PASS |
| Unauthenticated API, foreign Host/Origin, forwarding-header rejection | PASS |
| First login, synthetic profile import and desired service save | PASS; `runtime_applied=false` |
| Non-root state/key modes, no capabilities/OpenVPN/TUN | PASS |
| Restart / recreate / idle SIGKILL | PASS; config/profile/key/identity digests preserved; sessions revoked |
| Qualified preview remains running | PASS; management only |

The Windows skip checks POSIX mode bits; Linux instead skips Windows DACL
metadata. The Linux test image adds exactly pytest 9.2.0 and pytest-asyncio 1.5.0
to the candidate image; the runtime image does **not** acquire test dependencies.
The test container is UID/GID 10001, network `none`, read-only, all capabilities
dropped, with bounded `/tmp` tmpfs. `tests/docker_installed_safe_pytest.py` reuses
the existing audit guard and import checks, changing only its source root to
installed site-packages. The successful output explicitly confirms installed
imports. Test fixture source is not the import authority.

Seven-module scope: `test_docker_qualification_runner.py`,
`test_management_container.py`, `test_management_container_review.py`,
`test_management_bootstrap.py`, `test_management_packaging.py`,
`test_management_server.py`, `test_management_security_review.py`.

Artifacts and exact source/image/hardening evidence:
[qualified artifacts](evidence/round23/qualified-artifacts.json),
[Docker HTTP/persistence replay](evidence/round23/docker-management-after.json),
[Windows](evidence/round23/isolated-windows-final.log),
[installed Linux](evidence/round23/installed-linux-final.log).
The frozen build uses CRLF; carried working files use LF. Artifact evidence
records both exact byte hashes and verified LF-normalized equality, not a false
claim that differing line-ending bytes have equal hashes. Both source mirrors
remain equal.

## Preserved failures and review

- Initial loopback-only bridge publication was inaccessible from Windows.
- An early readiness fixture did not establish internal readiness; a corrected
  fixture later proved internal health 200 without Windows publication.
- A candidate using an `--internal` bridge likewise had internal health 200 but
  no Windows-published access on this Desktop engine. Matching the supplied
  Compose's ordinary dedicated bridge resolved the issue. Both before receipts
  remain in `evidence/round23/`.
- One subsequent run passed every container check but failed host preview-token
  export with `ModuleNotFoundError` under dependency-free system Python. It
  stopped its owned container and remains a failed run:
  [receipt](evidence/round23/preview-export-interpreter-failure.json).
  Replaying with the supported repository venv passed.
- Broad Linux collection was attempted with an incomplete fixture bundle:
  **nine collection errors**, no execution claim. Missing scripts, not an
  application failure, are shown in the retained
  [log](evidence/round23/linux-broad-fixture-failure.log).
  This does not establish a full Linux regression pass.
- The test-image builder rejected a bare local image ID in `FROM`; the verified
  existing local tag was used instead, with image ID readback. A G: read-only
  host bind was unavailable to this Desktop daemon, so public test fixtures were
  copied into the separate development image instead. Private build logs remain
  outside the repository.

The actual independent reviewer owns
[independent-review.json](evidence/round23/independent-review.json) and the 19-case
review test module. Their report was copied unchanged. This agent's later runner
tests and dynamic Docker replay are single-agent validation, not an additional
independent review.

## Private custody, replay and holds

All newly created image/container/cache/volume data use the already-relocated
Docker engine on the authorized G-drive Docker storage. Private qualification
inputs, logs, tokens and retained resources stay in the approved private G-drive
qualification workspace, never build inputs or Git.
Runtime image:
`sha256:0a42af702807788b0286746ff6c2e77ff96c01e28d774c679a65bc3080f247e7`.
Development test image:
`sha256:c5d472137593b7a77c151abdf3513d6b3131bf727fdfa17b5db3667b9a0e5060`.

Replay the expert runner with the supported venv, explicit local Docker executable
and context, immutable image ID, G: source/workspace and optional `--keep-running`.
For installed tests, build a separate development image from the verified
candidate with the two exact test dependency versions; copy the reviewed tests,
offline launcher and packaging fixtures to `/qualification`; run
`python /qualification/tests/docker_installed_safe_pytest.py` with the seven
modules above, `-ra -p no:cacheprovider`, under the hardening described above.
Private exact commands and frozen manifests remain alongside qualification data.

Preview URL: `http://127.0.0.1:18765`. Browser credentials are communicated privately
to the coordinator; no browser automation or visual acceptance is claimed here.
The desired synthetic service is not running and publishes no service port.

Open: complete ordinary installer and image distribution; clean-host Linux
native journey; full Linux regression fixture replay; browser/UX remediation;
upgrade/rollback/mount-failure matrices; reserved container-internal ports versus
future live service ports; authenticated transport for remote exposure; actual
isolated live routing. Private methodology recovery remains with the coordinator;
this subtrack does not certify method authority or close G00/G17. No human
acceptance is inferred.

## Append-only provenance clarification after freeze

An initial uncommitted draft inverted the newline descriptions. This was
corrected **before** commit `bf6b0b748dc273842780725bf22c0a81cda7cfa5`:
its lines 70–71 correctly say frozen CRLF, working LF. The original committed
receipt's raw-Git SHA-256 is
`66ad833b2a05c67f21b63323877ffdd1d3aeba3818cf7a947f41bff3b14cb222`.
The original committed `qualified-artifacts.json` is retained unchanged; its
raw-Git SHA-256 is
`c16fb89f62eb8cabf1feca2eddc484a451df72905060eb494cf035294d57f4fb`.

A subsequent read-only `docker exec` inspected every installed Nexus Python
source file in the **same running image**, without restarting/stopping the
preview or changing application state. All **78 installed Python files match
their frozen build input byte hashes exactly**. All 78 differ from committed
raw-Git bytes, and all 78 become exactly equal after CRLF-to-LF normalization.
Both raw hashes and actual newline counts are recorded per file in
[installed source byte provenance](evidence/round23/installed-source-byte-provenance.json).
Committed hashes were obtained with binary `git show HEAD:path` capture, not a
checkout/archive with platform newline conversion.

Consequently, the actual Docker HTTP/auth/persistence qualification and installed
Linux tests qualify the **CRLF-built candidate**, not an exact raw-Git LF build.
This is a line-ending-only source difference verified across every installed
Python file, not byte identity between different artifacts. **Exact raw-Git LF
combined rebuild/replay remains HOLD**, owned by the coordinator. No semantic
or byte-equivalence wording here substitutes for that artifact-specific replay.

### Later exact-source replay

The [raw-Git follow-up](round-23-raw-git-docker-qualification.md) now records a
separate LF-built artifact from `d93fd7dd`, with exact installed-byte proof and
73 passing scoped tests. It preserves, rather than replaces, this CRLF-candidate
receipt. Full installed Linux regression remains HOLD: 1,899 passed, five
explicitly retained failures, four skips and four unchanged deselections.
