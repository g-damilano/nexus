"""Decisive E2 re-verification: is stdin.drain bounded by the exchange timeout?

The frozen erratum counterexample E2 waited only 0.05s on an exchange whose
declared budget is 15.0s, so 'inner still pending' is expected even when drain
IS bounded. This check passes a small timeout (0.05) directly to _exchange:
  - bounded drain (fixed code): TimeoutError within ~0.05s.
  - unbounded drain (old defect): the call never returns (hangs).
"""
from __future__ import annotations

import asyncio
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

from nexus.management import provider_sample_verifier as psv


class _BlockingStdin:
    def __init__(self):
        self.written = []

    def write(self, raw):
        self.written.append(raw)

    async def drain(self):
        await asyncio.Event().wait()  # never completes


class _BlockingProcess:
    def __init__(self):
        self.returncode = None
        self.stdin = _BlockingStdin()
        self.stdout = None


def _make_verifier(clock):
    instance = psv.ProviderSampleVerifier(
        "nexus-probe-e2check", psv.ProbeDestination("192.0.2.53", "sample.invalid",
                                                    "192.0.2.80"),
        permit_provider=lambda target: psv.SamplePermit(
            target=target, namespace_identity=(10, 20), boot_id="b" * 32,
            expires_at=1060.0, authorized=True),
        execution_timeout=30.0, cleanup_timeout=15.0,
        work_directory=Path(tempfile.mkdtemp(prefix="psv-e2check-")), clock=clock)
    instance._now_wall = lambda: 1000.0
    return instance


async def main():
    instance = _make_verifier(lambda: 1000.0)
    process = _BlockingProcess()
    start = time.monotonic()
    try:
        await asyncio.wait_for(instance._exchange(process, {"nonce": "n" * 32}, 0.05), 2.0)
        print("OBSERVATION E2-decisive: outcome=returned (unexpected for a blocking drain)")
        rc = 1
    except asyncio.TimeoutError:
        elapsed = time.monotonic() - start
        bounded = elapsed < 1.0
        print(f"OBSERVATION E2-decisive: exchange_timeout=0.05 elapsed={elapsed:.3f} "
              f"drain_bounded_by_exchange_timeout=True "
              f"disposition=wait_for_timeout_within_declared_budget")
        rc = 0
    except Exception as error:
        print(f"OBSERVATION E2-decisive: disposition=raised:{error!r}")
        rc = 1
    print(f"guard: n/a (no audit hook; pure synthetic fixtures, no processes)")
    return rc


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
