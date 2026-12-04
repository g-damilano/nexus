"""Closed-span source controls for authorized finite client control-message size."""
import ast
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PRIOR=Path("G:/NexusQualification/biui-ir2i")
ORIGINAL=PRIOR/"transport/scripts/management_diagnostics_browser.py"
OLD=b'http.ws_connect(page["webSocketDebuggerUrl"])'
NEW=b'http.ws_connect(page["webSocketDebuggerUrl"], max_msg_size=8 * 1024 * 1024)'
def sha(b):return hashlib.sha256(b).hexdigest()
old=ORIGINAL.read_bytes()
assert sha(old)=="14b0dea97c1c9ccd3383f7a11e87ba873414d5c61afc65479a339abf9848e17f"
assert old.count(OLD)==1
expected=old.replace(OLD,NEW)
def qualify(data):
    assert data==expected
    tree=ast.parse(data)
    calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=="ws_connect"]
    assert len(calls)==1
    call=calls[0]
    assert ast.dump(call.args[0])==ast.dump(ast.parse('page["webSocketDebuggerUrl"]',mode="eval").body)
    assert len(call.keywords)==1 and call.keywords[0].arg=="max_msg_size"
    assert ast.dump(call.keywords[0].value)==ast.dump(ast.parse("8 * 1024 * 1024",mode="eval").body)
def main():
    actual=(ROOT/"transport/scripts/management_diagnostics_browser.py").read_bytes()
    qualify(actual);rejected=[]
    for name,bad in (
        ("omitted_limit",old),
        ("unlimited_zero",expected.replace(b"max_msg_size=8 * 1024 * 1024",b"max_msg_size=0")),
        ("too_large_16MiB",expected.replace(b"max_msg_size=8 * 1024 * 1024",b"max_msg_size=16 * 1024 * 1024")),
        ("nonmatching_connection",expected.replace(b'page["webSocketDebuggerUrl"]',b'"ws://unowned.invalid/control"')),
        ("extra_connection_change",expected.replace(NEW,NEW[:-1]+b", heartbeat=5)")),
        ("guard_changed",expected.replace(b"guard.ports.add(port)",b"guard.ports.add(port + 1)")),
        ("Fetch_inspection_removed",expected.replace(b'"Fetch.enable", patterns=[{"urlPattern": "*"}]',b'"Fetch.enable", patterns=[]'))):
        try:qualify(bad)
        except AssertionError:rejected.append(name)
        else:raise AssertionError("Transport source control accepted "+name)
    unchanged={}
    for name in ("management_control_browser.py","management_browser_smoke.py"):
        a=(ROOT/"raw/scripts"/name).read_bytes();b=(PRIOR/"raw/scripts"/name).read_bytes()
        assert a==b
        unchanged[name]=sha(a)
    assert (ROOT/"owned_browser_readiness.py").read_bytes()==(PRIOR/"owned_browser_readiness.py").read_bytes()
    result={"positive":"PASS","negative_rejected":rejected,"guard_CDP_filter_raw_files_unchanged":unchanged,
        "original_active_overlay_sha256":sha(old),"new_active_overlay_sha256":sha(actual),
        "client_control_ceiling_bytes":8*1024*1024,"finite":True,
        "endpoint_and_owned_child_readiness":"Byte-exact prior source except allowed ws keyword, no URL/port/command/filter changes",
        "memory_scope":"Finite per incoming control-message ceiling grows4MiB to8MiB; not total process RSS or product upload budget",
        "scope":"Offline source/AST controls only; no socket/browser/app; old message method/payload NOT_CAPTURED"}
    (ROOT/"results/transport-controls-result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
