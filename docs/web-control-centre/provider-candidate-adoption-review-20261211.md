# Provider candidate adoption — independent product/architecture review

2026-12-11. **Selection: DEFER Addendum A; NOT READY FOR BUILD.**
Reviewed committed proposal at `fe3ca01c5aeee9a2be36fdfa6eac57a755907272`,
blob `528d39a35378f9e4b621d4dae0f7ac3b6371624e`.
This is a product-value/support-boundary rejection of the proposed next increment,
not a claim that its atomic-selection model is impossible or unauthorized.
No standalone assessment/helper or alternative implementation is released.

## Decisive comparison

| Alternative | Actual outcome | Selection |
| --- | --- | --- |
| NO_CHANGE | Qualified candidate remains inactive; existing configuration, encrypted accounts, profile roots, controls and recovery retain their present contracts. No adoption delivered. | **Keep now**, honestly incomplete. Lower product/support risk than the proposed next increment. |
| Addendum A: canonical v2 envelope + immutable generation, with broad refusal closure | Durable synthetic data selection and reconstruction are real outcomes. But the opted-in state cannot use ordinary account writes, import, runtime/control/probe construction or existing recovery. Changed-release saved-account reuse remains unavailable. Large shared storage/consumer changes buy a read-only data island, not the next usable configured-provider workflow. | **DEFER**, disproportionate as the next delivery. |
| Assign Reader / sequential import→account save→Reader / compensate after failure | Smaller code footprint, but splits durable authority, loses restart selection/provider B, or exposes partial transitions. | Reject; no weakened atomicity. |
| Adopt new release and relabel old endpoint accounts / use acquisition proof as durable proof | Appears to finish setup by inventing exact-release authority or merging incompatible modes. Violates saved-account/proof and heterogeneous-endpoint contracts. | Reject. |
| Same-release/identical-data reconstruction only | Can avoid some migration cases but still needs coherent persistence/restart/recovery. It does not qualify changed-version/additive onboarding or justify v2 support regressions. | Not a substitute delivery. |
| Smaller complete supported candidate path using existing primitives only | No such path is established by the inspected consumers: account CAS covers one file; profile import is per-file; Reader choice is separate. Removing required consumers from the declared outcome does not make a supported adoption transaction. | Do not invent one merely to start BUILD. |

Opt-in preserves unversioned users, which is valuable. It does **not** make
post-opt-in loss of useful supported operations free. The proposal acknowledges
that v2 is not a supported ordinary installed instance; this review finds that
ceiling too low for the breadth and lifecycle cost of this next increment.
This conclusion does not require a timing estimate or a new regression campaign.

## Source-grounded counterexamples to sufficient operator value

Only affected acquisition/durable/storage consumers were inspected; no renewed
41-row/95-line product audit.

1. **Successful data selection cannot finish the changed-version account path.**
   Addendum A correctly preserves the entire old credentials section and forbids
   synthesized bindings. Existing `stage_saved`/`load_provider_sample` require
   exact provider/version/raw-digest/sample identity. After A1→A2 selection, old
   account identity must refuse. A new explicit sample plus durable completion
   would be the existing way to create a new binding, but `_complete_binding`
   calls `accounts.save`, which A5 forbids for v2. Manual re-entry cannot solve
   that write refusal. Thus “binding not completed” is not merely the next button
   in the proposed supported workflow; that continuation is excluded.
   Keeping old identity is correct; accepting fabricated new identity is not
   an alternative.

2. **Availability of data is separated from its consumers.** Management currently
   constructs control with `state.profiles_path`; both inventory methods build
   a registry from that path. `build_managed_control` separately reads canonical
   config/accounts and accepts a profile root. A5 must change or refuse all of
   those to prevent mixed generations. Its selected refusal removes not only
   live activation but managed control construction. “No live test authorized”
   does not require designing the new stored state to be unusable by control
   construction; source-level coherent consumption could be tested synthetically
   in a more complete future outcome without starting a service.

3. **Recovery becomes unavailable precisely when a new storage format is added.**
   `state_recreation._snapshot` copies canonical config/key plus the root profile
   tree, bounded to128 profiles/16MiB; `recreate_state` validates that snapshot
   and rebinds only the key path. It does not copy generations or selected source
   trees. A5 is right to refuse v2 rather than create an incomplete backup.
   But retaining predecessor bytes/orphans is not supported recovery, nor an
   authorized rollback after later edits. Opted-in users would lose the existing
   recreation route with no complete replacement.

4. **One-file selection still needs real consumer/API decisions.** Existing
   `/api/provider-library` calls the Reader catalogue, then reads
   `library.root/index.json` directly for one aggregate `library_version`.
   A composed generation has A from candidate and B from previous while preserving
   both raw source indexes. There is no single downloaded index/version describing
   that composition. A concrete-type routing Reader alone does not repair this
   consumer. Exact truthful metadata/API semantics must be specified without
   inventing release provenance or publishing unselected source providers.

5. **Configured account metadata is not an installed old library.** Canonical
   configured-update eligibility proves managed metadata, not discovery of a
   durable current Reader/profile generation. Acquisition `read_candidate`
   proves exact ready content and explicitly applied=false; bootstrap fixes
   root paths and startup injects a Reader, not a durable installed-provider
   selector. A proposal must state which actual old Reader/provider population
   makes configured adoption admissible, including account-bound providers
   absent from that Reader. Never synthesize a predecessor or treat metadata
   as installed evidence.

6. **The cost surface is structural, not just one new module.** Probe service
   constructs its namespace driver and broker with hardcoded root profiles and a
   separately constructed AccountStore. Recreation, legacy runtime loaders,
   configuration transactions/rollback, account mutations, bootstrap and
   importers have other root/config assumptions. The proposed fail-closed guards
   are necessary safety work if v2 is built, not dispensable “extra tests.”
   Their breadth is a reason to defer the low-utility outcome, not to omit guards.
   Two-source/first-transition refusal also means this is not yet a reusable
   multi-provider update lifecycle.

These are source-observed dependency/outcome counterexamples, not executed
failures. The proposal's single-file commit can give atomic selection to
cooperating pinned readers; it does not itself settle durable filesystem loss,
all consumer compatibility or recovery. Do not replace it with three writes,
symlink aliases, a second selector or an implicit rollback to reduce scope.

## What is sound and should be retained, not rebuilt now

- One authoritative commit over a fully prepared immutable view is a coherent
  candidate model; keeping ciphertext/logical config/member lists exact and
  provider B selected is materially better than sequential mutation.
- Original whole-file CAS, full candidate/manifest/profile validation, no
  old-proof transfer, branch-specific uncertainty/readback, explicit no-fallback
  startup and honest external-writer/power-loss limits are essential.
- A list envelope avoids silent old dictionary readers ignoring a new selector;
  old-binary refusal remains an actual version-bound qualification obligation.
- Candidate limits and additive-only success can be legitimate declared scope,
  but neither remove the need for a usable consumer/recovery continuation.

None of these observations constitute BUILD approval or adoption acceptance.

## Exact decisions still necessary for a supported adoption successor

Do not open another generic architecture/assessment round. Carry these concrete
decisions into the next complete functional contract when that outcome is selected:

1. **Supported postcommit use:** which existing management/account/control and
   recovery operations remain usable on the committed state? A data-readback-only
   state with those operations excluded is not selected here. Runtime construction
   support is distinct from authority to run VPN/network operations.
2. **Exact-release account continuation:** retain old bindings/ciphertext at data
   adoption, then specify a genuinely supported separately consented binding
   completion, or explicitly refuse that transition before adoption. Changing
   account metadata/ciphertext requires its own permitted delta; never infer it.
3. **Predecessor/B and catalogue identity:** require an actual pinned current
   provider population, preserve B's exact selected source, and define truthful
   composed-catalogue version metadata for the existing raw-index consumer.
   Configured metadata alone cannot establish an installed predecessor.
4. **Recovery and repeated transitions:** define one complete offline recreation/
   reconciliation path and supported update population, including bounds over
   full retained inventory/source slots. Orphans/predecessor storage are retained
   evidence, not that path. No blanket old-reader/downgrade guarantee.

Copy bounds and source/refusal closure must still be frozen for any approved
model, but implementing a broad refusal scaffold merely to measure it is not the
next functional outcome. These decisions are not requests for live/network,
credential, UI or deployment access.

## Next useful functional outcome and exit

Within provider adoption, select a future **supported offline configured-provider
transition**: real ready candidate→one authoritative prepared-data commit→fresh
backend reconstruction with exact provider B/ciphertext/membership retained,
truthful exact-release account readiness, usable coherent management/control
construction, and one supported offline recreation/reconciliation continuation.
No service start, live verifier, UI, transport, installation or deployment is
needed to freeze and later test that source-level outcome with generated fixtures.
The exact-release account operation remains separately explicit; old account
bindings and acquisition proof cannot be promoted to achieve completion.

This is the useful successor target, **not permission to expand today's BUILD**.
No smaller complete supported implementation has been demonstrated in the
present proposal. Keep candidate inactive and existing supported state intact
until a complete outcome is selected; pursue an independently ready functional
frontier rather than force an adoption/assessment unit or fill workers.
Do not repeat already delivered SAR/PSO cohorts or create a standalone feasibility
reporter as a substitute.

### Custody and qualification ceiling

Reviewed immutable proposal plus focused committed consumer excerpts:
`provider_setup.py` c20e2b6936864372a5b19ac169e2b9c331925f38;
`server.py`5513544155f53e4a7f175b7392da9f589320303e;
`acquisition.py`707dea07710517fc897d35a33afc90cbce94b25e;
`bootstrap.py`eb4d4f6095a17f8681b7b89568ddf01586741859;
`integration.py`7be0d926461291a46f7c09dc827cb87303715f62;
`probe_service.py`aa32fd3c18e5c000467d8da467270ac9a6112235;
`state_recreation.py`d724b5c9a3fa0205bbd1e7575f64a4fe6e56dad3.
Account/Reader/config/profile semantics and provider requirements are the
version-pinned dependencies named in the proposal and prior scoped review;
their old tests were not replayed or relabelled fresh.

Only this NEW review document written. No source/test/old receipt/status/register
changes, collection/tests/requests, worktrees, commits/push, UI/network/live/
real credentials/Docker/workers/occupancy actions. Same-role independent review
of the producer, same model; no model-diversity/native-method certification.
No source compatibility, product/human/installed/live/G17 or all-adoption gate
closed. Existing7H12 remains. Costs/savings UNKNOWN; no numeric efficiency claim.

**Final recommendation: DEFER Addendum A; retain NO_CHANGE for adoption now.
Do not BUILD the v2 read-only/refusal island or the standalone assessment.**
