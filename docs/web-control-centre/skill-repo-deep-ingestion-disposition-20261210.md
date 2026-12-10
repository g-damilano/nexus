# Skill-repo deep-ingestion disposition (2026-12-10) — lane L42, research/EXPLORE

**Supersession/annotation header:** This document supersedes and annotates — without editing — [skill-application-disposition-20261209.md](skill-application-disposition-20261209.md) (lane L25, 2026-12-09). The L25 artifact remains on the branch unmodified; where this document refines or corrects a L25 characterization, the delta is recorded in §6. L25's authority-ordering and scope rules remain in force here unchanged.

Scope: this is a research receipt for the web-control-centre feature branch (HEAD `bd19ecca56f1044a7053cac21899fc8b0398df7c` at task start). This lane owns exactly this file plus [evidence/skill-repo-ingestion-20261210/fetch-manifest.md](evidence/skill-repo-ingestion-20261210/fetch-manifest.md). Nothing else was created, modified, committed or pushed. No `src/`, `nexus/`, `tests/`, `scripts/` content was touched. No credential literals are reproduced. No private content is published; all four sources are public repositories. The pinned methodology (Adaptive Role-Gated Development Orchestration v0.3, recovered from the authorized private Kairos repository per project instructions; anchor `H:\kairos-recovery\adaptive-role-gated-v03.md`, pinned hash prefix `8e0522f9`) is cited by path/hash only and outranks every fetched skill below. **Every disposition item in this document is DIRECTIONAL-REFERENCE-ONLY. No item is certification, acceptance, or a substitute for the pinned methodology or for native method authority.**

Fetch method and per-file evidence: [fetch-manifest.md](evidence/skill-repo-ingestion-20261210/fetch-manifest.md) — tree enumeration via `api.github.com` (all trees `truncated: false`), 39 raw fetches all HTTP 200, SHA-256 recomputed in the workspace shell. `node` is unavailable in the workspace shell (per L25 receipt): all taste-skill gate/checker scripts and ponytail Node hooks were read but never executed.

---

## 1. Per-repo content inventory (actual fetched substance, not README-level)

### 1.1 multica-ai/andrej-karpathy-skills — tree `2c606141936f1eeef17fa3043a72095b4765b9c2`, 10 blobs

L25 characterized this repo from the single `skills/karpathy-guidelines/SKILL.md` (2518 B). Deep ingestion fetched all 6 content-bearing files; the repo is richer than L25 implied, though the rule substance is the same:

| Path | Faithful summary | Concrete technique worth mapping |
|---|---|---|
| `skills/karpathy-guidelines/SKILL.md` (2518 B) | Four rules: **Think Before Coding** (state assumptions; present multiple interpretations rather than pick silently; stop and name confusion), **Simplicity First** (minimum code that solves the problem; no speculative flexibility; rewrite if 200 lines could be 50), **Surgical Changes** (touch only what you must; don't "improve" adjacent code; every changed line traces to the request), **Goal-Driven Execution** (transform tasks into verifiable goals; step→verify plans). | Interpretation-surfacing before silent selection; line-level traceability to the request; goal-as-verifiable-test reformulation. |
| `CLAUDE.md` (2357 B) | Host adaptation carrying the same four rules verbatim for Claude Code. | — |
| `.cursor/rules/karpathy-guidelines.mdc` (2638 B) | Third verbatim mirror of the same rules as a Cursor rule. | — |
| `CURSOR.md` (1955 B) | Instructions that the mirrors must be kept in sync — the canonical rule text lives in one place and per-host files are copies that must not drift. | **Mirror-sync discipline**: directly analogous to the Nexus `src/nexus` ↔ `nexus/` mirror-equality requirement. |
| `EXAMPLES.md` (14838 B) | Before/after worked examples demonstrating each rule (e.g., speculative-abstraction removal, silent-interpretation correction). | Examples as the qualification artifact for a rule, not the rule alone. |
| `README.md` (6198 B) | Repo overview and install pointers for each host. | — |

**OBSERVATIONS.** All three rule carriers (SKILL.md, CLAUDE.md, .cursor/rules) carry the same four rules; `CURSOR.md` explicitly mandates keeping them in sync. The repo is small (10 blobs) and self-consistent.

**INFERENCES.** The mirror-sync mandate is an independent, public confirmation of a pattern Nexus already enforces (mirror equality until retirement); it strengthens the case for treating mirror drift as a defect class rather than a chore. The "present interpretations, don't pick silently" rule independently corroborates bounded-slice preflight (name ambiguity before acting). These are inferences about correspondence, not equivalence claims.

### 1.2 mattpocock/skills — tree `1fffdf0c54d934d4cde43044cdf7477ec5284dfd`, 225 blobs

L25 cited three URLs. Deep ingestion read 17 content-bearing files: 4 root docs and 13 skill files.

| Path | Faithful summary | Concrete technique worth mapping |
|---|---|---|
| `AGENTS.md` (9 B) | A pointer to `CLAUDE.md` — no independent content. | Single-source pointer instead of duplicated policy. |
| `CLAUDE.md` (4206 B) | Bucket organization rules for skills; plugin manifest rules; "No em-dashes anywhere"; every subagent dispatch must start with a fresh context window. | Fresh-context rule for every delegated unit of work. |
| `SCOPE.md` (2348 B) | Scope bar: only observed failures justify work; out-of-scope candidates go to `.out-of-scope/` rather than being silently dropped or silently absorbed. | **Observed-failure scope bar**; out-of-scope items get a durable record, not silence. |
| `GLOSSARY.md` (1768 B) | Controlled vocabulary: defined terms used consistently across all skills. | Controlled vocabulary for a method's terms (analogous to G00–G17 method names used consistently in receipts). |
| `skills/engineering/implement-spec/SKILL.md` (2985 B) | Spec + tickets form a task graph with a frontier; hands-on work delegated to fresh-context subagents; sparse communication via context pointers; single integration branch; merger subagent per implementer; code-review at the end; all review issues fixed in one fresh implementer; worktrees cleaned up. | Frontier-driven task execution; one-fix-per-issue batching in a fresh context. |
| `skills/engineering/code-review/SKILL.md` (6706 B) | Two-axis review (Standards vs Spec) as parallel sub-agents with fresh contexts; findings aggregated verbatim under fixed headings; axes never merged or reranked across; every finding quotes its spec line; per-axis one-line summary with worst issue. | **Axis separation that cannot be silently re-ranked** — a review-structure invariant, not a review opinion. |
| `skills/engineering/tdd/SKILL.md` (3629 B) | Red-green-refactor with pre-agreed seams: the test seam is agreed before implementation, so the oracle is frozen before the code exists. | **Oracle freezing before implementation.** |
| `skills/engineering/research/SKILL.md` (832 B) | Background-agent research; primary sources preferred; per-claim citations. | Per-claim citation discipline. |
| `skills/engineering/triage/SKILL.md` (6558 B) | Triage as an explicit state machine; mandatory AI disclosure in triaged output. | State-machine process with mandatory provenance disclosure. |
| `skills/engineering/triage/AGENT-BRIEF.md` (7942 B) | Brief template for triage agents; values durability of the written record over precision of recall. | **Durability-over-precision for handoff records** — directly analogous to lane receipts. |
| `skills/engineering/triage/OUT-OF-SCOPE.md` (4667 B) | Institutional memory: items declined as out-of-scope are recorded with reasons so they are not re-litigated. | Declined-work register (analogous to the remaining-slice ledger). |
| `skills/engineering/diagnosing-bugs/SKILL.md` (8664 B) | Feedback loop first (reproduce before diagnosing); secrets redacted from any captured output. | Reproduce-before-diagnose; redaction as a capture rule. |
| `skills/engineering/to-spec/SKILL.md` (3043 B) | Synthesis-not-interview: derive the spec from available evidence; sketch seams rather than interrogate the user. | Evidence-first synthesis. |
| `skills/engineering/to-tickets/SKILL.md` (5775 B) | Tickets as tracer bullets with explicit blocking edges. | Blocking-edge ticket graphs. |
| `skills/productivity/handoff/SKILL.md` (1136 B) | Handoff written to a temp dir; warns about staleness; redacts secrets. | Staleness marking on handoffs. |
| `skills/engineering/codebase-design/SKILL.md` (6446 B) | Deep-module vocabulary: interface simplicity, deep implementation, testability as design criteria. | Design vocabulary tied to testability. |
| `skills/misc/git-guardrails-claude-code/SKILL.md` (2313 B) | PreToolUse hook blocking destructive git operations. | Hard guardrails on destructive ops. |

**OBSERVATIONS.** The repo's substance is process structure: fresh-context delegation, frozen oracles (pre-agreed TDD seams), non-mergeable review axes, durable declined-work registers, controlled vocabulary, redaction rules. `AGENTS.md` is a 9-byte pointer, confirming single-source policy.

**INFERENCES.** The cluster of invariants (frozen seam, verbatim axis aggregation, declined-work register, durability-over-precision briefs) is an independent public expression of the same discipline Nexus already practices via oracle freezing, receipt discipline, and the slice ledger. The correspondence is behavioral, not normative; the pinned v0.3 remains the authority for what Nexus actually requires.

### 1.3 DietrichGebert/ponytail — tree `7820327f17ef3995a06f93d0dcf218245f5b350f`, 222 blobs

**HEAD drift since L25 (honest record):** L25 recorded `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10`; today the tree is `7820327f17ef3995a06f93d0dcf218245f5b350f`. New directories appeared since L25: `benchmarks/`, `tests/`, `hooks/band/`, `pi-extension/`. The rule content L25 characterized remains faithful for the files fetched below; the drift is recorded, not silently absorbed. 11 content-bearing files read:

| Path | Faithful summary | Concrete technique worth mapping |
|---|---|---|
| `AGENTS.md` (2721 B) | Repo-level agent instructions; describes the skill family and where behavior lives. | — |
| `skills/ponytail/SKILL.md` (3496 B) | "Lazy senior dev mode": smallest complete change; minimality ladder (does it need to exist → already in codebase → stdlib → dependency → one line → minimum working code); scope = everywhere the change must reach plus what it could break; never-cut list (trust-boundary validation, data-loss error handling, security, accessibility, hardware calibration, user requests); reply ends with skipped/unverified items and residual risk; lite/full/ultra levels. | Minimality ladder; **residual-risk tail on every reply**. |
| `skills/ponytail-audit/SKILL.md` (5417 B) | Whole-repo audit ordered correct→safe→load→tested→fast→lean; one-shot report; changes nothing. | **Read-only audit mode that changes nothing** — the shape of a research lane. |
| `skills/ponytail-debt/SKILL.md` (1769 B) | `shortcut: <limit>, <when to upgrade>` comment markers collected as a debt ledger so deferrals don't become permanent. | Deferred-work register with upgrade conditions. |
| `skills/ponytail-gain/SKILL.md` (2164 B) | Benchmark scoreboard; gains must be measured, not computed. | Measured-not-computed reporting. |
| `skills/ponytail-review/SKILL.md` (5143 B) | Reviews connected code, not only the diff; same priority order as the audit. | Review scope = connected code, not just changed lines. |
| `.opencode/command/ponytail-review.md` (2064 B) | Host adapter exposing the review skill as an OpenCode command. | Adapter pattern (see below). |
| `hooks/ponytail-subagent.js` (3497 B) | SubagentStart hook that injects the ruleset into subagents, because session context never reaches them; opt-in via `PONYTAIL_SUBAGENT_MATCHER` regex. | **Delegated units don't inherit context — inject the ruleset explicitly.** (Read only; not executed — no node.) |
| `docs/agent-portability.md` (12826 B) | Core behavior lives in `skills/`; host-specific files are adapters, not forks. | **Core-vs-adapter separation** — echoes mirror discipline. |
| `benchmarks/README.md` (6637 B) | Benchmark methodology: rule changes must beat the current version in paired runs, one change at a time. | **One-change-at-a-time paired evaluation.** |
| `benchmarks/results/2026-10-07-agentic.md` (11079 B) | 39 tasks (18 surgical + 21 size), 5 runs each, median-of-runs then geometric-mean ratios with 95% bootstrap intervals; Ponytail 5 vs no skill: −53% LOC, −45% output tokens, −26% cost, −41% time, −22% turns; hidden checks 87/90 (96.7%) vs 86/90 for both no-skill and Ponytail v4.13; all three arms pass 30/30 on the six security tasks. Rule changes must beat the current version in paired runs, one change at a time. | Reproducible multi-run result records with stated task population, stated statistics, and paired-run rule-change gating. |

**OBSERVATIONS.** The repo pairs a strict minimality ruleset with measurement infrastructure (benchmarks with paired runs, one change at a time) and an explicit core/adapter split. The subagent hook exists because context does not propagate to delegated units. The benchmark result file states its population (39 tasks, 5 runs) and metric deltas.

**INFERENCES.** "Rule changes must beat the current version in paired runs" is an independent public analogue of Nexus's "do not weaken the oracle / replay rather than trust reported results" rule. The core/adapter split and the subagent-context-injection insight both corroborate Nexus's mirror-equality and fresh-context delegation practices. The benchmark numbers are the repo's own claims about its own effect; they are not evidence about Nexus and must not be cited as such.

### 1.4 Leonxlnx/taste-skill — tree `952435f63acece7d2fcb4b4d3c1786c1c43603e0`, 1665 blobs

L25's row H9 marked this PROSPECTIVE. Deep ingestion read the substance beyond SKILL.md:

| Path | Faithful summary | Concrete technique worth mapping |
|---|---|---|
| `skills/taste-skill/SKILL.md` (30970 B, 381 lines) | Frontmatter name `design-taste-frontend`, version 2.5.1. Anti-slop frontend skill: nine house rules; business-kind → page-type/site-kind mapping; "deal, never choose by taste" via history-tracked deal scripts; finish gate `gate.mjs` with states `GATE: PASS/OPEN/DONE/SETUP/ERROR/OFF`, max three rounds; waivers in `.taste-skill/waivers.json` requiring a reason; never edit kit files or game the checks; Stop hook runs the gate; checklist rows each name their checker IDs; explicit "never" list (no scroll fade-ins, no stock-as-client imagery, no violet, etc.). | **Bounded-round finish gate with explicit states**; waiver-with-reason; never-list for protected properties. |
| `skills/taste-skill/references/gate.md` (13183 B) | Gate semantics: a build is not finished while the checker finds a fixable FAIL; arm the gate at step 1 before any page exists; local pages only (file, localhost/127.0.0.1/[::1]/*.localhost/*.test); `--start` on an open build updates targets but does not reset rounds; built pages are checked as built (rebuild before every run or the round is spent on the old build). | **Arm-the-exit-criterion before starting**; rounds are not resettable by relaunch; check the artifact you actually ship. |
| `skills/taste-skill/scripts/copy-lint.mjs` (41437 B; first 70 lines read) | Counts countable tells of model-written copy; FAIL/WARN/INFO levels with distinct exit codes (0/1/2); skips UI mocks and non-copy regions; kind-aware vocabulary; JSON output for the gate. | Severity-tiered checkers with machine-readable exit codes. (Skimmed, not fully read; described accordingly.) |
| `tests/frontmatter.mjs` (4069 B) | Parses every SKILL.md frontmatter with a strict YAML parser and fails loudly, because hosts silently drop skills whose frontmatter fails to parse. | **Fail-loudly validation of the thing hosts silently ignore.** |
| `tests/kit-clean.mjs` (11594 B) | The kit must pass its own checks: every shipped model page runs through the same consistency/layout checkers the gate runs on a builder's page, one page per headless Chrome, exit 1 on any finding, exit 2 if a page could not be checked. | **A toolset that submits itself to its own oracle.** |

**OBSERVATIONS.** The repo's transferable substance is the gate protocol: states, bounded rounds, non-resettable round counters, waiver-with-reason, checker-ID'd checklist rows, and the kit validating itself with the same checks it demands. The bulk asset tree (1665 blobs) was enumerated but not fetched file-by-file; only the five files above carry per-file evidence.

**INFERENCES.** The gate protocol is a public, concrete instance of the pattern Nexus needs for lane exit criteria: declare the finish states, bound the rounds, require reasons for anything waived, and never edit the checks to pass. L25's PROSPECTIVE marking was correct in direction; this ingestion confirms the mechanism exists in substance rather than only in the README.

---

## 2. Disposition mapping

Authority ordering (unchanged from L25): pinned v0.3 (`8e0522f9…`) outranks all four repos. Where a repo conflicts with v0.3, v0.3 wins and the item is NOT-APPLICABLE. Every adoption candidate below is bounded, safely scoped, and DIRECTIONAL-REFERENCE-ONLY: no runtime behavior change, no live ops, no credentials, no deployment, no merge into main.

| Repo | Confirms / contradicts pinned v0.3 | Corroborates Nexus lane practice | Bounded SAFE adoption candidate (DIRECTIONAL-REFERENCE-ONLY) |
|---|---|---|---|
| multica-ai/andrej-karpathy-skills | **Confirms**: interpretation-surfacing ↔ preflight-before-acting; surgical-changes line-tracing ↔ bounded slice; goal-as-verifiable-goal ↔ oracle freezing. **Contradicts nothing found.** Mirror-sync mandate independently matches the `src/nexus`↔`nexus/` equality rule. | Bounded slices; surgical scope; verifiable-goal reformulation. | When a lane slice is ambiguous, record the competing interpretations in the receipt instead of silently selecting one (documentation convention only). |
| mattpocock/skills | **Confirms**: frozen pre-agreed test seams ↔ oracle freezing; durability-over-precision briefs ↔ receipt discipline; declined-work register ↔ remaining-slice ledger; role-split skills ↔ role separation; axis non-merging ↔ single-agent vs independent-review distinction. **Contradicts nothing found.** | Oracle freezing; receipt discipline; role separation; declined-work durability. | Treat declined/out-of-scope candidates as a durable ledger entry with reason (the ledger already exists; this confirms its shape). Per-claim citation as a receipt-writing convention. |
| DietrichGebert/ponytail | **Confirms**: minimality ladder ↔ bounded slice; never-cut list ↔ protected requirements; paired-run one-change-at-a-time ↔ replay-over-reported-results and no-weakened-oracle; measured-not-computed ↔ exact-result receipts. **Contradicts nothing found.** | Bounded slices; honesty tails (skipped/unverified + residual risk); core/adapter split ↔ mirror equality; delegation-context injection ↔ fresh-context subagent practice. | End lane receipts with an explicit skipped/unverified-items-and-residual-risk tail (already partly practiced; formalize as convention). Record deferred decisions with upgrade conditions rather than dropping them. |
| Leonxlnx/taste-skill | **Confirms**: bounded-round finish gate with explicit states ↔ bounded slice with exit criteria; waiver-with-reason ↔ recorded deviation; never-edit-the-checks ↔ no weakened oracle; kit-passes-its-own-checks ↔ replay discipline. **Contradicts nothing found.** | Gate states map onto acceptance states (L25 row H9 PROSPECTIVE now has substance-level confirmation). | Adopt the gate *pattern* as a lane exit-criterion convention: declare finish states, bound rounds, require reasons for waivers, never adjust checks to pass. No script execution (node absent); pattern only. |

No item in this table may be read as method certification, human acceptance, or an inference of either.

## 3. Supersession/annotation vs L25 (delta record)

- **karpathy**: L25 characterized from the single 2518 B SKILL.md. Deep ingestion shows 6 content-bearing files; the four rules are unchanged, but `CURSOR.md`'s mirror-sync mandate and `EXAMPLES.md` are new substance L25 did not record. No L25 claim is contradicted.
- **mattpocock**: L25 cited 3 URLs. 17 content-bearing files were read; the additional files (SCOPE.md, GLOSSARY.md, triage support docs, handoff, git-guardrails, codebase-design, diagnosing-bugs) strengthen rather than change L25's characterization.
- **ponytail**: **Material drift recorded honestly** — HEAD moved `ebd8654c…` → `7820327f…`; `benchmarks/`, `tests/`, `hooks/band/`, `pi-extension/` are new since L25. L25's rule-level characterization remains faithful for the fetched files; the new benchmark methodology (paired runs, one change at a time) is new substance with a direct v0.3 analogue.
- **taste-skill**: L25 row H9 marked PROSPECTIVE. Substance-level reading (gate.md, copy-lint, both test files) confirms the gate mechanism exists in real form. Still PROSPECTIVE→now-evidenced; adoption remains a documentation convention only.
- L25's authority ordering, fetch method, and scope limits are inherited unchanged. The L25 file itself was not edited.

## 4. Unreachable repos / fetch anomalies

None. All four repositories were reachable via `api.github.com` and `raw.githubusercontent.com`; none was empty. One transient 404 occurred during the taste-skill batch from a path mistake in this lane's own fetch script (wrong `scripts/` prefix); it was corrected and the file refetched successfully (recorded in the fetch manifest). No repo-access caveat applies.

## 5. Files created by this lane

1. `docs/web-control-centre/skill-repo-deep-ingestion-disposition-20261210.md` (this file)
2. `docs/web-control-centre/evidence/skill-repo-ingestion-20261210/fetch-manifest.md`

Nothing else was created, modified, committed or pushed. All changes are left uncommitted for the orchestrator (sole committer). Scratch fetch directory (`%TEMP%\opencode\skill-ingest-20261210`, 39 files + `hashes.txt`) is outside the repo and will not be committed.
