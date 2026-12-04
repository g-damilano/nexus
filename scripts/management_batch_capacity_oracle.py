"""Pure capacity trace controls; no app imports or UI simulation claim."""
import json


def qualify_capacity(trace):
    expected = {
        "rows": 512, "shown_rows": 512, "empty_caption_hidden": True,
        "old_metadata_exact": True, "fences_retained": True,
        "file_reads": 1, "batch_posts": 1, "submit_disabled": True,
    }
    if set(trace) != set(expected) or any(
        type(trace[k]) is not type(value) or trace[k] != value
        for k, value in expected.items()
    ):
        raise AssertionError("Capacity retained-feedback/zero-extra-read-write predicate failed")


def controls():
    positive = {
        "rows":512,"shown_rows":512,"empty_caption_hidden":True,
        "old_metadata_exact":True,"fences_retained":True,
        "file_reads":1,"batch_posts":1,"submit_disabled":True,
    }
    qualify_capacity(positive)
    rejected = {}
    for name, field, value in (
        ("visible_false_empty","empty_caption_hidden",False),
        ("lost_old_metadata","old_metadata_exact",False),
        ("capacity_overrun","rows",513),
        ("extra_POST","batch_posts",2),
        ("extra_read","file_reads",2),
        ("lost_fence","fences_retained",False),
        ("lost_rendered_row","shown_rows",511),
    ):
        try:
            qualify_capacity({**positive,field:value})
        except AssertionError:
            rejected[name] = True
        else:
            raise AssertionError("Negative capacity control was accepted: "+name)
    return {"positive":True,"negative_controls":rejected,"scope":"Pure evaluator, not application evidence"}


if __name__ == "__main__":
    print(json.dumps(controls()))
