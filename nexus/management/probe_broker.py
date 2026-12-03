"""Opt-in least-authority probe RPC, NOT a general privileged control socket.

No bootstrap imports this module. Deployment, socket activation/permissions and
Linux qualification require separate authority. The helper's configured stores,
driver and independent permission callback are never supplied by a request.
"""
from __future__ import annotations

import asyncio
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import re
import secrets
import time

from .qualification import ProbeCleanup, ProbeObservation, ProbeTarget
from .service_control import ManagedServiceControl, ServiceIntent
from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry


class ProbeBrokerError(RuntimeError):
    """Fixed public failure; no remote text or private state is forwarded."""


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def _text(value):
    return isinstance(value, str) and 0 < len(value) <= 1024 and value.isprintable()


def _target(data):
    """Strict structural decode. This is identification, never authorization."""
    if (type(data) is not dict or set(data) != {
            "intent", "endpoint_id", "profile_fingerprint", "account_revision",
            "environment_revision", "started_at"}):
        raise ValueError
    intent = data["intent"]
    if (type(intent) is not dict or set(intent) != {
            "service_id", "configuration_revision", "desired_revision", "port", "endpoint_ids", "region"}
            or not all(_text(intent[k]) for k in ("service_id", "configuration_revision", "region"))
            or type(intent["desired_revision"]) is not int or intent["desired_revision"] < 1
            or type(intent["port"]) is not int or not 1 <= intent["port"] <= 65535
            or type(intent["endpoint_ids"]) is not list or not 0 < len(intent["endpoint_ids"]) <= 128
            or not all(_text(e) for e in intent["endpoint_ids"])
            or len(set(intent["endpoint_ids"])) != len(intent["endpoint_ids"])
            or not all(_text(data[k]) for k in (
                "endpoint_id", "profile_fingerprint", "account_revision", "environment_revision"))
            or data["endpoint_id"] not in intent["endpoint_ids"] or not _finite(data["started_at"])):
        raise ValueError
    return ProbeTarget(ServiceIntent(**(intent | {"endpoint_ids": tuple(intent["endpoint_ids"])})),
                       **{k: v for k, v in data.items() if k != "intent"})


def _request(value):
    if (type(value) is not dict or type(value.get("version")) is not int or value["version"] != 1
            or not isinstance(value.get("ticket"), str)
            or not re.fullmatch(r"[0-9a-f]{48}", value["ticket"])):
        raise ValueError
    operation = value.get("operation")
    keys = {"version", "ticket", "operation"}
    if operation == "open":
        keys.add("target")
        _target(value.get("target"))
    elif operation == "check":
        keys.add("check")
        if value.get("check") not in ("authentication", "tunnel", "dns", "traffic"):
            raise ValueError
    elif operation != "cleanup":
        raise ValueError
    if set(value) != keys:
        raise ValueError
    return value


class ProbeBroker:
    """One dedicated helper/driver, independently authorized, one resource owner.

    Completed cleanup receipts are retained, not evicted into false success.
    At the bounded receipt capacity new opens are denied. Unknown tickets,
    including tickets from a prior helper process, can NEVER attest cleanup.
    """

    def __init__(self, accounts, profiles_path, driver, *, management_uid,
                 environment_revision, authorization_provider=None, clock=time.time,
                 max_receipts=256, custody=None):
        if type(management_uid) is not int or management_uid <= 0:
            raise ValueError("One non-root management UID is required")
        if not _text(environment_revision):
            raise ValueError("A trusted environment revision is required")
        if type(max_receipts) is not int or not 1 <= max_receipts <= 1024:
            raise ValueError("A bounded cleanup receipt capacity is required")
        self.accounts, self.store = accounts, accounts.store
        self.profiles_path, self.driver = Path(profiles_path).absolute(), driver
        self.management_uid, self.environment_revision = management_uid, environment_revision
        self.authorization_provider, self.clock = authorization_provider, clock
        self.max_receipts = max_receipts
        self.custody = custody  # Trusted supervisor hook; never a request field.
        self._ticket = self._target = self._session = self._operation = None
        self._receipts = set()
        self._sequence = 0
        self._open_attempted = False
        self._admitted = False

    def _guard(self, target):
        now = self.clock()
        if (not _finite(now) or not now - 300 <= target.started_at <= now
                or target.environment_revision != self.environment_revision
                or not callable(self.authorization_provider)
                or self.authorization_provider(self.management_uid, target) is not True
                or self.driver.scope != "live" or self.driver.isolated is not True):
            raise ValueError
        if self.custody is not None and self.custody.authorized() is not True:
            raise ValueError
        desired = self.store.snapshot()
        if ManagedServiceControl._intent(desired, target.intent.service_id) != target.intent:
            raise ValueError
        content, document = self.store._read()
        if (hashlib.sha256(content).hexdigest() != target.intent.configuration_revision
                or document.get("dry_run") is not False):
            raise ValueError
        account = self.accounts.snapshot()
        if (account["state"] != "managed"
                or account["configuration_revision"] != target.intent.configuration_revision
                or account["account_revision"] != target.account_revision):
            raise ValueError
        records = ProfileInventory(VPNRegistry(regions_dir=self.profiles_path, dry_run=True),
                                   allow_managed_auth=True).snapshot()
        record = next(r for r in records if r.endpoint_id == target.endpoint_id)
        if record.status != "static_valid" or record.evidence_sha256 != target.profile_fingerprint:
            raise ValueError

    async def dispatch(self, peer_uid, value):
        """peer_uid MUST originate from kernel SO_PEERCRED, never message data."""
        ticket = value.get("ticket") if type(value) is dict else None
        response = {"version": 1, "ticket": ticket if isinstance(ticket, str) else "", "result": "denied"}
        try:
            if type(peer_uid) is not int or peer_uid != self.management_uid:
                return response
            request = _request(value)
            if self.custody is not None and self.custody.admit(request) is not True:
                return response | {"result": "held"}
            if self._operation is not None and not self._operation.done():
                return response | {"result": "held"}
            # No await between admission and recording the operation task.
            self._operation = asyncio.create_task(self._operate(request))
            return await asyncio.shield(self._operation)
        except asyncio.CancelledError:
            raise  # The owned operation continues; disconnect is NOT cleanup.
        except Exception:
            return response

    async def _operate(self, request):
        ticket, operation = request["ticket"], request["operation"]
        response = {"version": 1, "ticket": ticket, "result": "denied"}
        try:
            if operation == "cleanup" and ticket in self._receipts:
                return response | {"result": "cleaned", "complete": True}
            if operation == "open":
                if self._ticket is not None or ticket in self._receipts or len(self._receipts) >= self.max_receipts:
                    return response
                target = _target(request["target"])
                # Establish recovery identity before validation or invoking code.
                self._ticket, self._target = ticket, target
                self._open_attempted = False
                self._admitted = False
                self._guard(target)
                credentials = self.accounts.load_credentials(
                    expected_revision=target.intent.configuration_revision).list_credentials()
                secret = credentials[target.endpoint_id]  # No prefix/wildcard fallback.
                self._guard(target)
                if self.custody is not None:
                    await self.custody.begin(ticket, target)
                    self._guard(target)
                self._open_attempted = True
                session = await self.driver.open(target, (secret.username, secret.password))
                if (not callable(getattr(session, "check", None))
                        or not callable(getattr(session, "close", None))):
                    raise ValueError
                self._session = session
                self._guard(target)
                self._sequence = 0
                self._admitted = True
                return response | {"result": "opened"}
            if ticket != self._ticket:
                return response
            if operation == "cleanup":
                cleanup = (ProbeCleanup(self._target, True) if not self._open_attempted
                           else await self._session.close() if self._session is not None
                           else await self.driver.abort(self._target))
                if type(cleanup) is not ProbeCleanup or cleanup.target is not self._target or cleanup.complete is not True:
                    return response | {"result": "held"}
                if self.custody is not None:
                    await self.custody.cleaned(ticket, self._target)
                self._receipts.add(ticket)
                self._ticket = self._target = self._session = None
                self._admitted = False
                return response | {"result": "cleaned", "complete": True}
            order = ("authentication", "tunnel", "dns", "traffic")
            if (not self._admitted or self._session is None or self._sequence >= 4
                    or request["check"] != order[self._sequence]):
                return response
            self._guard(self._target)
            observation = await self._session.check(request["check"])
            self._guard(self._target)
            if (type(observation) is not ProbeObservation or observation.target is not self._target
                    or observation.check != request["check"] or observation.passed is not True
                    or observation.route_bound is not True or observation.scope != "live"
                    or not _finite(observation.checked_at)
                    or not self._target.started_at <= observation.checked_at <= self.clock()):
                raise ValueError
            self._sequence += 1
            return response | {"result": "observed", "check": observation.check,
                               "checked_at": observation.checked_at}
        except asyncio.CancelledError:
            if ticket == self._ticket and operation != "cleanup":
                self._admitted = False
            raise  # No success; retained target/session still require cleanup.
        except Exception:
            if ticket == self._ticket and operation != "cleanup":
                self._admitted = False
            return response


class BrokerProbe:
    """Unprivileged acquisition adapter; the transport must authenticate root.

    No credential, path, command, isolation or permission field crosses this
    boundary. Credentials supplied by the acquisition interface stay local.
    """
    scope = "live"
    isolated = True

    def __init__(self, transport):
        if not callable(getattr(transport, "call", None)):
            raise TypeError("A trusted authenticated broker transport is required")
        self.transport = transport
        self._target = self._ticket = self._session = None
        self._pending = set()

    async def _call(self, operation, **fields):
        if any(not task.done() for task in self._pending):
            raise ProbeBrokerError("probe_broker_request_busy")
        task = asyncio.create_task(self.transport.call(
            {"version": 1, "operation": operation, "ticket": self._ticket, **fields}))
        self._pending.add(task)
        def done(completed):
            self._pending.discard(completed)
            if not completed.cancelled():
                completed.exception()
        task.add_done_callback(done)
        response = await asyncio.shield(task)
        if (type(response) is not dict or type(response.get("version")) is not int
                or response["version"] != 1 or response.get("ticket") != self._ticket):
            raise ProbeBrokerError("probe_broker_response_rejected")
        return response

    async def open(self, target, credentials):
        if self._target is not None:
            raise ProbeBrokerError("probe_broker_cleanup_required")
        if type(target) is not ProbeTarget:
            raise ProbeBrokerError("probe_broker_target_rejected")
        encoded = json.loads(json.dumps(asdict(target)))
        if _target(encoded) != target:
            raise ProbeBrokerError("probe_broker_target_rejected")
        self._target, self._ticket = target, secrets.token_hex(24)
        self._session = _BrokerSession(self)
        reply = await self._call("open", target=encoded)
        if reply != {"version": 1, "ticket": self._ticket, "result": "opened"}:
            raise ProbeBrokerError("probe_broker_open_rejected")
        return self._session

    async def abort(self, target):
        if target is not self._target or self._session is None:
            return ProbeCleanup(target)
        return await self._session.close()


class _BrokerSession:
    def __init__(self, owner):
        self.owner, self.target = owner, owner._target
        self.sequence = 0
        self.closed = False

    async def check(self, check):
        if self.closed or self.sequence >= 4 or check != ("authentication", "tunnel", "dns", "traffic")[self.sequence]:
            raise ProbeBrokerError("probe_broker_check_rejected")
        reply = await self.owner._call("check", check=check)
        if (set(reply) != {"version", "ticket", "result", "check", "checked_at"}
                or reply["result"] != "observed" or reply["check"] != check
                or not _finite(reply["checked_at"])):
            raise ProbeBrokerError("probe_broker_observation_rejected")
        self.sequence += 1
        return ProbeObservation(self.target, check, True, reply["checked_at"], True, "live")

    async def close(self):
        if self.closed:
            return ProbeCleanup(self.target, True)
        if any(not task.done() for task in self.owner._pending):
            return ProbeCleanup(self.target)
        reply = await self.owner._call("cleanup")
        if (set(reply) != {"version", "ticket", "result", "complete"}
                or reply["result"] != "cleaned" or reply["complete"] is not True):
            return ProbeCleanup(self.target)
        self.closed = True
        self.owner._target = self.owner._ticket = self.owner._session = None
        return ProbeCleanup(self.target, True)
