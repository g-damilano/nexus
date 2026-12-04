# WSH CLI guard v2 — early review packet, no entry launch

Base `158de61d631499685d169ade04924c7ddf17d428`; preserves original attempt
`19cb81c727eb4298fb6ac8aa8f224fcabd763484` and all private evidence.
**Affected remains 4/4 PASS_SCOPED. Original WSH remains HOLD, exit1, without
internal EOF attestations.** Exact-owned normal-close recovery is not WSH
qualification. Actual creation remains CLOSED.

## Proposed test-only change

- New `tests/creation_wsh_initial_entry_v2.ps1`, not executed.
- New `tests/creation_wsh_cli_guard_v2.cs`: native Windows
  `CommandLineToArgvW`/Marshal/LocalFree adapter, following the existing private
  read-only recovery adapter. No tracked native adapter was found.
- Accept only the entire exact expected CLI or that identical body with
  **one additional ASCII32 immediately after the closing executable quote**.
  Both must also parse to exactly nine ordered, ordinal/case-preserving
  token values equal to the expected vector. No trimming, regex parsing or
  general whitespace normalization.
- The same matcher is used for child discovery and the immediate preclose
  check. Existing executable-path comparison policy, parent/creation checks,
  graph/worker checks, source custody, UI assertions, timeouts and report logic
  are unchanged.

The entry diff has exactly three changes: helper import and two CLI predicates.
Applying their inverse recovers the original `19cb` entry **byte-for-byte**
from raw Git LF bytes. Original guard/source stays in place. Production13,
original oracle, observers and Win32 inspector are unchanged.

## Pure controls only

Native Windows PowerShell5.1: **761/761 PASS** — two allowed-body positives,
two exact nine-token/order/value positives, and 757 negatives.
Controls cover additional/missing/reordered flags, wrong STA/File, executable/
source/path/case mutations, extra path/interior spaces, quoting tricks, extra
tokens, null/empty bodies and incorrect expected vector lengths.
Systematic controls reject extra ASCII spaces at every other offset, TAB/LF/CR
at every offset, and TAB/LF/CR replacements of every existing space.

First pure attempt's generic-list summary conversion failed under PS5.1;
preserved privately, with no result or launch. Only the new pure harness used
`List.ToArray()` for serialization on the second attempt; matcher/entry stayed
identical. A preceding preparation-only Git diff assertion also failed before
freezing; both limitations are retained in the packet. No relaxed evaluator.
Versioned entry was parsed, never executed. No GUI/WSH/product launch or
Check/Create/Consent/Read/Handoff/Docker/token/live activity.

Review [source hashes, exact diff identity, control population/results and
freeze](evidence/graphical-creation-wsh-guard-v2/qualification.json) and
[entry diff](evidence/graphical-creation-wsh-guard-v2/versioned-entry.diff).
Raw private CLI/logs and test-output fingerprints are excluded.

**Stop here. Parent assessment and explicit authorization are required before
one new WSH cohort.** No main/index changes or integration.
