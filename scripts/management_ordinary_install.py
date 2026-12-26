"""Pure declaration seam for journey gap (b) ordinary_install_procedure_composition
(count-150 slice).

Contract id: nexus.ordinary-install-procedure/1

Declares — purely, as fixed data — the QUALIFIED ordinary install procedure for
the direct/native server route, composed from the runbook-qualified procedure
text of `docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md` (QUALIFIED 2026-12-22
by the end-to-end live drill; user acceptance 2026-12-22). This is the
composition of the obligations-map §2 install-stage missing piece (b): "One
documented ordinary-install procedure per route that starts from an installed
artifact (retained wheel/image) rather than a checkout" — grounded here in the
runbook's precondition/preflight, transaction, and rollback procedure text,
with per-step runbook line citations.

Hard boundaries of this seam:

- Declaration data only: NO installer, NO host access, NO runtime behavior, NO
  process/filesystem/network surface, NO flags flipped. Nothing here executes,
  contacts, authorizes or changes anything.
- This seam flips NO authority flag: journey gap (b) is recorded CLOSED solely
  under the product-owner approval rec-0015 (direct/native server route
  composed; local Docker route composition open as rec-0016) as fixed data in
  `scripts/management_bootstrap_journey.py` (MISSING_PIECES row (b)); the
  JOURNEY_GAP_B mirror below carries the same recorded state, while every
  authority/enablement/readiness flag of this seam — including `gap_b_closed`
  and the top-level `gap_closed` — stays hardcoded False. Closure remains a
  recorded orchestrator decision and is never claimed by this seam.
- Every authority/enablement/readiness flag is hardcoded False;
  `AUTHORITY = "PENDING_AUTHORIZATION"`.
- No caller input is ever accepted or echoed: the projection function takes no
  arguments and returns fixed data only.
- No filesystem, network, process or subprocess imports; the only import is
  `copy` (deepcopy for projection isolation).
- H13: no credentials, secrets, tokens or key material anywhere in this module,
  its tests or its receipt.
"""
from copy import deepcopy


CONTRACT = "nexus.ordinary-install-procedure/1"

# Authority posture: PENDING_AUTHORIZATION; nothing in this seam authorizes
# anything, and every flag below is hardcoded False in every projection.
AUTHORITY = "PENDING_AUTHORIZATION"

# Fixed vocabulary identifying what this procedure composes.
ROUTE = "direct_native_server"
JOURNEY_STAGE = "install"  # journey STAGES vocabulary (management_bootstrap_journey)
QUALIFICATION = "runbook_qualified_2026_12_22"
RUNBOOK = "docs/web-control-centre/LIVE-UPGRADE-RUNBOOK.md"

# Authority/enablement/readiness flags; every one hardcoded False, always.
FLAGS = (
    "install_authorized",
    "host_contact_authorized",
    "runtime_changed",
    "procedure_qualified_here",
    "gap_b_closed",
    "deployment_authorized",
)

# Journey gap (b), recorded here as CLOSED fixed data solely under the
# product-owner approval rec-0015 (native route composed; local Docker route
# composition open as rec-0016). This enumeration mirrors the journey
# module's MISSING_PIECES row (b) without touching it; closure is a recorded
# orchestrator decision and can never be claimed here.
JOURNEY_GAP_B = {
    "gap": "(b)",
    "name": "ordinary_install_procedure_composition",
    "stage": "install",
    "closed": True,
    "closure_authority": "rec-0015",
    "route_scope": {
        "direct_native_server": "composed",
        "local_docker": {"status": "open", "gap": "rec-0016"},
    },
    "journey_module": "scripts/management_bootstrap_journey.py",
}

# The ordered procedure: fixed steps derived from the QUALIFIED runbook's
# ordinary-install procedure text (preconditions/preflight, transaction,
# rollback). Order is fixed vocabulary, never caller-supplied. Every step
# carries the runbook line range that grounds it.
PROCEDURE_STEPS = (
    {
        "step": 1,
        "phase": "preflight",
        "name": "preflight_environment_checks",
        "action": "Nonmutating preflight: confirm the service is active, "
                  "management health returns HTTP 200, inventory the releases "
                  "dir and the state dir with a SHA-256 hash snapshot, record "
                  "the current unit and drop-in hashes, match the candidate "
                  "wheel hash (local digest vs host sha256sum, compared "
                  "programmatically), confirm disk space, and record the "
                  "pinned source commit.",
        "verification": "All preflight steps are nonmutating; record every "
                        "observation before any write; re-run the service, "
                        "health and unit/drop-in checks after any pause "
                        "between preflight and the transaction.",
        "source": RUNBOOK + ":16-29",
    },
    {
        "step": 2,
        "phase": "transaction",
        "name": "build_wheel_from_pinned_commit",
        "action": "Build wheel from pinned commit: from a clean export of the "
                  "pinned commit, git archive the tree and run pip wheel "
                  "--no-deps on the export.",
        "verification": "One nexus_router-<version>-py3-none-any.whl artifact; "
                        "on failure stop — no host writes have occurred yet.",
        "source": RUNBOOK + ":35-38",
    },
    {
        "step": 3,
        "phase": "transaction",
        "name": "verify_wheel_hash",
        "action": "Compute the wheel SHA-256 locally; transfer to the host; "
                  "compute sha256sum there; compare programmatically.",
        "verification": "Digests equal (MATCH); the wheel SHA-256 becomes the "
                        "release directory name; on mismatch discard the "
                        "transfer and stop before any host write.",
        "source": RUNBOOK + ":39-42",
    },
    {
        "step": 4,
        "phase": "transaction",
        "name": "stage_release_directory",
        "action": "Create /opt/nexus/releases/<wheel-sha256>/; releases are "
                  "never deleted or overwritten; collision rule: if the "
                  "candidate hash equals an existing release directory, STOP "
                  "and record the collision — do not overwrite, rename or "
                  "force.",
        "verification": "Directory exists; prior release directories are "
                        "untouched.",
        "source": RUNBOOK + ":43-47",
    },
    {
        "step": 5,
        "phase": "transaction",
        "name": "create_fresh_venv",
        "action": "Create a fresh venv (/usr/bin/python3.13 -m venv "
                  "--system-site-packages) inside the new release directory.",
        "verification": "The release venv exists with its own bin/python; on "
                        "failure remove only the new release directory and "
                        "stop.",
        "source": RUNBOOK + ":48-51",
    },
    {
        "step": 6,
        "phase": "transaction",
        "name": "write_installation_manifest",
        "action": "Write the installation.json provenance manifest inside the "
                  "release directory, UTF-8 no BOM, with source_commit, "
                  "wheel_sha256, previous_release, upgrades_qualified (stays "
                  "false), publisher_authenticated (stays false) and built_utc.",
        "verification": "Manifest present and parseable; upgrades_qualified: "
                        "false and publisher_authenticated: false recorded "
                        "verbatim.",
        "source": RUNBOOK + ":52-55",
    },
    {
        "step": 7,
        "phase": "transaction",
        "name": "lockstep_unit_dropin_switch",
        "action": "Create timestamped .bak backups of the service unit and the "
                  "drop-in, then update both files in lockstep by switching "
                  "the old release hash to the new release hash.",
        "verification": "Both backups exist; both files reference only the new "
                        "hash; on failure restore both files from the .bak "
                        "backups (Nexus-owned changes only) and stop — never "
                        "edit anything under /var/lib/nexus-management/.",
        "source": RUNBOOK + ":56-59",
    },
    {
        "step": 8,
        "phase": "transaction",
        "name": "daemon_reload_and_restart",
        "action": "systemctl daemon-reload && systemctl restart "
                  "nexus-management.service.",
        "verification": "systemctl is-active reports active with a new "
                        "MainPID; on failure restore unit and drop-in from the "
                        ".bak backups and restart; no silent fallback beyond "
                        "the recorded previous release and no state-dir repair.",
        "source": RUNBOOK + ":60-63",
    },
    {
        "step": 9,
        "phase": "transaction",
        "name": "health_check",
        "action": "curl http://127.0.0.1:8766/health.",
        "verification": "HTTP 200; on failure execute the rollback transaction, "
                        "do not retry indefinitely.",
        "source": RUNBOOK + ":64-67",
    },
    {
        "step": 10,
        "phase": "transaction",
        "name": "api_smoke_check",
        "action": "Authenticated read-only API check against the restarted "
                  "service, using an existing authenticated session; this "
                  "procedure records no credentials (H13).",
        "verification": "The smoke endpoint returns 200 with the expected "
                        "payload shape for the pinned commit; on failure "
                        "execute the rollback transaction.",
        "source": RUNBOOK + ":68-71",
    },
    {
        "step": 11,
        "phase": "transaction",
        "name": "state_dir_hash_comparison",
        "action": "Re-hash every file in /var/lib/nexus-management/ (inventory "
                  "from the preflight snapshot) and compare against the "
                  "preflight snapshot.",
        "verification": "Byte-identical; all inventory entries present; any "
                        "state-dir difference is a conflict that is never "
                        "fixed by writing to the state dir — stop and escalate.",
        "source": RUNBOOK + ":72-75",
    },
    {
        "step": 12,
        "phase": "transaction",
        "name": "grep_readback",
        "action": "Grep both the unit and the drop-in for the new and old "
                  "release hashes.",
        "verification": "New hash appears exactly once per file; old hash has "
                        "zero occurrences in both files; on inconsistency "
                        "restore from the .bak backups, reload, restart and "
                        "re-verify.",
        "source": RUNBOOK + ":76-79",
    },
    {
        "step": 13,
        "phase": "transaction",
        "name": "release_inventory_readback",
        "action": "List /opt/nexus/releases/.",
        "verification": "The new release plus all previous releases present; a "
                        "missing prior release breaks the rollback guarantee — "
                        "stop.",
        "source": RUNBOOK + ":80-83",
    },
    {
        "step": 14,
        "phase": "rollback",
        "name": "rollback_transaction",
        "action": "Rollback transaction: determine the target from "
                  "previous_release in the new release's installation.json and "
                  "from the .bak backups (both must agree, else stop); switch "
                  "unit and drop-in back to the previous release hash in "
                  "lockstep with fresh .bak backups; daemon-reload and restart; "
                  "re-hash the state dir and confirm byte-identity; releases "
                  "are never deleted — the failed release directory remains on "
                  "disk as evidence.",
        "verification": "systemctl is-active reports active; /health returns "
                        "200; grep readback shows the previous hash once per "
                        "file and the failed release's hash zero occurrences; "
                        "state dir byte-identical.",
        "source": RUNBOOK + ":87-96",
    },
)

# Fixed failure/retry rules from the runbook; declaration data only.
FAILURE_RULES = (
    {
        "rule": "global_failure_rule",
        "text": "On failure undo only Nexus-owned changes using the .bak "
                "backups; never touch /var/lib/nexus-management/; no silent "
                "direct fallback; if automatic rollback cannot be verified, "
                "provide bounded manual recovery and stop.",
        "source": RUNBOOK + ":33",
    },
    {
        "rule": "idempotent_retry",
        "text": "If a step fails after partial completion, resume by exact "
                "phase, never by re-running the whole transaction blindly.",
        "source": RUNBOOK + ":85",
    },
)


def procedure_projection():
    """Return a deepcopy of the fixed procedure declaration.

    Takes NO caller input and echoes nothing: every value is fixed data. All
    authority/enablement/readiness flags are False; journey gap (b) is
    recorded closed solely under rec-0015 (native route composed; Docker
    route open as rec-0016) — this projection is never a closure claim,
    never authorization, and never host qualification.
    """
    return {
        "contract": CONTRACT,
        "authority": AUTHORITY,
        "route": ROUTE,
        "journey_stage": JOURNEY_STAGE,
        "qualification": QUALIFICATION,
        "steps": list(deepcopy(PROCEDURE_STEPS)),
        "failure_rules": list(deepcopy(FAILURE_RULES)),
        "journey_gap": deepcopy(JOURNEY_GAP_B),
        "flags": {flag: False for flag in FLAGS},
        "host_contacted": False,
        "runtime_changed": False,
        "gap_closed": False,
    }
