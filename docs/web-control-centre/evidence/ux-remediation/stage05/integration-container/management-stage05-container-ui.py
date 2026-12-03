"""Stage05 installed create/edit: unchanged guards plus mandatory native proof."""
import argparse
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import types

ROOT = Path("G:/NexusQualification/integrate-ux-docker-v1")
source = (ROOT / "scripts/management_container_ui_browser.py").read_bytes()
assert hashlib.sha256(source).hexdigest() == "3c2195cb74b759e82c054ec07e1e68351466134ea986bff6308725b6474518e6"
program = source.decode()
old = "['expected_revision','service_id','port','endpoint_ids','region']"
assert program.count(old) == 1
program = program.replace(old, "['expected_revision','service_id','port','endpoint_ids','region','expected_incarnation']")
old_entry = "entry={method,path:String(url),status:null,body};"
assert program.count(old_entry) == 1
program = program.replace(old_entry, """entry={method,path:String(url),status:null,body,
  raw_keys:Object.keys(raw).sort(),
  protocol:options.headers?.['X-Nexus-Configuration-Protocol'],
  original_proof_matches:method==='POST' ? raw.expected_incarnation===null :
    !!draft?.base && raw.expected_incarnation===draft.base.incarnation};""")
parent = types.ModuleType("stage05_bound_container_ui")
parent.__file__ = str(ROOT / "scripts/management_container_ui_browser.py") + "::stage05-proof"
exec(compile(program, parent.__file__, "exec"), parent.__dict__)
spec = importlib.util.spec_from_file_location(
    "visible_stage04_setup", "G:/NexusQualification/management-stage04-container-ui.py")
visible = importlib.util.module_from_spec(spec)
spec.loader.exec_module(visible)
parent.exercise_editor = visible.exercise
original_qualify = parent.qualify_editor_http


def qualify(result, mutations):
    original_qualify(result, mutations)
    expected_keys = sorted(["expected_revision", "service_id", "port", "endpoint_ids",
                            "region", "expected_incarnation"])
    for entry in mutations:
        if (entry["raw_keys"] != expected_keys
                or sorted(entry["body"]) != expected_keys
                or entry["protocol"] != "incarnation-v1"
                or entry["original_proof_matches"] is not True):
            raise ValueError("Native protocol/body/original incarnation mismatch.")
    if mutations[0]["body"]["expected_incarnation"] is not None:
        raise ValueError("Creation must explicitly request new identity.")
    proof = mutations[1]["body"]["expected_incarnation"]
    if not isinstance(proof, str) or len(proof) != 32 or any(c not in "0123456789abcdef" for c in proof):
        raise ValueError("Edit must preserve valid original incarnation.")
    return True


parent.qualify_editor_http = qualify


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--token-file", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    parser.add_argument("--stage", required=True, type=Path)
    parser.add_argument("--app-js-sha256", required=True)
    asyncio.run(parent.run(parser.parse_args()))
