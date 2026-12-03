"""Custody-verifier controls; no GitHub or subprocess execution."""
import base64
import importlib.util
from pathlib import Path

import pytest


SPEC = importlib.util.spec_from_file_location(
    "verify_checkpoint", Path(__file__).parents[1] / "scripts/verify_github_checkpoint.py"
)
verifier = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verifier)


def setup_verifier(monkeypatch, *, remote_tree="tree", body=b"same-source"):
    calls = []

    def git(*args):
        if args[0] == "diff-tree":
            return b"src/nexus/shared.py\0nexus/shared.py\0"
        if args[0] == "show":
            return b"same-source"
        target = args[1]
        if target.endswith("^{commit}"):
            return b"commit"
        if target.endswith("^{tree}"):
            return b"tree"
        if target.endswith("^"):
            return b"parent"
        return b"blob"

    def api(path):
        calls.append(path)
        if "/git/commits/" in path:
            return {"sha": "commit", "parents": [{"sha": "parent"}],
                    "tree": {"sha": remote_tree}}
        if "/git/ref/" in path:
            return {"object": {"sha": "commit"}}
        return {"sha": "blob", "encoding": "base64",
                "content": base64.b64encode(body).decode()}

    monkeypatch.setattr(verifier, "git", git)
    monkeypatch.setattr(verifier, "api", api)
    return calls


def test_exact_mirrors_reuse_one_remote_blob_but_verify_both_paths(monkeypatch):
    calls = setup_verifier(monkeypatch)
    result = verifier.verify("owner/repository", "HEAD", "feature")
    assert len(result["changed_paths"]) == 2
    assert result["unique_remote_blobs"] == 1
    assert sum("/git/blobs/" in path for path in calls) == 1
    assert all(item["readback"] == "PASS" for item in result["changed_paths"])


def test_wrong_remote_tree_fails_before_blob_acceptance(monkeypatch):
    calls = setup_verifier(monkeypatch, remote_tree="other-tree")
    with pytest.raises(ValueError, match="tree identity"):
        verifier.verify("owner/repository", "HEAD", "feature")
    assert not any("/git/blobs/" in path for path in calls)


def test_content_mismatch_remains_a_failure(monkeypatch):
    setup_verifier(monkeypatch, body=b"not-the-source")
    with pytest.raises(ValueError, match="content mismatch"):
        verifier.verify("owner/repository", "HEAD", "feature")
