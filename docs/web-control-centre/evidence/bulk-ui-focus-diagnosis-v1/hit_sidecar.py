"""Read-only observation at original samples; no application, focus, geometry or oracle mutation."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class DiagnosticStop(RuntimeError):
    """Stop if original assertion unexpectedly returns, without running another transition."""

async def observe_hits(cdp,output,atom):
    source=(ROOT/"hit_observation.js").read_text()
    detail=await cdp.evaluate("("+source+")("+json.dumps(atom)+")")
    target=output/"original-sample-hits.json"
    target.write_text(json.dumps(detail,indent=2)+"\n")
    # Accessible names are obtained through AX, never raw node text/value/innerHTML.
    doc=await cdp.call("DOM.getDocument")
    for entry in detail["elements"]:
        node=await cdp.call("DOM.querySelector",nodeId=doc["root"]["nodeId"],selector=entry["selector"])
        ax=await cdp.call("Accessibility.getPartialAXTree",nodeId=node["nodeId"],fetchRelatives=False)
        entry["AX"]=[{"ignored":n.get("ignored",False),"role":n.get("role",{}).get("value"),
            "safeName":n.get("name",{}).get("value")} for n in ax["nodes"]]
        target.write_text(json.dumps(detail,indent=2)+"\n")
