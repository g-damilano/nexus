"""Small independent recovery sampler; real installed HTTP/DOM, synthetic only."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path

from scripts.management_control_browser import click, login
from scripts.management_diagnostics_browser import run
from scripts.management_ux_stage03_review_browser import HELPERS, refresh, start, transition
from scripts.management_ux_stage04_review_browser import SelectorFixture, UI, search, select, value

assert hashlib.sha256(HELPERS.encode()).hexdigest() == "e9e1921cf4e558bfc8ceafa0d7c6b48d934950db0d9051d70b9a9bcfaf84a6c0"
RULES = {
    "conflict_fence": ("real409", "exact_body", "base_D_preserved", "no_retry", "failed_latest_locked", "latest_bytes_preserved"),
    "explicit_review_CAS": ("visible_B_D_L", "explicit_choice", "exact_reviewed_CAS", "actual_persisted", "unrelated_envelopes_preserved"),
    "identity_second_race": ("no_recreate", "collision_rejected", "fresh_missing_rejected", "second_race409", "explicit_identity_resolution"),
    "lost_response_fence": ("actual_commit", "transport_rejected", "one_exact_attempt", "duplicate_fenced", "base_D_preserved", "truthful_uncertain"),
    "uncertain_reconciliation": ("actual_fresh_read", "observed_exact_target", "truthful_no_causality", "explicit_new_intent", "no_duplicate"),
    "confirmed_refresh_failure": ("actual200", "actual_persisted", "saved_truth", "failed_GET_stale", "no_second_save", "no_activation", "unrelated_envelopes_and_account_revision_preserved"),
    "auth_boundary": ("actual401", "DOM_secrets_cleared", "truthful_loss", "no_restore_replay", "no_leak"),
    "cleanup_focus": ("back", "retained_Stop", "hidden_Stop_rejected", "cancel_no_action", "exact_Stop_focus", "resume_exact"),
}
CASES = {
    "conflict": ("conflict_fence", "explicit_review_CAS", "cleanup_focus"),
    "identity": ("identity_second_race",),
    "lost": ("lost_response_fence", "uncertain_reconciliation"),
    "confirmed": ("confirmed_refresh_failure",),
    "auth": ("auth_boundary",),
}


def exact_set(actual, expected):
    return (isinstance(actual, list) and isinstance(expected, list) and bool(expected)
            and all(isinstance(x, str) and x for x in actual + expected)
            and len(actual) == len(set(actual)) and sorted(actual) == sorted(expected))


def exact_D(actual, expected):
    return (isinstance(actual, dict) and actual == expected
            and expected.get("id") == "browser-service" and expected.get("port") == "8002"
            and expected.get("dirty") is True and isinstance(expected.get("revision"), str)
            and bool(expected["revision"]) and exact_set(actual.get("members"), ["UK:a", "UK:c"]))


def assess(name, facts):
    return all(facts.get(key) is True for key in RULES[name])


def qualify(results):
    if set(results) != set(RULES) or any(v is not True for v in results.values()):
        raise AssertionError("Missing or failed stage05 independent critical actual proof")


class ReviewFixture(SelectorFixture):
    def __init__(self, directory):
        super().__init__(directory)
        self.profile("UK", "d")
        self.document = {"host": "127.0.0.1", "port_map": {"8001": "UK", "8010": "DE"},
                         "services": {"8001": {"service_id": "browser-service", "desired_revision": 1,
                                                "endpoint_ids": ["UK:a", "UK:b"]},
                                      "8010": {"service_id": "peer-service", "desired_revision": 1,
                                                "endpoint_ids": ["DE:d"]}},
                         "reviewer_opaque": {"preserve": "synthetic-unrelated"}}
        self.write_configuration()

    def factory(self, store, profiles):
        control = super().factory(store, profiles)
        from nexus.management.accounts import AccountStore
        self.accounts = AccountStore(store, self.state.key_path)
        self.accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["DE:d"],
                           username="synthetic-reviewer", password="stage03-secret-only")
        self.saves.clear()
        return control


async def trace(cdp):
    return await cdp.evaluate("window.__s03Trace.filter(e=>e.path==='/api/services'&&!['GET','HEAD'].includes(e.method))")


async def prepare(cdp, fixture):
    # Inject the owned lost-response seam BELOW the original qualified tracer.
    # Actual real server response is consumed before rejection; no synthetic save.
    await cdp.evaluate("""(()=>{
      const original=window.fetch;window.__s05Lose=false;
      window.fetch=async(url,options={})=>{
        const r=await original(url,options);
        if(window.__s05Lose&&url==='/api/services'&&['PUT','POST'].includes(options.method)){
          window.__s05Lose=false;await r.text();throw new TypeError('Synthetic response lost after commit');
        }return r;
      };
    })()""")
    revision = fixture.control.store.snapshot()["revision"]
    await cdp.evaluate("window.__s03DraftIdentity=" + json.dumps({"id": "browser-service", "revision": revision}))
    helpers = HELPERS.replace("'stage03-secret-only',",
                              "'stage03-secret-only','8002','UK:a','UK:b','UK:c','UK:d',")
    await cdp.evaluate(helpers)
    await cdp.evaluate(UI)
    await click(cdp, 'button[data-service-id="browser-service"]')
    base = await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))")
    await cdp.evaluate("""(()=>{const e=document.getElementById('port');e.value='8002';
      e.dispatchEvent(new Event('input',{bubbles:true}));})()""")
    await search(cdp, "UK:b")
    await select(cdp, "endpoint:UK:b")
    await search(cdp, "UK:c")
    await select(cdp, "endpoint:UK:c")
    expected = await value(cdp)
    assert exact_D(expected, expected)
    assert base["port"] == 8001 and exact_set(base["endpoint_ids"], ["UK:a", "UK:b"])
    return expected, base


async def preserved(cdp, expected, base):
    return (exact_D(await value(cdp), expected)
            and await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))") == base)


def exact_body(fixture, expected):
    if len(fixture.saves) != 1:
        return False
    e = fixture.saves[0]
    b = dict(e["body"])
    b["endpoint_ids"] = sorted(b["endpoint_ids"])
    return e["method"] == "PUT" and b == dict(expected_revision=expected["revision"],
        service_id="browser-service", port=8002, endpoint_ids=["UK:a", "UK:c"], region="UK")


def persisted(fixture, expected):
    s = next(s for s in fixture.control.store.snapshot()["services"] if s["service_id"] == "browser-service")
    return s["port"] == 8002 and exact_set(s["endpoint_ids"], ["UK:a", "UK:c"])


async def submit(cdp):
    await click(cdp, "#save")
    await cdp.settle("!busy")


async def conflict(cdp, fixture, expected, base):
    setup_actions = len(fixture.actions())
    store = fixture.control.store
    store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                       port=8003, endpoint_ids=["UK:a", "UK:d"])
    # Actual unrelated account transaction changes full-file revision too.
    fixture.accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["DE:d"],
                          username="synthetic-updated", password="stage03-secret-only")
    # Separate the deliberate second-client write from the browser save sampler.
    fixture.saves.clear()
    latest = fixture.state.config_path.read_bytes()
    await submit(cdp)
    f = dict(real409=(await trace(cdp)) == [{"path": "/api/services", "method": "PUT", "status": 409}],
             exact_body=exact_body(fixture, expected), base_D_preserved=await preserved(cdp, expected, base))
    fixture.fail_configuration = True
    await refresh(cdp)
    f["failed_latest_locked"] = (await preserved(cdp, expected, base)
        and await cdp.evaluate("document.getElementById('save').disabled"))
    await cdp.evaluate("document.getElementById('save').click()")
    await cdp.settle("!busy")
    f["no_retry"] = len(await trace(cdp)) == len(fixture.saves) == 1
    f["latest_bytes_preserved"] = fixture.state.config_path.read_bytes() == latest
    review = {"visible_B_D_L": None, "explicit_choice": None, "exact_reviewed_CAS": None,
              "actual_persisted": None, "unrelated_envelopes_preserved": None}
    cleanup = {"back": await transition(cdp, "back")}
    fixture.control._records["browser-service"].phase = "cleanup_failed"
    await refresh(cdp)
    cleanup["retained_Stop"] = await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s05Style=window.__s03.stop().style.display;window.__s03.stop().style.display='none'")
    cleanup["hidden_Stop_rejected"] = not await cdp.evaluate("window.__s03.stopOkay()")
    await cdp.evaluate("window.__s03.stop().style.display=window.__s05Style")
    await click(cdp, 'button[data-control-service-id="browser-service"][data-control-action="stop"]')
    await cdp.settle("document.getElementById('control-dialog').open")
    for event in ("keyDown", "keyUp"):
        await cdp.call("Input.dispatchKeyEvent", type=event, key="Escape", code="Escape", windowsVirtualKeyCode=27)
    await cdp.settle("!busy&&!document.getElementById('control-dialog').open")
    cleanup["cancel_no_action"] = len(fixture.actions()) == setup_actions
    cleanup["exact_Stop_focus"] = await cdp.evaluate("window.__s03.stopFocus()")
    resumed = await transition(cdp, "resume")
    cleanup["resume_exact"] = resumed and await preserved(cdp, expected, base)
    return {"conflict_fence": f, "explicit_review_CAS": review, "cleanup_focus": cleanup}, {"explicit_review_CAS"}


async def lost(cdp, fixture, expected, base):
    await cdp.evaluate("window.__s05Lose=true")
    await submit(cdp)
    one = await trace(cdp)
    f = dict(actual_commit=persisted(fixture, expected),
             transport_rejected=len(one) == 1 and one[0].get("transport_rejected") is True,
             one_exact_attempt=exact_body(fixture, expected),
             base_D_preserved=await preserved(cdp, expected, base))
    await cdp.evaluate("document.getElementById('save').click()")
    observed_refresh = await refresh(cdp)
    f["duplicate_fenced"] = (len(await trace(cdp)) == len(fixture.saves) == 1
        and await cdp.evaluate("document.getElementById('save').disabled"))
    f["truthful_uncertain"] = await cdp.evaluate("""(()=>{
      const e=document.getElementById('save-blocker');return window.__s03.visible(e)
        &&/uncertain|not confirmed|revision|configuration changed/i.test(e.textContent);
    })()""")
    reconciliation = dict(actual_fresh_read=observed_refresh, observed_exact_target=None,
                          truthful_no_causality=None, explicit_new_intent=None,
                          no_duplicate=len(await trace(cdp)) == 1)
    return {"lost_response_fence": f, "uncertain_reconciliation": reconciliation}, {"uncertain_reconciliation"}


async def confirmed(cdp, fixture, expected, base):
    before = json.loads(fixture.state.config_path.read_bytes())
    account_revision = fixture.accounts.account_revision
    fixture.fail_configuration = True
    await submit(cdp)
    after = json.loads(fixture.state.config_path.read_bytes())
    f = dict(actual200=(await trace(cdp)) == [{"path": "/api/services", "method": "PUT", "status": 200}],
             actual_persisted=persisted(fixture, expected) and exact_body(fixture, expected),
             saved_truth=await cdp.evaluate("""/saved/i.test(document.getElementById('message').textContent)
               &&draft===null"""),
             failed_GET_stale=await cdp.evaluate("""snapshot.unavailable===true
               &&window.__s03Trace.some(e=>e.path==='/api/configuration'&&e.status===500)"""),
             no_second_save=len(fixture.saves) == len(await trace(cdp)) == 1,
             no_activation=not fixture.requests)
    f["unrelated_envelopes_and_account_revision_preserved"] = (
        before["credentials"] == after["credentials"]
        and before["reviewer_opaque"] == after["reviewer_opaque"]
        and fixture.accounts.account_revision == account_revision)
    f["exact_service_HTTP"] = await trace(cdp)
    return {"confirmed_refresh_failure": f}, set()


async def auth(cdp, fixture, expected, base):
    fixture.control.store.edit_service(expected_revision=expected["revision"],
        service_id="browser-service", port=8003, endpoint_ids=["UK:a", "UK:d"])
    fixture.saves.clear()
    await submit(cdp)
    prior = await trace(cdp)
    assert len(prior) == 1 and prior[0].get("status") == 409
    await cdp.evaluate("""document.getElementById('account-password').value='stage03-secret-only';
      api('/api/logout','POST',{}).then(()=>api('/api/session')).catch(()=>{});""")
    await cdp.settle("!busy&&!document.getElementById('login').hidden")
    f = await cdp.evaluate("""({
      actual401:window.__s03Trace.some(e=>e.path==='/api/session'&&e.status===401),
      DOM_secrets_cleared:document.getElementById('account-password').value===''
        &&document.getElementById('port').value===''&&draft===null
        &&!['UK:a','UK:c'].some(id=>document.getElementById('workspace').textContent.includes(id)),
      truthful_loss:window.__s03.visible(document.getElementById('message'))
        &&/draft|unsaved/i.test(document.getElementById('message').textContent)
        &&/discard|lost|cleared|not retained|not restored/i.test(document.getElementById('message').textContent),
      no_leak:!window.__s03.leakage()})""")
    from nexus.management.bootstrap import prepare_state
    prepare_state(fixture.state.directory)
    await login(cdp, fixture)
    f["no_restore_replay"] = (await cdp.evaluate("draft===null")
        and await trace(cdp) == prior and len(fixture.saves) == 1 and not fixture.requests)
    return {"auth_boundary": f}, set()


async def identity(cdp, fixture, expected, base):
    store = fixture.control.store
    store.remove_service(expected_revision=store.snapshot()["revision"], service_id="browser-service")
    original = fixture.state.config_path.read_bytes()
    await submit(cdp)
    no_recreate = (await trace(cdp))[-1].get("status") == 409 and fixture.state.config_path.read_bytes() == original
    # Direct malicious client calls check canonical authority, not a simulated UI.
    async def attempt(method, body):
        return await cdp.evaluate(f"""api('/api/services',{json.dumps(method)},{json.dumps(body)})
          .then(()=>200).catch(e=>e.status)""")
    store.create_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                         port=8003, endpoint_ids=["UK:a", "UK:d"])
    revision = store.snapshot()["revision"]
    original = fixture.state.config_path.read_bytes()
    collision = await attempt("POST", dict(expected_revision=revision, service_id="peer-service",
                                          port=8002, endpoint_ids=["UK:a"], region="UK"))
    port_collision = await attempt("PUT", dict(expected_revision=revision, service_id="browser-service",
                                               port=8010, endpoint_ids=["UK:a"], region="UK"))
    (fixture.state.profiles_path / "UK/c.ovpn").unlink()
    missing = await attempt("PUT", dict(expected_revision=revision, service_id="browser-service",
                                       port=8002, endpoint_ids=["UK:a", "UK:c"], region="UK"))
    return {"identity_second_race": dict(no_recreate=no_recreate,
        collision_rejected=collision == port_collision == 400,
        fresh_missing_rejected=missing == 400 and fixture.state.config_path.read_bytes() == original,
        second_race409=None, explicit_identity_resolution=None)}, {"identity_second_race"}


async def prem_metadata_compare(cdp, fixture, output):
    """One actual candidate2 native-UI experiment; never full stage qualification."""
    facts = {}
    report = dict(scope="NONFINAL/PRE_METADATA candidate2 explicit compare/CAS only", facts=facts)
    try:
        expected, base = await prepare(cdp, fixture)
        store = fixture.control.store
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                           port=8003, endpoint_ids=["UK:a", "UK:d"])
        fixture.accounts.save(expected_revision=store.snapshot()["revision"], endpoint_ids=["DE:d"],
                              username="synthetic-second-writer", password="stage03-secret-only")
        fixture.saves.clear()
        latest_bytes = fixture.state.config_path.read_bytes()
        latest_document = json.loads(latest_bytes)
        latest_revision = store.snapshot()["revision"]
        account_revision = fixture.accounts.account_revision
        await submit(cdp)
        facts["initial_exact409"] = ((await trace(cdp)) == [
            {"path": "/api/services", "method": "PUT", "status": 409}]
            and exact_body(fixture, expected) and await preserved(cdp, expected, base))
        await refresh(cdp)
        prior_HTTP = await cdp.evaluate("window.__s03Trace.length")
        # A real409 may already open the comparison. Never click a disabled
        # Review control or navigate an unrelated hidden/submit negative.
        comparison_open = await cdp.evaluate(
            "window.__s03.visible(document.getElementById('conflict-review'))")
        facts["comparison_already_open_after409"] = comparison_open
        if not comparison_open:
            await click(cdp, "#review-updated")
        facts["visible_B_D_L"] = await cdp.evaluate("""(()=>{
          const root=document.getElementById('conflict-review'),h=window.__s03;
          const field=legend=>[...root.querySelectorAll('fieldset')]
            .find(e=>e.querySelector('legend')?.textContent===legend);
          const port=field('Local port'),ids=field('Exact endpoint membership');
          const texts=e=>[...e.querySelectorAll('p')].filter(h.visible).map(n=>n.textContent);
          return h.visible(root)&&!!port&&!!ids
            &&['Original base: 8001','Your draft: 8002','Latest saved: 8003'].every(x=>texts(port).includes(x))
            &&['Original base: UK:a, UK:b','Your draft: UK:a, UK:c','Latest saved: UK:a, UK:d']
              .every(x=>texts(ids).includes(x))
            &&[...root.querySelectorAll('input[type=radio]')].filter(h.visible).length===4
            &&document.getElementById('conflict-accept').disabled===true;
        })()""")
        await click(cdp, "#conflict-cancel")
        facts["cancel_preserves_B_D_and_no_HTTP"] = (
            await preserved(cdp, expected, base)
            and fixture.state.config_path.read_bytes() == latest_bytes
            and await cdp.evaluate("window.__s03Trace.length") == prior_HTTP)
        await click(cdp, "#review-updated")
        # Use the real native bound radios; no private comparison/Set writes.
        for field in ("port", "endpoint_ids"):
            await click(cdp, f'input[type="radio"][data-conflict-field="{field}"][value="draft"]')
        facts["explicit_choice"] = await cdp.evaluate("""['port','endpoint_ids'].every(field=>{
          const e=document.querySelector('input[data-conflict-field="'+field+'"][value="draft"]');
          return window.__s03.visible(e)&&e.checked;
        })&&!document.getElementById('conflict-accept').disabled""")
        await click(cdp, "#conflict-accept")
        accepted = dict(expected, revision=latest_revision)
        facts["accept_is_not_Save_and_B_immutable"] = (
            await preserved(cdp, accepted, base)
            and await cdp.evaluate("window.__s03Trace.length") == prior_HTTP
            and fixture.state.config_path.read_bytes() == latest_bytes
            and len(fixture.saves) == 1)
        await submit(cdp)
        mutations = await trace(cdp)
        body = dict(fixture.saves[-1]["body"])
        body["endpoint_ids"] = sorted(body["endpoint_ids"])
        facts["exact_reviewed_CAS"] = (len(mutations) == len(fixture.saves) == 2
            and mutations[-1] == {"path": "/api/services", "method": "PUT", "status": 200}
            and body == dict(expected_revision=latest_revision, service_id="browser-service",
                            port=8002, endpoint_ids=["UK:a", "UK:c"], region="UK"))
        facts["actual_persisted"] = persisted(fixture, accepted)
        final_document = json.loads(fixture.state.config_path.read_bytes())
        facts["unrelated_envelopes_preserved"] = (
            latest_document["credentials"] == final_document["credentials"]
            and latest_document["reviewer_opaque"] == final_document["reviewer_opaque"]
            and fixture.accounts.account_revision == account_revision
            and latest_document["services"]["8010"] == final_document["services"]["8010"])
        facts["no_activation"] = not fixture.requests
        report.update(base=base, intended=expected, reviewed_revision=latest_revision,
                      actual_body=body, actual_HTTP=mutations,
                      persisted_service=next(s for s in store.snapshot()["services"]
                                             if s["service_id"] == "browser-service"))
        result = assess("explicit_review_CAS", facts) and all(facts[k] is True for k in (
            "initial_exact409", "cancel_preserves_B_D_and_no_HTTP",
            "accept_is_not_Save_and_B_immutable", "no_activation"))
        report["result"] = "PASS_SCOPED_NONFINAL_PRE_METADATA" if result else "NOT_QUALIFIED"
        if not result:
            raise AssertionError("Pre-metadata compare experiment missing exact critical proof")
        return {"premetadata_explicit_compare_CAS": True}, []
    finally:
        (output / "independent-stage05-candidate2.json").write_bytes(
            (json.dumps(report, indent=2) + "\n").encode())


async def exercise(cdp, fixture, output, case, baseline):
    if case == "premetadata-compare":
        if baseline:
            raise AssertionError("Pre-metadata experiment requires explicit frozen candidate")
        return await prem_metadata_compare(cdp, fixture, output)
    if case == "conflict":
        # Establish retained runtime through the existing canonical synthetic
        # Start fixture flow before opening B; never fabricate a control record.
        await start(cdp)
    setup_requests = len(fixture.requests)
    setup_actions = len(fixture.actions())
    expected, base = await prepare(cdp, fixture)
    facts, absent = await globals()[case](cdp, fixture, expected, base)
    results = {n: None if n in absent else assess(n, facts[n]) for n in CASES[case]}
    report = dict(case=case, results=results, facts=facts, absent_capabilities=sorted(absent),
                  scope="Actual installed synthetic baseline only; missing recovery tasks NOT_RUN",
                  base=base, intended=expected, service_attempts=await trace(cdp),
                  synthetic_setup_requests=setup_requests,
                  synthetic_setup_actions=setup_actions,
                  no_runtime_activation=len(fixture.actions()) == setup_actions)
    (output / "independent-stage05.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())
    if not baseline:
        raise AssertionError("Candidate replay not authorized before immutable stage05 inputs and native recovery locators")
    return results, []


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", type=Path, required=True)
    parser.add_argument("--browser", type=Path, required=True)
    parser.add_argument("--case", choices=(*CASES, "premetadata-compare"), required=True)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    async def selected(cdp, fixture, output):
        return await exercise(cdp, fixture, output, args.case, args.baseline)

    print(asyncio.run(asyncio.wait_for(run(args, fixture_class=ReviewFixture, exercise_case=selected), 180)))
