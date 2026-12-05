# Final independent static evidence review

Date: 2026-12-05.

## Verdict

**ACCEPT_SCOPED_FRESH95_CAPSULE_EVIDENCE**

No blocking consistency or scope finding in the public evidence reviewed. This accepts the evidence for fresh95 capsule issuance, installed consumer readback and saved entry metadata only. It is not an independent live replay or acceptance of entry execution/ordinary installation.

## Custody checked

Read only public receipt/results, public source/pins and the prior independent review. No tests rerun, recipe execution, Docker/network/COM/desktop action, private authority, key/token, raw event/stdout/stderr or private lab access.

- Public `live-results.json` SHA-256 independently recomputed: `7fcb8692153b526e989b65d36d813609b8b8414cf9df6a9d433208e0f769a820`, exactly the supplied digest.
- Recipe unchanged from accepted review: `d6619eb3311005e3a69b8883419cf175106c610e8ea88be0affc45830562e74e`.
- All eight source hashes match `source-pins.json`, including creator `9673ca948a534141257f54cb903300c7e5d8a20a0a8a115c7a203f5c7610c8f1`.
- Test unchanged: `348a87420d94ba036e8b4cbb868ab1cdf2e894d6ff64839853a55d6109e5cf01`.
- Prior helper unchanged: `9f48d6ce64db5147213631b0adf59f4d11a473c29b71519d42e0de692b4f728c`.

## Evidence consistency

Public live result reports PASS_SCOPED_FRESH95_CAPSULE_ISSUANCE, complete phase, exact95 image, `10.254.253.64/28`, health true, capsule/source/manifest verification true, runtime ACL verification true, shortcut metadata verification true, protected401, one Start/one Stop, final stopped and retained resources. Allocation totals are 36 networks, 34 allocations, 26 routes and seven addresses, no overlap and explicitly no reservation. These match the receipt and the unchanged accepted recipe's success path.

That success path covers the actual source-free creator and consumer verification before shortcut publication, followed by installed-consumer independent verification, eight input/bundle hash comparisons, five private runtime ACL checks, saved shortcut target/arguments/working-directory checks, protected GET and canonical owned Stop/readback. The receipt accurately distinguishes bundle-local COM shortcut issuance and COM metadata reading from entry/WSH/desktop execution. Port18909 and resource names are pinned recipe inputs, not separately serialized live-result fields.

Public event summary reports one volume/network/container creation and Start, exact network arguments, creator capsule-verified true, and no exec/cp/run/prune/rm in the creation events. Creation-log Stop count zero does not conflict with live Stop count one: the receipt explicitly assigns the later Stop proof to the canonical owner path, not the creation log. This reviewer checked the sanitized summary, not its private underlying inputs.

Public native result lists 29 PASS, including 23 existing cases plus six additions, matching prior independent offline replay; it is not an additional unique test population. Public source summary reports Python baseline25/candidate25, each 0.07s/exit0/guard[], and retained initial fixture failure. These are producer-reported evidence, not newly replayed results. Prior review already assessed the unchanged test and gate source; no renewed test run was needed.

## Qualification ceiling

The producer reports one actual recipe run and exit0. Public PASS/complete is consistent with the unchanged recipe's terminal exit behavior; no separate process observation was performed by this reviewer. Public hash equality establishes the supplied digest match, not independent raw-lab provenance or publisher authentication.

Token/desktop/login/entry-launch zeros are source-grounded operation-scope declarations, not OS-wide measured counters. No private reader type initialization is permitted by the recipe success path. Ownership metadata signing/verifying uses canonical ownership keys; this is distinct from application-key/token access. No claim of OS-wide process/write tracing, WSH availability, browser sign-in, desktop usability or human acceptance is accepted.

G00/G17/latest/full native authority, GUI/private handoff, held viewer/desktop, human acceptance, normal installation, publisher trust, broader security/accessibility, Linux-server and end-to-end service qualification remain HOLD/open. No release, deployment, runtime merge or publication authorization is added.

## Handoff

Final public-evidence review is complete for the exact hashes above. Feature-owner commit and exact remote readback, then README-only default-branch index custody, remain pending and outside this verdict. Preserve the original failure and private/public separation; do not rerun/adopt the consumed lab. Any changed executable bytes or expanded claim reopens the affected review. Cost/active/wait/token/provider telemetry unavailable; no efficiency or full-product convergence claim.
