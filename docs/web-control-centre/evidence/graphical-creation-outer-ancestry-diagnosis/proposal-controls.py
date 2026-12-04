"""Pure review model, NOT an implemented observer or launch authorization.

Only the proposed preparation boundary is modeled. Actual child/WSH/app
identity, source, graph, UI, exit and EOF assertions remain separate and
unchanged. No OS/process/native queries, imports, launch or cleanup.
"""


def may_freeze_self(own_pid, samples):
    if len(samples) != 1:
        return False
    sample = samples[0]
    return (
        sample.get("pid") == own_pid
        and bool(sample.get("path"))
        and bool(sample.get("CLI"))
        and isinstance(sample.get("creation"), int)
        and sample["creation"] > 0
    )


def controls():
    own = {"pid": 500, "parent": 400, "path": "synthetic observer",
           "CLI": "synthetic fixed source entry", "creation": 1000}
    cases = [
        ("self_only_no_older_ancestry_required", [own], True),
        ("self_parent_zero_no_root_lookup", [dict(own, parent=0)], True),
        ("self_parent_missing_from_snapshot", [dict(own, parent=999)], True),
        ("missing_self", [], False),
        ("wrong_self_PID", [dict(own, pid=501)], False),
        ("ambiguous_self", [own, own], False),
        ("unavailable_self_path", [dict(own, path=None)], False),
        ("unavailable_self_CLI", [dict(own, CLI=None)], False),
        ("unavailable_self_creation", [dict(own, creation=None)], False),
        ("invalid_self_creation", [dict(own, creation=0)], False),
    ]
    results = []
    for name, samples, expected in cases:
        actual = may_freeze_self(500, samples)
        assert actual is expected, name
        results.append((name, expected, actual))
    return results


if __name__ == "__main__":
    rows = controls()
    print("PASS_PURE_PROPOSAL_MODEL: %d/%d; OS queries=0; launches=0" %
          (len(rows), len(rows)))
