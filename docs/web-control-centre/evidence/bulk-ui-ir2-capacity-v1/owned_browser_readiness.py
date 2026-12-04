"""Only an exact newly spawned owned child's DevToolsActivePort readiness."""
import asyncio
import json
from pathlib import Path
import re
import sys
import time

class IncompleteControlFile(ValueError):
    pass

class OwnedReadinessFailure(RuntimeError):
    pass

def parse_complete_control(data):
    try:text=data.decode("ascii")
    except UnicodeDecodeError:raise IncompleteControlFile("invalid_encoding") from None
    lines=text.splitlines()
    if not data:raise IncompleteControlFile("empty")
    if len(lines)!=2:raise IncompleteControlFile("incomplete_or_extra_lines")
    if not re.fullmatch(r"[0-9]+",lines[0]):raise IncompleteControlFile("invalid_decimal_port")
    digits=lines[0].lstrip("0") or "0"
    if len(digits)>5:raise IncompleteControlFile("invalid_port_range")
    port=int(digits)
    if not 1<=port<=65535:raise IncompleteControlFile("invalid_port_range")
    if not re.fullmatch(r"/devtools/browser/[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",lines[1]):
        raise IncompleteControlFile("incomplete_or_invalid_browser_path")
    return port

def read_control_file(target):
    return target.read_bytes()

def clock():
    return time.monotonic()

async def pause(seconds):
    await asyncio.sleep(seconds)

def write_status(output,status):
    (output/"owned-readiness.json").write_text(json.dumps(status,indent=2)+"\n")

async def wait_owned_control_file(process, profile, *, owned_output, expected_command):
    profile=Path(profile);owned_output=Path(owned_output)
    command=tuple(expected_command)
    if (not owned_output.is_absolute() or profile!=owned_output/"owned-profile"
        or tuple(process.args)!=command
        or command.count("--user-data-dir="+str(profile))!=1):
        raise OwnedReadinessFailure("Owned profile/child command mismatch")
    target=profile/"DevToolsActivePort"
    started=clock();deadline=started+10.0
    status={"phase":"waiting","filename":"DevToolsActivePort","read_attempts":0,
        "missing":0,"permission":0,"incomplete":0,"last_reason":"not_read",
        "errno":None,"winerror":None,"complete":False,"port_valid":False}
    def record():
        status["elapsed_seconds"]=clock()-started
        write_status(owned_output,dict(status))
    def alive():
        if process.poll() is not None:
            status.update(phase="child_exited",last_reason="owned_child_exited")
            record()
            raise OwnedReadinessFailure("Owned browser exited before readiness")
    def timeout():
        status["phase"]="timeout";record()
        raise OwnedReadinessFailure("Owned browser control-file readiness timed out: "+status["last_reason"])
    try:
        while True:
            alive()
            if clock()>=deadline:timeout()
            status["phase"]="reading";status["read_attempts"]+=1
            try:data=read_control_file(target)
            except (FileNotFoundError,PermissionError) as error:
                kind="missing" if isinstance(error,FileNotFoundError) else "permission"
                status[kind]+=1
                status.update(phase="waiting",last_reason=kind,errno=error.errno,
                    winerror=getattr(error,"winerror",None))
            else:
                try:port=parse_complete_control(data)
                except IncompleteControlFile as error:
                    status["incomplete"]+=1
                    status.update(phase="waiting",last_reason=str(error),errno=None,winerror=None)
                else:
                    alive()
                    if clock()>=deadline:timeout()
                    status.update(phase="ready",last_reason="complete_owned_control_file",
                        errno=None,winerror=None,complete=True,port_valid=True)
                    record()
                    return port
            record()
            remaining=deadline-clock()
            if remaining<=0:timeout()
            await pause(min(.1,remaining))
    finally:
        error=sys.exc_info()[0]
        if error is not None and not issubclass(error,OwnedReadinessFailure):
            instance=sys.exc_info()[1]
            status.update(phase="unexpected_error",last_reason=error.__name__,
                errno=getattr(instance,"errno",None),winerror=getattr(instance,"winerror",None))
            record()
