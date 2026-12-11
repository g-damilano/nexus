# Deployment reconciliation — H02 consumer addendum

Integrator transcription of returned deployment lane findings.
Pinned source: `efdb84f8`. No tests, writes or operational actions by lane.
The lane subsequently returned its earlier 70-source-block matrix from
context. Its preserved scope and unresolved fields are recorded below.

## Consumer versus producer

| Path at pin | Observed scope | Not established |
|---|---|---|
| scripts/server-install-v1/preinst:2–8,36–49 | First-install-only, refuses upgrade/existing state/resources | Existing-install update or rollback |
| scripts/server-install-v1/prerm:3–11 | Stop/disable management on removal; preserve private state | Complete qualified uninstall/reinstall |
| scripts/server-install-v1/postrm:3–10 | Reload units without data/key/account removal | Interrupted-update recovery |
| src/nexus/management/service_packaging.py:31,71–72,120–124,218–260,284–312 | Offline versioned staging/verification/candidate selection, applied false | Host transition, restart/readiness, compatible-state rollback |
| scripts/management_bootstrap_native_producer.py:254–345 | Fixture plan evaluation from supplied booleans | Backup/install/commit/service-control execution |

These components cannot be combined by inference into an operational
upgrade/rollback consumer.

Requirements: DEPLOYMENT-SPECIFICATION.md:27,31,116,337,349–351;
DEVELOPMENT-UNITS.md:140–143,146.

Update transition, backup-before-migration, compatible rollback and durable
interruption recovery remain missing or UNKNOWN implementation, with
actual-target acceptance separately unqualified. Native uninstall
preservation source exists, but the full journey is not accepted.

## Missing frozen prerequisite

No reviewed operational consumer contract establishes all of:

1. Supported A-to-B-to-A artifact pair and state-schema compatibility.
2. Installation ownership/identity and writer exclusion.
3. Protected backup population, verification and recovery rules.
4. Commit point and durable interrupted-transition recovery states.
5. Explicit opt-in service-control/readiness/rollback success boundary.
6. Preservation on failure of keys/config/profiles/accounts/unrelated services.

These are required contract questions, not newly approved policy.

## Lawful next step

Recover and reconcile existing packaging/recreation/state-preservation
contracts at immutable versions. If sufficient, separately consider an
opt-in offline consumer restricted to marked disjoint candidate workspaces.
Do not silently remove native first-install refusal, adopt live state,
activate production or claim host rollback.

Actual APT/systemd updates, reboot and operational recovery remain outside
authority (AGENTS.md:3,23,26). H02 is not categorically acceptance-only HOLD.
Same deployment session continues contract recovery; no terminal conclusion.

## Preserved seventy-group mapping

Lane report: 48 operative specification groups + 12 clean-host groups +
10 development-unit groups = 70 mapped groups, zero unmapped groups within
that declared boundary. This is neither atomic-clause completeness nor
70 accepted predicates. The lane restored its existing mapping, not a fresh
re-derivation. Semicolon-separated requirements remain individually mandatory.

All source/evidence references below are immutable at `efdb84f8`.
S = DEPLOYMENT-SPECIFICATION.md; U = DEVELOPMENT-UNITS.md.
Both are under docs/web-control-centre. Implementation path prefixes:
scripts/ and src/nexus/management/.

Evidence keys: E1 profile preflight/deployment-profiles-v1; E2 topology
preflight/oracle; E3 deployment lifecycle; E4 transaction/L62; E5 local
journey; E6 no-login posture/L64; E7 routing scope/qualification fence;
E8 direct-server-command-v1/native install scripts; E9 native bootstrap
producer; E10 server-install static checker; E11 role boundary; E12 fixture
status projection; E13 canonical status_projection/server/L61; E14 release
context audit; E15 bootstrap journey; E16 legacy-path separation; E17 L46
local lifecycle; E18 L51r expiry follow-up; E19 log fixture seam; E20
development-unit historical deployment cohorts. Full cited record paths
are discoverable in the base index; key use preserves their scope ceilings,
not new execution. E4 includes declaration correction `846937d2`.

| Group / S line(s) | Evidence | Outstanding implementation/action or acceptance |
|---|---|---|
| D01 /7 | E1/E8 | Preserve native/admin milestone; current installed milestone UNKNOWN |
| D02 /11 | E1–E20 | Components not complete low-effort routing product |
| D03 /15 | E3–E6/E17 | Installer/acquisition/no-login incomplete; actual route/effort unqualified |
| D04 /16 | E8–E11/E13 | Direct/SSH equivalence/roles/status incomplete |
| D05 /17 | E1/E8/E16 | Retained95 not current; no unauthorized migration |
| D06 /18 | E1/E3/E8/E15 | Canonical architecture not complete executable adapters |
| D07 /19 | E5/E6/E11 | Runtime ownership/roles incomplete; actual negative security tests open |
| D08 /23 | E3/E4/E8/E15 | Lifecycle phases not full installer/adapters |
| D09 /25 | E2 | No complete host collector/domain coverage |
| D10 /27 | E8/E10/E14/E16/E17 | Update/rollback consumer not established |
| D11 /29 | E4/E8 | SSH transport/learning implementation UNKNOWN, not pure resume proof |
| D12 /31 | E17/E18/E20 | Restart not reboot; complete supported lifecycle incomplete |
| D13 /35 | E7/E1 | Exact/runtime details separate; actual route needs live authority |
| D14 /37 | E7 | Scope projection not capture adapter/real mechanism comparison |
| D15 /39 | E2/E7 | Platform/coexistence adapters and evidence incomplete |
| D16 /42 | E2 | Ownership fixtures not full DNS/leak/outage paths |
| D17 /43 | E2 | Partial conflicts; repair advice requires review, not auto-disable |
| D18 /44 | E7 | Fail-closed declaration not actual ingress/egress/fault matrix |
| D19 /46 | E7/E8 | Narrow privileged adapter/experiments incomplete |
| D20 /50–67 | Provider lane | Functional provider gaps separate from rights/live holds |
| D21 /69 | E5/E6/E13/E17 | Runtime loopback no-login incomplete, protected login remains |
| D22 /71 | E5/E6 | Simple/Expert projections not complete real tasks |
| D23 /75 | E11 | Post-milestone identity/session/preferences/routing not implemented by fixture |
| D24 /77 | E11 | Authorization/isolation/revocation runtime incomplete; milestone UNKNOWN |
| D25 /81 | E13 | Sanitized route exists; intended audience/reachability not qualified |
| D26 /83 | E13 | Fixed inputs, no complete timestamps/age/history |
| D27 /85 | E12/E13 | Same-process projection not independent failure observations/history |
| D28 /89 | Procedure lane | HORE input/custody not execution proof |
| D29 /93 | E17/E18 | Full local install/reboot/route/no-login/effort outcome absent |
| D30 /94 | E8–E10 | Native direct/SSH adapter/outcome equivalence incomplete |
| D31 /95 | UX lane | Real Simple/Expert task outcomes need actual users/candidate |
| D32 /96 | E11 | Admin/two-user preferences/data-plane implementation incomplete |
| D33 /97 | E13 | Logged-out fault recognition/freshness/timing incomplete |
| D34 /98 | E2/E7 | No real matched DNS/egress/coexistence/recovery comparison |
| D35 /100 | E17/E18 | Matched outcomes/cost/sufficiency UNKNOWN |
| D36 /104 | E1–E20 | Recoverable blueprints not implementation; actual useful source work exists |
| D37 /108 | E1 | Scoped profile contract, not installed profile qualification |
| D38 /109 | E2 | Full inventory collector/inspection incomplete |
| D39 /110 | E3/E4/E8–E10/E17 | Executable installer/update consumer incomplete |
| D40 /111 | E5/E6 | Runtime local journey/no-login incomplete |
| D41 /112 | E2/E7 | Actual route/coexistence mechanism/evidence incomplete |
| D42 /113 | E8–E10 | Native consumer qualifier held; update implementation UNKNOWN |
| D43 /114 | E11 | Post-prerequisite roles/real concurrent policy incomplete |
| D44 /115 | E12/E13 | Source freshness/history incomplete; actual faults unqualified |
| D45 /116 | E20 | Partial components not integrated lifecycle/G00–G17 proof |
| D46 /118 | E12/E3 | Matched actual comparisons absent; fixture comparison only |
| D47 /122 | Procedure lane | Private authority custody distinct from candidate mechanisms |
| D48 /124 | Existing history | No unauthorized action/acceptance/publication inferred |
| C01 /128 | E8/E17 | Clean-host ordinary installer/acquisition incomplete |
| C02 /130; AG:15–17,23,26 | E1/E15/E16/E20 | Preserve protected product/canonical plane; not legacy runtime fallback |
| C03 /149–151 | E4/E8 | First-install refusal not existing-instance repair/update/resume |
| C04 /153–157 | E8/E14/E17 | Pinned acquisition/publication/clean-host support incomplete |
| C05 /161,163–175 | E8/E20 | Minimal protected ordinary journey not complete adapter |
| C06 /179–201 | E1/E8 | Current installed admin-first human milestone UNKNOWN |
| C07 /203–262 | E11 | Optional deferred auth/2FA/roles; fixture not runtime delivery |
| C08 /266–333 | Separate deferral | HTTPS/trust/renewal implementation unknown; narrow LAN exception only |
| C09 /335 | E16/E17/E20 | Empty-state/privilege/mount/network matrix partial |
| C10 /337 | E8/E9/E20 | Backup/compatible rollback/update consumer incomplete |
| C11 /341–345 | E14/E17/E20 | Matched actual ordinary journey/evidence incomplete |
| C12 /349–351 | E14/E17/E18/E20 | Full per-target faults/lifecycle/log/task matrix incomplete |
| U01 /U:3–17 | E1/E8–E10 | Native source contract/consumer HOLD distinct; no repeated harness |
| U02 /U:19–32 | Existing process | Complete useful outcomes, actual cost UNKNOWN |
| U03 /U:36–45 | Unit contract | Freeze consumer boundary/oracle before BUILD |
| U04 /U:47–52 | Unit contract | Declaration helper cannot substitute usable consumer |
| U05 /U:56–73 | E4/E6/E12 | Canonical checks/reuse; named gaps only, no weaker/default oracle |
| U06 /U:75–94 | Existing receipts | Immutable dependencies/corrections/affected replay, not carried-as-fresh |
| U07 /U:96–100 | E17/E18/E20 | Scoped result not full platform/human/integrated acceptance |
| U08 /U:119–139 | E20 | Historical deployment cohorts retained, detailed currentness not rederived |
| U09 /U:140–146 | E8/E9/E20 | Same-semver triplet not operational update/rollback consumer |
| U10 /U:148–160 | Existing boundaries | Explicit platform/graphical scope; no speculative infrastructure/efficiency claims |

ND-10/E19 is supporting, outside denominator: injected bounded query fixture,
not HTTP authorization/backend/full D02 delivery.

Actual host install/reboot/update/removal requires AGENTS:3,23,26 authority;
actual traffic/DNS/egress requires S:44–46,112,351 authority. Human outcomes
require S:100,349–351 evidence. These limitations do not automatically hold
missing implementation. Historical preview scope does not authorize current
excluded actions. Deferred features are not silently recast as accepted.

## Consumer contract recovery result

Recovered immutable authority:

- service_packaging.py last change `e0c280e2`.
- state_recreation.py last change `518760cb`.
- state-recreation-v1.md last change `5bb18f4e`.
- windows-update-rollback-contract-v1.md `aa25d74b`.
- windows-artifact-compatibility-integrated-20261205.md at base, publication
  checkpoint `091780cc`.
- bootstrap.py/native install scripts inspected as exact base objects.

| Required field | Established primitive | Missing combined consumer decision |
|---|---|---|
| Artifact/state compatibility | Packaging:129–215 wheel/RECORD/protocol checks,218–281 digest/assets; historical Windows contract:24–42,108–118 exact same-schema A/B/A | No general supported state relation/new pair; exact pair and incompatible-pair refusal required |
| Ownership/concurrency | bootstrap.py:30–35,86–149 ownership/link/instance lock; packaging:96–127,218–245,299–329 marked workspace/CAS; recreation:78–120,141–166 disjoint destination/locks | No cross-resource owner/lock order/stale transaction protocol; privileged external writers excluded |
| Backup/restore | Recreation contract:9–38 and code:38–75,120–166 critical identity/key/config/profiles; historical backup contract:95–106 | Recreation excludes auth/history/logs and is not complete backup/restore; current admin state must not be inferred preserved |
| Durable interruption | Packaging:299–329 private pointer replace/fsync, still applied:false; bootstrap:94–108 file writes; recreation:141–166 incomplete marker | No operational commit/journal/crash-recovery/restore state machine; recreation contract:27–31 explicitly disclaims it |
| Opt-in/readiness | Existing expert recreation, nonexecuting packaging and historical three-process Windows oracle; native first-install refusal | No new consumer admission API/activation scope/readiness/rollback oracle approved |
| Per-phase preservation | Source never overwritten, partial protected destination blocked, prior keys/ciphertexts/profiles rechecked; native removal preserves state | No combined backup/migration/commit/rollback eligibility or cleanup contract |

**BUILD admission: NOT ESTABLISHED for a new update consumer.** Safe primitives
do not authorize their operational composition. Next step is bounded
product/architect reconciliation of these exact decisions, not another
host test or declaration-only module. Marked-disjoint workspace is an existing
primitive property, not approval to coordinate current state/artifact backups.
H02 implementation remains incomplete/UNKNOWN with separate host acceptance
holds; no terminal certification.
