# Independent static recipe review — image95 startup v1

Verdict: **ACCEPT_SCOPED_IMAGE95_STARTUP_RECIPE**.

Scope: the exact public recipe and prepared-input packet below, using accepted producer/launcher source commit `ffc4882a1bb62390f2a4e0f5731e97ac0f62517d`. Static acceptance only, not evidence that startup occurred or that release prerequisites are currently satisfied.

## Verified source and binding

- HEAD matches the supplied frozen source commit. Public Git diff from `d0273e3e8160f2a34a987db03c6575ff2d66b85d` to this commit has no `src/nexus` or `nexus` changes. No new application build is required by the recipe.
- Loaded only the inspected wrappers with non-main names. Their non-main operations read public templates and perform deterministic counted replacements. Compiled but **never executed** the effective startup driver.
- Effective Python and helper hashes match supplied pins. Source replacements are bounded to source/core/adapter/generator/image pins, fresh output root, retained95 wheel/proof paths and correct `NATIVE95_WHEEL_SHA256` prepared metadata. Helper applies the four counted pin/root replacements and exactly three subnet replacements.
- Public prepared-input packet matches recipe/helper/core/adapter/generator/image/wheel pins. Working source with CRLF normalized to Git LF matches all four prepared source pins. Raw checkout hashes from the earlier source review and raw Git LF hashes are distinct representations, not a new source change.
- Prior subnet binding and its original driver/helper inputs are hash asserted before construction. Reused HTTP/reader source is separately checked using the driver's explicit LF normalization.
- AST equality against the accepted subnet effective driver holds for `__init__`, `process`, `ps`, `environment`, `metadata`, `snapshot`, `native`, `observe`, `private_state`, `run`, and `cleanup`. Their critical oracles and execution/uncertainty handling are unchanged.

## Log custody and one-attempt boundary

No preparation/actual filename collision found. Preparation sequence1–9 uses `raw-git` (four), `prepare-port`, `derived-dry`, `fixture-event-sink-preflight`, `fixture-cold-denial` (two). Actual sequence restarts at1 but uses disjoint labels: `exact-context`, `actual-derived-launch`, `fixture-observe`, `metadata-container/volume/network`, `fixed-reader`, `fixture-stop/start`. Verified using the actual `Path.with_suffix` construction for command/stdout/stderr sinks, not numeric prefixes alone. Preparation-public, prepared-inputs, actual public-results, launch-result, creation-evidence and attempt-lock filenames are distinct.

`load()` checks recipe/helper/prepared bundle bytes before exclusive creation of `live-attempt.lock`; the actual mode does not call `prepare()`. Actual launch invokes only the already-derived bundle with explicit consent, fresh evidence path and `-NoBrowser`. The recipe itself does not perform fresh allocation review or grant release authority.

Fixed-reader argv contains only constant reader source and the exact observed container ID, never state bytes. Four reader results remain in memory; stdout/stderr are not written for `secret=True`, including failure paths. Reader is nonroot10001, seven fixed paths, finite sizes and no-follow ancestor/file opens, with bootstrap-auth metadata existence only. HTTP credentials/tokens/session/CSRF and decrypted state stay in parent memory, not public results or command argv. This is source analysis, not a claim about unobserved host-wide logging.

## Critical oracles retained

- Exactly19 bounded loopback HTTP requests: A13 and B6; four fixed private reads; fixture state calls3 in addition to initial canonical launch start.
- Synthetic profile/account/service seeding remains desired-state/static-only, with selected mixed2-of3 membership and explicit no-live-verification/runtime-not-applied assertions.
- Six persistent file byte identities, encrypted account material, no plaintext credentials in configuration, profile equality and API account decryption/state equivalence across the same-container restart.
- Initial bootstrap consumption, fresh rotated token, old session401, old token401, fresh login200 and consumption, API secret exclusion.
- Actual canonical Compose stopped-create command, no build/pull/recreate, fresh volume/network label and nonce sequence, explicit network subnet, exact local Docker pipe/context, original/derived bundle byte preservation.
- Fixture verifies creation provenance, exact image/container/volume/network/mount/security binding and actual subnet/gateway via canonical subnet guards. Stable metadata excludes only lifecycle lease fields; security and IPAM identity remain included.
- Fixture is qualification-only, not a manufactured product ownership manifest/adopter. Observe/Start/Stop require exact fresh-lab provenance; Remove stays denied.
- Normal completion ends stopped, retains resources, and proves final stable identity. Uncertain state/proof/child execution retains without additional state calls; no automatic retry/resume. Existing guarded failure stop remains unchanged.

## Exact SHA256 pins

| Input | SHA256 |
|---|---|
| image95-startup-v1/replay.py | 5e95b714d11ad307f4d6ae57725eb54bfc31d7482e36b89320dc5afe65dd6de7 |
| effective Python | 01f0826e41e2b594e746902320e0f3cfd19f38b4b1aa767fc26e30135d330360 |
| effective helper | e3ae81f2532292b05d39d9c43a1c1fd3a04b6faf1513c89434a5e9778eb7d4ae |
| prepared-inputs.json | d443c516be01e880b951ca21a912f037f9a2de0d5717dec6c0d3b6d24cb43118 |
| preparation-public.json | 93fd4c879fd327bb97a718ab4711798fb14c34febda07b06c3f2743b03b099a7 |
| allocation-public.json, historical snapshot only | b615ef4b5e3d4dfdb7af50fc4feec8772673178c4692401bfeed96a6cbc270fd |
| core, Git LF | ca671da0ec42319e247b31bf14e9c7678bc8e2f14e5824fb9c56c66b3895c7e3 |
| Compose adapter, Git LF | f47f1e39c05ccc91c74d824311f8f98b4e4012341220ac7bca79e3f70f5cfe91 |
| producer, Git LF | 8693f130262dd1c6b7e1cd47010931a7c08f8ad31668457e59a6cd05fc8f70e6 |
| port preparer, Git LF | 2d3f172ea1c2f32b7a1cde24cde2c98e8647b4c6ec15f1295158e5dd1cd3c4ab |
| prior subnet wrapper | 9f7c0924c05878c422eaf4df594081de8299782c677cfa83d9a288cf373fc355 |
| reused HTTP/reader, normalized LF | 3e98f771670f619f12e8b3aa459ae5007b7d689a48582230d345be70e7e9faf1 |

Image is `sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14`; wheel is `302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33`. Actual retained wheel/proof/private preparation root was not read by this reviewer. Preparation PASS9spawns/0connect/guard[] and historical allocation PASS are observed **public reports**, not independently rerun operations.

## Parent release prerequisites and remaining gates

Before one actual command, parent must preserve/freeze this review, exact recipe/dependencies/source/prepared-inputs; verify actual retained prepared-root bytes against that frozen packet; refresh allocation for `10.254.253.16/28` and chosen18898 port immediately before release; confirm no prior actual-attempt lock/result or resource-name/evidence collision; and record exact one-attempt release under the existing user authorization. Historical33-network snapshot is not a reservation. No preparation rerun, subnet scan/automatic selection, old `.0/28` bridge reuse/adoption/removal, prune, daemon/global pool change, new build or VPN is authorized by this review.

Recipe acceptance closes only static release-recipe review. It does not close actual startup/results review, ordinary protected-token handoff, normal-user installation, full native methods, whole-product security, accessibility, human acceptance, live-service or G00/G17 holds.

Reviewer executed only public source reads, static Python analysis/compile and local read-only Git. No Docker, private inputs, HTTP/socket, native entrypoint/GUI, preparation replay, resource change, new agent, owner edit, commit/push/publication. Reviewer files: `recipe_static_review.py` and `recipe-static-results.json` in this isolated review directory. Actual cost/active time unavailable; no efficiency/convergence claim. Any changed pin or oracle reopens affected scope.
