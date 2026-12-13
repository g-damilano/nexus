"""Real fresh private filesystem/in-process app recovery; no listening/VPN."""
import asyncio
import base64
import json
import os
from unittest.mock import AsyncMock, patch

from aiohttp.test_utils import make_mocked_request
import pytest

from nexus.management import state_recreation as recovery
from nexus.management.accounts import AccountStore
from nexus.management.admin_auth import AdminAuthentication
from nexus.management.bootstrap import BootstrapError, instance_lock, main, prepare_state, private_write
from nexus.management.configuration import ConfigurationStore
from nexus.management.qualification_fence import ATTESTATION_HEADER, FENCE_CONTRACT
from nexus.management.server import SESSION_HEADER, create_app

PASSWORD = "synthetic administrator test password"

PROFILE = (
    b"client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
    b"<ca>\nSYNTHETIC CA\n</ca>\n<cert>\nSYNTHETIC CERT\n</cert>\n"
    b"<key>\nPRIVATE SYNTHETIC KEY\n</key>\nauth-user-pass\n"
)
MEMBERS = ["North:alpha", "South:beta"]


async def request(app, method, path, body=None, session="", csrf=""):
    headers = {"Host": "127.0.0.1:8765", "Origin": "http://127.0.0.1:8765",
               "Content-Type": "application/json", SESSION_HEADER: session, "X-Nexus-CSRF": csrf,
               ATTESTATION_HEADER: FENCE_CONTRACT}  # ND-05 routing-scope attestation.
    req = make_mocked_request(method, path, app=app, headers=headers)
    with patch.object(type(req), "read", AsyncMock(return_value=json.dumps(body).encode())):
        return await app._handle(req)


def bytes_of(state):
    return {p.relative_to(state.directory).as_posix(): p.read_bytes()
            for p in state.directory.rglob("*") if p.is_file() and p.name != ".management.lock"}


def app_for(state):
    app = create_app(state)
    app.freeze()
    return app


def test_recreated_state_authentication_and_accounts(tmp_path):
    source = prepare_state(tmp_path / "source")
    # Password-first: the operator creates the administrator password on the
    # fresh source before first use; no bootstrap token is ever issued.
    AdminAuthentication(source.directory).set_password(PASSWORD)
    app = app_for(source)

    async def scenario():
        login = await request(app, "POST", "/api/login", {"password": PASSWORD})
        assert login.status == 200
        auth = json.loads(login.text)
        session, csrf = auth["session"], auth["csrf"]
        for region, filename in (("North", "alpha.ovpn"), ("South", "beta.ovpn"), ("North", "spare.ovpn")):
            response = await request(app, "POST", "/api/profiles",
                                     {"region": region, "filename": filename, "credential_mode": "managed",
                                      "content_base64": base64.b64encode(PROFILE).decode()}, session, csrf)
            assert response.status == 201
        accounts = json.loads((await request(app, "GET", "/api/accounts", session=session)).text)
        saved = await request(app, "PUT", "/api/accounts",
                              {"expected_revision": accounts["configuration_revision"], "endpoint_ids": MEMBERS,
                               "username": "synthetic-recovery-user", "password": "synthetic-recovery-password"},
                              session, csrf)
        assert saved.status == 200
        revision = json.loads(saved.text)["configuration_revision"]
        service = await request(app, "POST", "/api/services",
                                {"expected_revision": revision, "service_id": "recovery-scope", "port": 19080,
                                 "region": "*", "endpoint_ids": MEMBERS}, session, csrf)
        assert service.status == 200
        prepare_state(source.directory)  # Source still boots configured; no new login capability is issued.
        before = bytes_of(source)
        destination = recovery.recreate_state(source.directory, tmp_path / "destination")
        assert bytes_of(source) == before
        # Login capabilities are never copied: neither the inert legacy token
        # files nor the admin password store travel to the destination.
        assert not destination.token_path.exists() and not destination.auth_path.exists()
        assert not (destination.directory / "admin-auth.json").exists()
        copied = bytes_of(destination)
        assert set(copied) == {"instance-id", "credential.key", "configuration.json",
                               "profiles/North/alpha.ovpn", "profiles/North/spare.ovpn", "profiles/South/beta.ovpn"}
        assert all(copied[n] == raw for n, raw in before.items() if n in copied and n != "configuration.json")
        original_config, new_config = json.loads(before["configuration.json"]), json.loads(copied["configuration.json"])
        assert new_config["credentials"]["fernet_key_file"] == str(destination.key_path)
        assert new_config["credentials"]["entries"] == original_config["credentials"]["entries"]
        new_config["credentials"]["fernet_key_file"] = original_config["credentials"]["fernet_key_file"]
        assert new_config == original_config  # Exactly one explicit canonical path change.
        store = ConfigurationStore(destination.config_path)
        loaded = AccountStore(store, destination.key_path).load_credentials()
        assert all(loaded.get_credentials(m) == ("synthetic-recovery-user", "synthetic-recovery-password") for m in MEMBERS)
        with instance_lock(destination.directory):
            # The recreated destination carries no login capability, so the
            # operator creates a fresh administrator password there (first-run
            # screen semantics), then signs in with that password.
            started = prepare_state(destination.directory)
            AdminAuthentication(started.directory).set_password(PASSWORD)
            new_app = app_for(started)
            assert (await request(new_app, "GET", "/api/session", session=session)).status == 401
            # A wrong password on the fresh destination is refused and charged.
            assert (await request(new_app, "POST", "/api/login",
                                  {"password": "wrong-synthetic-password"})).status == 401
            response = await request(new_app, "POST", "/api/login", {"password": PASSWORD})
            assert response.status == 200
            current = json.loads(response.text)
            current_session, current_csrf = current["session"], current["csrf"]
            dto = json.loads((await request(new_app, "GET", "/api/configuration", session=current_session)).text)
            assert dto["runtime_applied"] is False
            row, = dto["services"]
            assert row["endpoint_ids"] == MEMBERS and row["desired_revision"] == 1
            assert row["recorded_applied_revision"] is None
            assert (await request(new_app, "GET", "/api/accounts", session=current_session)).status == 200
            assert (await request(new_app, "POST", "/api/logout", {}, current_session, current_csrf)).status == 200
            assert (await request(new_app, "GET", "/api/session", session=current_session)).status == 401
        assert bytes_of(source) == before
        assert not (destination.directory / recovery.MARKER).exists()
    asyncio.run(scenario())


def test_unconfigured_recreation_preserves_exact_config_and_excludes_history(tmp_path):
    source = prepare_state(tmp_path / "source")
    private_write(source.directory / "private-history.log", b"synthetic excluded history")
    before = bytes_of(source)
    dest = recovery.recreate_state(source.directory, tmp_path / "destination")
    assert dest.config_path.read_bytes() == source.config_path.read_bytes()
    assert set(bytes_of(dest)) == {"instance-id", "credential.key", "configuration.json"}
    assert bytes_of(source) == before


@pytest.mark.parametrize("kind", ["same", "child", "ancestor", "missing_source", "missing_parent", "existing"])
def test_paths_refused_before_copy(tmp_path, kind):
    source = prepare_state(tmp_path / "source")
    target = tmp_path / "destination"
    origin = source.directory
    if kind == "same":
        target = origin
    elif kind == "child":
        target = origin / "child"
    elif kind == "ancestor":
        target = tmp_path
    elif kind == "missing_source":
        origin = tmp_path / "absent"
    elif kind == "missing_parent":
        target = tmp_path / "absent" / "target"
    elif kind == "existing":
        target.mkdir()
        (target / "sentinel").write_bytes(b"keep")
    before = bytes_of(source)
    with pytest.raises(BootstrapError):
        recovery.recreate_state(origin, target)
    assert bytes_of(source) == before
    if kind == "existing":
        assert (target / "sentinel").read_bytes() == b"keep"


def test_busy_source_and_incomplete_source_are_held(tmp_path):
    source = prepare_state(tmp_path / "source")
    before = bytes_of(source)
    with instance_lock(source.directory), pytest.raises(BootstrapError, match="already using"):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert bytes_of(source) == before
    private_write(source.directory / recovery.MARKER, b"incomplete")
    with pytest.raises(BootstrapError, match="Incomplete"):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert not (tmp_path / "destination").exists()


@pytest.mark.parametrize("kind", ["missing_key", "invalid_key", "invalid_identity", "bad_json", "duplicate_json",
                                  "nonobject_json", "legacy_accounts", "corrupt_managed", "foreign_key_path", "oversize_config"])
def test_invalid_canonical_source_is_not_partially_recreated(tmp_path, kind):
    source = prepare_state(tmp_path / "source")
    if kind == "missing_key":
        source.key_path.unlink()
    elif kind == "invalid_key":
        private_write(source.key_path, b"not a key")
    elif kind == "invalid_identity":
        private_write(source.identity_path, b"not an identity")
    else:
        values = {
            "bad_json": b"{", "duplicate_json": b'{"port_map":{},"port_map":{}}',
            "nonobject_json": b"[]", "legacy_accounts": b'{"credentials":{"entries":[{}]}}',
            "corrupt_managed": json.dumps({"credentials": {"management_version": 1,
                "fernet_key_file": str(source.key_path), "entries": [{"endpoint": "North:alpha",
                "username_encrypted": "broken", "password_encrypted": "broken"}]}}).encode(),
            "foreign_key_path": json.dumps({"credentials": {"management_version": 1,
                "fernet_key_file": str(tmp_path / "foreign.key"), "entries": []}}).encode(),
            "oversize_config": b" " * (1024 * 1024 + 1),
        }
        private_write(source.config_path, values[kind])
    before = bytes_of(source)
    with pytest.raises(BootstrapError):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert bytes_of(source) == before and not (tmp_path / "destination").exists()


@pytest.mark.parametrize("kind", ["other_extension", "blocked", "nested", "oversize", "hardlink", "symlink"])
def test_unsafe_profile_population_is_held(tmp_path, kind):
    source = prepare_state(tmp_path / "source")
    region = source.profiles_path / "North"
    region.mkdir()
    path = region / "alpha.ovpn"
    if kind == "other_extension":
        private_write(region / "credentials.txt", b"not copied")
    elif kind == "blocked":
        private_write(path, PROFILE + b"up /synthetic-never-executed\n")
    elif kind == "nested":
        path.mkdir()
    elif kind == "oversize":
        private_write(path, b"x" * (1024 * 1024 + 1))
    else:
        outside = tmp_path / "outside"
        private_write(outside, PROFILE)
        if kind == "hardlink":
            os.link(outside, path)
        else:
            path.symlink_to(outside)
    with pytest.raises(BootstrapError):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert not (tmp_path / "destination").exists()


def test_interrupted_copy_is_retained_and_cannot_boot_or_resume(tmp_path, monkeypatch):
    source = prepare_state(tmp_path / "source")
    before = bytes_of(source)
    real_write = recovery.private_write
    def fail(path, raw, **kwargs):
        if path.name == "configuration.json":
            raise OSError("synthetic private failure")
        return real_write(path, raw, **kwargs)
    monkeypatch.setattr(recovery, "private_write", fail)
    target = tmp_path / "destination"
    with pytest.raises(BootstrapError):
        recovery.recreate_state(source.directory, target)
    assert (target / recovery.MARKER).exists()
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(target)
    with pytest.raises(BootstrapError, match="must not exist"):
        recovery.recreate_state(source.directory, target)
    assert bytes_of(source) == before
    # An interrupted copy receives no login capability of any kind.
    assert not (target / "bootstrap-token").exists()
    assert not (target / "admin-auth.json").exists()


def test_cli_recovery_is_explicit_and_uses_normal_management_boot(tmp_path):
    source = prepare_state(tmp_path / "source")
    for argv in (["--recreate-from", str(source.directory)],
                 ["--recreate-from", str(source.directory), "--state-dir", str(tmp_path / "target"), "--container-gateway"]):
        with pytest.raises(SystemExit) as error:
            main(argv)
        assert error.value.code == 2
    with patch("aiohttp.web.run_app") as run:
        assert main(["--recreate-from", str(source.directory), "--state-dir", str(tmp_path / "target")]) == 0
    assert run.call_args.kwargs["host"] == "127.0.0.1"
    assert run.call_args.kwargs["access_log"] is None
    # Password-first recovery boots the target without issuing any login
    # credential; the operator creates the administrator password in the
    # browser (before: a fresh bootstrap token file existed here).
    assert (tmp_path / "target/configuration.json").exists()
    assert not (tmp_path / "target/bootstrap-token").exists()
    assert not (tmp_path / "target/admin-auth.json").exists()


@pytest.mark.parametrize("kind", ["files", "regions", "bytes"])
def test_real_profile_population_bounds(tmp_path, kind):
    source = prepare_state(tmp_path / "source")
    if kind == "regions":
        for index in range(129):
            (source.profiles_path / f"region{index}").mkdir()
    else:
        region = source.profiles_path / "North"
        region.mkdir()
        payload = PROFILE if kind == "files" else PROFILE + b"#" + b"x" * (1024 * 1024 - len(PROFILE) - 2) + b"\n"
        for index in range(129 if kind == "files" else 17):
            private_write(region / f"profile{index}.ovpn", payload)
    with pytest.raises(BootstrapError):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert not (tmp_path / "destination").exists()


def test_source_change_during_copy_holds_partial_destination(tmp_path, monkeypatch):
    source = prepare_state(tmp_path / "source")
    real_write = recovery.private_write
    def change(path, raw, **kwargs):
        result = real_write(path, raw, **kwargs)
        if path.name == "credential.key":
            private_write(source.config_path, b'{"port_map":{},"services":{},"note":"changed"}')
        return result
    monkeypatch.setattr(recovery, "private_write", change)
    target = tmp_path / "destination"
    with pytest.raises(BootstrapError, match="changed"):
        recovery.recreate_state(source.directory, target)
    assert (target / recovery.MARKER).exists()
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(target)


def test_permission_failure_leaves_marker_before_any_secret_copy(tmp_path, monkeypatch):
    source = prepare_state(tmp_path / "source")
    before = bytes_of(source)
    def fail(*args, **kwargs):
        raise BootstrapError("synthetic denied protection")
    monkeypatch.setattr(recovery, "_private_permissions", fail)
    target = tmp_path / "destination"
    with pytest.raises(BootstrapError, match="denied"):
        recovery.recreate_state(source.directory, target)
    assert (target / recovery.MARKER).exists()
    assert not (target / "credential.key").exists()
    assert bytes_of(source) == before
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(target)


def test_mistyped_noncanonical_source_gets_no_lock_or_write(tmp_path):
    source = tmp_path / "unrelated"
    source.mkdir()
    (source / "sentinel").write_bytes(b"keep unrelated data")
    before = {p.name: p.read_bytes() for p in source.iterdir()}
    with pytest.raises(BootstrapError):
        recovery.recreate_state(source, tmp_path / "destination")
    assert {p.name: p.read_bytes() for p in source.iterdir()} == before
    assert not (source / ".management.lock").exists()
    assert not (tmp_path / "destination").exists()


def test_broken_link_marker_cannot_be_ignored(tmp_path):
    source = prepare_state(tmp_path / "source")
    (source.directory / recovery.MARKER).symlink_to(tmp_path / "absent")
    # Password-first sentinel: the administrator password store is the
    # critical credential a blocked re-prepare/recreation must not touch
    # (before, the fresh bootstrap token file played this role).
    AdminAuthentication(source.directory).set_password(PASSWORD)
    admin_bytes = (source.directory / "admin-auth.json").read_bytes()
    with pytest.raises(BootstrapError, match="Incomplete"):
        prepare_state(source.directory)
    with pytest.raises(BootstrapError, match="Incomplete"):
        recovery.recreate_state(source.directory, tmp_path / "destination")
    assert (source.directory / "admin-auth.json").read_bytes() == admin_bytes
    assert not (tmp_path / "destination").exists()


def test_original_independent_dotdot_regression(tmp_path):
    """Run the exact retained independent oracle; only relocate its fixture root.

    Password-first adaptation: the pinned oracle's critical() snapshot includes
    the legacy bootstrap-token/bootstrap-auth.json files that fresh state used
    to contain. Current versions issue neither, so the wrapper's prepare_state
    shim leaves inert legacy stand-ins in place and the oracle's mechanics run
    unchanged; the pinned oracle file itself is never modified.
    """
    from hashlib import sha256
    import importlib.util
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / (
        "docs/web-control-centre/evidence/state-recreation-independent-hold-v1/test_independent.py")
    assert sha256(path.read_bytes()).hexdigest() == "4f25848d607b3a7a2e01c5ea40e77710ea0163a05c8ba0d0ae061e60c29d09ab"
    spec = importlib.util.spec_from_file_location("retained_recovery_witness", path)
    witness = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(witness)
    witness.ROOT = tmp_path

    real_prepare = witness.prepare_state

    def prepare_with_legacy_inert_files(directory, **kwargs):
        state = real_prepare(directory, **kwargs)
        # Older versions issued these capability files on fresh state; current
        # versions never write them. Leave synthetic inert stand-ins so the
        # oracle's unchanged critical() snapshot still exercises them.
        state.token_path.write_bytes(b"synthetic inert legacy token\n")
        state.auth_path.write_bytes(b"{}\n")
        return state

    witness.prepare_state = prepare_with_legacy_inert_files
    witness.test_dotdot_alias_into_source_must_refuse_before_mutation()


@pytest.mark.parametrize("kind", ["outside_destination", "source"])
def test_parent_traversal_paths_refused_before_native_lock(tmp_path, kind):
    source = prepare_state(tmp_path / "source")
    (tmp_path / "detour").mkdir()
    origin = source.directory if kind == "outside_destination" else tmp_path / "detour" / ".." / "source"
    destination = tmp_path / "detour" / ".." / "destination" if kind == "outside_destination" else tmp_path / "destination"
    before = bytes_of(source)
    with pytest.raises(BootstrapError, match="parent traversal"):
        recovery.recreate_state(origin, destination)
    assert bytes_of(source) == before
    assert not (source.directory / ".management.lock").exists()
    assert not destination.exists()
