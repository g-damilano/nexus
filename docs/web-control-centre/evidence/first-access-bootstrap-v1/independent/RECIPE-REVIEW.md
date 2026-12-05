# Independent repaired bootstrap refusal-recipe review

Decision: **ACCEPT_SCOPED_REPAIRED_BOOTSTRAP_REFUSAL_RECIPE**

Static pre-execution acceptance for one bounded repaired replay only. No replay, PowerShell child, Docker, COM, network, token/key access or desktop operation was performed by this reviewer.

## Exact reviewed change

Reviewed the current recipe, preserved initial recipe, normalized initial failure and `docs/web-control-centre/first-access-bootstrap-v1.md`. An offline Python 3.12 `-B -P` check confirmed:

- Preserved initial recipe SHA-256: `fdc82b97a0f84c574f460b88c6587e666a22d5f7f9d0a81539413828fb86af43`, matching the normalized failure record.
- Repaired recipe SHA-256: `847066a66dcbcacf0509aa3489fd9c350c133e0ef704543e9b876882feb57d8e`.
- Exact byte equality after only two replacements: fresh root `entries` to `entries-v2`; the two baseline modes' fixture kind `missing_manager` to `throwing_manager`.
- Repaired Python AST parses. Both production source pins still match the preceding source review.

## Failure preservation and repair rationale

The normalized initial record reports the first baseline check failed the full-canary oracle: exit 1, stdout 0 bytes, stderr 730 bytes, raw error category/private root observed, full canary absent due to formatter truncation; zero candidate cases executed. Raw stderr was not accessed in this review. This remains a failed original oracle, not a retrospectively passed missing-manager canary test.

The receipt explicitly retains that failure and distinguishes observed path disclosure from exact-canary success. No candidate success or repaired execution is claimed.

The changed baseline uses the already-reviewed controlled throwing-manager writer, which emits the same complete canary as its exception message. Baseline and candidate throwing-manager cases now form a matched exception-containment comparison, without relying on long-path formatting. This is a justified fixture correction, not relaxation to a partial-path predicate. Whether Windows actually emits the complete message remains for the repaired replay to demonstrate.

## Scope and invariants

All eight candidate cases and every candidate assertion are byte-for-byte unchanged. Baseline still requires exit 1, empty stdout and the complete canary in stderr. No usable manager/core pair is added: the controlled manager only throws, and the remaining missing/malformed fixtures are unchanged. No new safety family, valid creation path or initialization action is introduced.

The fresh root retains create-only refusal; the consumed original root and its evidence are not reused. Exact-ten-child parent auditing, before/after source pins, absent bundle/evidence checks, local raw-output retention and normalized public results remain unchanged. Parent auditing is not OS-wide confinement. Timeout/start failure still records uncertainty and raises without kill/retry; any such failure must stop the affected scope rather than count as success.

The earlier `ACCEPT_SCOPED_BOOTSTRAP_CONTAINMENT_SOURCE` remains applicable at the unchanged creator and manager pins. This decision accepts only this exact repaired recipe for one negative-entry replay; any further recipe/source change requires review. No production edits or policy weakening were found.

All prior desktop, publisher-trust, native-method G00/G17, human/GUI, live, installed and integrated end-to-end holds remain unchanged. No measured success, efficiency or product convergence is asserted. Cost evidence: one offline parse/exact-delta/hash check and focused document reads; active time and monetary/token cost unmeasured.

Only this external review file was written.
