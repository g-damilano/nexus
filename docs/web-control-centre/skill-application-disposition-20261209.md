# Skill-application disposition (2026-12-09) — lane L25, research/EXPLORE

Scope: this is a research receipt for the web-control-centre feature branch (HEAD 896b1c0c at task start). This lane owns exactly this file. Nothing else was created, modified, committed or pushed. No `src/`, `nexus/`, `tests/`, `scripts/`, or `docs/web-control-centre/evidence/ux-remediation/stage06/l03-requalification-20261209/` content was touched. No credential literals are reproduced. No private content is published; all four sources are public repositories.

Authority ordering: the pinned methodology (Adaptive Role-Gated Development Orchestration v0.3, recovered from the authorized private Kairos repository per project instructions) outranks every fetched skill below. A fetched skill is applied only where it does not conflict; conflicts are marked NOT-APPLICABLE with reason. No skill from this receipt may be treated as certification, acceptance, or a substitute for the pinned methodology or for native method authority.

Fetch method: HTML fetches of repo pages returned navigation chrome only, so content was taken from raw.githubusercontent.com (`https://raw.githubusercontent.com/<owner>/<repo>/HEAD/<path>`, HEAD ref accepted) and repo trees from `https://api.github.com/repos/<owner>/<repo>/git/trees/HEAD?recursive=1`. All four repositories are public; no 404s, private repos, or empty repos were encountered.

## 1. Repo characterization (actual retrieved content)

### 1.1 mattpocock/skills — HEAD tree SHA `1fffdf0c54d934d4cde43044cdf7477ec5284dfd`

Skills live at `skills/<category>/<name>/SKILL.md` (categories: engineering/productivity/misc/in-progress/deprecated) plus a root `CLAUDE.md`. Raw URLs that worked:

- `https://raw.githubusercontent.com/mattpocock/skills/HEAD/skills/engineering/implement-spec/SKILL.md`
- `https://raw.githubusercontent.com/mattpocock/skills/HEAD/skills/engineering/code-review/SKILL.md`
- `https://raw.githubusercontent.com/mattpocock/skills/HEAD/CLAUDE.md`

Key instruction rules (not marketing):

- **implement-spec**: spec + tickets form a task graph with a frontier; all hands-on work is delegated to subagents with fresh context windows; sparse communication via context pointers; work proceeds on a single integration branch; a merger subagent merges each implementer; a `code-review` skill runs at the end; all review issues are fixed in one fresh implementer subagent; worktrees are cleaned up.
- **code-review**: two-axis review — Standards vs Spec — run as parallel sub-agents with fresh context windows; findings aggregated verbatim under `## Standards` / `## Spec`; axes are never merged or reranked across; every finding quotes the relevant spec line; each axis gets a one-line summary with its worst issue.
- **CLAUDE.md**: bucket organization rules, plugin manifest rules, "No em-dashes anywhere", and every subagent dispatch must start with a fresh context window.

### 1.2 multica-ai/andrej-karpathy-skills — HEAD tree SHA `2c606141936f1eeef17fa3043a72095b4765b9c2`

Single skill at `skills/karpathy-guidelines/SKILL.md` (2518 bytes). Raw URL that worked:

- `https://raw.githubusercontent.com/multica-ai/andrej-karpathy-skills/HEAD/skills/karpathy-guidelines/SKILL.md`

Four rules, explicitly biased toward caution over speed:

1. **Think before coding** — state assumptions explicitly; if multiple interpretations exist, present them, don't pick silently; if something is unclear, stop and name the confusion.
2. **Simplicity first** — minimum code that solves the problem; nothing speculative; no unrequested flexibility; if 200 lines could be 50, rewrite.
3. **Surgical changes** — touch only what you must; don't "improve" adjacent code; match existing style; mention (don't delete) unrelated dead code; clean up only orphans your own changes create; "every changed line should trace directly to the user's request."
4. **Goal-driven execution** — transform tasks into verifiable goals (e.g. "Fix the bug" → "Write a test that reproduces it, then make it pass"); multi-step work carries a step→verify plan; strong success criteria let a worker loop independently.

### 1.3 DietrichGebert/ponytail — HEAD tree SHA `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10`

A "lazy senior dev mode" skill distributed as per-agent rule files (`.agents/rules/`, `.cursor/rules/`, `.clinerules/`, `.windsurf/rules/`, `.qoder/rules/`, `.github/copilot-instructions.md`), OpenCode commands (`skills/ponytail*/SKILL.md`, `.opencode/command/*.md`), and hooks (`hooks/ponytail-subagent.js`, `hooks/ponytail-statusline.sh/.ps1`). Raw URLs that worked:

- `https://raw.githubusercontent.com/DietrichGebert/ponytail/HEAD/AGENTS.md`
- `https://raw.githubusercontent.com/DietrichGebert/ponytail/HEAD/skills/ponytail/SKILL.md`

Key rules:

- Scope = every place the change must reach (callers, tests, fixtures, config, exports) plus what it could break for users; extra features are not scope.
- Ordered minimality ladder: does it need to exist → already in codebase → stdlib/platform → installed dependency → one line → minimum code that works. Deletion beats addition; keep existing structure; shortest working diff wins once everything it must touch is known.
- "Be lazy about the solution, never about the change itself": finish callers, tests and fixtures the change breaks.
- Bug fix: grep every caller first, fix the root cause once in shared code; moved/merged code keeps its error handling and validation.
- New non-trivial logic leaves one small test or assert-based self-check; shortcuts carry a `shortcut: <limit>, <when to upgrade>` comment.
- Never cut: validation at trust boundaries, error handling that prevents data loss, security, accessibility, hardware calibration, anything the user asked for.
- Reply ends with one or two lines: what was skipped or not checked, and residual risk.
- Levels: lite (build asked-for, name smaller option), full (default), ultra (also push back on unjustified requests).

### 1.4 Leonxlnx/taste-skill — HEAD tree SHA `952435f63acece7d2fcb4b4d3c1786c1c43603e0`

`skills/taste-skill/SKILL.md` (~11k words) plus a large asset/reference tree: `references/*.md` (copy, layout-v4, motion, gate, effects-*, scenes, sections), `assets/` (layout, components/fx-*, effects, objects, scenes, moments, ui fragments), and a scripted verification pipeline (`gate.mjs`, `consistency.mjs`, `check.mjs`, `copy-lint.mjs`, `perf.mjs`, `photos.mjs`, `icons.mjs`, `deal.mjs`) run in headless Chrome. Raw URL that worked:

- `https://raw.githubusercontent.com/Leonxlnx/taste-skill/HEAD/skills/taste-skill/SKILL.md`

Key rules (condensed): nine house rules win over everything (no captions under visuals; every visual renders at 1440/1024/768/390; one section per screen; equal content edges; hover micro-interactions; real photographs; real icons; tech-only shader effects; sanitized addresses). Business kind (place/product/service/tech) dictates plan. Decisions are "dealt, never chosen by taste" via deal scripts with history files. Verification is a scripted browser gate (`GATE: PASS/OPEN/DONE`), FAILs block, false positives are waived in a waiver file with a reason — never by gaming or editing the checker; kit files are never edited to clear a check. Requires Node 22+ and headless Chrome. Note recorded for the workspace: `node` is not available in this environment's shell (observed 2026-12-09), so any future use would need an interpreter decision first.

## 2. Disposition table

| # | Practice (source) | Applied to | Disposition | Reason |
|---|---|---|---|---|
| 1 | Every lane/subagent dispatch starts from a fresh context window (mattpocock CLAUDE.md; implement-spec) | (a) lane prompt construction | APPLY | Compatible with pinned methodology's bounded, scoped lane dispatch; reinforces lane isolation and prevents context bleed across lanes. |
| 2 | Two-axis review, axes never merged or reranked, every finding quotes the spec line, one-line per-axis summary with worst issue (mattpocock code-review) | (b) orchestrator integration review | APPLY (adapted) | The orchestrator reviews the increment diff on two explicitly separated axes — standards/protected requirements vs spec/oracle compliance — kept separate in the receipt, each finding citing the governing requirement. Adaptation: review is performed by the orchestrator role under the pinned methodology, not by ad-hoc parallel sub-agents. |
| 3 | Fix all review issues in one fresh implementer pass; then clean up worktrees (mattpocock implement-spec) | (b) integration review loop | APPLY (adapted) | A remediation pass is bounded and fresh; matches "execute the next bounded development slice". Adaptation: cleanup and branch hygiene follow project commit/readback rules, not the fetched skill's worktree commands. |
| 4 | Single merger subagent role merging each implementer (mattpocock implement-spec) | (b) integration review | NOT-APPLICABLE | The pinned methodology defines role gating; an external merger role cannot be introduced by a fetched skill. Integration authority stays with the orchestrator on the feature branch. |
| 5 | "Every changed line should trace directly to the user's request"; don't touch adjacent code; match existing style (karpathy #3) | (a) lane prompt construction; (b) integration review | APPLY | Directly reinforces the lane write-set discipline (disjoint write sets, minimal diffs) and gives the reviewer a concrete test: each diff line traces to the bounded slice. |
| 6 | Transform tasks into verifiable goals with step→verify plans; loop until verified (karpathy #4) | (a) lane prompt construction | APPLY | Lane prompts already carry oracles; this sharpens them: each lane step must state its verification check explicitly (replay, scoped tests). Aligns with "strong success criteria let you loop independently". |
| 7 | Surface assumptions and interpretations; stop and ask when unclear (karpathy #1) | (a) lane prompt construction | APPLY (adapted) | Adapted for non-interactive lanes: a lane that finds ambiguity records the interpretation question in its receipt and proceeds only on the safely scoped independent work, rather than blocking the loop. The "don't silently pick an interpretation" rule stands. |
| 8 | Ordered minimality ladder; deletion beats addition; no speculative abstraction; grep callers before bug fixes (ponytail) | (a) lane prompt construction | APPLY | Sharpens "bounded slice, minimal diff" lane instructions with an actionable decision order for implementation lanes. |
| 9 | "Lazy about the solution, never about the change": finish callers/tests/fixtures the change touches; non-trivial logic gets one small test (ponytail) | (a) lane prompt construction; (b) integration review | APPLY | Matches the project requirement to preserve exact test populations and replay; a lane's diff is incomplete without its check. |
| 10 | Never cut validation at trust boundaries, error handling, security, accessibility (ponytail) | (a) lane prompt construction | APPLY | Consistent with protected requirements (protected access, no credential weakening, accessibility qualification in the design baseline). |
| 11 | End every reply with what was skipped/unchecked and residual risk (ponytail) | (a) lane prompt construction; evidence receipts | APPLY | Directly generalizable into the lane receipt template: each receipt should carry a "not checked / residual risk" line. This strengthens, not weakens, evidence discipline. |
| 12 | Ponytail lite/full/ultra interactive modes (ponytail SKILL.md) | n/a | NOT-APPLICABLE | Interactive user-level mode switching does not exist in the orchestrated lane model; lanes are bounded, not conversational. |
| 13 | taste-skill house rules and site-kind plans (photos-lead place pages, hero entrance, dealt moments, one section per screen) | (c) UI/design | NOT-APPLICABLE for Nexus UI | Conflicts with the mandated visual baseline: the Nexus design system v1.0 (executive/diagnostic hierarchy, existing tokens, components, mark, icon sprite, progressive disclosure) governs all UI work. A marketing landing-page grammar does not fit a control-oriented executive interface, and the UI chain is authority-gated regardless. |
| 14 | taste-skill browser-gate discipline: scripted checks fail the page, false positives are waived with a written reason, never by gaming the check or editing the checker (taste-skill SKILL.md §6, references/gate.md) | (c) UI/design — PROSPECTIVE only | PROSPECTIVE | The pattern (mechanical gate + waiver-with-reason + "never edit the kit to clear a check") is the same discipline this project already requires (no weakened oracle, exact before/after evidence, actual installed-app replay). Recorded as a prospective reference for future UI-stage qualification tooling only. The UI chain is authority-gated; nothing here proposes touching gated UI now, and the design-system baseline would remain authoritative over any taste-skill convention. |
| 15 | taste-skill "deal, never choose by taste" with history files | (c) UI/design | NOT-APPLICABLE | Design decisions in Nexus bind to the pinned design system and backend evidence; randomizing choices via deal scripts conflicts with token/component reuse requirements. Also blocked in practice: Node is absent from this workspace's shell. |
| 16 | taste-skill copy-lint / anti-slop copy rules | (c) UI/design | NOT-APPLICABLE | Copy rules target customer-facing marketing sites; Nexus UI copy follows the design system and operator-facing terminology in the existing app. No gated-UI action proposed. |

## 3. Concrete application summary

**(a) Subagent lane prompt construction** — three additions are safe and compatible, to be considered by the orchestrator at the next lane dispatch (this lane does not edit lane prompts):

1. Fresh-context-window requirement per dispatch (items 1) — already implicit in lane isolation; stated explicitly in prompts.
2. Verification-first framing (items 6, 9): each lane step names its check (scoped test replay, exact population); non-trivial logic requires at least one test or assert-based self-check.
3. Ambiguity protocol (item 7, adapted): lanes record interpretation questions in the receipt and proceed only on safely scoped independent work — never silently pick between conflicting readings of a protected requirement.
4. Minimalism ladder + "not checked / residual risk" closing line (items 5, 8, 11) folded into the lane receipt template as optional guidance, not as new authority.

**(b) Orchestrator integration review** — adopt the two-axis diff review structure (item 2): standards/protected-requirements axis kept strictly separate from spec/oracle axis, findings quoted against the governing requirement, one-line per-axis summary with the worst issue; remediation happens in one bounded fresh pass on the feature branch with exact remote readback per project rules (items 3, 5). The merger-role and parallel-sub-agent mechanics remain NOT-APPLICABLE because role gating is fixed by the pinned methodology.

**(c) UI/design work** — taste-skill is PROSPECTIVE only (item 14): its gate/waiver discipline is noted as a future reference pattern for UI-stage qualification tooling. All site-convention rules are NOT-APPLICABLE (items 13, 15, 16) because they conflict with the mandated Nexus design system v1.0 and because the UI chain is authority-gated. No gated-UI change is proposed or authorized by this receipt.

## 4. Limitations recorded

- The pinned methodology text itself lives in the private Kairos repository; this receipt applies it only through the project instructions' summary and existing receipts. No skill content was allowed to redefine role gating, acceptance, or certification.
- Fetches used `HEAD` refs; tree SHAs are recorded in §1 so any later readback can pin exact content.
- `node` is unavailable in this workspace shell (observed); both taste-skill and parts of ponytail assume a Node runtime — relevant only if any PROSPECTIVE item is later activated.
- This receipt performs no method certification and no human acceptance by inference.

## 5. Receipt of writes

Exactly one file was written by this lane: `docs/web-control-centre/skill-application-disposition-20261209.md`. No commit, no push, no other file created or modified.