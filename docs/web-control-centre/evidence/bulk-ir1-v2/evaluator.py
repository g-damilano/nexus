"""Independent observation evaluator; no application imports."""
import copy
import json


def evaluate(obs, expected):
    assert set(obs) == {"ledger", "files", "members", "calls", "claims"}
    body = obs["ledger"]
    assert set(body) == {"outcome", "reasons", "results", "live_verification", "runtime_applied"}
    assert body["live_verification"] == "not_run" and body["runtime_applied"] is False
    assert body["outcome"] == expected["outcome"]
    assert body["reasons"] == expected["reasons"]
    assert len(body["results"]) == len(expected["rows"])
    for i, (actual, wanted) in enumerate(zip(body["results"], expected["rows"])):
        assert set(actual) == {"index", "outcome", "reasons", "profile"}
        assert actual == {"index": i, **wanted}
        if actual["profile"] is not None:
            assert set(actual["profile"]) <= {
                "endpoint_id", "region", "status", "connectivity", "credential_requirement"}
            assert actual["profile"]["connectivity"] == "unverified"
    assert obs["files"] == expected["files"]
    assert obs["members"] == expected["members"]
    assert obs["calls"] == expected["calls"]
    assert obs["claims"] == []  # No retry/atomic/installed/live assertions authorized.
    for canary in ("REVIEW_PRIVATE_CANARY", "content_base64", "dependencies", "host_path", "sha256"):
        assert canary not in json.dumps(body)


def controls():
    expected = {
        "outcome": "unconfirmed", "reasons": ["import_unconfirmed"],
        "rows": [
            {"outcome": "accepted", "reasons": [], "profile": {
                "endpoint_id": "North:a", "region": "North", "status": "static_valid",
                "connectivity": "unverified"}},
            {"outcome": "unconfirmed", "reasons": ["profile_import_unconfirmed"], "profile": None},
            {"outcome": "not_attempted", "reasons": ["prior_import_unconfirmed"], "profile": None}],
        "files": {"North/a.ovpn": b"original"}, "members": ["North:existing"],
        "calls": ["a.ovpn", "b.ovpn"]}
    correct = {"ledger": {
        "outcome": expected["outcome"], "reasons": expected["reasons"],
        "results": [{"index": i, **copy.deepcopy(r)} for i, r in enumerate(expected["rows"])],
        "live_verification": "not_run", "runtime_applied": False},
        "files": copy.deepcopy(expected["files"]), "members": expected["members"][:],
        "calls": expected["calls"][:], "claims": []}
    evaluate(correct, expected)
    for control in range(1, 10):
        bad = copy.deepcopy(correct)
        rows = bad["ledger"]["results"]
        if control == 1:
            rows.pop()
        elif control == 2:
            rows.append(copy.deepcopy(rows[0]))
        elif control == 3:
            rows[0], rows[1] = rows[1], rows[0]
        elif control == 4:
            bad["files"]["North/a.ovpn"] = b"overwritten"
        elif control == 5:
            bad["claims"].append("unconfirmed safe to retry")
        elif control == 6:
            bad["calls"].append("c.ovpn")
        elif control == 7:
            bad["members"].append("North:a")
        elif control == 8:
            rows[0]["profile"]["raw"] = "REVIEW_PRIVATE_CANARY"
        else:
            bad["claims"].append("atomic exactly-once installed live")
        try:
            evaluate(bad, expected)
        except AssertionError:
            continue
        raise AssertionError(f"Evaluator accepted C{control:02}")
    print("Evaluator positive PASS; C01-C09 rejected (9/9). Application not imported.")


if __name__ == "__main__":
    controls()
