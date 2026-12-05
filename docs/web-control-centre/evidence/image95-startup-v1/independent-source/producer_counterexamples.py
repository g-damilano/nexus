"""Independent synthetic producer controls; no real artifact qualification."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import zipfile

BASE = Path("G:/NexusQualification/integrate-ux-docker-v1")
ROOT = Path("G:/NexusQualification/image95-binding-independent-v1")
spec = importlib.util.spec_from_file_location("review_producer", BASE / "scripts/management_compose_bundle.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
rows = []
original = (m.WHEEL_SHA256, m.NATIVE95_WHEEL_SHA256)
with tempfile.TemporaryDirectory(dir=ROOT) as td:
    root = Path(td)
    for count in (93, 95):
        wheel = root / f"{count}.whl"
        package = {f"nexus/x{i}.py": f"# {i}\n".encode() for i in range(count)}
        entries = {"nexus-management": "nexus.management.bootstrap:main",
                   **{f"fixture{i}": "fixture:main" for i in range(4)}}
        with zipfile.ZipFile(wheel, "w") as z:
            for name, data in package.items():
                z.writestr(name, data)
            z.writestr("fixture.dist-info/entry_points.txt",
                       "[console_scripts]\n" + "\n".join(f"{k}={v}" for k, v in entries.items()))
        pin = hashlib.sha256(wheel.read_bytes()).hexdigest()
        setattr(m, "WHEEL_SHA256" if count == 93 else "NATIVE95_WHEEL_SHA256", pin)
        proof = root / f"{count}.json"
        proof.write_text(json.dumps({"package_sha256": {k: hashlib.sha256(v).hexdigest() for k,v in package.items()},
                                     "entries": entries}))
        images = [m.NATIVE95_IMAGE_ID,
                  "sha256:0337463db09b2ebe8088a108b5e6a25b5b79e3d89d211f7ff455f4e53ddb699f",
                  "sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1",
                  "sha256:" + "b" * 64,
                  m.NATIVE95_IMAGE_ID.upper(), m.NATIVE95_IMAGE_ID + "\0",
                  m.NATIVE95_IMAGE_ID + " "]
        for i, image in enumerate(images):
            expected = (count == 95 and i == 0) or (count == 93 and 1 <= i <= 3)
            out = root / f"out{count}-{i}"
            try:
                manifest = m.generate(out, wheel, proof, image, "nexus-review", "nexus-review-state",
                                      18898, "a"*40, network_subnet="10.254.253.16/28")
                accepted = True
                assert manifest["wheel_sha256"] == pin
                assert len(manifest["package_sha256"]) == count
                assert manifest["image_id"] == image
            except ValueError:
                accepted = False
            assert accepted == expected, (count, i, accepted)
            assert out.exists() == accepted
            rows.append({"count": count, "image_case": i, "accepted": accepted, "status": "PASS"})
m.WHEEL_SHA256, m.NATIVE95_WHEEL_SHA256 = original
report = {"status": "PASS", "count": len(rows), "cases": rows, "python": sys.version,
          "scope": "synthetic pins only; legacy producer foreign-image behavior preserved, launcher separately refuses"}
(ROOT / "producer-counterexamples.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps(report, indent=2))
