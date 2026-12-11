"""ND-03 install-transaction producer seam (fixture-only, contract level).

Extends the frozen ``nexus.deployment-lifecycle/1`` contract (imported and
consumed from scripts.management_deployment_lifecycle, never redefined) into
idempotent, resumable install-transaction logic per
DEPLOYMENT-SPECIFICATION.md:

- line 23 (Sec 0.2 normal path): the ordered install journey this ledger walks.
- line 27: "idempotent retry" and reviewable change sets.
- line 29: "Resume by exact installation identity and phase, not by blind rerun."
- line 110 (ND-03 row): fresh/existing/conflict/failed install matrix.

Scope boundaries:
- Pure: no process, filesystem, network, Docker/systemd execution or mutation.
  Every observation and evaluation is supplied by the caller as fixture data.
- Contract/producer level only. This seam does NOT execute a host install, does
  NOT qualify one, and does not touch systemd adapters or live behavior. The
  ND-06 native consumer HOLD (cause UNKNOWN) stands untouched.
- Fail-closed: malformed ledgers, steps, evaluations or identities yield
  BLOCKED with all seven authority flags False; unknown states never become OK.
- No echo: caller-supplied evaluation values and identities are consumed, never
  reproduced in any result.
- The frozen lifecycle contract module is not modified; the lifecycle blob
  recorded in deployment-lifecycle-v1.md stays byte-identical.
"""
import re

from scripts.management_deployment_lifecycle import (
    FLAGS, PHASES, evaluate_lifecycle, lifecycle_contract,
)

CONTRACT = "nexus.deployment-transaction/1"
LIFECYCLE_CONTRACT = "nexus.deployment-lifecycle/1"

# Ordered install steps, mapped to DEPLOYMENT-SPECIFICATION.md Sec 0.2 (line 23):
# discover host/existing installation -> display preflight and change plan ->
# obtain explicit consent -> install or reuse verified artifact -> provision
# owned network and persistent private state -> start management (routing
# inactive until authorised) -> check actual management readiness -> verify the
# actual data path. Additive transaction vocabulary; the frozen lifecycle
# PHASES tuple is consumed, not redefined.
INSTALL_STEPS = ("discover", "plan", "consent", "artifact", "state",
                 "start", "readiness", "verify")

# Entry matrix kinds (ND-03 row, line 110). Classified through the frozen
# lifecycle evaluator over the fresh/existing/conflict/failed phases only.
MATRIX_KINDS = ("fresh", "existing", "conflict", "failed")

LEDGER_STATES = ("planned", "in_progress", "failed", "completed")
STEP_OUTCOMES = ("OK", "CONFLICT", "UNKNOWN", "BLOCKED")

# Installation identity: opaque, pattern-bounded token. Resume matches it by
# exact equality; results never reproduce it.
IDENTITY_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")

# Canonical step-evaluation codes: lowercase snake_case identifiers only, so
# arbitrary caller/secret material can never be echoed through a recorded code.
CODE_PATTERN = re.compile(r"[a-z][a-z0-9_]{0,63}")


def _blocked(code):
    result = {"contract": CONTRACT, "outcome": "BLOCKED", "code": code}
    for flag in FLAGS:
        result[flag] = False
    return result


def _flags_false(result):
    for flag in FLAGS:
        result[flag] = False
    return result


def install_transaction_contract(profile, invocation):
    """Declare the install-transaction obligation for one resolved ND-01 pair.

    Resolves through the single canonical chain transaction -> lifecycle ->
    deployment_profile_contract (consumed, not duplicated). Declares the ordered
    install steps, the entry matrix kinds and the retry/resume semantics. No
    authority is granted anywhere.
    """
    resolved = lifecycle_contract(profile, invocation)
    if resolved["outcome"] != "CONTRACT_ONLY":
        return _blocked("unsupported_profile_or_invocation")
    result = _blocked("explicit_profile_resolved")
    result.update(outcome="CONTRACT_ONLY", code="explicit_profile_resolved",
                  profile=profile, invocation=invocation,
                  adapter=resolved["adapter"],
                  lifecycle_contract=LIFECYCLE_CONTRACT,
                  install_steps=INSTALL_STEPS,
                  matrix_kinds=MATRIX_KINDS,
                  retry_semantics=("idempotent_replay_of_completed_steps plus "
                                   "re-evaluation_of_recorded_non_ok_entries"),
                  resume_semantics="exact_identity_and_first_incomplete_step")
    return result


def classify_install(observed, profile, invocation):
    """Classify the fresh/existing/conflict/failed matrix entry kind.

    Consumes the frozen lifecycle evaluator over exactly the four matrix
    phases; never redefines their semantics. A recorded failure
    (failure_recorded_without_readiness) is kind ``failed`` and retryable; the
    evaluator's ``failure_not_recorded`` conflict only means the entry is not
    a failed one and must not mask fresh/existing classification. UNKNOWN or
    BLOCKED observations fail closed; workload or state conflicts are CONFLICT
    with kind ``conflict``.
    """
    if not isinstance(observed, dict) or not all(
            isinstance(k, str) for k in observed):
        return _blocked("invalid_observation")
    if lifecycle_contract(profile, invocation)["outcome"] != "CONTRACT_ONLY":
        return _blocked("unsupported_profile_or_invocation")

    # A recorded failure (failure_recorded_without_readiness) is the retryable
    # ``failed`` matrix entry. The frozen evaluator's ``failure_not_recorded``
    # conflict only means this is NOT a failed entry; it must not mask a fresh
    # or existing classification. ``failed_installation_claims_ready`` is a
    # genuine conflict.
    failed = evaluate_lifecycle(observed, profile, invocation, "failed")
    if failed["outcome"] == "OK":
        return _flags_false({
            "contract": CONTRACT, "outcome": "OK",
            "code": failed["code"], "kind": "failed",
            "matrix_phase": "failed",
        })
    if failed["outcome"] == "CONFLICT" and \
            failed["code"] != "failure_not_recorded":
        return _flags_false({
            "contract": CONTRACT, "outcome": "CONFLICT",
            "code": failed["code"], "kind": "conflict",
            "matrix_phase": "failed",
        })
    if failed["outcome"] != "CONFLICT":
        return _flags_false({
            "contract": CONTRACT, "outcome": failed["outcome"],
            "code": failed["code"], "matrix_phase": "failed",
        })

    conflict = evaluate_lifecycle(observed, profile, invocation, "conflict")
    if conflict["outcome"] == "CONFLICT":
        return _flags_false({
            "contract": CONTRACT, "outcome": "CONFLICT",
            "code": conflict["code"], "kind": "conflict",
            "matrix_phase": "conflict",
        })
    if conflict["outcome"] != "OK":
        return _flags_false({
            "contract": CONTRACT, "outcome": conflict["outcome"],
            "code": conflict["code"], "matrix_phase": "conflict",
        })

    fresh = evaluate_lifecycle(observed, profile, invocation, "fresh")
    if fresh["outcome"] == "OK":
        return _flags_false({
            "contract": CONTRACT, "outcome": "OK",
            "code": fresh["code"], "kind": "fresh",
            "matrix_phase": "fresh",
        })
    if fresh["outcome"] != "CONFLICT":
        return _flags_false({
            "contract": CONTRACT, "outcome": fresh["outcome"],
            "code": fresh["code"], "matrix_phase": "fresh",
        })

    existing = evaluate_lifecycle(observed, profile, invocation, "existing")
    if existing["outcome"] == "OK":
        return _flags_false({
            "contract": CONTRACT, "outcome": "OK",
            "code": existing["code"], "kind": "existing",
            "matrix_phase": "existing",
        })
    if existing["outcome"] == "CONFLICT":
        return _flags_false({
            "contract": CONTRACT, "outcome": "CONFLICT",
            "code": existing["code"], "kind": "conflict",
            "matrix_phase": "existing",
        })
    return _flags_false({
        "contract": CONTRACT, "outcome": "UNKNOWN",
        "code": existing["code"], "matrix_phase": "existing",
    })


def _validate_ledger(ledger):
    """Strict fail-closed shape validation; returns None when invalid."""
    if not isinstance(ledger, dict):
        return None
    if ledger.get("contract") != CONTRACT:
        return None
    if ledger.get("profile") not in ("LOCAL-DOCKER", "DIRECT-SERVER"):
        return None
    if ledger.get("invocation") not in ("local", "direct", "ssh"):
        return None
    identity = ledger.get("installation_identity")
    if not isinstance(identity, str) or IDENTITY_PATTERN.fullmatch(identity) is None:
        return None
    if ledger.get("entry_kind") not in ("fresh", "existing", "failed"):
        return None
    if ledger.get("state") not in LEDGER_STATES:
        return None
    steps = ledger.get("steps")
    if not isinstance(steps, list) or any(
            not isinstance(entry, dict)
            or entry.get("step") not in INSTALL_STEPS
            or entry.get("outcome") not in STEP_OUTCOMES
            or not isinstance(entry.get("code"), str)
            or CODE_PATTERN.fullmatch(entry["code"]) is None
            for entry in steps):
        return None
    recorded = [entry["step"] for entry in steps]
    if len(set(recorded)) != len(recorded):
        return None
    effects = ledger.get("effects")
    if not isinstance(effects, list) or not all(isinstance(e, str) for e in effects):
        return None
    if any(e not in INSTALL_STEPS for e in effects):
        return None
    if len(set(effects)) != len(effects):
        return None
    ok_steps = {entry["step"] for entry in steps if entry["outcome"] == "OK"}
    if not ok_steps.issubset(set(effects)):
        return None
    return ledger


def open_transaction(observed, profile, invocation, identity):
    """Open a fresh install ledger for one resolved pair and matrix entry.

    The entry is gated through classify_install: a conflict entry never opens
    (BLOCKED ``install_entry_conflict``); a recorded failure opens with entry
    kind ``failed`` (retryable); fresh/existing open normally. The identity is
    a pattern-bounded opaque token retained only inside the caller's ledger;
    it is never reproduced in any result.
    """
    declared = install_transaction_contract(profile, invocation)
    if declared["outcome"] != "CONTRACT_ONLY":
        return _blocked("unsupported_profile_or_invocation")
    if not isinstance(identity, str) or IDENTITY_PATTERN.fullmatch(identity) is None:
        return _blocked("invalid_installation_identity")
    classified = classify_install(observed, profile, invocation)
    if classified["outcome"] != "OK":
        if classified["outcome"] == "CONFLICT":
            return _blocked("install_entry_conflict")
        return _flags_false({
            "contract": CONTRACT, "outcome": classified["outcome"],
            "code": classified["code"],
        })
    return {
        "contract": CONTRACT,
        "profile": profile,
        "invocation": invocation,
        "installation_identity": identity,
        "entry_kind": classified["kind"],
        "state": "planned",
        "steps": [],
        "effects": [],
    }


def _step_entry(ledger, step):
    for entry in ledger["steps"]:
        if entry["step"] == step:
            return entry
    return None


def _next_state(ledger):
    recorded = {entry["step"]: entry["outcome"] for entry in ledger["steps"]}
    if all(recorded.get(step) == "OK" for step in INSTALL_STEPS):
        return "completed"
    if any(outcome in ("CONFLICT", "BLOCKED") for outcome in recorded.values()):
        return "failed"
    return "in_progress"


def _valid_evaluation(evaluation):
    return isinstance(evaluation, dict) \
        and evaluation.get("outcome") in STEP_OUTCOMES \
        and isinstance(evaluation.get("code"), str) \
        and CODE_PATTERN.fullmatch(evaluation["code"]) is not None


def record_step(ledger, step, evaluation):
    """Record one install step evaluation; effects are recorded at most once.

    Fail-closed on malformed ledger/step/evaluation. A completed ledger never
    accepts new records. A step recorded once is never re-recorded here (use
    retry_step); an OK step records its effect exactly once, so duplicate
    effects are impossible.
    """
    if _validate_ledger(ledger) is None:
        return _blocked("invalid_transaction_ledger")
    if not isinstance(step, str) or step not in INSTALL_STEPS:
        return _blocked("invalid_install_step")
    if not _valid_evaluation(evaluation):
        return _blocked("invalid_step_evaluation")
    if ledger["state"] == "completed":
        return _blocked("transaction_completed")
    if _step_entry(ledger, step) is not None:
        return _blocked("step_already_recorded")
    ledger["steps"].append({"step": step, "outcome": evaluation["outcome"],
                            "code": evaluation["code"]})
    if evaluation["outcome"] == "OK" and step not in ledger["effects"]:
        ledger["effects"].append(step)
    ledger["state"] = _next_state(ledger)
    result = _flags_false({
        "contract": CONTRACT, "outcome": evaluation["outcome"],
        "code": evaluation["code"], "step": step,
        "ledger_state": ledger["state"], "replayed": False,
    })
    return result


def retry_step(ledger, step, evaluation):
    """Idempotent re-invocation of a recorded step.

    A step already recorded OK replays its recorded outcome with zero new
    effects and zero new ledger entries (same observable outcome, no duplicate
    effect). A step recorded non-OK is re-evaluated (recovery); its effect is
    still recorded at most once. An unrecorded step runs like record_step.
    The evaluation argument is shape-validated but never echoed.
    """
    if _validate_ledger(ledger) is None:
        return _blocked("invalid_transaction_ledger")
    if not isinstance(step, str) or step not in INSTALL_STEPS:
        return _blocked("invalid_install_step")
    if not _valid_evaluation(evaluation):
        return _blocked("invalid_step_evaluation")
    entry = _step_entry(ledger, step)
    if entry is not None and entry["outcome"] == "OK":
        return _flags_false({
            "contract": CONTRACT, "outcome": entry["outcome"],
            "code": entry["code"], "step": step,
            "ledger_state": ledger["state"], "replayed": True,
        })
    if entry is not None:
        entry["outcome"] = evaluation["outcome"]
        entry["code"] = evaluation["code"]
        if evaluation["outcome"] == "OK" and step not in ledger["effects"]:
            ledger["effects"].append(step)
        ledger["state"] = _next_state(ledger)
        return _flags_false({
            "contract": CONTRACT, "outcome": evaluation["outcome"],
            "code": evaluation["code"], "step": step,
            "ledger_state": ledger["state"], "replayed": False,
        })
    return record_step(ledger, step, evaluation)


def resume_transaction(ledger, identity):
    """Return the resume point for an exact installation identity.

    Resume is matched by exact installation identity and phase, never by blind
    rerun (spec line 29): a mismatched identity is BLOCKED without echoing it.
    The resume point is the first step not yet recorded OK, so a transaction
    interrupted at step k resumes at k (or at the first recorded non-OK step),
    never restarts at zero. A fully completed ledger returns the same
    completion outcome on every re-invocation (idempotent). The identity is
    never reproduced in any result.
    """
    if _validate_ledger(ledger) is None:
        return _blocked("invalid_transaction_ledger")
    if not isinstance(identity, str) \
            or IDENTITY_PATTERN.fullmatch(identity) is None:
        return _blocked("invalid_installation_identity")
    if identity != ledger.get("installation_identity"):
        return _blocked("installation_identity_mismatch")
    recorded = {entry["step"]: entry["outcome"] for entry in ledger["steps"]}
    for step in INSTALL_STEPS:
        if recorded.get(step) != "OK":
            return _flags_false({
                "contract": CONTRACT, "outcome": "OK",
                "code": "resume_point_identified",
                "resume_step": step,
                "completed_steps": tuple(s for s in INSTALL_STEPS
                                         if recorded.get(s) == "OK"),
                "ledger_state": ledger["state"],
            })
    return _flags_false({
        "contract": CONTRACT, "outcome": "OK",
        "code": "transaction_completed",
        "resume_step": None,
        "completed_steps": INSTALL_STEPS,
        "ledger_state": "completed",
    })


__all__ = ["CODE_PATTERN", "CONTRACT", "FLAGS", "IDENTITY_PATTERN",
           "INSTALL_STEPS", "LEDGER_STATES", "LIFECYCLE_CONTRACT",
           "MATRIX_KINDS", "PHASES", "STEP_OUTCOMES", "classify_install",
           "install_transaction_contract", "open_transaction", "record_step",
           "resume_transaction", "retry_step"]