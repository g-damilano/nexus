"""Strict cross-route trace controls; pure evaluator, not UI simulation."""
import copy
import json


def qualify(trace):
    assert set(trace)=={"blocked","fresh","metadata_retained","batch_guard_no_reads_posts","helper_controls"}
    assert len(trace["blocked"])==4
    for row in trace["blocked"]:
        assert row["file_reads"]==0 and row["single_posts"]==0
    assert trace["fresh"]=={"file_reads":1,"single_posts":1,"status":201,"exact_body_and_bytes":True}
    for key in ("metadata_retained","batch_guard_no_reads_posts","helper_controls"):
        assert trace[key] is True


def controls():
    positive={"blocked":[{"file_reads":0,"single_posts":0} for _ in range(4)],
        "fresh":{"file_reads":1,"single_posts":1,"status":201,"exact_body_and_bytes":True},
        "metadata_retained":True,"batch_guard_no_reads_posts":True,"helper_controls":True}
    qualify(positive)
    mutations={
        "unconfirmed_read":lambda t:t["blocked"][0].update(file_reads=1),
        "accepted_POST":lambda t:t["blocked"][1].update(single_posts=1),
        "alias_POST":lambda t:t["blocked"][2].update(single_posts=1),
        "blanket_disable_fresh":lambda t:t["fresh"].update(single_posts=0),
        "fresh_not_accepted":lambda t:t["fresh"].update(status=409),
        "lost_metadata":lambda t:t.update(metadata_retained=False),
        "batch_flag_bypass":lambda t:t.update(batch_guard_no_reads_posts=False),
    }
    negative={}
    for name,mutate in mutations.items():
        row=copy.deepcopy(positive)
        mutate(row)
        try:qualify(row)
        except AssertionError:negative[name]=True
        else:raise AssertionError("Contradictory trace accepted: "+name)
    return {"positive":True,"negatives":negative,"scope":"Pure evaluator only"}


if __name__=="__main__":
    print(json.dumps(controls()))
