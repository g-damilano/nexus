"""Pure counterexamples for the trial browser oracle; no browser or credentials."""
import copy
from pathlib import Path
import runpy

import pytest

qualify_workspace = runpy.run_path(
    str(Path(__file__).with_name("creation_firstaccess_browser_trial.py"))
)["qualify_workspace"]

VALID = {
    "initial_login_visible": True, "login_form_submitted": True,
    "authenticated_workspace": True, "token_input_cleared": True,
    "requests": [
        {"path": "/api/login", "method": "POST", "status": 200},
        *({"path": path, "method": "GET", "status": 200} for path in (
            "/api/inventory", "/api/status", "/api/configuration",
            "/api/accounts", "/api/service-control",
        )),
    ],
}


def test_exact_login_and_workspace_reads_pass():
    qualify_workspace(copy.deepcopy(VALID))


@pytest.mark.parametrize("field", [
    "initial_login_visible", "login_form_submitted",
    "authenticated_workspace", "token_input_cleared",
])
def test_missing_dom_proof_fails(field):
    report = copy.deepcopy(VALID)
    report[field] = False
    with pytest.raises(RuntimeError, match="login_form_contract_failed"):
        qualify_workspace(report)


@pytest.mark.parametrize("case", [
    "missing_read", "failed_read", "failed_login", "duplicate_login", "runtime_action",
])
def test_incomplete_or_extra_requests_fail(case):
    report = copy.deepcopy(VALID)
    if case == "missing_read":
        report["requests"].pop()
    elif case == "failed_read":
        report["requests"][-1]["status"] = 500
    elif case == "failed_login":
        report["requests"][0]["status"] = 401
    elif case == "duplicate_login":
        report["requests"].append(copy.deepcopy(report["requests"][0]))
    else:
        report["requests"].append({
            "path": "/api/service-control/action", "method": "POST", "status": 200,
        })
    with pytest.raises(RuntimeError):
        qualify_workspace(report)
