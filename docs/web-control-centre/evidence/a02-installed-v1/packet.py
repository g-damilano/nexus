"""Public allowlist projection only; never republishes private raw browser state."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "public-packet-v4"
assert not OUT.exists()
OUT.mkdir()


def write(name, obj):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8", newline="\n")


def pick(obj, keys):
    return {k: obj[k] for k in keys if k in obj}


def trace(rows):
    result = []
    for row in rows:
        state = row.get("state", {})
        safe = pick(state, ("view", "libraryTask", "viewport", "window", "internal",
            "focus", "focusRect", "focusVisible", "focusUnoccluded", "focusOutline",
            "count", "countRect", "saveRect", "reviewRect", "submits"))
        draft = state.get("draft")
        safe["draft"] = pick(draft, ("selected", "values")) if draft else None
        safe["calls"] = []
        for call in state.get("calls", []):
            c = pick(call, ("path", "method", "status", "desired_only"))
            if isinstance(call.get("body"), dict):
                c["body"] = pick(call["body"], ("service_id", "port", "endpoint_ids", "region"))
            safe["calls"].append(c)
        result.append({"action": row.get("action"), "state": safe})
    return result


opaque_values = set()


def collect_opaque(value):
    if isinstance(value, dict):
        for k, v in value.items():
            if (k in ("expected_revision", "expected_incarnation", "revision", "incarnation",
                      "csrf", "token", "password", "cookie") or k.endswith("_revision")):
                if isinstance(v, str) and len(v) >= 16:
                    opaque_values.add(v)
            collect_opaque(v)
    elif isinstance(value, list):
        for item in value:
            collect_opaque(item)


for suffix in ("6yfqu68p", "pwqfn33k"):
    for name in ("independent-facts.json", "t6-facts.json"):
        collect_opaque(json.loads((Path("G:/NexusQualification/a02ci/nexus-diagnostics-browser-" + suffix) / name).read_bytes()))

summary = {}
coverage = {}
for mode, suffix, counts, images in (
    ("editor", "6yfqu68p", (45, 216), ("t6-scope-320.png", "t6-save-access-320.png",
        "t6-save-access-1440.png", "mixed-completed-1440.png", "invalid-retained-1440.png")),
    ("accounts", "pwqfn33k", (30, 46), ("account-return-Back.png", "t6-account-320.png")),
):
    directory = Path("G:/NexusQualification/a02ci/nexus-diagnostics-browser-" + suffix)
    report = json.loads((directory / "report.json").read_bytes())
    assert report["guard_events"] == [] and report["blocked_page_requests"] == report["page_errors"] == 0
    coverage[mode] = {"private_directory": str(directory), "raw_files": {
        sha256(p.relative_to(directory).as_posix().encode()).hexdigest(): {
            "sha256": sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size}
        for p in directory.rglob("*") if p.is_file()}}
    for index, filename in enumerate(("independent-facts.json", "t6-facts.json")):
        data = json.loads((directory / filename).read_bytes())
        assert data["status"] == "PASS_SCOPED"
        assert len(data["checks"]) == counts[index] and all(c["passed"] is True for c in data["checks"])
        assert data["served7_before"] == data["served7_after"]
        route_hashes = {("/" if n == "index.html" else "/" + n): h
            for n, h in report["asset_sha256"].items()}
        assert data["served7_before"] == route_hashes
        safe = pick(data, ("status", "population", "case", "fixture_map", "expected_selected",
            "zoom200", "served7_before", "served7_after"))
        safe["checks"] = [pick(c, ("name", "passed")) for c in data["checks"]]
        safe["trace"] = trace(data["trace"])
        if "persisted" in data:
            safe["persisted"] = [
                dict(host=p["host"], port_map=p["port_map"], a02_unrelated=p.get("a02_unrelated"),
                    services={k: pick(v, ("service_id", "endpoint_ids")) for k, v in p["services"].items()})
                for p in data["persisted"]]
        safe["disclosure"] = "Allowlisted synthetic membership/config/HTTP/focus; raw revision/incarnation/base and headers excluded. Equality predicates unchanged in private original."
        write(f"{mode}/{filename}", safe)
    write(f"{mode}/guard-report.json", pick(report, ("synthetic_only", "scenarios", "guard_events",
        "blocked_page_requests", "page_errors", "scope", "limits", "asset_sha256")))
    for name in images:
        shutil.copyfile(directory / name, OUT / mode / name)
    summary[mode] = dict(original_facts_pass=counts[0], t6_facts_pass=counts[1],
        failed=0, guard_events=0, blocked_page_requests=0, page_errors=0,
        served7_pairs=2, actual_frames_visually_inspected=list(images))

custodies = [ROOT / "logs" / n for n in ("custody-before-browser.json",
    "custody-after-editor.json", "custody-after-accounts.json")]
assert len({p.read_bytes() for p in custodies}) == 1
for name in ("raw-source-proof.json", "package-manifest.json", "helper-bindings.json",
    "adapter-seal-v1.json", "build-adapter-seal-v1.json", "build-record.json",
    "ADAPTER-FREEZE-v1.md", "acquire.py", "build.py", "launch.py", "custody.py", "packet.py"):
    shutil.copyfile(ROOT / name, OUT / name)
write("custody-pre-post-identical.json", json.loads(custodies[0].read_bytes()))
for row in coverage.values():
    for item in row["raw_files"].values():
        if item["sha256"] in opaque_values:
            item["sha256"] = "WITHHELD: content digest is an actual opaque revision value"
write("private-coverage.json", coverage)
write("results.json", dict(status="PASS_SCOPED",
    product="a64f9226a2b260432a74c8158fe86d31c8fdd4bd",
    qualification="Single-agent combined installed validation after independent A02 semantic review; NOT independent whole-product acceptance",
    cohorts=summary, source_custody_identical_before_after=True,
    protected_holds=["viewer", "genuine200", "L03 UI", "installation", "human",
        "native method", "live", "deployment", "full product"],
    additional_replays="NOT_RUN; no native22/focus13 rerun or other baseline/source/backend/evaluator cohorts",
    source_qualification_context="Parent reported original282P1F legacy exact BUTTON-only syntax assertion;14 new projection checks PASS; later test-only follow-up parent-owned, NOT_RUN here. Pinned original a64 tests retained.",
    no_source_edits_push_or_integration=True))
shutil.copyfile(ROOT / "RECEIPT.md", OUT / "RECEIPT.md")
manifest = {p.relative_to(OUT).as_posix(): sha256(p.read_bytes()).hexdigest()
    for p in sorted(OUT.rglob("*")) if p.is_file()}
write("PACKET-FILES.json", manifest)
archive = ROOT / "a02-selective-installed-public-v3.zip"
assert not archive.exists()
with ZipFile(archive, "x", ZIP_DEFLATED) as z:
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            z.write(p, p.relative_to(OUT).as_posix())
with ZipFile(archive) as z:
    assert all(sha256(z.read(n)).hexdigest() == h for n, h in manifest.items())
seal = dict(packet=str(archive), sha256=sha256(archive.read_bytes()).hexdigest(),
    files_including_manifest=len(manifest) + 1, bytes=archive.stat().st_size)
(ROOT / "packet-seal-v3.json").write_text(json.dumps(seal, indent=2) + "\n", encoding="utf-8")
print(json.dumps(seal, indent=2))
