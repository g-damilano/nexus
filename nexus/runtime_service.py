"""Entry point used when running Nexus as a background service."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from nexus.runtime import NexusRuntime


async def _main(config_path: Path) -> None:
    runtime = NexusRuntime.from_config(config_path)
    try:
        await runtime.run_forever()
    finally:
        await runtime.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Nexus runtime daemon")
    parser.add_argument(
        "config",
        type=Path,
        help="Path to the runtime configuration JSON file",
    )
    args = parser.parse_args()

    asyncio.run(_main(args.config))


if __name__ == "__main__":
    main()
