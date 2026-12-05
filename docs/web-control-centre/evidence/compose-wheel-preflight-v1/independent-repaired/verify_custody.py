"""Public snapshot-only source custody comparison. Does not run retained driver."""
import difflib
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parent
old = root.parent / "candidate/scripts/management_compose_bundle.py"
new = root / "candidate/scripts/management_compose_bundle.py"
normalize = lambda b: b.replace(b"\r\n", b"\n")
expected = normalize(old.read_bytes()).replace(
    b"import ipaddress\n", b"import ipaddress\nimport io\n"
).replace(b"zipfile.ZipFile(wheel)", b"zipfile.ZipFile(io.BytesIO(wheel_bytes))")
assert normalize(new.read_bytes()) == expected
assert (root/"test_adversarial.py").read_bytes() == (root.parent/"test_adversarial.py").read_bytes()
assert (root/"test_adversarial.py").read_bytes() == (root/"candidate/tests/test_compose_wheel_counterexamples_v1.py").read_bytes()
assert (root/"candidate/tests/test_management_compose_bundle.py").read_bytes() == (
    root.parent/"candidate/tests/test_management_compose_bundle.py").read_bytes()
assert hashlib.sha256((root/"replay.py").read_bytes()).hexdigest() == "4cdf91b1c84c8d429116e4489e6009757da3df54ce9d4403924e589947038e31"
paths = [new, root/"candidate/tests/test_management_compose_bundle.py",
         root/"test_adversarial.py", root/"candidate/tests/test_compose_wheel_counterexamples_v1.py",
         root/"replay.py", root/"replay-v2.py", root/"run_review.py"]
result = {"status": "PASS_PUBLIC_SOURCE_CUSTODY", "only_producer_changes": [
    "import io", "ZipFile(io.BytesIO(wheel_bytes))"],
    "unchanged_witness_exact_bytes": True, "unchanged_44_test_source_exact_bytes": True,
    "producer_raw_sha256": hashlib.sha256(new.read_bytes()).hexdigest(),
    "producer_lf_sha256": hashlib.sha256(normalize(new.read_bytes())).hexdigest(),
    "source_sha256": {str(p.relative_to(root)).replace("\\", "/"):
                      hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
assert result["producer_raw_sha256"] == "cfda0704ef2436e103c307c412669c001e3d52729efe8cef5c557a29beaaeb81"
assert result["producer_lf_sha256"] == "0fc91513f9785d0a7f863f658fe927efb6c265962bb7f5b2dee2ef9e163dee67"
(root/"source-custody.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
print(json.dumps(result, indent=2))
