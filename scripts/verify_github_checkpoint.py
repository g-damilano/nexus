"""Read a committed increment back from GitHub without writing remote state.

Run with the supported Python interpreter from any directory. Git and the
authenticated GitHub CLI must be available. Compare committed bytes, not working
tree line endings. This verifies custody only, never execution or acceptance.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]


def command(*args: str) -> bytes:
    return subprocess.run(args, cwd=ROOT, check=True, capture_output=True).stdout


def git(*args: str) -> bytes:
    return command("git", "-c", f"safe.directory={ROOT.as_posix()}", *args)


def api(path: str) -> dict:
    return json.loads(command("gh", "api", path))


def verify(repository: str, revision: str, branch: str) -> dict:
    sha = git("rev-parse", f"{revision}^{{commit}}").decode().strip()
    local_parent = git("rev-parse", f"{sha}^").decode().strip()
    remote = api(f"repos/{repository}/git/commits/{sha}")
    if remote["sha"] != sha or remote["parents"][0]["sha"] != local_parent:
        raise ValueError("Remote commit or parent identity mismatch")
    tree = git("rev-parse", f"{sha}^{{tree}}").decode().strip()
    if remote["tree"]["sha"] != tree:
        raise ValueError("Remote source tree identity mismatch")
    head = api(f"repos/{repository}/git/ref/heads/{branch}")["object"]["sha"]
    if head != sha:
        raise ValueError(f"Branch changed: expected {sha}, observed {head}")
    paths = git("diff-tree", "--no-commit-id", "--name-only", "-r", "-z", sha).decode().split("\0")
    results = []
    blobs = {}
    for path in filter(None, paths):
        blob = git("rev-parse", f"{sha}:{path}").decode().strip()
        expected = git("show", f"{sha}:{path}")
        if blob not in blobs:
            blobs[blob] = api(f"repos/{repository}/git/blobs/{blob}")
        response = blobs[blob]
        if response["encoding"] != "base64":
            raise ValueError(f"Unsupported remote encoding: {path}")
        observed = base64.b64decode(response["content"])
        if observed != expected or response["sha"] != blob:
            raise ValueError(f"Remote content mismatch: {path}")
        results.append({
            "path": path, "blob": blob,
            "sha256": hashlib.sha256(expected).hexdigest(),
            "bytes": len(expected), "readback": "PASS",
        })
    return {
        "repository": repository, "branch": branch, "commit": sha,
        "parent": local_parent, "changed_paths": results,
        "tree": tree, "unique_remote_blobs": len(blobs),
        "scope": "exact remote custody; no execution, usability or convergence claim",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default="g-damilano/nexus")
    parser.add_argument("--revision", default="HEAD")
    parser.add_argument("--branch", default="feature/web-control-centre-v01")
    args = parser.parse_args()
    print(json.dumps(verify(args.repository, args.revision, args.branch), indent=2))
