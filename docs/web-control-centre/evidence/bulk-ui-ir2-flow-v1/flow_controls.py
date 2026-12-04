"""Pure real-StreamReader/stub-contract controls; no Nexus/listener/HTTP parser."""
import asyncio
import json
from pathlib import Path
from aiohttp import StreamReader
from flow_protocol import FlowProtocol
ROOT=Path(__file__).resolve().parent
async def main():
    facts={}
    def require(name,value):
        facts[name]=value is True
        (ROOT/"results/flow-controls-progress.json").write_text(json.dumps(facts,indent=2)+"\n")
        if value is not True:raise AssertionError(name)
    protocol=FlowProtocol()
    stream=StreamReader(protocol,2**16,loop=asyncio.get_running_loop())
    require("unchanged_low65536_high131072",stream.get_read_buffer_limits()==(2**16,2**17))
    stream.feed_data(b"x"*(2**17))
    require("at_high_water_not_paused",not protocol._reading_paused and protocol.pause_calls==0)
    stream.feed_data(b"x")
    require("above_high_water_pauses",protocol._reading_paused and protocol.pause_calls==1)
    drained=await stream.readany()
    require("drain_bytes_exact",drained==b"x"*(2**17+1))
    require("below_low_water_resumes_on_drain",not protocol._reading_paused and protocol.resume_calls==1)
    stream.feed_eof()
    require("EOF_resume_parser_false_contract_supported",stream.at_eof() and not protocol._reading_paused)
    result={"facts":facts,"scope":"Pure socket-free predecoded transport-flow stub contract, not real HTTP/OS transport boundary",
            "limits_unchanged":True,"Nexus_imports":0,"listeners":0}
    (ROOT/"results/flow-controls-result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":asyncio.run(main())
