"""Versioned artifact/TEMP launcher; original reviewer fixture/exercise untouched."""
import argparse
import asyncio
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace


async def main(args):
    packet = args.packet.resolve()
    manifest = json.loads((packet / "packet-manifest.json").read_bytes())
    for name, expected in manifest.items():
        assert sha256((packet / name).read_bytes()).hexdigest() == expected, name
    replay = packet / "replay_v2.py"
    assert sha256(replay.read_bytes()).hexdigest() == "d159d3a0914ee425fd9f6f731f436a3079ab9ea2a96fa647a9182642097a7bb3"
    spec = importlib.util.spec_from_file_location("frozen_a02_replay_v2", replay)
    original = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    # Original fixture and STATE/fullrect/native Tab predicates remain untouched.
    # Keep the original source's existing transport/guard import, not a new adapter.
    from scripts import management_diagnostics_browser
    state = args.state.resolve()
    assert state.drive.upper() == "G:" and state.is_dir()
    management_diagnostics_browser.TEMP = state
    original.ARGS = SimpleNamespace(arm="candidate", population=72, case="tasks",
        installed=args.installed.resolve(), browser=args.browser.resolve())
    return await original.run(original.ARGS, fixture_class=original.ReviewFixture,
                              exercise_case=original.exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("packet", "state", "installed", "browser"):
        parser.add_argument("--" + name, type=Path, required=True)
    print(asyncio.run(main(parser.parse_args())))
