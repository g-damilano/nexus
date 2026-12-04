from paint_evaluator import evaluate_occlusion
"""Two original semantic focus oracles, no title-visibility proxy."""
def evaluate(atom,kind):
    expected={"validation":("batch-files","button","VPN profiles (.ovpn)"),
        "results":("batch-results-title","heading","Per-file results")}[kind]
    assert (atom["id"],atom["role"],atom["name"])==expected,"meaningful activeElement"
    assert atom["visible"] and not atom["disabled"],"visible enabled activeElement"
    assert atom["focusVisible"] and atom["outlineWidth"]>0 and atom["outlineStyle"] not in ("none","hidden"),"visible focus outline"
    assert atom["outlineColor"] not in ("transparent","rgba(0, 0, 0, 0)"),"opaque focus outline"
    assert atom["fullRect"] and atom["fullOutline"] and not atom["clipped"],"full viewport/ancestor containment"
    evaluate_occlusion(atom)
    assert atom["nativeBefore"] and not atom["helperAfterTransition"],"native provenance/no late helper"
    assert atom["transitionComplete"],"completed actual transition"
    if kind=="validation":assert atom["blocker"]=="Each file must be at most 1 MiB." and atom["submitDisabled"],"discoverable blocker"

def controls():
    from copy import deepcopy
    good=dict(id="batch-results-title",role="heading",name="Per-file results",visible=True,disabled=False,
        focusVisible=True,outlineWidth=3,outlineStyle="solid",outlineColor="rgb(0, 0, 255)",
        fullRect=True,fullOutline=True,clipped=False,unoccluded=True,nativeBefore=True,
        helperAfterTransition=False,transitionComplete=True)
    evaluate(good,"results")
    rejected=[]
    for label,delta in (
        ("title_visible_other_activeElement",{"id":"batch-submit","role":"button","name":"Import reviewed files"}),
        ("hidden_focus",{"visible":False}),("disabled_focus",{"disabled":True}),
        ("clipped_outline",{"fullOutline":False}),("ancestor_clip",{"clipped":True}),
        ("occluded_outline",{"unoccluded":False}),("late_helper_focus",{"helperAfterTransition":True}),
        ("no_native_input",{"nativeBefore":False}),("no_visible_outline",{"focusVisible":False})):
        bad=deepcopy(good);bad.update(delta)
        try:evaluate(bad,"results")
        except AssertionError:rejected.append(label)
        else:raise AssertionError("Contradiction accepted")
    validation=good|dict(id="batch-files",role="button",name="VPN profiles (.ovpn)",
        blocker="Each file must be at most 1 MiB.",submitDisabled=True)
    evaluate(validation,"validation")
    return {"positive_oracles":2,"negative_rejected":rejected,"network":False}
