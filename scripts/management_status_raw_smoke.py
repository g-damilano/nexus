"""Run the frozen Stage07 minimum task with actual served raw-asset custody.

The task and original guard/runner are imported from the specified immutable
source snapshot, not substituted by working-copy application/test code.
"""
import argparse
import asyncio
from hashlib import sha256
import json
from pathlib import Path
import sys


async def main(args):
    sys.path.insert(0, str(args.source.resolve()))
    from scripts import management_status_workspace_browser as task
    from scripts.management_diagnostics_browser import run

    task.CASE = args.case
    task.BASELINE = False
    assets = args.installed / "nexus/management/static"
    expected = {
        "/" if path.name == "index.html" else "/" + path.name:
        sha256(path.read_bytes()).hexdigest()
        for path in assets.iterdir() if path.is_file()
    }

    async def served(cdp):
        value = await cdp.evaluate("""(async()=>{
          const paths=['/','/app.js','/style.css','/components.css','/tokens.css','/icons.svg','/nexus-mark.svg'];
          return JSON.stringify(Object.fromEntries(await Promise.all(paths.map(async path=>{
            const response=await fetch(path,{credentials:'omit'});
            if(!response.ok)throw Error('Actual served asset fetch failed');
            const hash=await crypto.subtle.digest('SHA-256',await response.arrayBuffer());
            return [path,Array.from(new Uint8Array(hash),b=>b.toString(16).padStart(2,'0')).join('')];
          }))));})()""")
        hashes = json.loads(value)
        assert hashes == expected, "Actual served raw assets differ from installed candidate"
        return hashes

    async def exercise(cdp, fixture, output):
        before = await served(cdp)
        results, captures = await task.exercise(cdp, fixture, output)
        after = await served(cdp)
        (output / "served-raw-custody.json").write_text(json.dumps({
            "source": str(args.source), "case": args.case,
            "before": before, "after": after, "installed": expected,
            "original_frozen_task_population": len(results),
        }, indent=2) + "\n", encoding="utf-8", newline="\n")
        return results, captures

    return await run(args, fixture_class=task.StatusFixture, exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--case", required=True, choices=("status", "recovery"))
    print(asyncio.run(main(parser.parse_args())))
