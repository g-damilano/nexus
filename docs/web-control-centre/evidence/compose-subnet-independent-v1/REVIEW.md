# Independent offline subnet source/security review

**Verdict: ACCEPT_SCOPED_SUBNET_SOURCE**

Baseline: `a6266a62e31a77cdd13e67e3b3275351733d4aee`.
Reviewed uncommitted candidate in `G:/NexusQualification/integrate-ux-docker-v1`.
This reviewer is separate from the implementing parent. No owner source was edited.
Acceptance is limited to this optional source change, not Docker startup or delivery.

## Evidence and custody

- `results.json`: 32/32 targeted cases PASS, exit 0, Windows PowerShell
  `5.1.26100.9818`; three explicitly fake external seam calls; zero real Docker calls.
- `review-tests.ps1`: independent test source, AST-extracted function definitions
  only. Neither launcher entrypoint nor canonical orchestrator was executed.
- `Start-NexusComposeCandidate.ps1` and `management_compose_bundle.py`: exact
  reviewed source copies. Source SHA-256s and supporting file hashes in results.
- Adapter SHA-256:
  `6a414ab69334f60635b73590f23e3a6366b077f0fa3b17690ea8b1461e9f1136`.
- Producer SHA-256:
  `b1017d432a16b04dc3110bea568e8a69aa16ee71f8fe35da54f9b961ae3d95c1`.

Command:

```powershell
powershell.exe -NoProfile -NonInteractive -File G:\NexusQualification\compose-subnet-independent-v1\review-tests.ps1
```

The existing result intentionally refuses overwrite. Replay from a fresh owned
directory containing this test, preserving the original evidence.

## Source observations

1. Python strict IPv4 network parsing plus exact serialization and explicit three
   RFC1918 parents avoids the broader `is_private` category. Validation is before
   wheel read and output creation. Omitted value does not add a manifest field.
   Python was source-reviewed, not executed by this reviewer.
2. Native validation rejects shortened/integer/hex IP aliases, padded octets,
   netmask aliases, prefix padding, trailing whitespace, CRLF, embedded NUL and
   RFC1918-adjacent boundaries. RFC1918 edge network addresses accept.
   Ordinal equality prevents .NET linguistic NUL equivalence from becoming an
   accepted canonical spelling.
3. Actual-object binding rejects NUL/alias gateway and subnet values, case-changed
   bridge driver, NUL IPAM driver, missing config/IPv6 and numeric IPv6 false.
   Wrapper tests independently exercise observed-gateway and image-label rejection.
   These are JSON-shaped synthetic observations, NOT daemon evidence.
4. Exact captured argv retains the old default-network command and volume command;
   opt-in network creation adds only the selected two subnet arguments. No subnet
   argument is attached to volume creation.
5. Canonical source calls the wrapped network observation before container-create.
   Adapter validation occurs before dot-sourcing controlling code. Existing fresh
   namespace refusal and nonce ownership checks remain in canonical core. No new
   network adoption, global pool rewrite, restart, deletion or live VPN operation.
6. Producer Compose contract stays external-network-only. Consumer no-consent plan
   explicitly adds subnet; no image-admission expansion is introduced by this diff.
   Port preparation mutates port/hash/derivation on the deserialized manifest,
   preserving the subnet property by construction; this reviewer did not run the
   port helper or its socket preflight.

## Residual risks and boundaries

- **Characterized, not hidden:** binding does not reject `IPRange`,
  `AuxiliaryAddresses`, IPAM options or bridge options. The explicit fixture with
  IPRange and auxiliary reservation passes. This is not a counterexample to the
  stated bridge/default-IPAM/one-CIDR/exact-gateway/IPv6-false contract: these fields
  cannot silently change the checked subnet, but can change allocation capacity
  or network behavior. Do not describe this guard as full network equivalence or
  complete IPAM attestation. The new argv does not request those fields. Actual
  newly created network evidence should report/inspect them before broader claims.
- The /28 validator is not an overlap detector or reservation. Parent-reported
  reviewed allocation facts are producer-attributed; this reviewer did not read
  private topology or independently verify freshness/overlaps. Recheck before the
  separately reviewed single fresh-resource attempt.
- Daemon honesty/concurrent privileged host modification, future/remote routes,
  successful allocation, container startup, health and persistence remain unproven
  here. Existing local checksums are custody, not publisher trust.
- No full regression, Python tests, installed application, first-access, browser,
  live network or native-method certification was performed. Parent-reported
  baseline13, Python32 and native35 are not independently replayed or added to this
  review's denominator. No safety blocks or protected scopes were circumvented.

## Process / handoff

Read repository handoff, deployment specification, design baseline, execution
approach and public method-custody receipt. Historical handoff baseline predates
current HEAD; this review preserved all intervening owner changes. Exact private
directive/native authority was not recovered in this offline-only assignment.
G00/full-native/G17 and broader product gates remain held; substitute is explicit
source review and real Windows PowerShell execution of pure extracted functions.

Selected targeted held-outs and source-order checks over rerunning the parent's
35-case population: directly challenges canonicalization and observed binding at
lower resource risk without replacing existing tests. One offline run, no retries,
no observed test failures. Active time/provider cost UNKNOWN; no efficiency claim.
Newly closed: independent scoped subnet-source review and the 32 listed test atoms,
not integrated deployment acceptance. Startup recipe review is a separate next
decision. Any source-hash change reopens affected review. Parent retains canonical
source/commit/readback responsibility; no commit, push, remote action or subagents
were performed here.
