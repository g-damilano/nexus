"""Actual synthetic installed UI save/edit and real-zoom replay, no VPN.

Reuses the reviewed zoom runner's exact browser/process/page guards. Requires an
owned instance with synthetic valid profiles in at least two locations. Records
only allowlisted service-intent fields, never request headers or credentials.
"""
import argparse
import asyncio
import json
from pathlib import Path

from scripts import management_browser_zoom as zoom
from scripts.management_browser_smoke import exercise_editor


def qualify_editor_http(result, mutations):
    if (result.get("runtime_applied") is not False
            or type(result.get("created_revision")) is not int
            or type(result.get("edited_revision")) is not int
            or result.get("created_revision") != 1 or result.get("edited_revision") != 2):
        raise ValueError("Desired save/edit result was not independently read back.")
    members = result.get("selected_members")
    if (not isinstance(members, list) or len(members) < 2
            or any(not isinstance(value, str) for value in members)
            or len(set(members)) != len(members)):
        raise ValueError("Expected an exact mixed-profile selection.")
    service_id = result.get("service_id")
    if (not isinstance(service_id, str) or not service_id
            or type(result.get("port")) is not int or not 1 <= result["port"] <= 65535):
        raise ValueError("Invalid saved identity or listener port.")
    # Canonical server uses one fixed URI; stable target identity is in both bodies.
    expected = [("POST", "/api/services"), ("PUT", "/api/services")]
    if len(mutations) != len(expected):
        raise ValueError("Unexpected extra mutation or hidden retry.")
    for entry, (method, path) in zip(mutations, expected):
        body = entry["body"]
        if (entry["method"] != method or entry["path"] != path
                or type(entry.get("status")) is not int or entry["status"] != 200
                or not isinstance(body.get("expected_revision"), str)
                or not body["expected_revision"]
                or type(body.get("port")) is not int or not 1 <= body["port"] <= 65535
                or body.get("service_id") != service_id
                or not isinstance(body.get("endpoint_ids"), list)
                or sorted(body["endpoint_ids"]) != sorted(members)):
            raise ValueError("HTTP target, revision, membership or outcome mismatch.")
    if mutations[1]["body"].get("port") != result["port"]:
        raise ValueError("Edited port differs from authoritative readback.")
    if mutations[0]["body"]["expected_revision"] == mutations[1]["body"]["expected_revision"]:
        raise ValueError("Configuration CAS revision did not change after creation.")
    if mutations[0]["body"]["port"] == mutations[1]["body"]["port"]:
        raise ValueError("Port edit evidence contains no port change.")
    return True


async def run(args):
    if args.stage.exists():
        raise FileExistsError("Use a new owned qualification stage.")
    original_cdp = zoom.RecordedCDP
    observed = {}
    owned_stage = False

    class TracedEditorCDP(original_cdp):
        instances = 0

        def __init__(self, *values):
            nonlocal owned_stage
            super().__init__(*values)
            owned_stage = True
            type(self).instances += 1
            self.exercise_pending = type(self).instances == 1

        async def evaluate(self, expression):
            if expression == zoom.METRICS and self.exercise_pending:
                self.exercise_pending = False
                asset = await super().evaluate("""(async()=>{
                  const response=await fetch('/app.js');
                  if(!response.ok)throw Error('Installed asset unavailable');
                  const digest=await crypto.subtle.digest('SHA-256',await response.arrayBuffer());
                  return [...new Uint8Array(digest)].map(n=>n.toString(16).padStart(2,'0')).join('');
                })()""")
                observed["app_asset_before_mutation"] = asset
                if asset != args.app_js_sha256:
                    raise ValueError("Installed application asset mismatch before any configuration mutation.")
                await super().evaluate("""(()=>{
                  window.__serviceMutations=[];const original=window.fetch;
                  window.fetch=async(url,options={})=>{
                    const method=(options.method||'GET').toUpperCase();
                    let entry=null;
                    if(!['GET','HEAD'].includes(method)){
                      const body={};let raw={};
                      if(String(url)==='/api/services'||String(url).startsWith('/api/services/')){
                        try{raw=JSON.parse(options.body||'{}')}catch(_){}
                        for(const key of ['expected_revision','service_id','port','endpoint_ids','region'])
                          if(Object.hasOwn(raw,key))body[key]=raw[key];
                      }
                      entry={method,path:String(url),status:null,body};
                      window.__serviceMutations.push(entry);
                    }
                    try{
                      const response=await original(url,options);
                      if(entry)entry.status=response.status;
                      return response;
                    }catch(error){
                      if(entry)entry.transport_rejected=true;
                      throw error;
                    }
                  };
                })()""")
                try:
                    result = await exercise_editor(self)
                except Exception:
                    try:
                        observed.update(mutations=await super().evaluate("window.__serviceMutations"),
                                        oracle="NOT_QUALIFIED")
                    except Exception:
                        observed.update(trace_capture="UNAVAILABLE", oracle="NOT_QUALIFIED")
                    raise
                mutations = await super().evaluate("window.__serviceMutations")
                observed.update(result=result, mutations=mutations, oracle="NOT_QUALIFIED")
                qualify_editor_http(result, mutations)
                observed.update(oracle="PASS_SCOPED", no_runtime_mutation=True)
            return await super().evaluate(expression)

    zoom.RecordedCDP = TracedEditorCDP
    report = {"outcome": "RUNNING"}
    try:
        report = await zoom.run(args)
        if not observed:
            raise ValueError("Editor exercise was not executed.")
        if report["app_js_sha256"] != args.app_js_sha256:
            raise ValueError("Browser did not consume the expected installed application asset.")
        return report
    except Exception as error:
        report.update(outcome="FAIL", ui_failure_type=type(error).__name__)
        raise
    finally:
        zoom.RecordedCDP = original_cdp
        report["scope"] = "Actual installed synthetic desired create/edit plus real browser zoom; no VPN"
        report["no_runtime_or_configuration_mutations_requested"] = False
        report["configuration_mutations_expected"] = 2
        report["editor_mutation_trace_qualified"] = observed.get("oracle") == "PASS_SCOPED"
        report["functional_editor_http"] = observed
        if owned_stage and args.stage.is_dir():
            (args.stage / "report.json").write_text(
                json.dumps(report, indent=2)+"\n", encoding="utf-8")
            (args.stage / "ui-report.json").write_text(
                json.dumps(report, indent=2)+"\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--app-js-sha256", required=True)
    asyncio.run(run(parser.parse_args()))
