# Deployment reconciliation — H02 consumer addendum

Integrator transcription of returned deployment lane findings.
Pinned source: `efdb84f8`. No tests, writes or operational actions by lane.
The lane referenced an earlier 70-source-block matrix not yet delivered to
the integrator; it is requested, not counted as verified coverage here.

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
