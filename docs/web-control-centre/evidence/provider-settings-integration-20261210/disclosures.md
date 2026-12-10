# Disclosures — slice R1 (2026-12-10)

Recorded decisions and corrections. Nothing here is a silent weakening; each item names what
changed, why, and what evidence anchors it.

## 1. Post-RED oracle edit (kwargs merge, oracle line ~88)

The parametrized four-case entry-gate test originally passed `**overrides` alongside explicit
keyword arguments, producing a duplicate-keyword `TypeError` at collection of that node. The
fix merged the overrides into the kwargs dict before invocation (`kwargs.update(overrides)`).

- Timing: made AFTER the genuine RED (exit 2) was recorded.
- Semantics: preserved exactly — each of the four cases still blocks on precisely its own gate
  (`focus`, `enabled`, `no_dirty_fields`, `no_pending_operation` ordering intact); the merged
  call passes the same values the original explicit kwargs carried.
- No assertion was weakened, removed, or relaxed; all 13 nodes pass against the frozen API.
- Consequence for sealing: the sealed oracle blob (`6716d0c3...`) is the post-fix version; the
  RED transcript was recorded against the pre-fix version (see red-transcript.md).

## 2. `primary_action` is row-derived, deliberately NOT dirty-folded (deviation from app.js 393)

app.js line 393 derives the primary action with dirty folding:
`dirty || !row.credentials_staged ? "provider-stage" : row.can_complete ? "provider-complete" : "provider-test"`.

The frozen oracle contract instead requires:

- `primary_action` invariant under a pending override (`during["primary_action"] ==
  before["primary_action"]`, oracle line 152) — so pending must NOT fold into primary.
- `verified["primary_action"] == "complete"` once proof is current (oracle line 60).

The implementation therefore derives primary from row facts only:
`not credentials_staged -> "stage"; can_complete -> "complete"; else "test"`. Dirty input is
expressed through `DIRTY_LABEL` and the `no_dirty_fields` gate rather than re-deriving the
primary action, so decision dicts stay comparable before and after an in-flight override
resolves. No oracle assertion exists for primary under dirty/focus, so the oracle does not
contradict app.js here; the deviation is deliberate, oracle-anchored, and disclosed. The
keyword-only parameters (`focus, enabled, dirty, pending`) remain in the signature for API
stability and are simply unused by the row derivation.

## 3. HEAD moved during the slice

Slice checkpoint recorded HEAD `fbb0f5c7`. The orchestrator landed L37 (`ca5da693`,
attestation-header remediation over an 11-file test population) and L39 (`31c81aed`,
deployment-bootstrap native producer seam), then folded status at `716aacb4`. All lane work
remained untracked/uncommitted throughout; the consolidated sealed replay was re-run at
`716aacb4` so every sealed figure derives from one recorded tree state (see run-log.md).

## 4. Oracle node-count correction

The slice checkpoint reported "12 oracle test functions"; direct collection verification shows
**10 test functions producing 13 collected nodes** (the parametrized entry-gate test carries
4 cases: 9 + 4 = 13). The replay totals use the verified figure.

## 5. Scope and review status

- Single-agent lane (L38 BUILD). No independent-agent review is claimed.
- Fixture-only evidence: synthetic library/verifier fixtures, no network, no live provider, no
  credential literals beyond owned synthetic constants. This evidence advances no HOLD gate;
  H15 (wheel build) and H16 remain held.
- `src/nexus/management/provider_setup.py` consumed read-only; no genuine gap blocked the
  slice, so no STOP condition was triggered.
- No commit or push by this lane; the orchestrator is sole committer.
