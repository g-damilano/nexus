# Batch UI validation — resume-contract oracle HOLD

**Pure fixture-control failure, not product failure.** Application, observer
lifecycle and browser runs0 in this increment. No batch UI integration.

[Independent review](evidence/bulk-ui-ir2-flow-v1/REVIEW.md),
[frozen controls](evidence/bulk-ui-ir2-flow-v1/flow_controls.py),
[flow stub](evidence/bulk-ui-ir2-flow-v1/flow_protocol.py),
[manifest](evidence/bulk-ui-ir2-flow-v1/PACKET-FILES.json).
Parent retained12 original entries after verifying11 payload hashes/sizes.
ZIP SHA256:
`eb802d9cbaf48003cf85093236279716e5e66f4b0ca5b2eea891fac97d01fdf9`;
manifest SHA256:
`eab232a9c4846dfa5f0a58969a58b688de8771eab15ab58202acf7d7758ef59c`.

Four facts pass: original65536/131072 watermarks unchanged; exactly high-water
bytes do not pause; one additional byte pauses; drain returns the exact131073
expected bytes. The next frozen predicate, `not paused and resume_calls == 1`,
fails. Individual atom values were **not retained**; do not infer the count,
paused state or successful resume from that conjunction.

Source inspection supports a validation-oracle defect: the contract requires
resumed flow after drain, not exactly one invocation. The real StreamReader
may resume while draining each below-low-water buffer chunk. That explains why
an exact-count oracle is unsupported, but is not a new observation of this run.
EOF compatibility, all observer lifecycle controls and matrix replay remain
NOT_RUN. There is no new HTTP/frame/served evidence.

Parent reviewed the exact control and stub. The minimum authorized test-only
revision requires `not paused and resume_calls >= 1`, retains exact bytes/
watermarks/threshold checks, and explicitly checks repeated resume is idempotent.
Do not change the stub, real stream, canonical parser, observer, UI predicates,
limits or production to force a pass. Add safe per-atom/phase capture **before**
compound assertions and preserve partial facts on exceptions; missing old atoms
remain missing. Freeze the tiny diff before execution, then qualify still-paused,
zero-callback, wrong-byte and altered-watermark contradictory controls.

Only a fully passing pure contract cohort permits the already-authorized
bounded observer lifecycle controls. Only qualified observer controls permit
the interrupted matrix replay. No original U0721/12/26, backend/full populations
or unchanged application baselines are repeated. New critical failures stop
again with actual values; no permission for speculative fixture expansion.

Narrow93-file/exact entry5/no-bytecode pre/post custody passes; raw3403 proof is
carried, not rescanned. Original U07 pass21, historical U07 failure, observer
handler200/browser500 and prior seven-fact construction failure remain separate
immutable cohorts. This is a source-grounded validation-owner correction under
the pinned orchestration, not native certification or convergence.
Independent reviewer owns qualification; parent publication/integration.
No product code, release, live VPN, main runtime merge or broader gate closure.
