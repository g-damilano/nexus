# L79 declaration note — retry_semantics contract string reconciliation

Source finding: `docs/web-control-centre/independent-review-l76-receipt-20261211.md`
(landed `98913cd9`), Q3 advisory + Advisory finding #2: the declared contract string
`retry_semantics = "idempotent_replay_of_completed_steps"` (producer line 92) does not
name the non-OK re-evaluation that the module docstring documents and the tests pinned
at `4568e8e2` prove (CONFLICT→OK recovery, failed→in_progress). The declaration named
only half the behavior — misleading for any future consumer of the seam.

## Old → new declaration text (producer `install_transaction_contract`, line 92)

- OLD (blob `6c8fea8b`, line 92):
  `retry_semantics="idempotent_replay_of_completed_steps"`
- NEW (working copy, blob `94f70e9d`):
  `retry_semantics=("idempotent_replay_of_completed_steps plus "
                    "re-evaluation_of_recorded_non_ok_entries")`

The two adjacent string literals concatenate at compile time to the fixed literal
`"idempotent_replay_of_completed_steps plus re-evaluation_of_recorded_non_ok_entries"`.
No dynamic content; the value is a compile-time constant.

## Vocabulary basis

- Module docstring, `retry_step` (lines 314-321): "A step recorded non-OK is
  re-evaluated (recovery)" — L76 Q2 verified this quote verbatim-accurate. The new
  wording uses "re-evaluation", the nominal form of the docstring's "re-evaluated".
- L72 pinned semantics note (`evidence/retry-semantics-oracle-l72-20261211/semantics-note.md`,
  line 66) and L72 receipt (lines 42-45): replay strictness for completed steps is
  intact and independently tested; the non-OK branch is overwrite/re-evaluation.
  The new declaration names both branches without asserting anything the code does not
  do (L76 Q2 verified all four pinned behaviors at producer lines 301-305, 336-346,
  330-335, 240-243).

## Scope of the change

- Producer: one declaration field's literal widened. No evaluator logic, flags,
  control flow, other contract fields (`resume_semantics`, `install_steps`,
  `matrix_kinds`, etc.) or module docstrings changed.
- Test: the pre-existing contract test at `tests/test_management_deployment_transaction.py`
  line 82 asserted the OLD literal and was updated deliberately in the same change
  (disclosed in the receipt). No new test added; suite count stays 74.

## Mirror status (checked, not assumed)

- Repo-wide glob `**/management_deployment_transaction*` matched only
  `scripts/management_deployment_transaction.py`.
- Grep for `management_deployment_transaction` under `src/nexus` (packaged source):
  zero matches. Recursive search of the historical `nexus/` root mirror for
  `*deployment*`: zero matches. `git ls-files` shows all `management_deployment*`
  entries under `scripts/` and `tests/` only.
- Conclusion: NO packaged counterpart exists; the scripts-only status established by
  L67/L62 is re-confirmed independently. No mirror parity obligation applies.
