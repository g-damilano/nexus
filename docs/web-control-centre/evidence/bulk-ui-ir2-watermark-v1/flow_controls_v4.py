"""Adjudicated resume contract + per-gate actual atoms; no target imports."""
import asyncio
import copy
import json
from pathlib import Path
import sys
from aiohttp import StreamReader
from flow_protocol import FlowProtocol
ROOT=Path(__file__).resolve().parent

def qualify_resume(atoms):
    assert atoms["paused"] is False
    assert atoms["resume_calls"]>=1
    assert atoms["watermarks"]==[2**16,2**17]
    assert atoms["drained_length"]==2**17+1 and atoms["drained_exact"] is True

async def main():
    facts={};observations=[];phase="initialize";complete=False
    protocol=FlowProtocol()
    stream=StreamReader(protocol,2**16,loop=asyncio.get_running_loop())
    drained=b""
    def atoms():
        return {"paused":protocol._reading_paused,"pause_calls":protocol.pause_calls,
            "resume_calls":protocol.resume_calls,"buffered_bytes":stream._size,
            "watermarks":list(stream.get_read_buffer_limits()),"drained_length":len(drained),
            "drained_exact":drained==b"x"*(2**17+1),"at_eof":stream.at_eof()}
    def flush(exception=None):
        (ROOT/"results/flow-controls-progress.json").write_text(json.dumps({
            "phase":phase,"facts":facts,"actual_atoms":atoms(),"observations":observations,
            "complete":complete,"exception_name":exception},indent=2)+"\n")
    def require(name,value):
        nonlocal phase
        phase=name
        observations.append({"phase":name,"atoms":atoms(),"predicate_value":value is True})
        flush()
        facts[name]=value is True
        flush("AssertionError" if value is not True else None)
        if value is not True:raise AssertionError(name)
    try:
        require("unchanged_low65536_high131072",stream.get_read_buffer_limits()==(2**16,2**17))
        stream.feed_data(b"x"*(2**17))
        require("at_high_water_not_paused",not protocol._reading_paused and protocol.pause_calls==0)
        stream.feed_data(b"x")
        require("above_high_water_pauses",protocol._reading_paused and protocol.pause_calls==1)
        drained=await stream.readany()
        require("drain_bytes_exact",drained==b"x"*(2**17+1))
        require("below_low_water_resumes_on_drain",not protocol._reading_paused and protocol.resume_calls>=1)
        actual_resume_atoms=atoms()
        qualify_resume(actual_resume_atoms)
        rejected=[]
        for name,alter in (
            ("still_paused",lambda a:a.update(paused=True)),
            ("zero_resume_callbacks",lambda a:a.update(resume_calls=0)),
            ("wrong_drained_bytes",lambda a:a.update(drained_exact=False,drained_length=0)),
            ("altered_watermark",lambda a:a.update(watermarks=[2**17,2**18]))):
            phase="contradiction_"+name;flush()
            wrong=copy.deepcopy(actual_resume_atoms);alter(wrong)
            try:qualify_resume(wrong)
            except AssertionError:rejected.append(name)
            else:raise AssertionError("Flow evaluator accepted "+name)
        require("four_semantic_contradictions_rejected",len(rejected)==4)
        stream.feed_eof()
        require("EOF_resume_parser_false_contract_supported",stream.at_eof() and not protocol._reading_paused)
        protocol.resume_reading()
        require("explicit_repeat_resume_idempotently_unpaused",not protocol._reading_paused and protocol.resume_calls>=1)
        complete=True;phase="complete";flush()
        result={"facts":facts,"observations":observations,"actual_resume_atoms":actual_resume_atoms,
            "final_atoms":atoms(),"contradictions_rejected":rejected,"complete":True,
            "scope":"Pure real StreamReader/socket-free predecoded flow stub, not real HTTP boundary",
            "source_authority":"Installed aiohttp streams.py _read_nowait_chunk resumes for each drained chunk below low watermark; invocation count is not unique",
            "old_missing_atoms":"Remain NOT_RETAINED; these counts are fresh measurements only"}
        (ROOT/"results/flow-controls-result.json").write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result,indent=2))
    finally:
        error=sys.exc_info()[0]
        flush(error.__name__ if error else None)
if __name__=="__main__":asyncio.run(main())
