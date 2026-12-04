"""Fixed observed contour only. All acceptance uses recorded geometry/point/hit associations."""
import math
def mapping(p):
    r=p["rect"];radius={"batch-files":10.0,"batch-results-title":0.0}[p["focusId"]]
    border=1.0 if radius else 0.0
    assert p["radii"]==[f"{int(radius)}px"]*4,"unsupported contour"
    assert p["borders"]==[f"{int(border)}px"]*4,"unsupported border"
    assert p["borderStyles"]==(["solid"]*4 if border else ["none"]*4),"unsupported border paint"
    assert r["width"]==r["right"]-r["left"] and r["height"]==r["bottom"]-r["top"]
    assert r["width"]>0 and r["height"]>0 and min(r["width"],r["height"])>=2*radius,"unsupported overlap"
    assert p["outlineWidth"]=="3px" and p["outlineOffset"]=="3px","unsupported outline"
    assert p["pointerEvents"]=="auto" and float(p["opacity"])>0,"unsupported hit provenance"
    l,t,rr,b=r["left"],r["top"],r["right"],r["bottom"];cx=(l+rr)/2;cy=(t+b)/2
    result={}
    def add(k,x,y,kind):result[k]=(x,y,kind)
    for i,(x,y) in enumerate(((l,t),(rr-1,t),(l,b-1),(rr-1,b-1),(cx,cy))):add("original-element-"+str(i),x,y,"element")
    for i,(x,y) in enumerate(((l-3,cy),(rr+3,cy),(cx,t-3),(cx,b+3))):add("original-outline-"+str(i),x,y,"outline")
    for key,x,y,sx,sy in (("tl",l+radius,t+radius,-1,-1),("tr",rr-radius,t+radius,1,-1),
        ("bl",l+radius,b-radius,-1,1),("br",rr-radius,b-radius,1,1)):
        if radius:
            add("border-arc-"+key,x+sx*(radius-border/2)/math.sqrt(2),y+sy*(radius-border/2)/math.sqrt(2),"paint")
            add("outline-arc-"+key,x+sx*(radius+4.5)/math.sqrt(2),y+sy*(radius+4.5)/math.sqrt(2),"outline")
        else:add("outline-corner-"+key,x+sx*4.5,y+sy*4.5,"outline")
    if border:
        for key,x,y in (("top",cx,t+border/2),("bottom",cx,b-border/2),("left",l+border/2,cy),("right",rr-border/2,cy)):
            add("border-"+key,x,y,"paint")
    add("center",cx,cy,"paint")
    return result,radius

def evaluate_occlusion(a):
    p=a["paint"]
    assert p["version"]==1 and p["focusId"]==a["id"],"point provenance"
    for key in ("rect","viewport","scroll","helperSerial","transitionHelperMark"):assert p[key]==a[key],"capture association"
    assert p["helperSerial"]==p["transitionHelperMark"] and a["nativeBefore"] and not a["helperAfterTransition"],"native/late helper"
    expected,radius=mapping(p)
    r=p["rect"];v=p["viewport"]
    assert 0<=r["left"]<=r["right"]<=v["width"] and 0<=r["top"]<=r["bottom"]<=v["height"],"strict actual full rect"
    assert 0<=r["left"]-6 and r["right"]+6<=v["width"] and 0<=r["top"]-6 and r["bottom"]+6<=v["height"],"strict actual full outline"
    assert len(p["points"])==len(expected) and len({x["key"] for x in p["points"]})==len(expected),"missing/duplicate witness"
    rect=p["rect"]
    def inside(x,y):
        if not(rect["left"]<=x<=rect["right"] and rect["top"]<=y<=rect["bottom"]):return False
        if not radius:return True
        xx=max(rect["left"]+radius,min(x,rect["right"]-radius))
        yy=max(rect["top"]+radius,min(y,rect["bottom"]-radius))
        return (x-xx)**2+(y-yy)**2<=radius**2
    for point in p["points"]:
        x,y,kind=expected[point["key"]]
        # Exact CSS-derived points, not a viewport epsilon or accepted supplied booleans.
        assert (point["x"],point["y"],point["kind"])==(x,y,kind),"swapped/incorrect witness"
        hit=point["hit"];stack=point["stack"]
        assert hit and stack and hit==stack[0],"missing hit/stack provenance"
        assert hit["relationship"] in ("focus","descendant","ancestor"),"unrelated top hit"
        assert all(n["relationship"] in ("focus","descendant","ancestor") for n in stack),"unrelated paint layer"
        assert any(n["relationship"] in ("focus","ancestor") for n in stack),"unrelated stack"
        if kind=="paint" or (kind=="element" and inside(x,y)):
            assert hit["relationship"] in ("focus","descendant"),"ancestor at painted point"
        if hit["relationship"]=="focus":assert hit["id"]==a["id"],"wrong focus hit identity"
