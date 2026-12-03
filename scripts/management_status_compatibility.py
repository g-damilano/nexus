"""Disclosed native Stage07 layout adapter for the frozen archive15 task.

Only positive repair/archive interactions receive visible task navigation.
Original assertions, file upload, bodies, tokens and confirmation remain frozen.
"""
import argparse
import asyncio
import json
from pathlib import Path
import sys


class NativeHistoryTasks:
    def __init__(self, cdp, fixture):
        self.cdp, self.fixture = cdp, fixture
        self.adaptations = []

    def __getattr__(self, name):
        return getattr(self.cdp, name)

    async def native(self, selector):
        await self.cdp.evaluate(f"""(()=>{{const e=document.querySelector({json.dumps(selector)});
          if(!e||e.disabled||!e.checkVisibility())throw Error('Native task navigation unavailable');
          e.focus();e.click();}})()""")
        await self.cdp.settle("!busy")

    async def prepare(self, selector, task):
        if await self.cdp.evaluate(f"document.querySelector({json.dumps(selector)}).checkVisibility()"):
            return
        assert await self.cdp.evaluate("!busy&&!!session&&mode==='status'"), "No hidden-submit rescue"
        before = await self.cdp.evaluate("""window.__historyAdapterDraft=draft;
          window.__historyAdapterBase=draft?.base;
          JSON.stringify(draft&&[draft.values,[...draft.selected],draft.revision,draft.dirty])""")
        file_before = await self.cdp.evaluate("document.getElementById('history-file').files[0]?.name||null")
        requests = len(self.fixture.api_calls)
        if not await self.cdp.evaluate("document.getElementById('history-tools').open"):
            await self.native("#history-tools > summary")
        direct = "#history-capacity-action" if task == "archives" else "#history-return-repair"
        if await self.cdp.evaluate(f"document.querySelector({json.dumps(direct)}).checkVisibility()"):
            await self.native(direct)
        else:
            if await self.cdp.evaluate("document.getElementById('history-task-back').checkVisibility()"):
                await self.native("#history-task-back")
            await self.native("#history-archives-open" if task == "archives" else "#history-repair-open")
        after = await self.cdp.evaluate("""JSON.stringify(draft&&[
          draft.values,[...draft.selected],draft.revision,draft.dirty])""")
        assert before == after
        assert await self.cdp.evaluate("draft===window.__historyAdapterDraft&&draft?.base===window.__historyAdapterBase")
        assert file_before == await self.cdp.evaluate("document.getElementById('history-file').files[0]?.name||null")
        assert requests == len(self.fixture.api_calls), "Navigation sent recovery request"
        await self.cdp.evaluate("delete window.__historyAdapterDraft;delete window.__historyAdapterBase")
        self.adaptations.append({"positive_task": task, "before_control": selector,
                                 "same_B_D_base_and_selected_upload": True, "zero_recovery_requests": True})

    async def call(self, method, **params):
        if method == "DOM.querySelector" and params.get("selector") == "#history-file":
            await self.prepare("#history-file", "repair")
        return await self.cdp.call(method, **params)

    async def evaluate(self, expression):
        if "e.click();" in expression and "Control unavailable" in expression:
            for selector, task in (("#history-preview", "repair"), ("#archive-list", "archives")):
                if f"document.querySelector({json.dumps(selector)})" in expression:
                    await self.prepare(selector, task)
        return await self.cdp.evaluate(expression)


async def main(args):
    sys.path.insert(0, str(args.source.resolve()))
    from scripts.management_diagnostics_browser import run
    from scripts.management_history_recovery_browser import RecoveryFixture
    from scripts.management_archive_custody_browser import exercise as original

    async def exercise(cdp, fixture, output):
        adapter = NativeHistoryTasks(cdp, fixture)
        try:
            return await original(adapter, fixture, output)
        finally:
            (output / "history-native-layout-adaptations.json").write_text(json.dumps({
                "scope": "Positive legacy tasks only; native navigation, no private state writes, original assertions/body/auth/custody unchanged",
                "adaptations": adapter.adaptations,
            }, indent=2) + "\n", encoding="utf-8", newline="\n")

    return await run(args, fixture_class=RecoveryFixture, exercise_case=exercise)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True, type=Path)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(main(parser.parse_args())))
