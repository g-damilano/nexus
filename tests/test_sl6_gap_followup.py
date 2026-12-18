"""SL-6 gap follow-up: verification-only tests for the two recorded gaps.

Closes the first two gaps recorded at the SL-6 landing
(docs/web-control-centre/CURRENT-STATUS.md, SL-6 entry, "Recorded gaps"):

  Gap 1: ``action_impact_preview`` was not proven end-to-end over HTTP.
         server.py passes ``manager.control.snapshot()`` verbatim through
         GET /api/service-control; these tests drive the real request
         handler and pin the field's exact serialized shape, its parity
         with the same manager's snapshot(), and the absence of any
         token/allowed/blocker key inside a preview.
  Gap 2: the ``_intent`` exception branch (empty ``endpoint_ids`` ->
         ``ControlError(409, "explicit_membership_required")`` -> start
         preview null) was not directly tested. These tests prove the
         branch fires at the manager level and that snapshot() swallows
         it into a null start preview while stop/reconnect previews stay
         independently computed from the retained resource.

Rigs are adapted from tests/test_service_control_impact_preview.py and
tests/test_managed_control_review.py (no cross-file fixture imports), and
the HTTP harness from tests/test_management_service_control_http.py.
Synthetic runtime and files only; never live operations.
"""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import prepare_state
from nexus.management.configuration import ConfigurationStore
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.runtime_adapter import RuntimeServiceAdapter
from nexus.management.server import SESSION_HEADER, create_app
from nexus.management.service_control import (
    ControlError, ExecutionContext, ManagedServiceControl, QualificationProof,
)
from nexus.runtime_config import ServiceConfig
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


CONTROL = "/api/service-control"
PASSWORD = "synthetic administrator test password"
SYNTHETIC_PROFILE = (
    "client\ndev tun\nproto udp\nremote approved.invalid 1194\n"
    "<ca>\nSYNTHETIC CA\n</ca>\n"
)
PREVIEW_ACTIONS = ("start", "stop", "reconnect")
PREVIEW_KEYS = {
    "shared_endpoint_services", "routing_dependents", "untracked_shared_use",
    "requires_acknowledgement", "impact_complete", "safety_disclosures",
}
ROW_KEYS = {
    "service_id", "desired", "applied", "retained_intent", "applied_scope",
    "runtime_applied", "operation_pending", "cleanup_required", "observed",
    "action_impact_preview",
}
FORBIDDEN_PREVIEW_KEYS = ("impact_token", "allowed", "blocker")


def _row(control, service_id):
    return next(s for s in control.snapshot()["services"] if s["service_id"] == service_id)


def _rig(tmp_path):
    """Synthetic shared-endpoint rig; adapted from test_service_control_impact_preview.py."""
    profiles = tmp_path / "approved"
    (profiles / "east").mkdir(parents=True)
    (profiles / "east/alpha.ovpn").write_text(SYNTHETIC_PROFILE)
    path = tmp_path / "configuration.json"
    path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {"19081": [19080]},
        "services": {
            str(port): {"service_id": name, "desired_revision": 1,
                        "endpoint_ids": ["east:alpha"]}
            for port, name in ((19080, "a"), (19081, "b"))
        },
    }))
    store = ConfigurationStore(path)
    revision = store.snapshot()["revision"]
    active = set()
    runtime = SimpleNamespace(
        dry_run=False,
        connection_executor=SimpleNamespace(dry_run=False),
        services={port: ServiceConfig(name, ("east:alpha",), desired_revision=1)
                  for port, name in ((19080, "a"), (19081, "b"))},
        port_map={19080: "east", 19081: "east"},
        port_redistribution={19081: (19080,)},
        active_service_ids=active,
        vpn_registry=VPNRegistry(regions_dir=profiles, dry_run=True),
    )

    async def start(name, **kwargs):
        active.add(name)

    async def stop(name, **kwargs):
        active.discard(name)

    runtime.start_service, runtime.stop_service = start, stop
    runtime.bind_service_control = lambda token: None
    adapter = RuntimeServiceAdapter(runtime, revision)
    record = ProfileInventory(VPNRegistry(regions_dir=profiles)).snapshot()[0]

    def proof(intent):
        return QualificationProof(
            intent.service_id, revision, 1,
            (("east:alpha", record.evidence_sha256),),
            "account", "environment", 990.0, 1100.0,
            scope="live",
            checks=ManagedServiceControl.REQUIRED_CHECKS,
        )

    control = ManagedServiceControl(
        store, profiles, adapter=adapter, qualification_provider=proof,
        context_provider=lambda: ExecutionContext("account", "environment", True),
        clock=lambda: 1000.0,
    )

    def args(service_id="a", action="start"):
        state = control.snapshot()
        return dict(service_id=service_id, action=action,
                    expected_configuration_revision=state["configuration_revision"],
                    expected_control_revision=state["control_revision"])

    return SimpleNamespace(control=control, adapter=adapter, active=active,
                           args=args, path=path)


# ---------------------------------------------------------------------------
# Gap 2: the _intent explicit_membership_required branch (manager level).


def test_intent_membership_branch_raises_recorded_control_error(tmp_path):
    """The saved empty-membership row is exactly the branch's trigger."""
    r = _rig(tmp_path)
    document = json.loads(r.path.read_text())
    document["services"]["19080"]["endpoint_ids"] = []  # explicit empty selection
    r.path.write_text(json.dumps(document))
    # The store serves the row with the empty membership (a saved, inactive
    # selection, never a wildcard); validation accepts it.
    desired = r.control._desired()
    assert desired is not None
    empty_row = next(s for s in desired["services"] if s["service_id"] == "a")
    assert empty_row["endpoint_ids"] == []
    # Direct branch proof: _intent raises the recorded 409 reason.
    with pytest.raises(ControlError) as excinfo:
        ManagedServiceControl._intent(desired, "a")
    assert excinfo.value.status == 409
    assert excinfo.value.reason == "explicit_membership_required"
    # Control within the same document: intact membership yields an intent.
    intact = next(s for s in desired["services"] if s["service_id"] == "b")
    intent = ManagedServiceControl._intent(desired, "b")
    assert intact["endpoint_ids"] == ["east:alpha"]
    assert intent.service_id == "b"
    assert intent.endpoint_ids == ("east:alpha",)


@pytest.mark.asyncio
async def test_membership_branch_nulls_start_preview_with_computed_siblings(tmp_path):
    """snapshot() swallows the branch: start null, stop/reconnect computed."""
    r = _rig(tmp_path)
    # Retain a resource for "a" through the sanctioned manager path.
    await r.control.act(**r.args())
    document = json.loads(r.path.read_text())
    document["services"]["19080"]["endpoint_ids"] = []
    r.path.write_text(json.dumps(document))
    # snapshot() must never raise because of preview computation.
    snapshot = r.control.snapshot()
    rows = {row["service_id"]: row for row in snapshot["services"]}
    assert set(rows) == {"a", "b"}
    assert rows["a"]["desired"]["endpoint_ids"] == []
    preview = rows["a"]["action_impact_preview"]
    assert set(preview) == set(PREVIEW_ACTIONS)
    # The exception branch fired: start previews null from empty membership.
    assert preview["start"] is None
    # The retained resource keeps stop/reconnect computed independently, so
    # the null is the membership branch, not a blanket null.
    assert preview["stop"] is not None
    assert preview["reconnect"] is not None
    for action in ("stop", "reconnect"):
        assert set(preview[action]) == PREVIEW_KEYS
    # Control within the same snapshot: intact membership computes start.
    assert rows["b"]["action_impact_preview"]["start"] is not None
    # Existing row keys are intact.
    assert set(rows["a"]) == ROW_KEYS


# ---------------------------------------------------------------------------
# Gap 1: action_impact_preview across the real GET /api/service-control wire.


def _configured_state(path):
    """Password-first fixture seam adapted from test_management_service_control_http.py."""
    state = prepare_state(path)
    admin = AdminAuthentication(state.directory)
    if not admin.configured:
        admin.set_password(PASSWORD)
    return state


class Browser:
    """Stream real bytes through aiohttp Request.read/json and app middleware.

    Adapted from the Requests harness in test_management_service_control_http.py.
    """

    def __init__(self, state, control_factory):
        # Password-first: the administrator exists before the app, because the
        # manager caches authentication at creation time.
        self.control = None

        def capture(store, profiles_path):
            self.control = control_factory(store, profiles_path)
            return self.control

        self.app = create_app(state, control_factory=capture)
        self.app.freeze()
        self.session = ""
        self.csrf = ""

    async def request(self, method, path, body=None, *, headers=None):
        values = {
            "Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
            "Content-Type": "application/json", SESSION_HEADER: self.session,
            "X-Nexus-CSRF": self.csrf,
            ATTESTATION_HEADER: FENCE_CONTRACT,  # ND-05 routing-scope attestation.
        }
        values.update(headers or {})
        raw = json.dumps(body).encode()
        payload = Mock()
        payload.readany = AsyncMock(side_effect=[raw, b""])
        request = make_mocked_request(
            method, path, headers=values, app=self.app, payload=payload,
            client_max_size=self.app._client_max_size,
        )
        return await self.app._handle(request)

    async def login(self):
        response = await self.request("POST", "/api/login", {"password": PASSWORD})
        assert response.status == 200, response.text
        self.session = json.loads(response.text)["session"]
        self.csrf = json.loads(response.text)["csrf"]


def _keys_deep(value):
    """Every mapping key at any depth inside a JSON value."""
    found = set()
    if isinstance(value, dict):
        for key, child in value.items():
            found.add(key)
            found |= _keys_deep(child)
    elif isinstance(value, list):
        for child in value:
            found |= _keys_deep(child)
    return found


def test_action_impact_preview_crosses_the_real_http_wire(tmp_path):
    """Every preview field survives server.py's verbatim json_response."""
    state = _configured_state(tmp_path)
    # Synthetic profile library under the canonical state profiles path.
    (state.profiles_path / "east").mkdir()
    (state.profiles_path / "east" / "alpha.ovpn").write_text(SYNTHETIC_PROFILE)
    # Desired configuration: two services sharing east:alpha on the canonical
    # store path, so the served snapshot carries real impact facts.
    state.config_path.write_text(json.dumps({
        "host": "127.0.0.1",
        "port_map": {"19080": "east", "19081": "east"},
        "port_redistribution": {"19081": [19080]},
        "services": {
            str(port): {"service_id": name, "desired_revision": 1,
                        "endpoint_ids": ["east:alpha"]}
            for port, name in ((19080, "a"), (19081, "b"))
        },
    }))
    revision = ConfigurationStore(state.config_path).snapshot()["revision"]
    # Synthetic runtime and bound adapter (manager-rig pattern), built over the
    # canonical store so the captured control passes the canonical-store check.
    active = set()
    runtime = SimpleNamespace(
        dry_run=False,
        connection_executor=SimpleNamespace(dry_run=False),
        services={port: ServiceConfig(name, ("east:alpha",), desired_revision=1)
                  for port, name in ((19080, "a"), (19081, "b"))},
        port_map={19080: "east", 19081: "east"},
        port_redistribution={19081: (19080,)},
        active_service_ids=active,
        vpn_registry=VPNRegistry(regions_dir=state.profiles_path, dry_run=True),
    )

    async def start(name, **kwargs):
        active.add(name)

    async def stop(name, **kwargs):
        active.discard(name)

    runtime.start_service, runtime.stop_service = start, stop
    runtime.bind_service_control = lambda token: None
    adapter = RuntimeServiceAdapter(runtime, revision)
    record = ProfileInventory(
        VPNRegistry(regions_dir=state.profiles_path, dry_run=True)).snapshot()[0]

    def proof(intent):
        return QualificationProof(
            intent.service_id, revision, 1,
            (("east:alpha", record.evidence_sha256),),
            "account", "environment", 990.0, 1100.0,
            scope="live",
            checks=ManagedServiceControl.REQUIRED_CHECKS,
        )

    def control_factory(store, profiles_path):
        return ManagedServiceControl(
            store, profiles_path, adapter=adapter, qualification_provider=proof,
            context_provider=lambda: ExecutionContext("account", "environment", True),
            clock=lambda: 1000.0,
        )

    browser = Browser(state, control_factory)

    async def scenario():
        try:
            # The snapshot route requires auth (replicated header set).
            assert (await browser.request("GET", CONTROL)).status == 401
            await browser.login()
            # Unmanaged wire snapshot: start previews computed, stop/reconnect null.
            first = await browser.request("GET", CONTROL)
            assert first.status == 200, first.text
            wire = json.loads(first.text)
            assert {row["service_id"] for row in wire["services"]} == {"a", "b"}
            for row in wire["services"]:
                preview = row["action_impact_preview"]
                assert preview["start"] is not None
                assert preview["stop"] is None and preview["reconnect"] is None
            # Manage both services through the real action endpoint so the
            # second wire snapshot carries retained resources and shared facts.
            for service_id in ("a", "b"):
                response = await browser.request("POST", CONTROL + "/action", {
                    "service_id": service_id, "action": "start",
                    "expected_configuration_revision": wire["configuration_revision"],
                    "expected_control_revision": wire["control_revision"],
                })
                assert response.status == 200, response.text
                assert json.loads(response.text)["outcome"] == "completed"
                wire = json.loads((await browser.request("GET", CONTROL)).text)
            # The managed wire snapshot crosses the real handler end-to-end.
            response = await browser.request("GET", CONTROL)
            assert response.status == 200, response.text
            assert response.headers["Cache-Control"] == "no-store"
            wire = json.loads(response.text)
            expected = browser.control.snapshot()  # the same manager instance
            assert {row["service_id"] for row in wire["services"]} == {"a", "b"}
            assert len(wire["services"]) == len(expected["services"])
            for wire_row, expected_row in zip(wire["services"], expected["services"]):
                service_id = wire_row["service_id"]
                assert service_id == expected_row["service_id"]
                # Pre-existing row keys all present on the wire.
                assert ROW_KEYS <= set(wire_row)
                assert set(wire_row) == set(expected_row)
                wire_preview = wire_row["action_impact_preview"]
                expected_preview = expected_row["action_impact_preview"]
                assert set(wire_preview) == set(PREVIEW_ACTIONS)
                # Parity, field by field, not hardcoded: the wire values equal
                # the same manager's snapshot() output.
                for action in PREVIEW_ACTIONS:
                    assert wire_preview[action] == expected_preview[action]
                # Exact key-set equality after the JSON round-trip: the
                # meaningfulness pin — a field that failed to serialize fails here.
                for action in PREVIEW_ACTIONS:
                    entry = wire_preview[action]
                    if entry is not None:
                        assert set(entry) == PREVIEW_KEYS
                    # No token/allowed/blocker key anywhere inside any preview.
                    assert not (_keys_deep(entry) & set(FORBIDDEN_PREVIEW_KEYS))
            # Non-trivial facts crossed the wire, not only empty containers.
            row_a = next(row for row in wire["services"] if row["service_id"] == "a")
            stop_preview = row_a["action_impact_preview"]["stop"]
            assert stop_preview["shared_endpoint_services"] == ["b"]
            assert stop_preview["routing_dependents"] == ["b"]
            assert stop_preview["requires_acknowledgement"] is True
            assert stop_preview["impact_complete"] is True
            # Raw wire text carries the serialized field itself.
            assert '"action_impact_preview"' in response.text
        finally:
            await browser.app.cleanup()

    asyncio.run(scenario())
