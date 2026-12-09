# start_docker.sh Credential Remediation Receipt — 2026-12-09

BUILD subagent slice; base HEAD 101638e6 (feature/web-control-centre-v01). No commit/push performed; working tree left for orchestrator review/replay/commit.

## Defect and fix
- Defect: scripts/start_docker.sh line 39 hardcoded the NEXUS_CREDENTIAL_KEY value inline in the docker run invocation (referred to here only as "the hardcoded value at line 39"; never reproduced in any artifact).
- Fix (scripts/start_docker.sh only):
  - Runtime resolution with fail-fast semantics, placed BEFORE any docker action (ahead of docker build): use NEXUS_CREDENTIAL_KEY env var if set and non-empty; else read operator secret file from NEXUS_CREDENTIAL_FILE (missing file -> stderr error + exit 1); else print operator instruction to stderr + exit 1.
  - docker run passes the resolved key as `-e NEXUS_CREDENTIAL_KEY="$NEXUS_CREDENTIAL_KEY"`; no new literal.
  - All other behavior preserved: image name, Dockerfile path, config/regions existence checks, volumes, --cap-add=NET_ADMIN, --device /dev/net/tun, all seven -p mappings, --rm -it, image arg, trailing bash. Diff: 19 insertions, 1 deletion; LF line endings preserved.

## Owned paths (written)
- scripts/start_docker.sh (modified)
- tests/test_start_docker_credential.py (new; frozen oracle; structural/text-only, in-process)
- docs/web-control-centre/start-docker-credential-remediation-20261209.md (this receipt)

## Replay
- Command: `$env:PYTHONIOENCODING='utf-8'; J:\GitHub\nexus\.venv\Scripts\python.exe -B -P scripts/safe_pytest.py -q -o addopts= -p pytest_asyncio.plugin tests/test_start_docker_credential.py`
- Result: **7 passed in 0.04s**; offline guard blocked events: []; **EXIT=0**.
- Oracle population (7 tests): shebang + set -euo pipefail retained; no inline literal (quoted / unquoted / generic long base64-like run); NEXUS_CREDENTIAL_FILE secret-file option; fail-fast non-zero exit with stderr instruction before docker build and docker run; env-var pass-through form in docker run; preserved-behavior fragments (image, volumes, ports, flags); balanced double quotes.
- Negative control: identical oracle regexes evaluated in-memory against the HEAD pre-fix script fail 4/6 checks (no_quoted_literal, no_b64_run, secret_file_option, passthrough_env) and pass 6/6 on the worktree — the oracle genuinely detects the defect.
- No subprocess execution from tests; no bash/docker invoked anywhere in the oracle.

## Other occurrences of the literal (reported only, NOT fixed — out of scope)
- nexus_config.json (repo root, tracked): 2 occurrences in the worktree; also present at HEAD. Runtime config file — out of owned scope.
- Git history: occurrence count changed in commits b3c1a385 ("Add startup script for Docker development environment") and f2708bde ("nexus_config"); literal present in the HEAD tree.
- No occurrences found in src/nexus, nexus/ mirrors, docker/, scripts/ (post-fix), or the untracked evidence directory.

## Holds
- No commit/push (orchestrator owns that step).
- nexus_config.json occurrences not remediated (not an owned path).
- Key rotation and history scrubbing not performed — separate authorization required.
- Known pre-existing baseline failure test_connection_executor.py::test_probe_egress_identity_binds_interface: not run, not touched (unrelated per directive).
- Pre-existing untracked docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/ left untouched (not owned by this slice).

## Next frontier
- Orchestrator: review diff + oracle, replay, commit on the feature branch.
- Decide handling of the two nexus_config.json occurrences and whether credential rotation / history scrubbing is authorized.
- Operator note: start_docker.sh now requires NEXUS_CREDENTIAL_KEY or NEXUS_CREDENTIAL_FILE at invocation; fold into deployment docs if this script is on a supported path.
- Audit helpers (outside repo, contain no literal): %TEMP%\opencode\scan_start_docker_literal.py and scan_start_docker_history.py; reusable for orchestrator replay of the occurrence scan.
