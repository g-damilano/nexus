"""Independent installed stage-01 binding negatives; synthetic owned fixture only."""
import argparse
import asyncio
import json
from pathlib import Path

from scripts.management_control_browser import click
from scripts.management_diagnostics_browser import DiagnosticFixture, run
from scripts.management_ux_oracles import qualify_cases


async def exercise(cdp, fixture, output):
    results, observed = {}, {}
    await fixture.observe(200)
    await click(cdp, "#refresh")
    await cdp.settle("!busy")
    await cdp.evaluate("""(async()=>{
      window.__reviewFetch=window.fetch;
      const headers={'X-Nexus-Session':session,'X-Nexus-CSRF':csrf};
      window.__reviewStatus=await (await window.__reviewFetch('/api/status',{headers})).json();
      window.__reviewControl=await (await window.__reviewFetch('/api/service-control',{headers})).json();
    })()""")
    cases = [
        ("baseline_fresh_request_available", "", True),
        ("conflicting_status_envelope_revision_unknown",
         "s.configuration_revision='independent-conflicting-revision';", False),
        ("missing_control_runtime_binding_unknown", "delete c.runtime_binding;", False),
        ("unconfigured_control_runtime_binding_unknown", "c.runtime_binding='unconfigured';", False),
        ("missing_live_admission_unknown", "delete c.services[0].observed.current_admission;", False),
        ("dryrun_control_scope_unknown", "c.services[0].observed.execution_scope='dry_run';", False),
        ("duplicate_bound_status_rows_unknown", "s.services.push(structuredClone(s.services[0]));", False),
        ("duplicate_control_rows_unknown", "c.services.push(structuredClone(c.services[0]));", False),
    ]
    for name, change, expected_available in cases:
        await cdp.evaluate("""(()=>{
          const s=structuredClone(window.__reviewStatus),c=structuredClone(window.__reviewControl);
          """ + change + """
          window.fetch=(url,options)=>['/api/status','/api/service-control'].includes(url)
            ?Promise.resolve(new Response(JSON.stringify(url==='/api/status'?s:c),
              {status:200,headers:{'Content-Type':'application/json'}}))
            :window.__reviewFetch(url,options);
        })()""")
        await click(cdp, "#refresh")
        await cdp.settle("!busy")
        value = json.loads(await cdp.evaluate("""JSON.stringify({
          availability:servicePresentations()[0].availability,
          summary:document.getElementById('services').textContent,
          status:document.getElementById('status-services').textContent,
          reason:servicePresentations()[0].evidenceReason
        })"""))
        observed[name] = {
            "expected": "available" if expected_available else "unknown",
            "actual": value,
        }
        results[name] = value["availability"] == ("available" if expected_available else "unknown")
    results["zero_runtime_mutations"] = not fixture.actions()
    (output / "independent-counterexamples.json").write_text(
        json.dumps({"results": results, "observed": observed, "synthetic_only": True}, indent=2),
        encoding="utf-8")
    qualify_cases(results)
    return results, []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    print(asyncio.run(run(parser.parse_args(), fixture_class=DiagnosticFixture,
                          exercise_case=exercise)))
