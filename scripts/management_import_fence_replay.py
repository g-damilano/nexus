"""First postrepair replay: original frozen witness plus strict shared-guard controls."""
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
    from fence_oracle import qualify
    spec=importlib.util.spec_from_file_location("single_witness",root/"single-driver.py")
    original=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original)
    original.ROOT=root
    original.EXPECT="guarded"
    async def replay(cdp,fixture,output):
        try:
            facts,captures=await original.exercise(cdp,fixture,output)
            result=json.loads((output/"single-result.json").read_text())
            metadata=await cdp.evaluate("JSON.stringify(batchAttempts)")
            helper=await cdp.evaluate("""retainedImportTargetFenced('South','unconfirmed.ovpn')
              &&retainedImportTargetFenced('sOUTH','UNCONFIRMED.ovpn')
              &&retainedImportTargetFenced('North','accepted.ovpn')
              &&!retainedImportTargetFenced('West','unconfirmed.ovpn')
              &&!retainedImportTargetFenced('South','unconfirmed-other.ovpn')
              &&!retainedImportTargetFenced('South ','unconfirmed.ovpn')
              &&!retainedImportTargetFenced('Sóuth','unconfirmed.ovpn')""")
            await cdp.evaluate("""document.getElementById('import-batch-mode').click();
              (()=>{const t=new DataTransfer();t.items.add(new File(['SYNTHETIC'],'UNCONFIRMED.ovpn'));
              const e=document.getElementById('batch-files');e.files=t.files;e.dispatchEvent(new Event('change',{bubbles:true}));
              const r=document.getElementById('batch-region-0');r.value='sOUTH';r.dispatchEvent(new Event('input',{bubbles:true}));})()""")
            reads=await cdp.evaluate("window.__singleReads")
            posts=sum(r["method"]=="POST" for r in fixture.http)
            await cdp.evaluate("""(()=>{const e=document.getElementById('batch-submit');
              e.disabled=false;e.click();updateBatchControls();})()""")
            no_write=(await cdp.evaluate("window.__singleReads")==reads and
                      sum(r["method"]=="POST" for r in fixture.http)==posts)
            kept=await cdp.evaluate("JSON.stringify(batchAttempts)")==metadata
            observations=result["observations"]
            trace={"blocked":[{k:r[k] for k in ("file_reads","single_posts")} for r in observations[:4]],
                "fresh":{**{k:observations[-1][k] for k in ("file_reads","single_posts")},
                    "status":next(r["status"] for r in fixture.http if r["path"]=="/api/profiles" and r["method"]=="POST"),
                    "exact_body_and_bytes":facts["fresh_exact_legacy_request_shape"] and facts["fresh_single_actual201_exact_bytes"]},
                "metadata_retained":kept,"batch_guard_no_reads_posts":no_write,"helper_controls":helper}
            qualify(trace)
            facts["strict_shared_guard_controls"]=True
            post=await original.served_assets(fixture)
            assert post==result["served_pre"]
            (output/"cross-route-final.json").write_text(json.dumps({
                "trace":trace,"facts":facts,"http":fixture.http,
                "served_pre":result["served_pre"],"served_post":post,
                "scope":"Unchanged85ddfdd1 witness replay, helper controls and labelled DOM-disabled-flag override"
            },indent=2)+"\n")
            return facts,captures
        except Exception as error:
            atoms=await cdp.evaluate("""({reads:window.__singleReads,rows:batchResultCount(),
              empty_hidden:document.getElementById('batch-empty').hidden,
              message:document.getElementById('import-result').textContent})""")
            (output/"cross-route-failure.json").write_text(json.dumps({
                "reason":str(error),"atoms":atoms,"http":fixture.http,"guard_observed":fixture.guard.events
            },indent=2)+"\n")
            shot=await cdp.call("Page.captureScreenshot",format="png",captureBeyondViewport=False)
            (output/"cross-route-failure.png").write_bytes(base64.b64decode(shot["data"]))
            raise
    print(asyncio.run(original.run(args,fixture_class=original.FenceFixture,exercise_case=replay)))


if __name__=="__main__":
    main()
