"""Compare installed-only code metadata with the frozen expected artifact."""
import json
from pathlib import Path


def verify(observed, expected, baseline, count):
    if len(observed["package_sha256"]) != count or observed["package_sha256"] != expected["package_sha256"]:
        raise ValueError("Installed package count/hash mismatch")
    if observed["entries"] != expected["entries"] or len(observed["entries"]) != 5:
        raise ValueError("Installed console metadata mismatch")
    for field in ("dependencies", "console_wrapper_sha256", "python"):
        if observed[field] != baseline[field]:
            raise ValueError("Installed baseline mismatch: " + field)
    if observed["no_package_bytecode_or_links"] is not True:
        raise ValueError("Installed package safety mismatch")


if __name__ == "__main__":
    verify(json.loads(Path("/candidate-proof.json").read_bytes()),
           json.loads(Path("/candidate-expected.json").read_bytes()),
           json.loads(Path("/candidate-baseline.json").read_bytes()), 95)
