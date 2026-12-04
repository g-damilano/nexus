"""Independent capacity observation evaluator; no target imports."""
import json
def qualify(actual):
    expected={"rows":512,"shown_rows":512,"empty_hidden":True,"old_metadata_exact":True,
        "fence_retained":True,"file_reads":1,"batch_posts":1,"submit_disabled":True}
    assert set(actual)==set(expected)
    assert all(type(actual[k]) is type(v) and actual[k]==v for k,v in expected.items())
def controls():
    good={"rows":512,"shown_rows":512,"empty_hidden":True,"old_metadata_exact":True,
        "fence_retained":True,"file_reads":1,"batch_posts":1,"submit_disabled":True}
    qualify(good);rejected=[]
    for key,value in (("rows",513),("shown_rows",511),("empty_hidden",False),
        ("old_metadata_exact",False),("fence_retained",False),("file_reads",2),
        ("batch_posts",2),("submit_disabled",False)):
        try:qualify({**good,key:value})
        except AssertionError:rejected.append(key)
        else:raise AssertionError("Capacity evaluator accepted "+key)
    return {"positive":"PASS","contradictory_negatives_rejected":rejected,
            "scope":"Evaluator only; not capacity runtime proof"}
if __name__=="__main__":print(json.dumps(controls(),indent=2))
