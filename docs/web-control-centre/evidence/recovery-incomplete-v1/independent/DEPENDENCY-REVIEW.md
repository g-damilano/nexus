# Independent dependency and execution-frontier reassessment

Verdict: **ACCEPT_SCOPED_REPAIRED_INCOMPLETE_RECIPE — ONE FRESH ACTUAL ATTEMPT ONLY**

Date: 2026-12-05. This is the explicitly requested process reassessment after repeated non-product holds in this family. It precedes another actual attempt; no application recipe was executed by this reviewer. Prior HOLD and recipe acceptance reviews remain intact.

## Frozen identities (SHA-256)

- Current `docs/web-control-centre/evidence/recovery-incomplete-v1/replay.py`: `86ccbb13ad1a5ea04eb1deca01a9aad37ed94f69448a96b26d3ae81fc6160bbb`
- Current `guard_controls.py`: `2fa36c6864c187b78ea4434be42fbc87c6342d756635cbd8ce7d19f82bde7839`
- Retained `first-execution-replay.py`: `7ab3387fed582aab57d3e0db297fd208c60c803f85201f12c56b07d37a889d26` (matches prior accepted identity).
- Public normalized `first-execution-hold.json`: `3518f93e28fba56fae1571d9cc36a15e6c0bfa52dad4981ff8529f9e19097a85`
- Supported Python 3.12 stdlib `platform.py`: `2ba439e96bd5962b3c1f3569b5ac6dc37fbf4920fca2cfd447140de14dbb81b3`

Production HEAD `70f0fbb6ce38c68009cd8fdceec3cb75efdb7ae8` supplied unchanged, not remotely verified here. Retained95 custody/wheel proof is reused from prior review; the recipe still rechecks public/private custody, every installed package hash, and exact wheel before fixtures, then package/origins after calls. No rebuild authorized or needed.

## Earliest-cause diagnosis and evidence limits

The normalized first-execution receipt reports exit 1 during cold dependency import, `socket.gethostname`, zero completed refusal cases, and a consumed fresh root. This is reported execution evidence, not independently replayed or verified against private raw traceback. Do not count any of the three actual refusal obligations as passed.

Independent static reads support the causal chain:

- `F:/GitHub/nexus/.venv/Lib/site-packages/aiohttp/helpers.py:13,57-58` imports platform and calls `platform.system()` at module initialization.
- `C:/Users/giaco/AppData/Local/Programs/Python/Python312/Lib/platform.py`: `system()` returns `uname().system`; uncached `uname()` falls back from unavailable `os.uname()` to `_node()` on Windows; `_node()` calls `socket.gethostname()` with no arguments.
- `uname()` caches its result. Two platform.system calls therefore do not by themselves require two hostname queries. No runtime platform call or hostname retrieval was performed in this review.

Classification: observer/dependency contract mismatch, not a demonstrated recovery product defect. A no-argument hostname query obtains local OS metadata; it is not address resolution, connection, binding, or transport. The original guard was overbroad for the intended no-network-transport scope. This does not establish that all future dependency behavior is harmless: stdlib fallback paths can attempt other operations, and those must remain denied.

## Narrow repair is legitimate, not safety-gate circumvention

Reviewed full recipe diff against first-execution recipe: changes are fresh ROOT `installed-v2`, a counter initialized once, one exact event/empty-args/zero-count exception, its counter increment, and count-only reporting. No server/platform fake, prewarming, mock, application patch, dependency replacement or permission change.

The literal previous “all socket events except socket.__new__” predicate is intentionally narrowed; it must not be described as textually unchanged. The **critical transport/DNS prohibition** remains unchanged. Only one `socket.gethostname` event with `args == ()` may return; subsequent occurrences and nonempty arguments fall through to the original rejection. Hostname value is neither captured by the guard nor serialized in results. Count is reported. The exception is event-based, not caller-attested: it permits one such query anywhere in this process, not proven exclusively from aiohttp. That limited local-metadata allowance is acceptable for this bounded scope, not general network permission.

All process denial predicates, armed full-path write-open accounting and exact current-lock allowlist, unknown-fd rejection, token read prohibitions, package checks, snapshots, exact stderr/exit/empty-stdout oracles, absent destination, marker retention and native lock reacquisition are unchanged. Native ACL effects remain real and outside byte-write accounting; Python audit remains not an OS sandbox.

## Frontier/process decision

Alternatives considered non-compensatorily:

1. **NO_CHANGE/HOLD**: safe but cannot reach the missing installed refusal evidence with a known cold-import observer mismatch.
2. **Selected: exact bounded metadata correction and one fresh attempt**: smallest repair at the earliest identified cause; retains cold import, real installed main/parser/native locks and every critical recovery oracle. Potentially closes three named refusal obligations with unchanged production/package.
3. Prewarm/fake platform or mock server, rebuild/churn application, broaden socket permissions, retry-loop: rejected. They either hide the actual import journey, change unrelated scope, or relax critical protection.

This reassessment satisfies the requested two-non-product-hold process checkpoint only for this bounded next decision. It is not proof of improved throughput or a full native-method execution.

## Independent preflight result

Ran only:

`F:/GitHub/nexus/.venv/Scripts/python.exe -B -I G:/NexusQualification/integrate-ux-docker-v1/docs/web-control-centre/evidence/recovery-incomplete-v1/guard_controls.py`

Result **22 PASS**, stdout only: previous 19 controls plus one local metadata allowance, repeat refusal and argument refusal. Exact guard functions are AST-extracted; represented process/network/file operations are synthetic calls, not actual operations. Static inspection separately confirms the empty-argument predicate (the argument negative control occurs after the allowance has been consumed). No installed application import, actual hostname call, actual network/process attempt, fixture read, key/token access or application recipe execution performed.

## Strict one-attempt handoff

- Accept only the pinned current recipe for **one invocation** comprising the three existing installed-main refusal cases, under supported `-B -I`, at fresh `G:/NexusQualification/recovery-incomplete-v1/installed-v2`.
- Existing first-attempt root is consumed evidence: do not read/adopt/resume/delete it or its fixture state. Fresh root must still satisfy the recipe's `exist_ok=False` check.
- Preserve original import failure and zero-case outcome. No claim that the repaired attempt has completed yet.
- On any additional actual failure, unexpected audit event, counter exhaustion, dependency fallback or oracle failure: **STOP affected scope, retain reached evidence, return HOLD for reassessment**. No automatic retries, additional event exceptions, alternate runners, warmups or permission expansion.
- No production changes, new infrastructure, Docker/desktop/viewer work, services, VPN, network transport, credential reads or package rebuild.

Selected work remains qualification-only. Source baseline result and initial selection failure are historical, not rerun here. Actual fault/power-loss restore, automatic repair/protected handoff, normal installation, integrated/end-to-end, security/accessibility/human, desktop/viewer and native-method/G00–G17 holds remain separate and unchanged. Private/native authority not newly recovered. Actual time/provider cost unavailable; no comparative efficiency or convergence claim. No commit, publication or remote readback performed.
