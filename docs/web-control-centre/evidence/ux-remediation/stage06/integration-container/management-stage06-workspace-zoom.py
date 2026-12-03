"""Extend exact focused zoom runner with actual exclusive account task."""
import argparse
import asyncio
from pathlib import Path
import types

root = Path("G:/NexusQualification/integrate-ux-docker-v1")
source = (root / "scripts/management_workspace_zoom.py").read_text()
assert source.count('for view in ("editor", "library"):') == 2
# Change only exercise's population, not the inherited four-view oracle.
needle = '    for view in ("editor", "library"):\n        if view == "library":'
assert source.count(needle) == 1
source = source.replace(needle, '    for view in ("editor", "library", "accounts"):\n        if view == "library":')
needle = '            await click(cdp, "#editor-import")'
assert source.count(needle) == 1
source = source.replace(needle, '''            await cdp.evaluate("document.getElementById('editor-import').focus()")
            if not await cdp.evaluate("document.activeElement===document.getElementById('editor-import')"):
                raise ValueError("Visible Import origin did not receive native focus.")
            await click(cdp, "#editor-import")''')
needle = '        facts = await cdp.evaluate(f"""'
assert source.count(needle) == 1
source = source.replace(needle, '''        if view == "accounts":
            await click(cdp, "#library-overview")
            await click(cdp, "#library-accounts")
            if not await cdp.evaluate("""window.__workspaceZoom.visible(document.getElementById('account-form'))
                &&!window.__workspaceZoom.visible(document.getElementById('profile-import'))"""):
                raise ValueError("Accounts must be the exclusive visible library task.")
        facts = await cdp.evaluate(f"""''')
source = source.replace('await click(cdp, "#return-to-selection")', 'await click(cdp, "#library-close")')
needle = 'await cdp.settle("document.activeElement===document.getElementById(\'endpoint-search\')")'
assert source.count(needle) == 1
source = source.replace(needle, 'await cdp.settle("document.activeElement===document.getElementById(\'editor-import\')")')
module = types.ModuleType("stage06_focused_zoom")
module.__file__ = str(root / "scripts/management_workspace_zoom.py") + "::stage06-accounts"
exec(compile(source, module.__file__, "exec"), module.__dict__)
original = module.qualify_views


def qualify(rows):
    if len(rows) != 6 or {(r["factor"], r["view"]) for r in rows} != {
            (factor, view) for factor in (1, 2) for view in ("editor", "library", "accounts")}:
        raise ValueError("Missing exact six-view focused population.")
    original([row for row in rows if row["view"] != "accounts"])
    # Apply every inherited visibility/focus/draft/layout/hash/zoom assertion to
    # accounts too, using a separate comparison population rather than dropping it.
    accounts = [dict(row, view="library") for row in rows if row["view"] == "accounts"]
    original([row for row in rows if row["view"] == "editor"] + accounts)
    return True


module.qualify_views = qualify
if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--app-js-sha256", required=True)
    asyncio.run(module.run(parser.parse_args()))
