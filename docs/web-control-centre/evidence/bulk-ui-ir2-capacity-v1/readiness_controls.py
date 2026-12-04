"""Offline own-file/process/clock mocks; no real browser/listener/socket task."""
import asyncio
import errno
import json
from pathlib import Path
import sys
from unittest.mock import patch
import owned_browser_readiness as readiness
ROOT=Path(__file__).resolve().parent
OUTPUT=ROOT/"mock-owned-output"
PROFILE=OUTPUT/"owned-profile"
COMMAND=["owned-test-chrome","--headless=new","--user-data-dir="+str(PROFILE),"about:blank"]
VALID=b"43123\n/devtools/browser/01234567-89ab-cdef-0123-456789abcdef"

class Child:
    def __init__(self,states=None,args=None):
        self.args=list(COMMAND if args is None else args)
        self.states=list([None] if states is None else states)
    def poll(self):
        value=self.states[0]
        if len(self.states)>1:self.states.pop(0)
        return value

async def main():
    results=[];phase="initialize";complete=False
    def flush(error=None):
        (ROOT/"results/readiness-controls-progress.json").write_text(json.dumps({
            "phase":phase,"scenarios":results,"complete":complete,"exception_name":error},indent=2)+"\n")
    async def scenario(name,script,expected,*,states=None,profile=PROFILE,child_args=None):
        nonlocal phase
        phase=name;flush()
        sequence=list(script);events=[];reads=[];registered=[];connections=[];t=0.0
        child=Child(states,child_args)
        def read(target):
            assert target==PROFILE/"DevToolsActivePort","Never read a nonowned path"
            reads.append(target.name)
            value=sequence[0]
            if len(sequence)>1:sequence.pop(0)
            if isinstance(value,BaseException):raise value
            return value
        def now():return t
        async def pause(seconds):
            nonlocal t
            assert 0<seconds<=.1
            t+=seconds
        def record(output,status):
            assert output==OUTPUT
            events.append(status)
        error=None
        with patch.object(readiness,"read_control_file",read),patch.object(readiness,"clock",now),patch.object(
            readiness,"pause",pause),patch.object(readiness,"write_status",record):
            try:
                port=await readiness.wait_owned_control_file(child,profile,
                    owned_output=OUTPUT,expected_command=COMMAND)
                # Model the unchanged runner AFTER helper return; no socket calls.
                registered.append(port);connections.append(port)
            except BaseException as caught:error=caught
        terminal=events[-1] if events else {}
        if expected=="ready":
            assert error is None and registered==[43123] and connections==[43123]
            assert terminal["phase"]=="ready" and terminal["complete"] and terminal["port_valid"]
        elif expected=="timeout":
            assert isinstance(error,readiness.OwnedReadinessFailure) and terminal["phase"]=="timeout"
            assert registered==connections==[] and 10<=t<=10.000001
        elif expected=="child_exited":
            assert isinstance(error,readiness.OwnedReadinessFailure) and terminal["phase"]=="child_exited"
            assert registered==connections==[]
        elif expected=="unexpected":
            assert error is script[0] and isinstance(error,OSError)
            assert terminal["phase"]=="unexpected_error" and registered==connections==[]
        elif expected=="ownership":
            assert isinstance(error,readiness.OwnedReadinessFailure) and not reads and registered==connections==[]
        else:raise AssertionError("Unknown expected outcome")
        if name=="temporary_missing_then_valid":assert any(e["missing"]>=1 for e in events)
        if name=="temporary_denied_then_valid":assert any(e["permission"]>=1 and e["errno"]==13 and "winerror" in e for e in events)
        if name=="temporary_incomplete_then_valid":assert any(e["incomplete"]>=1 for e in events)
        results.append({"name":name,"PASS":True,"expected":expected,"actual_terminal":terminal.get("phase","ownership_rejected"),
            "actual_safe_counters":terminal,"registered_or_connected":bool(registered or connections),
            "file_reads":len(reads),"elapsed_seconds":t})
        flush()
    try:
        await scenario("normal_complete_control",[VALID],"ready")
        await scenario("temporary_missing_then_valid",[FileNotFoundError(2,"synthetic missing"),VALID],"ready")
        await scenario("temporary_denied_then_valid",[PermissionError(13,"synthetic denied"),VALID],"ready")
        await scenario("temporary_incomplete_then_valid",[b"43123\n/devtools/browser/0123",VALID],"ready")
        await scenario("child_exit_before_read",[VALID],"child_exited",states=[7])
        await scenario("child_exit_while_waiting",[FileNotFoundError(2,"synthetic missing")],"child_exited",states=[None,7])
        await scenario("child_exit_after_valid_read",[VALID],"child_exited",states=[None,7])
        await scenario("persistent_denial_deadline",[PermissionError(13,"synthetic denied")],"timeout")
        await scenario("persistent_missing_deadline",[FileNotFoundError(2,"synthetic missing")],"timeout")
        for name,data in (
            ("empty",b""),("port_only",b"43123"),("incomplete_path",b"43123\n/devtools/browser/0123"),
            ("malformed_port",b"abc\n/devtools/browser/01234567-89ab-cdef-0123-456789abcdef"),
            ("zero_port",VALID.replace(b"43123",b"0",1)),
            ("overflow_port",VALID.replace(b"43123",b"65536",1)),
            ("negative_port",VALID.replace(b"43123",b"-1",1)),
            ("foreign_path",b"43123\n/devtools/page/01234567-89ab-cdef-0123-456789abcdef"),
            ("extra_lines",VALID+b"\nextra")):
            await scenario("invalid_"+name+"_never_registers",[data],"timeout")
        unexpected=OSError(errno.EIO,"synthetic unexpected IO")
        await scenario("unexpected_OSerror_propagates",[unexpected],"unexpected")
        await scenario("nonowned_profile_rejected_before_read",[VALID],"ownership",profile=ROOT/"foreign"/"owned-profile")
        await scenario("different_child_command_rejected_before_read",[VALID],"ownership",child_args=["another-child"])
        complete=True;phase="complete";flush()
        result={"complete":True,"scenarios":results,"scope":"Offline helper own-file/process/clock mocks only; no real browser/listener/CDP or product qualification",
                "expected_missing_denied_incomplete_retry_budget_seconds":10,
                "unexpected_OSerror_propagated":True,"nonowned_reads":0}
        (ROOT/"results/readiness-controls-result.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result,indent=2))
    finally:
        error=sys.exc_info()[0];flush(error.__name__ if error else None)
if __name__=="__main__":asyncio.run(main())
