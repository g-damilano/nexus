"""Replay original account/onboarding assertions after explicit library entry.

Only navigation setup changes: original exercises, safety guards, assertions
and result populations are used unchanged. Also works on the old A0 wheel.
"""
import argparse
import asyncio
from pathlib import Path

from scripts import management_accounts_browser as harness
from scripts.management_control_browser import click


async def run(args):
    if args.suite == "onboarding":
        from scripts.management_onboarding_browser import exercise
    else:
        exercise = harness.exercise

    async def disclosed(cdp, fixture, output):
        if await cdp.evaluate("!!document.getElementById('library-open')"):
            await click(cdp, "#library-open")
            assert await cdp.evaluate(
                "document.getElementById('library-tasks').open"
                " && document.getElementById('account-form').checkVisibility()")
        return await exercise(cdp, fixture, output)

    harness.exercise = disclosed
    return await harness.run(args)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--suite", choices=("accounts", "onboarding"), required=True)
    print(asyncio.run(run(parser.parse_args())))
