# Management-event viewer candidate4 — critical independent failure

**FAIL_CRITICAL; viewer not accepted for qualified feature integration.**
The feature's qualified A01/backend remains unchanged. Producer12 installed
tasks do not override this independent counterexample.

Candidate source `add542a888442340129d97cbb7ed1f68d2d347d9`;
test/receipt `6c247aae37fa21d6d65b52d73c42017edc6e3f7f`;
wheel `d25902c91ec0e62f2cad9a48c63e8dabd66714d4814f04a39c270ede4a9093cd`.

## Actual counterexample

[Original review](evidence/eu-ir1-v1/review.json),
[counterexample](evidence/eu-ir1-v1/counterexample.json),
[requirements-first freeze](evidence/eu-pr1-v1/ORACLE-FREEZE.md),
[replay](evidence/eu-ir1-v1/REPLAY.md).

On the same real owned synthetic server, native page reload restores session A
and starts actual `/api/session`. Its accepted200 is held at the fetch boundary.
Public fixture bootstrap issues B's token, and native B login succeeds. After
B's valid workspace is open, delivering A200 makes the unfenced startup callback
install A's CSRF and call `openWorkspace`. B's backend session stays valid, but
its next native Start plan returns403. No action is invoked.

The shared API captures request ownership for401 and event-read successes, but
the startup restoration callback at app.js2153 does not fence its successful
session data. This is a frontend ownership defect, not backend authorization
failure. Whether newly introduced or inherited is not established.

## Exact review population and custody

Eight original task families/40 critical facts/eight controls remain unchanged:
**21 facts pass, one critical fact fails,18 NOT_RUN; eight controls pass.**
V01/V03/V06 are complete in their named scopes; V02/V05 are partial;
V04/V07 and remaining V08 branches were not completed after the first critical
failure. No full-viewer pass is inferred.

The first preparation envelope assumption and first browser expected-context
failure are retained. The second adapter corrects canonical services context,
not the acceptance predicate. All2944 raw files,93 package pairs, five
entrypoints and seven actually served assets match before/after. Zero guard,
blocked-request and page-error events. No private auth/generation/draft injection.

Original prerequisite ZIP SHA256:
`3088d283fea3e41a82e7b17ea3507027feb4920b71858f19b6017c93397de86a`.
Review ZIP:
`ff00fb5f7ac86ad0f5a74ff110cc54f92017067ed9a944e2384aec9c2308cdd8`;
review:
`08830d43b97a68030d8341766d1bd6ad811bedaee84c6c5ce26524ca15e1ba0c`.
Parent verified both ZIPs and every manifest-bound member, retaining23 and36
original entries exactly. Private outputs, credentials, session/CSRF values,
state fingerprints and raw downloads remain outside Git.

## Routed repair and holds

Route to the originating session-restoration implementation. Preserve this
counterexample and original oracles. The bounded candidate must discard stale
restoration success/error updates without impairing current-session restoration,
current401 cleanup, legitimate B controls or uncertain write-result semantics.
Do not blindly change all API result handling or replay writes.

A02 work is paused at a recoverable checkpoint while this shared-session defect
is repaired. Independently replay the original counterexample first on the new
immutable artifact, then complete applicable remaining families. No current
candidate rerun or new test framework is needed. Actual visibility, genuine200%
zoom and the separate unresolved-event-read availability concern are NOT_RUN;
the latter is not claimed as a reproduced bug.

Full D02/runtime logging, installation, native-method, live, human and whole-
product gates remain separate. No runtime merge into main or live operations.
G16 awaits exact feature/default README readback; independent failure evidence
is not product convergence or acceptance.
