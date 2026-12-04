"""Observe actual capacity atoms; never change corrected adapter predicates."""
import argparse
import asyncio
import base64
import importlib.util
import json
import sys
from pathlib import Path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed",required=True,type=Path)
    parser.add_argument("--browser",required=True,type=Path)
    args=parser.parse_args()
    root=args.installed.resolve().parent
    sys.path[:0]=[str(root),str(root/"raw")]
    from capacity_oracle import qualify_capacity
    spec=importlib.util.spec_from_file_location("capacity_adapter",root/"capacity-adapter.py")
    adapter=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adapter)
    adapter.ROOT=root
    adapter.CASE="capacity"

    async def exercise(cdp, fixture, output):
        observations=[]
        async def atoms():
            values=await cdp.evaluate("""({
              rows:batchResultCount(),
              shown_rows:document.querySelectorAll('#batch-results [data-outcome]').length,
              empty_caption_hidden:document.getElementById('batch-empty').hidden,
              old_metadata_exact:JSON.stringify(batchAttempts.slice(0,-1))===window.__capacityBefore,
              fences_retained:batchAttempts[0]?.rows[0]?.outcome==='unconfirmed',
              file_reads:window.__reads,
              submit_disabled:document.getElementById('batch-submit').disabled
            })""")
            values["batch_posts"]=sum(r["method"]=="POST" and r["path"]=="/api/profiles/batch" for r in fixture.http)
            return values
        class Observed:
            def __getattr__(self,name):
                return getattr(cdp,name)
            async def evaluate(self,expression):
                value=await cdp.evaluate(expression)
                if "batchResultCount()===512" in expression:
                    observations.append({"actual_predicate_result":value,"atoms":await atoms()})
                    (output/"capacity-v2-atoms.json").write_text(json.dumps(observations,indent=2)+"\n")
                return value
        try:
            facts,captures=await adapter.exercise(Observed(),fixture,output)
            final=await atoms()
            qualify_capacity(final)
            (output/"capacity-v2-result.json").write_text(json.dumps({
                "facts":facts,"actual_atoms":final,"predicate_observations":observations,
                "scope":"Original capacity JS predicates, same caption atom corrected at both uses; qualified semantic evaluator"
            },indent=2)+"\n")
            return facts,captures
        except Exception as error:
            try:
                values=await atoms()
            except Exception:
                values={"status":"ATOMS_NOT_OBTAINED"}
            (output/"capacity-v2-failure.json").write_text(json.dumps({
                "error_type":type(error).__name__,"reason":str(error),"actual_atoms":values,
                "observations":observations,"served_after":"NOT_OBTAINED","guard_final":"NOT_OBTAINED"
            },indent=2)+"\n")
            shot=await cdp.call("Page.captureScreenshot",format="png",captureBeyondViewport=False)
            (output/"capacity-v2-failure.png").write_bytes(base64.b64decode(shot["data"]))
            raise
    print(asyncio.run(adapter.run(args,fixture_class=adapter.RetentionFixture,exercise_case=exercise)))


if __name__=="__main__":
    main()
