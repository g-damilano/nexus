"""Pure declaration seam for journey gap (c)
install_to_first_access_handoff_projection (count-151 slice).

Contract id: nexus.first-access-handoff/1

Declares — purely, as fixed ordered data — the install→first-access handoff:
how the clean-host install ends and the operator's first access begins, for
the journey gap (c) composition
(`scripts/management_bootstrap_journey.py` MISSING_PIECES row (c), stage
`first_access`, `closed: True` with `closure_authority: "rec-0008"` — the
recorded product-owner gap-by-gap approval, 2026-12-26; and
`scripts/management_bootstrap_native_producer.py` lines 176-180, the same
gap entry kept OPEN as separate producer data until its own decision). This
is declaration data only: it composes what the grounded sources below already
state; it qualifies nothing and authorizes nothing.

Grounding anchors (exact line ranges in the cited files):

- `src/nexus/management/bootstrap.py` lines 1-8 (module docstring): fresh
  instances open with browser-side administrator password setup; no bootstrap
  token is issued, printed or stored, and no token is ever accepted;
  configured administrator passwords and device sessions persist across
  management restarts; the encryption key is private instance state, not a
  browser credential or an environment-wide default.
- `src/nexus/management/bootstrap.py` lines 231-237 (`BootstrapState`
  docstring): token_path/auth_path are inert legacy references; current
  versions never write, read or accept them.
- `src/nexus/management/bootstrap.py` lines 249-292 (`prepare_state`): fresh
  unconfigured instances receive no bootstrap credential of any kind (lines
  254-255); the first administrator password is created in the browser
  first-run screen; the instance identity/key pair is created create-only and
  loss is an error, never a silent rotation (lines 270-279); the config seed
  is loopback-only (`127.0.0.1`, lines 280-285).
- `src/nexus/management/bootstrap.py` lines 368-379 (`main` ready()): the
  loopback URL is printed only after listening sites have started (a failed
  bind never prints a seemingly usable entry point); configured instances get
  the sign-in banner ("Sessions survive management restarts. No VPN is
  started."), fresh instances the first-run banner ("First run: open the URL
  above and create your administrator password. No VPN is started.").
- `scripts/management_bootstrap_journey.py` MISSING_PIECES row (c) (closed
  fixed data under the recorded rec-0008 approval), `STAGE_EVIDENCE
  ["first_access"]` (FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95,
  src/nexus/management/bootstrap.py) and the FLAGS vocabulary this seam
  inherits unchanged.
- `docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md` line 69 (ND-01):
  the qualified single-owner loopback mode opens the default web interface
  without routine account selection, password entry or bootstrap-token
  retrieval; protected first access is preserved for all other scopes; no
  login-free remote admin.
- Product-owner direction recorded 2026-12-25/26 (exchange rec-0007; the
  same wording in `AGENTS.md`, `docs/web-control-centre/OPENCODE-HANDOFF.md`
  §3 F and `docs/web-control-centre/OPENCODE-GOAL.txt`, committed at
  6e32245e): ordinary first access is web-interface only; first use is set
  up with an administrator password; no token of any kind; no timeout during
  first-time use. The legacy CLI/Python/launcher option is gated expert-only.

Hard boundaries of this seam:

- Declaration data only: NO installer, NO host access, NO runtime behavior,
  NO process/filesystem/network surface, NO flags flipped. Nothing here
  executes, contacts, authorizes or changes anything.
- Journey gap (c) closure is recorded fixed data under the product-owner
  approval rec-0008 (exchange rec-0008, gap-by-gap decision, 2026-12-26),
  mirrored from `scripts/management_bootstrap_journey.py` MISSING_PIECES
  row (c) (`closed: True`, `closure_authority: "rec-0008"`). This module
  never flips, computes or re-opens any gap flag itself and never claims
  closure on its own authority; the native producer's separate row (c)
  stays open until its own decision.
- Every authority/enablement/readiness flag is hardcoded False (the journey
  FLAGS vocabulary, inherited unchanged); `AUTHORITY =
  "PENDING_AUTHORIZATION"`.
- Evidence vocabulary references landed declarations and separately
  PASS_SCOPED receipts only (FA-CHECK, FA-ISSUE95, FA-BOOT, GUI95) plus the
  bootstrap source path; nothing is re-qualified here.
- No caller input is ever accepted or echoed: the projection function takes
  no arguments and returns fixed data only.
- No filesystem, network, process or subprocess imports; the only import is
  `copy` (deepcopy for projection isolation).
- H13: no credentials, secrets, tokens or key material anywhere in this
  module, its tests or its receipt (quoted banner text contains no secret).
"""
from copy import deepcopy


CONTRACT = "nexus.first-access-handoff/1"

# Authority posture: PENDING_AUTHORIZATION; nothing in this seam authorizes
# anything, and every flag below is hardcoded False in every projection.
AUTHORITY = "PENDING_AUTHORIZATION"

# Fixed vocabulary identifying what this handoff composes.
HANDOFF = "install_to_first_access"
JOURNEY_STAGE = "first_access"  # journey STAGES vocabulary (management_bootstrap_journey)
BOOTSTRAP = "src/nexus/management/bootstrap.py"
DEPLOYMENT_SPEC = "docs/web-control-centre/DEPLOYMENT-SPECIFICATION.md"

# Authority/enablement/readiness vocabulary inherited unchanged from the
# journey module (scripts/management_bootstrap_journey.py FLAGS);
# every one hardcoded False, always.
FLAGS = (
    "launch_authorized",
    "provisioning_authorized",
    "state_written",
    "authentication_change_authorized",
    "migration_authorized",
    "management_ready",
    "routing_verified",
)

# Evidence vocabulary for the handoff: the journey first_access
# STAGE_EVIDENCE vocabulary (management_bootstrap_journey.py) — references
# to landed declarations and separately PASS_SCOPED receipts only, never
# re-qualified here.
EVIDENCE_VOCABULARITY = (
    "FA-CHECK",
    "FA-ISSUE95",
    "FA-BOOT",
    "GUI95",
    "src/nexus/management/bootstrap.py",
)

# Journey gap (c), recorded here as CLOSED fixed data solely under the
# recorded product-owner approval rec-0008 (gap-by-gap decision,
# 2026-12-26). This enumeration mirrors the journey module's MISSING_PIECES
# row (c) without touching it; this seam never claims closure on its own
# authority, and the native producer's separate row (c) stays open until its
# own decision.
JOURNEY_GAP_C = {
    "gap": "(c)",
    "name": "install_to_first_access_handoff_projection",
    "stage": "first_access",
    "closed": True,
    "closure_authority": "rec-0008",
    "journey_module": "scripts/management_bootstrap_journey.py",
}

# The ordered handoff: fixed steps from the end of install to the ND-01
# posture statement. Order is fixed vocabulary, never caller-supplied. Every
# step carries its grounding anchors (file:line or file:line-line).
HANDOFF_STEPS = (
    {
        "step": 1,
        "name": "install_ends_with_service_running",
        "action": "Install ends with the management service running on its "
                  "qualified exposure: the qualified single-owner loopback "
                  "boundary of the deployment specification is the access "
                  "boundary, and the fresh instance still holds no bootstrap "
                  "credential of any kind. This handoff references only "
                  "landed install declarations and receipts; it never "
                  "re-qualifies them.",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (DEPLOYMENT_SPEC + ":69",
                   BOOTSTRAP + ":254-255"),
    },
    {
        "step": 2,
        "name": "operator_opens_printed_loopback_url",
        "action": "The operator opens the printed loopback URL. The "
                  "management process prints the local URL only after its "
                  "listening sites have started, so a failed bind never "
                  "prints a seemingly usable entry point; the startup "
                  "banner ends with 'No VPN is started.'",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (BOOTSTRAP + ":368-379",),
    },
    {
        "step": 3,
        "name": "fresh_instance_browser_password_setup",
        "action": "A fresh instance shows browser-side administrator "
                  "password setup: ordinary first access is the web "
                  "interface only — administrator-password-only first use, "
                  "no bootstrap token of any kind is issued, printed or "
                  "stored, no token is ever accepted, and there is no "
                  "timeout during first-time use; the first administrator "
                  "password is created in the browser first-run screen "
                  "('First run: open the URL above and create your "
                  "administrator password. No VPN is started.'). The "
                  "token_path/auth_path state references are inert legacy "
                  "references that current versions never write, read or "
                  "accept.",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (BOOTSTRAP + ":1-8",
                   BOOTSTRAP + ":231-237",
                   BOOTSTRAP + ":249-292",
                   BOOTSTRAP + ":368-379"),
    },
    {
        "step": 4,
        "name": "identity_key_created_as_private_instance_state",
        "action": "The instance identity/key pair is created as private "
                  "instance state: a fresh key and identity are written "
                  "create-only, an incomplete or invalid identity/key is an "
                  "error that is never silently rotated, and the encryption "
                  "key stays private instance state — never a browser "
                  "credential or an environment-wide default.",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (BOOTSTRAP + ":1-8",
                   BOOTSTRAP + ":249-292"),
    },
    {
        "step": 5,
        "name": "password_and_sessions_persist_across_restarts",
        "action": "Configured administrator passwords and device sessions "
                  "persist across management restarts; the sign-in banner "
                  "states 'Administrator password sign-in. Sessions survive "
                  "management restarts. No VPN is started.'",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (BOOTSTRAP + ":1-8",
                   BOOTSTRAP + ":368-379"),
    },
    {
        "step": 6,
        "name": "nd01_posture_statement",
        "action": "ND-01 posture statement: in the qualified single-owner "
                  "loopback mode the default web interface opens without "
                  "routine account selection, password entry or "
                  "bootstrap-token retrieval; protected first access is "
                  "preserved for all other scopes and legacy deployments; "
                  "host ownership plus loopback/origin/CSRF protection is "
                  "the access boundary. No login-free remote admin.",
        "evidence": EVIDENCE_VOCABULARITY,
        "source": (DEPLOYMENT_SPEC + ":69",),
    },
)


def handoff_projection():
    """Return a deepcopy of the fixed handoff declaration.

    Takes NO caller input and echoes nothing: every value is fixed data. All
    authority/enablement/readiness flags are False and AUTHORITY stays
    PENDING_AUTHORIZATION; `gap_closed` mirrors only the recorded rec-0008
    closure of journey gap (c) — this projection is never an authorization,
    never a closure claim on its own authority, and never host qualification.
    """
    return {
        "contract": CONTRACT,
        "authority": AUTHORITY,
        "handoff": HANDOFF,
        "journey_stage": JOURNEY_STAGE,
        "steps": list(deepcopy(HANDOFF_STEPS)),
        "evidence_vocabulary": list(deepcopy(EVIDENCE_VOCABULARITY)),
        "journey_gap": deepcopy(JOURNEY_GAP_C),
        "bootstrap_source": BOOTSTRAP,
        "deployment_spec": DEPLOYMENT_SPEC,
        "flags": {flag: False for flag in FLAGS},
        "host_contacted": False,
        "runtime_changed": False,
        # Mirrors the recorded rec-0008 closure of row (c) only; fixed data,
        # never a caller claim and never an authorization.
        "gap_closed": JOURNEY_GAP_C["closed"],
    }