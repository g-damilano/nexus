"""One actual canonical stale managed-row boundary; unchanged runner and guards."""
import argparse
import asyncio
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent
spec = importlib.util.spec_from_file_location("candidate_owned_sampler", PARENT / "sampler.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
from scripts.management_ux_stage04_review_browser import search, select, value

sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
RUNTIME = Path("G:/NexusQualification/ux-stage06-runtime")


def custody(phase):
    old = json.loads((PARENT / "custody-before.json").read_text())
    wheel = RUNTIME / "candidate1-artifacts/nexus_router-0.1.0-py3-none-any.whl"
    assert sha(wheel) == old["wheel_sha256"]
    with zipfile.ZipFile(wheel) as z:
        for name, digest in old["package_sha256"].items():
            raw = z.read(name)
            assert hashlib.sha256(raw).hexdigest() == digest
            assert raw == (RUNTIME / "candidate1-source/src" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-source" / name).read_bytes()
            assert raw == (RUNTIME / "candidate1-installed" / name).read_bytes()
        ep = next(n for n in z.namelist() if n.endswith(".dist-info/entry_points.txt"))
        raw = z.read(ep)
        assert raw == (RUNTIME / "candidate1-installed" / ep).read_bytes()
        assert dict(l.split(" = ", 1) for l in raw.decode().splitlines() if " = " in l) == old["entrypoints"]
    assert sha(PARENT / "review.json") == "ad9c50efab14aba0e5ad1b53ae612328b4d51a28851dfd75fa23d97558d9835b"
    assert sha(PARENT / "sampler.py") == "96c0d0cf2e3bc49cc4e3568698869c8cd59a6162d515e0d1cd3c766ee20b8efd"
    for name, digest in old["original_harness_sha256"].items():
        assert sha(PARENT.parent / "qualified/scripts" / name) == digest
    record = dict(core=old["core"], evidence=old["commit"], package_sha256=old["package_sha256"],
                  wheel_sha256=old["wheel_sha256"], entrypoints=old["entrypoints"],
                  original_review_sha256=sha(PARENT / "review.json"),
                  probe_sha256=sha(Path(__file__)), freeze_sha256=sha(ROOT / "resolution-freeze.md"))
    if phase == "after":
        assert record == json.loads((ROOT / "custody-before.json").read_text())
    dest = ROOT / ("custody-" + phase + ".json")
    assert not dest.exists()
    dest.write_text(json.dumps(record, indent=2) + "\n")
    return old


async def exercise(cdp, fixture, output):
    f = c.Facts()
    report = dict(scope="actual stale-disabled boundary only", facts=f.rows, status="INCOMPLETE")
    try:
        old = json.loads((PARENT / "custody-before.json").read_text())
        report["served_before"] = await c.baseline.assets(cdp, old["package_sha256"])
        await c.seams(cdp)
        initial, base = await c.prepare(cdp, fixture)
        original_config = fixture.state.config_path.read_bytes()
        await c.native(cdp, "#editor-import")
        await c.put_file(cdp, name="boundary.ovpn", text=c.PROFILE + "auth-user-pass\n", managed=True)
        await c.submit(cdp, "#import-submit")
        f.check("canonical_managed_import201_and_persisted", await cdp.evaluate(
            "window.__s03Trace.some(e=>e.path==='/api/profiles'&&e.method==='POST'&&e.status===201)")
            and (fixture.state.profiles_path / "UK/boundary.ovpn").read_text() == c.PROFILE + "auth-user-pass\n")
        await c.native(cdp, "#return-to-selection")
        f.check("import_did_not_autoselect_or_change_original_B_D",
                await c.preserved(cdp, initial, base))
        await search(cdp, "UK:boundary")
        await select(cdp, "endpoint:UK:boundary")
        expected = await value(cdp)
        f.check("native_explicit_selection_exact", expected == dict(initial,
                members=["UK:a", "UK:boundary", "UK:c"]))

        async def same():
            return (await value(cdp) == expected
                    and await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))") == base)

        f.check("fresh_canonical_selected_record_has_managed_marker", await cdp.evaluate(
            "accountInventoryFresh&&endpoints.some(e=>e.endpoint_id==='UK:boundary'"
            "&&e.status==='static_valid'&&e.credential_requirement==='managed_account')"
            "&&draft.selected.has('UK:boundary')"))
        await cdp.evaluate("window.__s06.failInventory=true")
        await c.refresh(cdp)
        button = '[data-selection-key="problem-account:UK:boundary"]'
        f.check("real_inventory_GET_delivered500_prior_managed_retained", await cdp.evaluate(
            "window.__s06.injected500===1&&window.__s03Trace.some(e=>e.path==='/api/inventory'&&e.status===500)"
            "&&!accountInventoryFresh&&endpoints.some(e=>e.endpoint_id==='UK:boundary'"
            "&&e.credential_requirement==='managed_account')"))
        f.check("selected_stale_problem_row_visible_account_action_disabled", await cdp.evaluate(
            """(()=>{const e=document.querySelector('[data-selection-key="problem-account:UK:boundary"]');
              return window.__s03.visible(document.getElementById('selection-problems'))
                &&window.__s03.visible(e)&&e.disabled===true&&draft.selected.has('UK:boundary');})()"""))
        f.check("visible_stale_reason_and_explicit_refresh", await cdp.evaluate(
            """window.__s03.visible(document.getElementById('selection-evidence'))
            &&/stale or unavailable.*refresh/i.test(document.getElementById('selection-evidence').textContent)
            &&[...document.getElementById('selection-problem-list').children].some(row=>
              window.__s03.visible(row)&&row.textContent.includes('UK:boundary')
              &&/stale profile evidence.*refresh/i.test(row.textContent))""")
            and await c.baseline.visible(cdp, "#refresh"))
        trace_before = await cdp.evaluate("window.__s03Trace.length")
        rejected = False
        try:
            await c.native(cdp, button)
        except AssertionError:
            rejected = True
        f.check("unchanged_native_visibility_helper_rejects_disabled_attempt", rejected)
        f.check("disabled_attempt_no_task_request_or_draft_change",
            await same() and await cdp.evaluate("controlView==='editor'&&accountContext===null"
                "&&window.__s06.requests.length===0&&window.__s03Trace.length===" + str(trace_before))
            and not fixture.saves and not fixture.requests)
        # No hidden control or private handler invocation: a guarded activation
        # attempt was refused. Recovery is the visible native Refresh action.
        await cdp.evaluate("window.__s06.failInventory=false")
        await c.refresh(cdp)
        normal = '[data-selection-key="endpoint-account:UK:boundary"]'
        f.check("canonical_successful_Refresh_clears_stale_problem", await cdp.evaluate(
            "accountInventoryFresh&&window.__s03Trace.filter(e=>e.path==='/api/inventory').at(-1).status===200"
            "&&!document.querySelector('[data-selection-key=\"problem-account:UK:boundary\"]')"
            "&&document.getElementById('selection-problems').hidden"))
        f.check("fresh_recovery_same_original_B_D_incarnation_no_widen", await same()
            and await c.baseline.visible(cdp, normal))
        await c.native(cdp, normal)
        f.check("fresh_trusted_target_review_not_automatic_assignment", await cdp.evaluate(
            "controlView==='library'&&libraryTask==='accounts'&&accountContext.endpoint_id==='UK:boundary'"
            "&&!accountContext.reviewed&&document.getElementById('account-save').disabled"
            "&&accountSelected.size===0&&window.__s03.visible(document.getElementById('account-context'))"))
        await c.native(cdp, "#library-close")
        f.check("fresh_normal_origin_return_exact_and_no_assignment", await same()
            and await cdp.evaluate("document.activeElement.dataset.selectionKey==='endpoint-account:UK:boundary'"
                "&&window.__s03.editorFocus()&&window.__s06.requests.length===0"))
        f.check("one_import_no_other_mutation_activation_or_persistence_change",
            fixture.state.config_path.read_bytes() == original_config
            and not fixture.saves and not fixture.requests
            and await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/profiles'&&e.method==='POST').length===1"
                                  "&&window.__s06.requests.length===0&&!window.__s03.leakage()"))
        report["served_after"] = await c.baseline.assets(cdp, old["package_sha256"])
        report["status"] = "PASS" if all(r["status"] == "PASS" for r in f.rows.values()) else "FAIL"
        return {"stale_disabled_canonical_boundary": report["status"] == "PASS"}, []
    except Exception as error:
        import traceback
        report["exception_type"] = type(error).__name__
        report["frames"] = [dict(file=Path(t.filename).name, line=t.lineno)
                            for t in traceback.extract_tb(error.__traceback__)]
        f.not_run("remaining_probe_completion")
        raise
    finally:
        (output / "observations.json").write_text(json.dumps(report, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    args = parser.parse_args()
    custody("before")
    temp = ROOT / "runs"
    temp.mkdir()
    c.runner.TEMP = c.control.TEMP = temp
    try:
        output = asyncio.run(c.runner.run(args, fixture_class=c.ReviewFixture, exercise_case=exercise))
    except Exception as error:
        print("INCOMPLETE:" + type(error).__name__)
        custody("after")
        raise SystemExit(2)
    (ROOT / "output.txt").write_text(str(output))
    custody("after")
    report = json.loads((output / "observations.json").read_text())
    print(report["status"] + ":" + str(output))
    raise SystemExit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
