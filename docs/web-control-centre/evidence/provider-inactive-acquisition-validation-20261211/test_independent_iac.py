"""Discriminating consumed IAC controls; owned temporary data, no network."""
import asyncio
from dataclasses import replace
import hashlib
import json
import stat

import pytest

from nexus.management.provider_setup import SampleResult
from nexus.providers import acquisition as module
from tests.test_provider_inactive_acquisition import (
    PROFILE, READY, ROUTE, fixture, operation, row, stage, verify, zip_bytes,
)


def test_exact_128k_sample_uses_exact_expected_bytes_and_full_membership(tmp_path):
    state, source, acq, transport, _, setup, browser = fixture(tmp_path)
    raw = PROFILE + b"#" + b"x" * (131072 - len(PROFILE) - 1)
    assert len(raw) == 131072
    profile_hash = hashlib.sha256(raw).hexdigest()
    manifest = json.loads((source / "sample/manifest.json").read_bytes())
    manifest["profiles"][0]["sha256"] = profile_hash
    manifest_raw = (json.dumps(manifest, indent=3) + "\n").encode()
    manifest_hash = hashlib.sha256(manifest_raw).hexdigest()
    assert manifest_hash != hashlib.sha256(json.dumps(
        manifest, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    index = json.loads((source / "index.json").read_bytes())
    index["providers"][0]["manifest_sha256"] = manifest_hash
    entries = []
    for path in source.rglob("*"):
        if path.is_file():
            name = path.relative_to(source).as_posix()
            data = (manifest_raw if name == "sample/manifest.json" else
                    json.dumps(index).encode() if name == "index.json" else
                    raw if name == "sample/openvpn/Location/endpoint.ovpn" else path.read_bytes())
            entries.append((name, data, stat.S_IFREG))
    archive = zip_bytes(entries)
    transport.sample_data, transport.archive_data = raw, archive
    sample = replace(
        acq.release.sample, manifest_sha256=manifest_hash,
        profile_sha256=profile_hash, profile_bytes=len(raw),
    )
    acq.release = replace(
        acq.release, sample=sample, manifest_sha256=manifest_hash,
        archive_sha256=hashlib.sha256(archive).hexdigest(), archive_bytes=len(archive),
    )
    verified_sizes = []

    async def verifier(context):
        assert context.profile == raw  # Exact independent reference, not truncated/prefix.
        verified_sizes.append(len(context.profile))
        assert [kind for kind, _ in transport.calls] == ["sample"]
        return SampleResult(context.attempt_id, "success", True)

    setup.verifier = verifier

    async def scenario():
        revision = await verify(browser, state)
        assert verified_sizes == [131072] and not acq.plan.destination.exists()
        value = json.loads((await operation(browser, "complete", revision)).text)
        assert row(value)["phase"] == "candidate_ready"
        assert [kind for kind, _ in transport.calls] == ["sample", "full"]
        assert transport.calls[0][1] == transport.calls[1][1]
        assert (acq.plan.destination / "library/sample/openvpn/Location/endpoint.ovpn").read_bytes() == raw
        assert module.read_candidate(acq.plan.destination, acq.release)["manifest_sha256"] == manifest_hash
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_success_returned_at_original_draft_deadline_cannot_create_proof(tmp_path):
    state, _, acq, transport, now, setup, browser = fixture(tmp_path)
    observed = []

    async def verifier(context):
        draft = next(iter(setup._drafts.values()))
        now[0] = draft.created + setup.DRAFT_SECONDS
        observed.append(now[0])
        return SampleResult(context.attempt_id, "success", True)

    setup.verifier = verifier

    async def scenario():
        revision = await stage(browser, state)
        value = json.loads((await operation(browser, "sample", revision, consent=True)).text)
        assert observed and setup._acquisition_proofs == {}
        assert not row(value)["can_complete"] and not row(value)["credentials_staged"]
        assert not acq.plan.destination.exists()
        assert [kind for kind, _ in transport.calls] == ["sample"]
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_original_proof_cutoff_still_applies_during_final_readiness(tmp_path, monkeypatch):
    state, _, acq, transport, now, setup, browser = fixture(tmp_path)
    check, write = module._reader_check, module._json_write
    reader_calls, ready_writes, cutoff = [], [], []

    def checked(*args):
        result = check(*args)
        reader_calls.append(True)
        if len(reader_calls) == 2:  # publication's real final readback
            now[0] = cutoff[0]
        return result

    def recorded_write(path, value):
        if path.name == READY:
            ready_writes.append(True)
        return write(path, value)

    monkeypatch.setattr(module, "_reader_check", checked)
    monkeypatch.setattr(module, "_json_write", recorded_write)

    async def scenario():
        revision = await verify(browser, state)
        proof = next(iter(setup._acquisition_proofs.values()))
        cutoff.append(proof.proof_deadline)
        assert proof.proof_deadline <= proof.draft_deadline
        now[0] = cutoff[0] - 1
        value = json.loads((await operation(browser, "complete", revision)).text)
        assert len(reader_calls) == 2
        assert ready_writes == [] and not (acq.plan.destination / READY).exists()
        assert row(value)["phase"] == "candidate_rejected"
        assert [kind for kind, _ in transport.calls] == ["sample", "full"]
        assert all(not draft.username and not draft.password for draft in setup._drafts.values())
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_configured_other_provider_does_not_authorize_sample_transport(tmp_path):
    state, _, acq, transport, _, setup, browser = fixture(tmp_path, intent="configured_update")
    setup.accounts.save(
        expected_revision=setup.accounts.snapshot()["configuration_revision"],
        endpoint_ids=["Other:fixture"], username="other-fixture", password="other-fixture",
        provider_binding=dict(provider_id="other", library_version="2026.12.06.1",
                              manifest_sha256="d" * 64),
    )

    async def scenario():
        await browser.login(state)
        before = state.config_path.read_bytes()
        response = await operation(
            browser, "credentials", "none",
            username="requested-fixture", password="requested-fixture",
        )
        assert response.status in {400, 409, 503}
        assert transport.calls == [] and not acq.plan.destination.exists()
        assert state.config_path.read_bytes() == before
        await browser.app.cleanup()

    asyncio.run(scenario())


def test_ready_marker_without_profile_cannot_reconcile_ready_or_activate(tmp_path):
    state, _, acq, transport, _, setup, browser = fixture(tmp_path)
    old_reader = setup.library

    async def scenario():
        revision = await verify(browser, state)
        before = state.config_path.read_bytes(), state.key_path.read_bytes()
        value = json.loads((await operation(browser, "complete", revision)).text)
        assert value["candidate"]["state"] == "ready"
        assert (acq.plan.destination / READY).exists()
        (acq.plan.destination / "library/sample/openvpn/Location/endpoint.ovpn").unlink()
        value = json.loads((await browser.request("GET", ROUTE)).text)
        assert value["candidate"]["state"] == "unconfirmed"
        assert setup.library is old_reader
        assert value["runtime_applied"] is False and value["profiles_imported"] is False
        assert value["accounts_changed"] is False
        assert (state.config_path.read_bytes(), state.key_path.read_bytes()) == before
        assert [kind for kind, _ in transport.calls] == ["sample", "full"]
        browser.control.act.assert_not_called()
        await browser.app.cleanup()

    asyncio.run(scenario())
