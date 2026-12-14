import hashlib
import re
from pathlib import Path

d = Path(r"H:\nexus-wcc-v01\docs\web-control-centre\evidence\provider-sample-outcomes-receipt-20261214")
for name in ["red.log", "green.log", "red-correction.log", "green-correction.log",
           "baseline-combined.txt", "baseline-verifier.txt", "baseline-executor.txt"]:
    raw = (d / name).read_bytes()
    print(name, len(raw), hashlib.sha256(raw).hexdigest())

repo = Path(r"H:\nexus-wcc-v01")
for rel in ["src/nexus/executors/connection_executor.py",
            "nexus/executors/connection_executor.py",
            "src/nexus/management/provider_sample_verifier.py",
            "nexus/management/provider_sample_verifier.py",
            "tests/test_connection_executor.py",
            "tests/test_provider_sample_verifier.py",
            "docs/web-control-centre/provider-sample-runner-contract-20261214.md",
            "docs/web-control-centre/provider-sample-outcomes-receipt-20261214.md"]:
    raw = (repo / rel).read_bytes()
    print(rel, len(raw), hashlib.sha256(raw).hexdigest())

# Machine-validate the 64-hex strings embedded in the receipt.
receipt = (repo / "docs/web-control-centre/provider-sample-outcomes-receipt-20261214.md").read_text(encoding="utf-8")
for m in re.finditer(r"\b[0-9a-f]{16,}\b", receipt):
    token = m.group(0)
    print("receipt token:", len(token), token, "64-hex" if len(token) == 64 and re.fullmatch(r"[0-9a-f]{64}", token) else "SHORT/INVALID")