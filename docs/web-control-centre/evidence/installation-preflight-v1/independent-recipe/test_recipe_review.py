"""Pure recipe review: never instantiate Journey or run real external operations."""
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).parent
REPO = Path("G:/NexusQualification/integrate-ux-docker-v1")
RECIPE = REPO / "docs/web-control-centre/evidence/installation-preflight-v1/replay.py"
PIN = "be9291d6e90f71ff233abf049a2ec3ec8413e164c150d2cbba14ad75e80369ca"


@pytest.fixture(scope="module")
def recipe():
    raw = RECIPE.read_bytes()
    assert sha256(raw).hexdigest() == PIN
    # All top-level imported inputs are public pinned source, read before review.
    # __main__ blocks are not executed; Journey.__init__ is never called.
    namespace = {"__file__": str(RECIPE), "__name__": "independent_recipe_review"}
    exec(compile(raw, str(RECIPE), "exec"), namespace)
    return namespace


def test_effective_bindings_and_source_identity(recipe):
    assert sha256(recipe["text"].encode()).hexdigest() == "fd64f653fc648c9a2abadcddccc73eb3eebb113e88539bafb7dd272221f60352"
    assert sha256(recipe["NEW_HELPER"]).hexdigest() == "a46509afa35aed88b22133fa950cd7d6aef00f529939da3d9c6b43193e39ec37"
    expected = {
        "Start-NexusManagementCandidate.ps1": recipe["CORE"],
        "Start-NexusComposeCandidate.ps1": recipe["ADAPTER"],
        "management_compose_bundle.py": recipe["PRODUCER"],
    }
    for name, pin in expected.items():
        # Earlier source review froze Windows worktree bytes; Git inputs are LF.
        assert sha256((ROOT / "source" / name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == pin
    assert recipe["bound"]["BASE"] == recipe["SOURCE"] == "5a1f6af9e098864c21323ac9d77b080209634656"
    assert recipe["PORT"] == 18898
    assert recipe["IMAGE"] == "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"
    assert recipe["NEW_HELPER"].count(b"10.254.253.32/28") == 3


def test_public_preparation_consistency(recipe):
    here = RECIPE.parent
    raw = (here / "prepared-inputs.json").read_bytes()
    assert sha256(raw).hexdigest() == "113a098ad90d18ad01466de4df44ab102db49aa48fe47887dc58240e0bd8dd18"
    inputs = json.loads(raw)
    assert inputs["recipe_sha256"] == PIN
    assert inputs["helper_sha256"] == sha256(recipe["NEW_HELPER"]).hexdigest()
    assert inputs["base"] == recipe["SOURCE"]
    assert inputs["source_pins"] == recipe["bound"]["PINS"]
    assert inputs["image"] == recipe["IMAGE"]
    assert inputs["wheel_sha256"] == "302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33"
    for key in ("original", "derived"):
        assert inputs[key]["Start-NexusManagementCandidate.ps1"] == recipe["CORE"]
        assert inputs[key]["Start-NexusComposeCandidate.ps1"] == recipe["ADAPTER"]
    preparation = json.loads((here / "preparation-public.json").read_bytes())
    assert preparation["status"] == "PASS_PREPARATION_ONLY"
    assert preparation["guard"] == {"spawns": 9, "connects": 0, "blocked": []}
    assert preparation["resource_gate"] == "CLOSED"


def audit_function(recipe):
    tree = ast.parse(recipe["text"])
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Journey")
    init = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
    audit = next(n for n in init.body if isinstance(n, ast.FunctionDef) and n.name == "audit")
    # Isolated nested function only. No sys.addaudithook or socket operation.
    ns = {"self": SimpleNamespace(active=None, occupied_probe=object(),
                                  guard={"connects": 0, "blocked": []}),
          "PORT": 18898, "Hold": recipe["bound"]["Hold"]}
    exec(compile(ast.Module(body=[audit], type_ignores=[]), "<isolated-audit>", "exec"), ns)
    return ns["audit"], ns["self"]


def test_only_one_exact_occupied_probe_bind_is_permitted(recipe):
    audit, owner = audit_function(recipe)
    audit("socket.bind", (owner.occupied_probe, ("127.0.0.1", 18898)))
    assert owner.guard["fixture_port_binds"] == 1
    with pytest.raises(recipe["bound"]["Hold"]):
        audit("socket.bind", (owner.occupied_probe, ("127.0.0.1", 18898)))
    assert owner.guard["blocked"] == ["socket.bind"]


@pytest.mark.parametrize("variant", ["different_object", "wrong_port", "public_host", "wildcard", "cleared_probe"])
def test_probe_bind_negative_boundaries(recipe, variant):
    audit, owner = audit_function(recipe)
    probe = owner.occupied_probe
    address = ("127.0.0.1", 18898)
    if variant == "different_object":
        probe = object()
    elif variant == "wrong_port":
        address = ("127.0.0.1", 18899)
    elif variant == "public_host":
        address = ("192.0.2.1", 18898)
    elif variant == "wildcard":
        address = ("0.0.0.0", 18898)
    else:
        owner.occupied_probe = None
    with pytest.raises(recipe["bound"]["Hold"]):
        audit("socket.bind", (probe, address))
    assert owner.guard.get("fixture_port_binds", 0) == 0


def test_parent_connect_budget_is_two_and_cannot_target_other_addresses(recipe):
    audit, owner = audit_function(recipe)
    for _ in range(2):
        audit("socket.connect", (object(), ("127.0.0.1", 18898)))
    assert owner.guard["connects"] == 2
    with pytest.raises(recipe["bound"]["Hold"]):
        audit("socket.connect", (object(), ("127.0.0.1", 18898)))
    for address in (("127.0.0.1", 18899), ("192.0.2.1", 18898)):
        audit, owner = audit_function(recipe)
        with pytest.raises(recipe["bound"]["Hold"]):
            audit("socket.connect", (object(), address))
        assert owner.guard["connects"] == 0


def snapshot_result(recipe):
    return {"outcome": "PREREQUISITES_VERIFIED", "code": "snapshot_only_review_then_approve",
            "creation_authorized": False, "resources_created": False, "health_verified": False,
            "protected_first_access_verified": False,
            "plan": {"image": recipe["IMAGE"], "port": 18898, "network_subnet": recipe["SUBNET"]}}


@pytest.mark.parametrize("mutation", ["creation_authorized", "resources_created", "health_verified",
                                     "protected_first_access_verified", "image", "port", "network_subnet"])
def test_check_case_rejects_false_readiness_or_identity(recipe, tmp_path, monkeypatch, mutation):
    value = snapshot_result(recipe)
    if mutation in value:
        value[mutation] = True
    else:
        value["plan"][mutation] = "wrong"
    ns = recipe["PreflightJourney"].check_case.__globals__
    monkeypatch.setitem(ns, "ROOT", tmp_path)
    owner = object.__new__(recipe["PreflightJourney"])
    owner.public = {"preflight_cases": []}
    owner.ps = lambda *args: deepcopy(value)
    code = "preflight_result_mismatch" if mutation in {
        "creation_authorized", "resources_created", "health_verified"
    } else "preflight_snapshot_mismatch"
    with pytest.raises(recipe["bound"]["Hold"], match=code):
        owner.check_case("fixture", [], "PREREQUISITES_VERIFIED", "snapshot_only_review_then_approve", 0)
    assert owner.public["preflight_cases"] == []


def test_check_case_positive_arguments_and_evidence_noncreation(recipe, tmp_path, monkeypatch):
    monkeypatch.setitem(recipe["PreflightJourney"].check_case.__globals__, "ROOT", tmp_path)
    owner = object.__new__(recipe["PreflightJourney"])
    owner.public = {"preflight_cases": []}
    calls = []
    def fake_ps(*args):
        calls.append(args)
        return snapshot_result(recipe)
    owner.ps = fake_ps
    owner.check_case("ready", [], "PREREQUISITES_VERIFIED", "snapshot_only_review_then_approve", 0)
    assert calls[0][1] == ["-CheckPrerequisites", "-EvidenceDirectory", str(tmp_path / "creation-evidence"), "-NoBrowser"]
    assert calls[0][-1] == {0}
    (tmp_path / "creation-evidence").mkdir()
    with pytest.raises(recipe["bound"]["Hold"], match="preflight_evidence_created"):
        owner.check_case("ready", [], "PREREQUISITES_VERIFIED", "snapshot_only_review_then_approve", 0)


@pytest.mark.parametrize("occupied_failure", [False, True])
def test_run_uses_only_reduced_scope_and_releases_probe_before_launch(recipe, tmp_path, monkeypatch, occupied_failure):
    events = []
    owner = object.__new__(recipe["PreflightJourney"])
    owner.guard = {}
    owner.public = {"http": [], "private_reader_calls": 0, "fixture_state_calls": 0}
    owner.identity = {"synthetic": True}
    owner.inputs = {"original": {}, "derived": {}}
    owner.load = lambda: events.append("load")
    def check_case(label, *args):
        events.append(label)
        if occupied_failure and label == "preflight-occupied":
            raise RuntimeError("synthetic_occupied_case_failure")
    owner.check_case = check_case
    class Probe:
        def __enter__(self):
            events.append("probe_open")
            return self
        def setsockopt(self, *args):
            assert args[-1] == 1
            events.append("exclusive")
        def bind(self, address):
            assert owner.occupied_probe is self and address == ("127.0.0.1", 18898)
            owner.guard["fixture_port_binds"] = 1
            events.append("probe_bind")
        def listen(self, n):
            assert n == 1
        def __exit__(self, *args):
            assert owner.occupied_probe is None
            events.append("probe_closed")
    fake_socket = SimpleNamespace(AF_INET=2, SOCK_STREAM=1, SOL_SOCKET=65535,
                                  SO_EXCLUSIVEADDRUSE=-5, socket=lambda *args: Probe())
    ns = recipe["PreflightJourney"].run.__globals__
    monkeypatch.setitem(ns, "socket", fake_socket)
    monkeypatch.setitem(ns, "ROOT", tmp_path)
    monkeypatch.setitem(ns, "files", lambda path: {})
    def launch():
        assert events[-1] == "probe_closed" and owner.occupied_probe is None
        events.append("launch")
    owner.launch = launch
    def request(stage, label, method, path, expected):
        events.append((method, path, expected))
        owner.public["http"].append({"status": expected})
    owner.request = request
    def native(operation):
        assert operation == "Stop"
        owner.public["fixture_state_calls"] += 1
        events.append("Stop")
    owner.native = native
    owner.snapshot = lambda running: owner.identity if running is False else None
    if occupied_failure:
        with pytest.raises(RuntimeError, match="synthetic_occupied_case_failure"):
            owner.run()
        assert owner.occupied_probe is None
        assert events[-1] == "probe_closed" and "launch" not in events
        return
    owner.run()
    assert events == ["load", "preflight-conflict", "preflight-ready", "probe_open", "exclusive",
                      "probe_bind", "preflight-occupied", "probe_closed", "launch",
                      ("GET", "/health", 200), ("GET", "/api/configuration", 401), "Stop"]
    assert owner.public["status"] == "PASS_SCOPED_PREFLIGHT_AND_STARTUP"
    assert owner.public["starts"] == owner.public["stops"] == 1
    assert owner.public["token_reads"] == owner.public["login_requests"] == 0


@pytest.mark.parametrize("hold", ["id_none", "state_uncertain", "proof_uncertain", "final_stopped"])
def test_inherited_cleanup_holds_do_not_retry_state_calls(recipe, hold):
    owner = object.__new__(recipe["BaseJourney"])
    owner.id = None if hold == "id_none" else "synthetic"
    owner.state_uncertain = hold == "state_uncertain"
    owner.proof_uncertain = hold == "proof_uncertain"
    owner.final_stopped = hold == "final_stopped"
    owner.public = {}
    def forbidden(*args):
        raise AssertionError("cleanup_must_not_touch_external_state")
    owner.observe = owner.native = owner.snapshot = forbidden
    owner.cleanup()
    assert owner.public["failure_disposition"] == "retain_no_additional_state_call"


def test_new_main_is_explicit_and_uses_only_new_run_not_old_auth_run(recipe):
    tree = ast.parse(RECIPE.read_bytes())
    main = tree.body[-1]
    assert isinstance(main, ast.If)
    text = ast.get_source_segment(RECIPE.read_text(), main)
    assert '["--run-reviewed-preflight-and-health"]' in text
    assert "journey = PreflightJourney()" in text
    assert "journey.cleanup()" in text
    assert "journey.run()" in text
    assert "journey.private_state" not in text
    new_run = recipe["PreflightJourney"].run
    assert new_run is not recipe["BaseJourney"].run
    helper = recipe["NEW_HELPER"].decode()
    assert "'Observe','Start','Stop','Preflight'" in helper
    assert "'container','stop','--time','10',$launch.container_id" in helper
    assert "product_ownership_authority=$false" in helper
    assert "Assert-NexusStoppedBinding $info $plan $launch.nonce $launch.container_id $false" in helper


def test_log_prefixes_do_not_collide_between_prepare_and_fresh_run(recipe):
    # process() computes {sequence:03d}-{label}, then adds the three suffixes.
    text = recipe["text"]
    assert 'f"{self.sequence:03d}-{label}"' in text
    prepared = ["raw-git"] * 4 + ["prepare-port", "derived-dry",
                                "fixture-event-sink-preflight", "fixture-cold-denial",
                                "fixture-cold-denial"]
    live = ["preflight-conflict", "preflight-ready", "preflight-occupied",
            "exact-context", "actual-derived-launch", "fixture-observe",
            "metadata-container", "metadata-volume", "metadata-network", "fixture-stop",
            "metadata-container", "metadata-volume", "metadata-network"]
    def paths(labels):
        return {Path(f"{n:03d}-{label}").with_suffix(suffix)
                for n, label in enumerate(labels, 1)
                for suffix in (".command-private.json", ".stdout-private", ".stderr-private")}
    assert not paths(prepared) & paths(live)
    assert len(paths(prepared)) == 27
    assert len(paths(live)) == 39
