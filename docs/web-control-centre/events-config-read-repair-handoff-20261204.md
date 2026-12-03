# A07 candidate2 — original read counterexample repaired, core still separate

Owner source fix `954098bcf491e68b70cab5493152608186e69a1d`,
artifact/results `efff91e65fb5bb68ea2dbe70d15512863c1be515`,
branch `work/management-events-core-v1`.
[Exact owner handoff](https://github.com/g-damilano/nexus/blob/efff91e65fb5bb68ea2dbe70d15512863c1be515/docs/web-control-centre/management-events-candidate2-handoff-v1.md).
**Producer PASS_SCOPED; independent review and feature integration pending.**
No logging-core source is added to the qualified A01 application by this receipt.

The [original parent two-case failure](events-config-read-finding-20261204.md)
is retained. The repaired handler only reads canonical configuration for a valid
service filter; unfiltered/severity/time/cursor/limit history and export read
bounded in-memory evidence without configuration. Unreadable service-filter
context returns fixed503, not raw text, unsafe identity adoption or empty history.
Malformed service selectors still fail400 before lookup.

Parent reviewed the exact lazy-lookup diff and unchanged auth/query/CSRF/cache/
redaction/filter/retention/action contracts before authorizing a separate bounded
management-event UI prototype. That prototype is not integrated or accepted.

Actual producer execution order:

- Unchanged parent2 first:2/2 source and2/2 installed pass.
- Existing core205 plus22 new context/failure cases:227/227 source and227/227
  installed pass, zero guard events.
- Counts overlap by source/install;229 unique across own core and external
  parent predicates, not458 unique tests. No new skip/xfail or relaxed assertion.

All2763 raw Git source paths/hashes, all93 source/root/wheel/install package pairs
and all5 entrypoints match before/after. Wheel SHA256
`207c0bd074930c469d854251dd5f6915e5792b8ae3c14addf165a6de49bf0348`;
package manifest `45e0e104bcd40a55b4935e88fb2f7f76af5ef936dc4b7746b6e3fe78ab3a6bd3`.
Fresh candidate2 paths, separate build source, both LF flags and external caches;
candidate1 is not overwritten or relabelled. Parent's earlier cache addition/
retained move/exact2756 recovery is explicitly historical, not untouched custody.

Independent requirements/oracles were frozen before candidate inspection:
18 semantic cases/72 required facts/nine strict controls initially NOT_RUN,
source-freeze SHA256
`5b294b612460df3245c3767ec2ab13ac574837ab910b445d72f1fbd802bc3fa1`.
Review receives this immutable candidate after the currently authorized native
Emergency case. No independent PASS is inferred from producer counts.

Full D02/A07 requires qualified UI and runtime event sources; management events
are not process logs, health or persistent audit. No broad/full2534/old1194/
browser/Docker/native114 replay is credited here. Actual VPN, ordinary
installation, human/native/full-product and creation gates remain held.
G16 requires exact new owner/source/default-index publication; repair source
must stay separate until critical review and combined integration qualify it.
