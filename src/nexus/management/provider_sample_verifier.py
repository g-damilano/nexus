"""Source-only provider SampleContext verifier for pre-provisioned netns.

Runs one provider OpenVPN sample inside an ALREADY provisioned, dedicated
``nexus-probe-*`` network namespace through the canonical ConnectionExecutor,
returning a provider_setup.SampleResult. This module never creates networks,
grants permission, installs into the default bootstrap, or touches live
services; installed Linux execution remains unqualified until an explicitly
authorized isolated-platform replay.

Settled coordinator decisions (provider-sample-runner-contract-20261214.md):

- D1: dedicated pre-provisioned netns; flock exclusivity on the netns inode;
  empty-PID precondition; baseline/post identity + link/address/route/rule
  equality; no add/delete/vhost/host-route mutation anywhere.
- D2: namespace device/inode plus observed ``boot_id`` bind the target; the
  child verifies its own namespace identity AND that its parent is outside it.
- D3: REQUIRED explicit finite execution and cleanup budgets (0 < value <= 120,
  finite, monotonic deadlines). On incomplete cleanup the task/lock/workspace
  are retained in quarantine; cleanup runs even after authorization expiry and
  never yields a success proof.
"""
from __future__ import annotations

import asyncio
from contextlib import chdir
from dataclasses import dataclass
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import re
import secrets
import signal
import stat
import sys
import tempfile
import time

from ..providers.public_data import public_profile

from .namespace_probe import ProbeDestination
from .namespace_worker import _dns, _interface, _isolated, _traffic
from .provider_setup import SampleContext, SampleResult

# Directive first-tokens that execute code or alter routing inside OpenVPN.
_PROFILE_DENY = frozenset({
    "script-security", "up", "down", "plugin", "management-query-passwords",
    "management-forget-disconnect",
})

_MAX_BUDGET = 120.0
_PERMIT_WINDOW = 300.0

# SIGKILL is POSIX-only; the owned-group kill is Linux behavior, but the seam
# must stay importable/testable on hosts without signal.SIGKILL.
_KILL_SIGNAL = getattr(signal, "SIGKILL", 9)

_wall_clock = time.time


class ProviderSampleVerifierError(Exception):
    """Fixed public failure; never carries worker output or credential bytes."""


@dataclass(frozen=True)
class SampleTarget:
    """Provider target digest bound to the OBSERVED namespace environment.

    Fabricates no ServiceIntent. Every field is either supplied by the caller
    context or observed from the host environment (D2). Permit binding uses
    object identity, so the trusted provider must return the exact target it
    was handed.
    """

    provider_id: str
    library_version: str
    configuration_revision: str
    attempt_id: str
    profile_sha256: str
    namespace_identity: tuple[int, int]
    boot_id: str


@dataclass(frozen=True)
class SamplePermit:
    """Trusted Python permission, freshly bound to this exact target object."""

    target: SampleTarget
    namespace_identity: tuple[int, int]
    boot_id: str
    expires_at: float
    authorized: bool = False


class ProviderSampleVerifier:
    """Callable verifier: ``await verifier(context) -> SampleResult``.

    No default construction: every privileged parameter is explicit and
    validated. Every phase re-checks ``context.authorized``/``cancelled`` and
    the permit window; once a child may exist, cleanup is unconditional.
    """

    def __init__(self, namespace, destination, *, permit_provider,
                 execution_timeout, cleanup_timeout, work_directory,
                 clock=time.monotonic):
        if not isinstance(namespace, str) or not re.fullmatch(r"nexus-probe-[a-z0-9-]{1,32}", namespace):
            raise ValueError("A dedicated nexus-probe namespace name is required")
        if type(destination) is not ProbeDestination:
            raise TypeError("A typed probe destination is required")
        if not callable(permit_provider):
            raise ValueError("A trusted permit provider is required")
        for name, value in (("execution_timeout", execution_timeout),
                            ("cleanup_timeout", cleanup_timeout)):
            if (type(value) not in (int, float) or not math.isfinite(value)
                    or not 0 < value <= _MAX_BUDGET):
                raise ValueError(f"A bounded {name} is required")
        if not callable(clock):
            raise ValueError("A monotonic clock is required")
        work = Path(work_directory)
        if not work.is_dir():
            raise ValueError("An existing supervisor-owned scratch parent is required")
        self.namespace = namespace
        self.destination = destination
        self._permit_provider = permit_provider
        self.execution_timeout = float(execution_timeout)
        self.cleanup_timeout = float(cleanup_timeout)
        self.work_directory = work
        self._clock = clock
        self._target = None
        self._quarantine = []
        self.spawn = None
        self._spawn_task = None
        self._inspections = set()
        # P3: the declared interval of the current phase and its ABSOLUTE
        # monotonic deadline. The deadline is latched once per phase; every
        # await recomputes the TOTAL remaining against it — never the full
        # interval re-copied per command or per await.
        self._phase_budget = self.execution_timeout
        self._phase_deadline = None

    # ------------------------------------------------------------------
    # Observed environment (D2)
    def _now_wall(self):
        return _wall_clock()

    def _namespace_identity(self):
        if sys.platform != "linux" or os.geteuid() != 0:
            raise ProviderSampleVerifierError("linux_privileged_probe_required")
        path = Path("/run/netns") / self.namespace
        info = path.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
                or info.st_mode & 0o022 or path.is_symlink()):
            raise ProviderSampleVerifierError("namespace_identity_rejected")
        identity = (info.st_dev, info.st_ino)
        host = os.stat("/proc/self/ns/net")
        if identity == (host.st_dev, host.st_ino):
            raise ProviderSampleVerifierError("host_namespace_rejected")
        return identity

    def _boot_identity(self):
        if sys.platform != "linux":
            raise ProviderSampleVerifierError("linux_privileged_probe_required")
        try:
            raw = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        except OSError:
            raise ProviderSampleVerifierError("boot_identity_unavailable") from None
        if not re.fullmatch(r"[0-9a-f]{32}", raw):
            raise ProviderSampleVerifierError("boot_identity_unavailable")
        return raw

    def _lock_namespace(self, identity):
        """D1 exclusivity: flock the mounted namespace inode itself."""
        import fcntl
        fd = os.open("/run/netns/" + self.namespace, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(fd)
            if (info.st_dev, info.st_ino) != identity:
                raise ProviderSampleVerifierError("namespace_identity_changed")
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BaseException:
            os.close(fd)
            raise
        return fd

    @staticmethod
    def _release_lock(fd):
        if fd is None:
            return
        try:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_UN)
        except Exception:
            pass
        try:
            os.close(fd)
        except OSError:
            pass

    # ------------------------------------------------------------------
    # Phase deadlines (P3): one absolute monotonic deadline per phase
    def _phase_remaining(self):
        """TOTAL monotonic remaining of the current phase, computed NOW.

        The deadline is latched once per phase (admission/execution vs the
        independent cleanup phase). A directly invoked snapshot seam without
        a started phase latches the declared budget once, so even a hand-set
        budget can never be re-copied as a fresh full interval per command.
        """
        if self._phase_deadline is None:
            self._phase_deadline = self._clock() + self._phase_budget
        return self._phase_deadline - self._clock()

    # ------------------------------------------------------------------
    # Read-only namespace inspection (D1); never add/delete/host routes
    async def _command(self, args, timeout):
        # Precedent (namespace_probe._inspect): the whole inspection, including
        # spawn, is shielded into tracked state, so a cancel mid-spawn never
        # orphans the ip process; the tracked task kills its own child.
        async def inspect():
            process = await asyncio.create_subprocess_exec(
                "/usr/sbin/ip", *args, stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.DEVNULL, limit=65536)
            try:
                async def read():
                    output = bytearray()
                    while len(output) <= 65536:
                        block = await process.stdout.read(min(8192, 65537 - len(output)))
                        if not block:
                            break
                        output.extend(block)
                    return bytes(output)
                output = await asyncio.wait_for(read(), timeout)
                if len(output) > 65536:
                    raise ProviderSampleVerifierError("namespace_inspection_failed")
                await asyncio.wait_for(process.wait(), timeout)
                if process.returncode != 0:
                    raise ProviderSampleVerifierError("namespace_inspection_failed")
                return output
            finally:
                if process.returncode is None:
                    process.kill()
                    await process.wait()

        task = asyncio.create_task(inspect())
        self._inspections.add(task)
        try:
            # P3: the caller's wait is bounded by the phase's TOTAL remaining
            # time, but the shielded task is NEVER abandoned on timeout or
            # cancel: it stays owned in _inspections and its own finally
            # terminates the late child. Cleanup refuses to grant while the
            # task is unresolved.
            return await asyncio.wait_for(asyncio.shield(task), timeout)
        finally:
            # Completed tasks remain until cleanup; retrieving errors prevents
            # unhandled-task diagnostics from disclosing subprocess details.
            if task.done() and not task.cancelled():
                task.exception()

    async def _snapshot(self):
        # P3: each command receives the TOTAL monotonic remaining of the
        # CURRENT phase, recomputed now per command against the latched
        # absolute deadline — execution_timeout while admitting/running, and
        # an independent cleanup_timeout once the cleanup proof begins. A
        # phase whose deadline has passed refuses before another command.
        result = []
        remaining = self._phase_remaining()
        if remaining <= 0:
            raise ProviderSampleVerifierError("sample_phase_timeout")
        pids = await self._command(("netns", "pids", self.namespace),
                                   remaining)
        if pids.strip():
            raise ProviderSampleVerifierError("namespace_not_empty")
        for command in (("link", "show"), ("address", "show"),
                        ("-4", "route", "show", "table", "all"),
                        ("-6", "route", "show", "table", "all"),
                        ("-4", "rule", "show"), ("-6", "rule", "show")):
            remaining = self._phase_remaining()
            if remaining <= 0:
                raise ProviderSampleVerifierError("sample_phase_timeout")
            raw = await self._command(("-n", self.namespace, "-j", *command),
                                      remaining)
            result.append(json.loads(raw))
        return result

    # ------------------------------------------------------------------
    # Admission guards
    def _check_context(self, context):
        """Context STRUCTURE, identity, credential format, cancellation and
        authorization — all fixed exceptions, checked before any profile
        classification. The profile TYPE is context; profile ADMISSIBILITY is
        classified separately in ``_profile_admissible``."""
        if type(context) is not SampleContext:
            raise ProviderSampleVerifierError("sample_context_rejected")
        for value in (context.provider_id, context.library_version,
                      context.configuration_revision, context.attempt_id,
                      context.username):
            if (not isinstance(value, str) or not value or len(value) > 4096
                    or any(ord(c) < 33 for c in value)):
                raise ProviderSampleVerifierError("sample_context_rejected")
        password = context.password
        if (not isinstance(password, str) or not password or len(password) > 4096
                or any(c in password for c in ("\r", "\n", "\0"))):
            raise ProviderSampleVerifierError("sample_credentials_rejected")
        if not isinstance(context.profile, bytes):
            raise ProviderSampleVerifierError("sample_profile_rejected")
        if not isinstance(context.cancelled, asyncio.Event):
            raise ProviderSampleVerifierError("sample_context_rejected")
        if context.cancelled.is_set():
            raise ProviderSampleVerifierError("sample_cancelled")
        if not callable(context.authorized) or context.authorized() is not True:
            raise ProviderSampleVerifierError("sample_not_authorized")

    def _profile_admissible(self, profile):
        """Public-data ADMISSIBILITY only — never context or authorization.

        With a valid, authorized context, ANY failure here means the profile
        is a REJECTED public-data candidate: it classifies unsupported_profile
        before any namespace observation, lock, workspace or spawn, so nothing
        is allocated and no global cleanup hold is needed. It never relabels a
        context/credential rejection, never weakens the child's own
        ``public_profile`` safety gate, and an admissible profile still has to
        pass every execution check — success is never implied here.
        """
        if not profile or len(profile) > 128 * 1024:
            return False
        if b"\0" in profile or b"PRIVATE KEY" in profile:
            return False
        try:
            text = profile.decode("utf-8")
        except UnicodeDecodeError:
            return False
        for line in text.splitlines():
            stripped = line.strip()
            if not stripped or stripped[0] in "#;":
                continue
            if stripped.split()[0].lower() in _PROFILE_DENY:
                return False
        try:
            public_profile(profile)
        except ValueError:
            return False
        return True

    def _authorize(self, target):
        permit = self._permit_provider(target)
        now = self._now_wall()
        if (type(permit) is not SamplePermit or permit.target is not target
                or permit.authorized is not True
                or type(permit.namespace_identity) is not tuple
                or permit.namespace_identity != self._observed_identity
                or permit.boot_id != self._observed_boot_id
                or type(permit.expires_at) not in (int, float)
                or not math.isfinite(permit.expires_at)
                or type(now) not in (int, float) or not math.isfinite(now)
                or not now < permit.expires_at <= now + _PERMIT_WINDOW):
            raise ProviderSampleVerifierError("sample_permit_rejected")
        return permit

    def _phase_guard(self, context, permit, deadline):
        # Checked before AND after every privileged exchange (D3).
        if self._clock() >= deadline:
            raise ProviderSampleVerifierError("sample_execution_timeout")
        if context.cancelled.is_set():
            raise ProviderSampleVerifierError("sample_cancelled")
        if not callable(context.authorized) or context.authorized() is not True:
            raise ProviderSampleVerifierError("sample_not_authorized")
        now = self._now_wall()
        if (type(permit.expires_at) not in (int, float)
                or not math.isfinite(permit.expires_at)
                or type(now) not in (int, float) or not math.isfinite(now)
                or not now < permit.expires_at <= now + _PERMIT_WINDOW):
            raise ProviderSampleVerifierError("sample_permit_expired")

    # ------------------------------------------------------------------
    # Child custody (private child entrypoint lives in this module)
    async def _spawn(self, session, work_dir):
        # Precedent (namespace_probe._NamespaceSession.start): the creation is
        # shielded into tracked state referenced by BOTH the verifier and the
        # session, so cancellation while the spawn is pending retains custody
        # and retry_cleanup can still resolve and kill the late child (P1).
        task = asyncio.create_task(asyncio.create_subprocess_exec(
            "/usr/sbin/ip", "netns", "exec", self.namespace,
            sys.executable, "-I", "-m", "nexus.management.provider_sample_verifier",
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.DEVNULL, limit=16384, start_new_session=True,
            env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8",
                 "TMPDIR": work_dir}))
        self._spawn_task = task
        session.spawn_task = task
        # P3: the wait is bounded by the execution phase's TOTAL remaining
        # time. On timeout or cancel the creation task is NOT abandoned: the
        # shield keeps it alive and referenced by the session, so
        # retry_cleanup can still resolve and kill the late child (P1).
        remaining = self._phase_remaining()
        if remaining <= 0:
            raise ProviderSampleVerifierError("sample_phase_timeout")
        try:
            return await asyncio.wait_for(asyncio.shield(task), remaining)
        finally:
            if task.done() and not task.cancelled():
                task.exception()

    async def _exchange(self, process, payload, timeout):
        if process is None or process.returncode is not None:
            raise ProviderSampleVerifierError("sample_worker_unavailable")

        async def whole():
            process.stdin.write(json.dumps(payload).encode() + b"\n")
            # P3: drain is INSIDE the bounded exchange — the whole
            # write/drain/read shares the one TOTAL remaining budget, so a
            # stalled drain can never outlive the phase deadline.
            await process.stdin.drain()
            raw = await process.stdout.readline()
            if len(raw) > 16384:
                raise ProviderSampleVerifierError("sample_worker_rejected")
            return json.loads(raw)

        return await asyncio.wait_for(whole(), timeout)

    async def _terminate_owned(self, process, budget):
        # Owned process-group termination only; never unknown PIDs.
        if process is None:
            return True
        if process.returncode is None:
            try:
                os.killpg(process.pid, _KILL_SIGNAL)
            except (OSError, AttributeError):
                # AttributeError only where killpg does not exist (non-Linux).
                pass
        try:
            await asyncio.wait_for(process.wait(), budget)
        except Exception:
            return process.returncode is not None
        return process.returncode is not None

    # ------------------------------------------------------------------
    # Full cleanup proof (D1/D3)
    async def _cleanup_proof(self, session, context, permit, deadline):
        # P3: cleanup runs under its OWN independent TOTAL budget: one
        # absolute deadline covering termination + inspection + FS proof, and
        # even after execution expiry, cancellation or permit expiry (D3) no
        # execution-phase guard may block the proof. The remaining is
        # recomputed now at every await; it is never re-opened as a fresh
        # full budget mid-phase. An incomplete proof never yields success;
        # the caller retains custody on False.
        cleanup_deadline = self._clock() + self.cleanup_timeout
        self._phase_budget = self.cleanup_timeout
        self._phase_deadline = cleanup_deadline
        if not await self._terminate_owned(session.process,
                                           self._phase_remaining()):
            return False
        # P3: an owned inspection task left unresolved by an expired command
        # wait blocks the grant; the session stays held instead.
        if any(not task.done() for task in self._inspections):
            return False
        try:
            if self._clock() >= cleanup_deadline:
                return False
            current = await self._snapshot()
            if self._clock() >= cleanup_deadline:
                return False
            if self._namespace_identity() != session.identity:
                return False
            if self._boot_identity() != session.boot_id:
                return False
            if current != session.baseline:
                return False
        except Exception:
            return False
        # P4: the workspace is removed BEFORE the lock is released. On a
        # workspace failure the lock stays held and the fd reference survives
        # so retry_cleanup finishes the job with exactly one close.
        try:
            if session.work is not None:
                session.work.cleanup()
        except OSError:
            return False
        self._release_lock(session.lock_fd)
        session.lock_fd = None
        self._target = None
        self._spawn_task = None
        return True

    def _authority_intact(self, context, permit):
        """P5: cancellation / authorization / permit window, checked NOW.

        Used for the post-cleanup recheck before a success grant. Cleanup
        itself stays auth-free by design; this only decides whether a
        COMPLETED proof may still be granted.
        """
        if context.cancelled.is_set():
            return False
        if not callable(context.authorized) or context.authorized() is not True:
            return False
        now = self._now_wall()
        return (type(permit.expires_at) in (int, float)
                and math.isfinite(permit.expires_at)
                and type(now) in (int, float) and math.isfinite(now)
                and now < permit.expires_at <= now + _PERMIT_WINDOW)

    def _hold(self, session, reason):
        # Retain lock, workspace and process custody; never kill unknowns.
        # Idempotent: the same session is only ever held once.
        if any(entry["session"] is session for entry in self._quarantine):
            return
        self._quarantine.append({"session": session, "reason": reason})

    async def _resolve_spawn(self, session, budget):
        """Resolve a retained pending spawn into process custody (P1).

        Returns True once custody is resolved — either the late child exists
        or the creation failed (no child, nothing started). Returns False
        while the creation is still pending beyond the cleanup budget; the
        shielded task keeps running and remains referenced by the session.
        P3: the wait is bounded by the CURRENT phase's TOTAL remaining, never
        a fresh full budget copied per call.
        """
        task = getattr(session, "spawn_task", None)
        if task is None:
            return True
        if not task.done():
            try:
                await asyncio.wait_for(asyncio.shield(task), budget)
            except Exception:
                return False
        try:
            session.process = task.result()
        except BaseException:
            # Creation failed: no child exists and nothing was started.
            session.process = None
        return True

    async def retry_cleanup(self):
        """Reconcile retained custody. NEVER yields a success proof."""
        if not self._quarantine:
            raise ProviderSampleVerifierError("sample_nothing_to_clean")
        session = self._quarantine[-1]["session"]
        # P3: ONE cleanup deadline for the whole retry attempt — pending
        # creation resolve, termination and the proof snapshot share the same
        # absolute deadline, and the remaining is recomputed now at every
        # await. Expiry mid-phase leaves the session held (references and
        # workspace survive) and never opens a second full budget inside one
        # attempt. A later EXPLICIT retry may latch a new cleanup deadline,
        # but this path never records a success proof.
        self._phase_budget = self.cleanup_timeout
        self._phase_deadline = self._clock() + self.cleanup_timeout
        if not await self._resolve_spawn(session, self._phase_remaining()):
            return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
        if self._phase_remaining() <= 0:
            return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
        if not await self._terminate_owned(session.process,
                                           self._phase_remaining()):
            return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
        try:
            current = await self._snapshot()
            if self._namespace_identity() != session.identity:
                return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
            if self._boot_identity() != session.boot_id:
                return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
            if current != session.baseline:
                return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
        except Exception:
            return {"outcome": "cleanup_unconfirmed", "proof_recorded": False}
        # P4: workspace first; on failure the lock stays held and the fd ref
        # survives so the close happens exactly once, on a later retry.
        if session.work is not None:
            session.work.cleanup()
        self._release_lock(session.lock_fd)
        session.lock_fd = None
        self._quarantine.pop()
        self._target = None
        self._spawn_task = None
        return {"outcome": "cleaned", "proof_recorded": False}

    # ------------------------------------------------------------------
    # The verified sample run
    async def __call__(self, context):
        if self._target is not None or self._quarantine:
            raise ProviderSampleVerifierError("sample_cleanup_required")
        self._check_context(context)
        # P6 correction: with a valid context and authorization, EVERY profile
        # admissibility failure classifies unsupported_profile BEFORE any
        # namespace observation, lock, workspace or child — nothing is
        # allocated, so no cleanup hold is warranted. Context structure,
        # credential format, cancellation and authorization were already
        # checked above and are never relabeled. An unsupported result means
        # a REJECTED profile, never verified credentials or a valid profile.
        if not self._profile_admissible(context.profile):
            return SampleResult(context.attempt_id, "unsupported_profile", True)
        self._observed_identity = self._namespace_identity()
        self._observed_boot_id = self._boot_identity()
        target = SampleTarget(
            provider_id=context.provider_id,
            library_version=context.library_version,
            configuration_revision=context.configuration_revision,
            attempt_id=context.attempt_id,
            profile_sha256=sha256(context.profile).hexdigest(),
            namespace_identity=self._observed_identity,
            boot_id=self._observed_boot_id,
        )
        permit = self._authorize(target)
        self._target = target
        session = _Session(target, self._observed_identity, self._observed_boot_id,
                           secrets.token_hex(24))
        deadline = self._clock() + self.execution_timeout
        self._phase_budget = self.execution_timeout
        self._phase_deadline = deadline
        spawned = False
        cleanup_complete = False
        try:
            session.lock_fd = self._lock_namespace(session.identity)
            session.baseline = await self._snapshot()
            session.work = tempfile.TemporaryDirectory(prefix="nexus-sample-",
                                                   dir=self.work_directory)
            profile_path = Path(session.work.name) / "provider-sample.ovpn"
            profile_path.write_bytes(context.profile)
            profile_path.chmod(0o600)
            self._phase_guard(context, permit, deadline)
            process = await self._spawn(session, session.work.name)
            session.process = process
            spawned = True
            reply = await self._exchange(process, {
                "nonce": session.nonce,
                "boot_id": session.boot_id,
                "namespace_identity": list(session.identity),
                "profile_path": str(profile_path),
                "profile_sha256": target.profile_sha256,
                "endpoint_id": "provider-sample",
                "credentials": [context.username, context.password],
                "destination": vars(self.destination),
                "expires_at": permit.expires_at,
            }, deadline - self._clock())
            if (type(reply) is dict and set(reply) == {"nonce", "state"}
                    and reply["nonce"] == session.nonce
                    and reply["state"] == "auth_rejected"):
                # P6: the child observed a definitive AUTH_FAILED rejection.
                # Run the SAME unconditional cleanup proof, then recheck
                # authority/cancellation/permit SYNCHRONOUSLY before granting
                # the terminal negative. Failed cleanup retains custody; no
                # phantom quarantine and no second cleanup budget.
                if not await self._cleanup_proof(session, context, permit, deadline):
                    self._hold(session, "sample_cleanup_unconfirmed")
                    raise ProviderSampleVerifierError("sample_cleanup_unconfirmed")
                cleanup_complete = True
                if not self._authority_intact(context, permit):
                    raise ProviderSampleVerifierError("sample_result_revoked")
                return SampleResult(context.attempt_id, "credentials_rejected", True)
            if reply != {"nonce": session.nonce, "state": "ready"}:
                raise ProviderSampleVerifierError("sample_worker_rejected")
            for check in ("authentication", "tunnel", "dns", "traffic"):
                self._phase_guard(context, permit, deadline)
                reply = await self._exchange(
                    process, {"nonce": session.nonce, "check": check},
                    deadline - self._clock())
                self._phase_guard(context, permit, deadline)
                if (type(reply) is not dict or set(reply) != {"nonce", "check", "passed"}
                        or reply["nonce"] != session.nonce
                        or reply["check"] != check or reply["passed"] is not True):
                    raise ProviderSampleVerifierError("sample_check_failed")
            reply = await self._exchange(
                process, {"nonce": session.nonce, "close": True},
                deadline - self._clock())
            if reply != {"nonce": session.nonce, "state": "closed"}:
                raise ProviderSampleVerifierError("sample_worker_rejected")
            if not await self._cleanup_proof(session, context, permit, deadline):
                self._hold(session, "sample_cleanup_unconfirmed")
                raise ProviderSampleVerifierError("sample_cleanup_unconfirmed")
            # P5: cleanup is COMPLETE (child terminated, workspace removed,
            # lock released) — recheck cancellation / authorization / permit
            # window SYNCHRONOUSLY, with no await between the completed proof
            # and any grant. Revocation raises; it never re-kills, never
            # re-quarantines and never opens a second cleanup budget.
            cleanup_complete = True
            if not self._authority_intact(context, permit):
                raise ProviderSampleVerifierError("sample_result_revoked")
            return SampleResult(context.attempt_id, "success", True)
        except asyncio.CancelledError:
            # Cleanup already ran to completion: nothing may be killed, held
            # or discarded again (no phantom quarantine, no double close).
            if cleanup_complete:
                raise
            # Never abandon an owned child or a pending spawn: while the
            # creation task exists, custody is retained (P1) and the session
            # stays quarantined until retry_cleanup resolves the late child.
            if spawned or self._spawn_task is not None:
                if spawned:
                    await self._terminate_owned(session.process, self.cleanup_timeout)
                self._hold(session, "sample_cancelled")
            else:
                self._discard(session)
            raise
        except ProviderSampleVerifierError:
            # Includes post-proof revocation: never re-kill or re-hold a
            # session whose cleanup proof already completed.
            if cleanup_complete:
                raise
            if spawned or self._spawn_task is not None:
                if spawned:
                    await self._terminate_owned(session.process, self.cleanup_timeout)
                self._hold(session, "sample_inconclusive")
            else:
                self._discard(session)
            raise
        except Exception:
            if cleanup_complete:
                raise
            if spawned or self._spawn_task is not None:
                if spawned:
                    await self._terminate_owned(session.process, self.cleanup_timeout)
                self._hold(session, "sample_inconclusive")
            else:
                self._discard(session)
            raise ProviderSampleVerifierError("sample_inconclusive") from None

    def _discard(self, session):
        # Nothing may exist yet: release the lock and remove the workspace.
        self._release_lock(session.lock_fd)
        if session.work is not None:
            session.work.cleanup()
        self._target = None
        self._spawn_task = None


class _Session:
    """Owned artifacts of one attempt: lock fd, workspace, child process."""

    def __init__(self, target, identity, boot_id, nonce):
        self.target = target
        self.identity = identity
        self.boot_id = boot_id
        self.nonce = nonce
        self.baseline = None
        self.lock_fd = None
        self.work = None
        self.process = None
        self.spawn_task = None


def _observed_boot_id():
    """Host boot identity as seen from inside the child namespace.

    boot_id is host-wide (not namespaced), so a child in the dedicated netns
    observes the same value its parent observed. A mismatch means the host
    rebooted between permit issuance and child execution (D2). Unreadable or
    malformed returns None, which the child guard treats as a mismatch.
    """
    try:
        raw = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    except OSError:
        return None
    if not re.fullmatch(r"[0-9a-f]{32}", raw):
        return None
    return raw


def _child_guard(request, isolated, now, boot_id):
    """Authoritative child-side authority check (P2/D2).

    Valid only while: the child is isolated in its own netns, the permit is
    strictly unexpired (now < expires_at), the expiry lies inside the 300s
    window (no impossible future bound), and the handshake boot_id matches
    the child's observed boot identity. A missing/malformed boot_id is a
    mismatch. Returns a plain bool; the caller raises on False.
    """
    expiry = request.get("expires_at")
    if type(expiry) not in (int, float) or not math.isfinite(expiry):
        return False
    if now >= expiry or expiry > now + _PERMIT_WINDOW:
        return False
    if not isolated:
        return False
    handed = request.get("boot_id")
    if type(handed) is not str or handed != boot_id:
        return False
    return True


def _read():
    raw = sys.stdin.buffer.readline(16385)
    if not raw or len(raw) > 16384 or not raw.endswith(b"\n"):
        raise ValueError("sample_protocol_rejected")
    return json.loads(raw)


async def _run(request, emit):
    """Child entrypoint: fresh executor + private state inside the netns."""
    from nexus.executors.connection_executor import (
        ConnectionExecutor, OpenVPNAuthenticationRejected)
    from nexus.providers.public_data import public_profile
    from nexus.utilities.credentials_store import CredentialsStore
    from nexus.utilities.vpn_registry import EndpointInfo

    def guard():
        # D2/P2/P7: the child re-verifies its own isolation, the permit
        # window (now < expires_at <= now + 300) and the boot_id binding
        # handed over by the parent. Missing boot_id is a mismatch.
        if not _child_guard(request, _isolated(request["namespace_identity"]),
                            _wall_clock(), _observed_boot_id()):
            raise ValueError("sample_authority_expired")

    guard()
    destination = ProbeDestination(**request["destination"])
    profile_path = Path(request["profile_path"])
    raw = profile_path.read_bytes()
    if sha256(raw).hexdigest() != request["profile_sha256"]:
        raise ValueError("sample_profile_changed")
    # Authoritative public-data gate (fixed ValueError reasons, no worker
    # output); the parent's _PROFILE_DENY stays as the first fence.
    public_profile(raw)
    credentials = request["credentials"]
    if (not isinstance(credentials, list) or len(credentials) != 2
            or any(not isinstance(c, str) or not c or len(c) > 4096
                   or any(x in c for x in ("\r", "\n", "\0")) for c in credentials)):
        raise ValueError("sample_credentials_rejected")
    # Private bundle: profile copy, DNS state and logs stay inside it. TMPDIR
    # is pinned per child by the parent's spawn env; the parent's global env
    # is never mutated and no inherited NEXUS_DNS_STATE is read.
    bundle = tempfile.TemporaryDirectory(prefix="nexus-sample-bundle-")
    executor = None
    nonce = request["nonce"]
    try:
        bundle_root = Path(bundle.name)
        frozen = bundle_root / "provider-sample.ovpn"
        frozen.write_bytes(raw)
        frozen.chmod(0o400)
        endpoint = EndpointInfo(endpoint_id=request["endpoint_id"], region="provider",
                                ovpn_path=frozen, hostname="provider-sample")
        store = CredentialsStore(dry_run=False)
        store.set_credentials(endpoint.endpoint_id, *credentials)
        executor = ConnectionExecutor(credentials_store=store, dry_run=False,
                                      ignore_redirect_gateway=False,
                                      state_path=bundle_root / "dns-state.json")
        guard()
        # OpenVPN resolves relative certificate paths from its process cwd.
        try:
            with chdir(frozen.parent):
                await executor.connect(endpoint)
        except OpenVPNAuthenticationRejected:
            # P6: definitive server-side credential rejection — emit the exact
            # typed frame (no raw OpenVPN output, no credential bytes) and let
            # the enclosing finally still terminate the engine and remove the
            # bundle. Every other error keeps the generic rejected path.
            emit({"nonce": nonce, "state": "auth_rejected"})
            return
        guard()
        emit({"nonce": nonce, "state": "ready"})
        for check in ("authentication", "tunnel", "dns", "traffic"):
            command = await asyncio.to_thread(_read)
            if command == {"nonce": nonce, "close": True}:
                break
            if command != {"nonce": nonce, "check": check}:
                raise ValueError("sample_check_order_rejected")
            guard()
            interface = _interface(executor._connections[endpoint.endpoint_id])
            if check == "dns":
                _dns(interface, destination)
            elif check == "traffic":
                _traffic(interface, destination)
            guard()
            emit({"nonce": nonce, "check": check, "passed": True})
        else:
            if await asyncio.to_thread(_read) != {"nonce": nonce, "close": True}:
                raise ValueError("sample_protocol_rejected")
    finally:
        if executor is not None:
            await executor.shutdown()
        bundle.cleanup()
    emit({"nonce": nonce, "state": "closed"})


def main():
    # No argument can turn off namespace verification: the child must be in a
    # different netns than its parent (D2).
    request = _read()
    if not _isolated(request.get("namespace_identity", ())):
        return 2
    output = sys.stdout
    with tempfile.TemporaryDirectory(prefix="nexus-sample-log-") as directory:
        os.environ["NEXUS_LOG_DIR"] = directory
        with open(os.devnull, "w") as sink:
            sys.stdout = sink
            try:
                def emit(value):
                    output.write(json.dumps(value) + "\n")
                    output.flush()
                asyncio.run(_run(request, emit))
            except BaseException:
                # Never raw exceptions, OpenVPN output or credential bytes.
                emit({"state": "rejected"})
                return 1
            finally:
                sys.stdout = output
    return 0


if __name__ == "__main__":
    raise SystemExit(main())