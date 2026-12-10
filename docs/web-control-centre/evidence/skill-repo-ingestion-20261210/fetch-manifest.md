# Skill-repo deep-ingestion fetch manifest (2026-12-10) — lane L42, research/EXPLORE

Companion evidence record for [skill-repo-deep-ingestion-disposition-20261210.md](../../skill-repo-deep-ingestion-disposition-20261210.md). This lane owns exactly this file plus that disposition document. No commits, no pushes, no tracked source/test edits.

## Fetch method

- Trees enumerated via `https://api.github.com/repos/<owner>/<repo>/git/trees/HEAD?recursive=1`. Every returned tree reported `truncated: false`; blob counts recorded below.
- Content fetched from `https://raw.githubusercontent.com/<owner>/<repo>/HEAD/<path>` (HEAD ref accepted, same convention as the L25 receipt). All 39 raw fetches returned HTTP 200.
- One transient 404 occurred from a path mistake during the taste-skill batch (wrong `scripts/` prefix); it was corrected and refetched successfully as `skills/taste-skill/scripts/copy-lint.mjs`. No repository was unreachable; none was empty. Recorded honestly per lane instructions.
- SHA-256 and byte counts recomputed in the workspace shell (`Get-FileHash`) over the fetched files, not taken from HTTP headers. Values below are the authoritative recomputed hashes.
- `node` is unavailable in the workspace shell (per L25 receipt): taste-skill gate/checker scripts and ponytail Node hooks were read but never executed.

## Tree enumeration records (observed 2026-12-10)

| Repo | Tree API URL | HEAD tree SHA | Blobs | Truncated |
|---|---|---|---|---|
| mattpocock/skills | `https://api.github.com/repos/mattpocock/skills/git/trees/HEAD?recursive=1` | `1fffdf0c54d934d4cde43044cdf7477ec5284dfd` | 225 | false |
| DietrichGebert/ponytail | `https://api.github.com/repos/DietrichGebert/ponytail/git/trees/HEAD?recursive=1` | `7820327f17ef3995a06f93d0dcf218245f5b350f` | 222 | false |
| Leonxlnx/taste-skill | `https://api.github.com/repos/Leonxlnx/taste-skill/git/trees/HEAD?recursive=1` | `952435f63acece7d2fcb4b4d3c1786c1c43603e0` | 1665 | false |
| multica-ai/andrej-karpathy-skills | `https://api.github.com/repos/multica-ai/andrej-karpathy-skills/git/trees/HEAD?recursive=1` | `2c606141936f1eeef17fa3043a72095b4765b9c2` (re-verified fresh) | 10 | false |

HEAD-drift note: L25 (2026-12-09) recorded ponytail at `ebd8654c2c627f721eb8f9c0d1bd4090a29f9e10`; today it is `7820327f17ef3995a06f93d0dcf218245f5b350f`. The other three tree SHAs match L25's records.

## Per-file fetch records (39 files, all HTTP 200)

URL pattern: `https://raw.githubusercontent.com/<owner>/<repo>/HEAD/<path>`.

### DietrichGebert/ponytail — 11 files

| Path | Bytes | SHA-256 |
|---|---|---|
| `.opencode/command/ponytail-review.md` | 2064 | `444d0b0a94e7a7d312a2c7ef906adbc3009ef0d00927d25d4e7ad4e944555e3d` |
| `AGENTS.md` | 2721 | `b98b15e1d683ee205e124b52b8d330128593f4a87b545cf8185e2712cd1bb25f` |
| `benchmarks/README.md` | 6637 | `6ffe9a80889c82f161b3f395a028dea1dec0ec5805e3320899e3b05f35ef613f` |
| `benchmarks/results/2026-10-07-agentic.md` | 11079 | `a985555ce1835e82c17aa425f2d3743e0373345c8e73ad761923a700dcc341e0` |
| `docs/agent-portability.md` | 12826 | `e75c14482302710bba6a2cf96afe4e2a10710d031a64648866c94c40bb35b6dc` |
| `hooks/ponytail-subagent.js` | 3497 | `e2cef430619aff95ca26379ef736e16766b26358b69828cc74bc8c78abc70860` |
| `skills/ponytail-audit/SKILL.md` | 5417 | `2b3223a02c386d1263e1b08343cb8eb3a53e444cdafb1d79e26c8ec2a8fcad28` |
| `skills/ponytail-debt/SKILL.md` | 1769 | `b5ec2762f6ba8c4af9ea7173aa6c9f91b88655a25e43f9de0264f6ce8722b25f` |
| `skills/ponytail-gain/SKILL.md` | 2164 | `231034a896d6762e4b5c8468287083422c56b499119976ec9f76821f7d083090` |
| `skills/ponytail-review/SKILL.md` | 5143 | `33fe4ebe22a460924e5d4a261e223df22e409cc94ab76182bee9fb91a3ef022e` |
| `skills/ponytail/SKILL.md` | 3496 | `9badd22a32e19cb884e46dfa8d3aae82bb81dfa5484105b8b4f0262df823a509` |

### Leonxlnx/taste-skill — 5 files

| Path | Bytes | SHA-256 |
|---|---|---|
| `skills/taste-skill/references/gate.md` | 13183 | `14946f5ad6b4abdf6dad65a693b2eeb98912e8253b9c4f10da0840e4efafc651` |
| `skills/taste-skill/scripts/copy-lint.mjs` | 41437 | `1d9238959378867f24fdc232279c8526fe985aa09435d36ad745c0573b646bdb` |
| `skills/taste-skill/SKILL.md` | 30970 | `0c7a5852a5217be79cab422c6d58329b776f0c25bd6da8a7a01707ce75be6206` |
| `tests/frontmatter.mjs` | 4069 | `571147eaace6706a4c44435c6da3dd76a0038a8128f55a0f92b7dcea46d9be3f` |
| `tests/kit-clean.mjs` | 11594 | `3a1c11111e393577e3335d0ab8ce37edd83c457c6a5973f79ce72ac32c2fe6bc` |

### mattpocock/skills — 17 files

| Path | Bytes | SHA-256 |
|---|---|---|
| `AGENTS.md` | 9 | `6ebdb617a8104a7756d0cf36578ab01103dc9f07e4dc6feb751296b9c402faf7` |
| `CLAUDE.md` | 4206 | `49be3ee6ecd6122a75cd9db494a5b8f0eda3c2b472ddef184ac09d99834ad6b2` |
| `GLOSSARY.md` | 1768 | `4b5291aae26ee0cca5ee31c20b4652d3988a063b2348ed48a751ce9c660a5614` |
| `SCOPE.md` | 2348 | `4d5c09ef33193d9db3dac2e6e11e5d6b1abcfe08135d20c8a6d9cd3b0d6ed866` |
| `skills/engineering/code-review/SKILL.md` | 6706 | `034f9ad06a221478f76139f907727782a4f30514142838136761c7b5446bb06d` |
| `skills/engineering/codebase-design/SKILL.md` | 6446 | `2c20617f87ec8af6a434859f381b2f061a69b530444e74eb39e78bb016a6d1e2` |
| `skills/engineering/diagnosing-bugs/SKILL.md` | 8664 | `849198df88cdb65fd0d97236604c1fca7ff2f22d2f705f9724a800d0266b118d` |
| `skills/engineering/implement-spec/SKILL.md` | 2985 | `345e208863ad4a5404e0a323b2db3b1d974993e1e9f1c49b3044e835a75d3db0` |
| `skills/engineering/research/SKILL.md` | 832 | `1f629e18ab899412683bc6a1c4efb4339999e27c2fdac328f26ee10a8c031d33` |
| `skills/engineering/tdd/SKILL.md` | 3629 | `5505d25bbaa8fc14a79e4d20163936958992a2995b7f1dd1d6197edc9ed722e0` |
| `skills/engineering/to-spec/SKILL.md` | 3043 | `43ad9cf318e5e7d3d1fa360253a37021796dc87a0c2e595ad262661a10f85088` |
| `skills/engineering/to-tickets/SKILL.md` | 5775 | `d952e2e773ace0bf72e06356d37e375f06e7e89c6071668699b3f6dffb3543c1` |
| `skills/engineering/triage/AGENT-BRIEF.md` | 7942 | `7f5f87fed3033df1b06e083c480f3e847b1fbb0647746b8a4c6a50f9f26ef44f` |
| `skills/engineering/triage/OUT-OF-SCOPE.md` | 4667 | `1fbf9b432130c6380aa65813b55553cfda150309b27c595e183f8e335b8a190d` |
| `skills/engineering/triage/SKILL.md` | 6558 | `917b0baf74be583e74f110857ed45df2766617f75c00baf61fd136d7af515edf` |
| `skills/misc/git-guardrails-claude-code/SKILL.md` | 2313 | `69b291d655626a01602b998a1836fcb93c058ede68dfafddfd71e87f17074764` |
| `skills/productivity/handoff/SKILL.md` | 1136 | `b6976f8159ee2d55c4810f955bbf6e16183c80ffcaff6f9627c0d7b6fa96fb05` |

### multica-ai/andrej-karpathy-skills — 6 files

| Path | Bytes | SHA-256 |
|---|---|---|
| `.cursor/rules/karpathy-guidelines.mdc` | 2638 | `259cf32ac1a493b7bf863992bbb968079a2b6ffdce99dad092ec6f4e2764717d` |
| `CLAUDE.md` | 2357 | `694a2d721e41c385f3db492838c23299826df5ba9809e3b0721aac70021e196a` |
| `CURSOR.md` | 1955 | `ef0850c959524000801ce8ea6b8393b00196cb502ff407fb4a449b45e15ae937` |
| `EXAMPLES.md` | 14838 | `9bc0ba934077a0514bab0fc7a4ffad37ecd40bfddf57f29d0b8cef5e5b3d1f28` |
| `README.md` | 6198 | `daf314efb31894b86d68b67786c820bd8470bb2126e578ba9cd0e3e2667883f8` |
| `skills/karpathy-guidelines/SKILL.md` | 2518 | `6e22cc54cb02a5e98ae42d06d9d7292db0c1b43894831b32879beb0166b2aea7` |

## Scope limits

- Only content-bearing files were fetched (rules, skills, docs, tests, hooks, benchmark results); bulk asset kits (taste-skill `assets/`, per-agent rule mirrors already covered by one representative each, ponytail `pi-extension/` and `hooks/band/`) were enumerated from the tree JSON but not fetched file-by-file, and are described as tree-level observations only.
- No credentials, no private-source material, no live-system output appears in this record or its companion disposition.
- Pinned methodology (Adaptive Role-Gated Development Orchestration v0.3, private Kairos repository, cited by path/hash only) outranks all four fetched repositories; nothing here certifies or accepts anything.
