"""One parametric changed-oracle cohort, same evaluator/mapping as actual records."""
import copy
import json
from pathlib import Path
from paint_evaluator import mapping
from focus_evaluator import evaluate
ROOT=Path(__file__).resolve().parent
def positive(kind):
    focus="batch-files" if kind=="validation" else "batch-results-title"
    radius=10 if kind=="validation" else 0
    r=dict(left=33.,top=100.,right=272.,bottom=144.,width=239.,height=44.)
    a=dict(id=focus,role="button" if radius else "heading",name="VPN profiles (.ovpn)" if radius else "Per-file results",
        visible=True,disabled=False,focusVisible=True,outlineWidth=3,outlineOffset=3,outlineStyle="solid",outlineColor="rgb(36, 90, 145)",
        fullRect=True,fullOutline=True,clipped=False,nativeBefore=True,helperAfterTransition=False,transitionComplete=True,
        blocker="Each file must be at most 1 MiB.",submitDisabled=True,rect=r,viewport=dict(width=320,height=800),
        scroll=dict(x=0,y=0),helperSerial=2,transitionHelperMark=2)
    p=dict(version=1,focusId=focus,rect=r,viewport=a["viewport"],scroll=a["scroll"],helperSerial=2,transitionHelperMark=2,
        radii=[f"{radius}px"]*4,borders=["1px" if radius else "0px"]*4,
        borderStyles=["solid" if radius else "none"]*4,outlineWidth="3px",outlineOffset="3px",
        pointerEvents="auto",opacity="1")
    points,_=mapping(p)
    target=dict(tag="INPUT" if radius else "H4",id=focus,classes=[],relationship="focus")
    ancestor=dict(tag="DIV",id="parent",classes=[],relationship="ancestor")
    p["points"]=[]
    for key,(x,y,k) in points.items():
        hit=ancestor if k=="outline" or (radius and key in ("original-element-0","original-element-1","original-element-2","original-element-3")) else target
        p["points"].append(dict(key=key,x=x,y=y,kind=k,hit=copy.deepcopy(hit),
            stack=[copy.deepcopy(target),copy.deepcopy(ancestor)] if hit is target else [copy.deepcopy(ancestor)]))
    a["paint"]=p;return a
rejected=[]
for kind in ("validation","results"):evaluate(positive(kind),kind)
good=positive("validation")
def reject(label,change):
    a=copy.deepcopy(good);change(a)
    try:evaluate(a,"validation")
    except (AssertionError,KeyError,ValueError,TypeError):rejected.append(label)
    else:raise AssertionError("Contradiction accepted: "+label)
def overlay(a,key):
    p=next(p for p in a["paint"]["points"] if p["key"]==key)
    p["hit"]=dict(tag="DIV",id="overlay",classes=[],relationship="unrelated");p["stack"].insert(0,p["hit"])
for p in good["paint"]["points"]:reject("overlay:"+p["key"],lambda a,key=p["key"]:overlay(a,key))
heading=positive("results")
for point in heading["paint"]["points"]:
    bad=copy.deepcopy(heading);overlay(bad,point["key"])
    try:evaluate(bad,"results")
    except AssertionError:rejected.append("heading-overlay:"+point["key"])
    else:raise AssertionError("Heading overlay accepted")
for key in ("border-arc-tl","border-top","center"):
    def ancestor(a,key=key):
        p=next(p for p in a["paint"]["points"] if p["key"]==key)
        p["hit"]=dict(tag="DIV",id="parent",classes=[],relationship="ancestor");p["stack"]=[p["hit"]]
    reject("ancestor-painted:"+key,ancestor)
reject("missing-witness",lambda a:a["paint"]["points"].pop())
reject("swapped-witness",lambda a:a["paint"]["points"][0].update(key=a["paint"]["points"][1]["key"]))
reject("wrong-coordinate",lambda a:a["paint"]["points"][0].update(x=34.))
reject("missing-hit",lambda a:a["paint"]["points"][0].update(hit=None))
reject("missing-native",lambda a:a.update(nativeBefore=False))
reject("late-helper",lambda a:a.update(helperAfterTransition=True))
reject("wrong-provenance",lambda a:a["paint"].update(focusId="other"))
reject("unsupported-contour",lambda a:a["paint"].update(radii=["10px 5px"]*4))
reject("unsupported-border",lambda a:a["paint"].update(borders=["2px"]*4))
def original_overflow(a):
    old=json.loads(Path("G:/NexusQualification/biui-ir2l/appdata/Temp/opencode/nexus-diagnostics-browser-awf_5zwf/validation-320.json").read_bytes())
    assert old["rect"]["bottom"]==800.125 and old["outlineRect"]["bottom"]==806.125
    a.update(old)
reject("original-viewport-overflow800.125/806.125",original_overflow)
reject("ancestor-clip",lambda a:a.update(clipped=True))
result=dict(positive=2,negative_rejected=rejected,scope="Changed paint-aware oracle only; no browser/old cohort")
(ROOT/"results/changed-controls.json").write_text(json.dumps(result,indent=2)+"\n")
print("Changed oracle2positive/",len(rejected),"negative PASS")
