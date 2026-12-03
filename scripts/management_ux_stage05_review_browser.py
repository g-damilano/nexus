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


async def conflict(cdp, fixture, expected, base, *, fenced=False):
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
             exact_body=(final_body(fixture.saves[0]["body"], expected, base)
                         if fenced and len(fixture.saves) == 1 else exact_body(fixture, expected)),
             base_D_preserved=await preserved(cdp, expected, base))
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


async def confirmed(cdp, fixture, expected, base, *, fenced=False):
    before = json.loads(fixture.state.config_path.read_bytes())
    account_revision = fixture.accounts.account_revision
    fixture.fail_configuration = True
    await submit(cdp)
    after = json.loads(fixture.state.config_path.read_bytes())
    f = dict(actual200=(await trace(cdp)) == [{"path": "/api/services", "method": "PUT", "status": 200}],
             actual_persisted=persisted(fixture, expected) and (
                 final_body(fixture.saves[-1]["body"], expected, base) if fenced else exact_body(fixture, expected)),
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


async def prem_metadata_compare(cdp, fixture, output, *, fenced=False):
    """One actual candidate2 native-UI experiment; never full stage qualification."""
    facts = {}
    report = dict(scope="NONFINAL/PRE_METADATA candidate2 explicit compare/CAS only", facts=facts)
    try:
        expected, base = await prepare(cdp, fixture)
        if fenced:
            await final_protocol(cdp, base)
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
            and (final_body(fixture.saves[0]["body"], expected, base) if fenced
                 else exact_body(fixture, expected)) and await preserved(cdp, expected, base))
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
            &&texts(port).some(x=>/^Original base(?: \\(comparison base\\))?: 8001$/.test(x))
            &&['Your draft: 8002','Latest saved: 8003'].every(x=>texts(port).includes(x))
            &&texts(ids).some(x=>/^Original base(?: \\(comparison base\\))?: UK:a, UK:b$/.test(x))
            &&['Your draft: UK:a, UK:c','Latest saved: UK:a, UK:d'].every(x=>texts(ids).includes(x))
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
        expected_body = dict(expected_revision=latest_revision, service_id="browser-service",
                             port=8002, endpoint_ids=["UK:a", "UK:c"], region="UK")
        if fenced:
            expected_body["expected_incarnation"] = base["incarnation"]
        facts["exact_reviewed_CAS"] = (len(mutations) == len(fixture.saves) == 2
            and mutations[-1] == {"path": "/api/services", "method": "PUT", "status": 200}
            and body == expected_body)
        facts["actual_persisted"] = persisted(fixture, accepted)
        final_document = json.loads(fixture.state.config_path.read_bytes())
        facts["unrelated_envelopes_preserved"] = (
            latest_document["credentials"] == final_document["credentials"]
            and latest_document["reviewer_opaque"] == final_document["reviewer_opaque"]
            and fixture.accounts.account_revision == account_revision
            and latest_document["services"]["8010"] == final_document["services"]["8010"])
        facts["no_activation"] = not fixture.requests
        if fenced:
            facts["mandatory_protocol_and_stable_proof"] = (
                await protocol_ok(cdp) and store.management_snapshot()["services"][0].get("incarnation") == base["incarnation"])
        report.update(base=base, intended=expected, reviewed_revision=latest_revision,
                      actual_body=body, actual_HTTP=mutations,
                      persisted_service=next(s for s in store.snapshot()["services"]
                                             if s["service_id"] == "browser-service"))
        result = assess("explicit_review_CAS", facts) and all(facts[k] is True for k in (
            "initial_exact409", "cancel_preserves_B_D_and_no_HTTP",
            "accept_is_not_Save_and_B_immutable", "no_activation"))
        if fenced:
            result = result and facts["mandatory_protocol_and_stable_proof"] is True
        report["result"] = "PASS_SCOPED_NONFINAL_PRE_METADATA" if result else "NOT_QUALIFIED"
        if not result:
            raise AssertionError("Pre-metadata compare experiment missing exact critical proof")
        return {"explicit_review_CAS" if fenced else "premetadata_explicit_compare_CAS": True}, []
    finally:
        (output / ("independent-stage05-final-compare.json" if fenced else "independent-stage05-candidate2.json")).write_bytes(
            (json.dumps(report, indent=2) + "\n").encode())


def final_body(body, expected, base):
    """No stripping extra fields/proof or legacy fallback."""
    if not isinstance(base.get("incarnation"), str) or len(base["incarnation"]) != 32:
        return False
    actual = dict(body)
    if not isinstance(actual.get("endpoint_ids"), list):
        return False
    ids = actual["endpoint_ids"]
    if not exact_set(ids, expected["members"]):
        return False
    actual["endpoint_ids"] = sorted(ids)
    return actual == dict(expected_revision=expected["revision"], service_id=expected["id"],
        port=int(expected["port"]), endpoint_ids=sorted(expected["members"]), region="UK",
        expected_incarnation=base["incarnation"])


async def final_protocol(cdp, base):
    if (not isinstance(base.get("incarnation"), str) or len(base["incarnation"]) != 32
            or any(c not in "0123456789abcdef" for c in base["incarnation"])):
        raise AssertionError("Missing mandatory original incarnation")
    assert await cdp.evaluate("snapshot.identity_protocol==='incarnation-v1'")
    await cdp.evaluate("""(()=>{
      const original=window.fetch;window.__s05Protocols=[];
      window.fetch=(url,options={})=>{
        const path=new URL(url,location.href).pathname;
        if(['/api/configuration','/api/services'].includes(path))
          window.__s05Protocols.push({path,method:options.method||'GET',
            protocol:new Headers(options.headers||{}).get('X-Nexus-Configuration-Protocol')});
        return original(url,options);
      };
    })()""")


async def protocol_ok(cdp):
    return await cdp.evaluate("""window.__s05Protocols.length>0
      &&window.__s05Protocols.every(e=>e.protocol==='incarnation-v1')""")


async def compare_open(cdp):
    if not await cdp.evaluate("window.__s03.visible(document.getElementById('conflict-review'))"):
        await click(cdp, "#review-updated")


async def choose_conflicts(cdp, choice="draft"):
    for field in ("port", "endpoint_ids"):
        selector = f'input[data-conflict-field="{field}"][value="{choice}"]'
        if await cdp.evaluate(f"!!document.querySelector({json.dumps(selector)})"):
            await click(cdp, selector)


async def final_lost(cdp, fixture, expected, base, mode):
    await cdp.evaluate("window.__s05Lose=true")
    await submit(cdp)
    first = await trace(cdp)
    lost_facts = dict(actual_commit=persisted(fixture, expected),
        transport_rejected=len(first) == 1 and first[0].get("transport_rejected") is True,
        one_exact_attempt=len(fixture.saves) == 1 and final_body(fixture.saves[0]["body"], expected, base),
        base_D_preserved=await preserved(cdp, expected, base))
    gate = await cdp.evaluate("""({
      read_required:draft.reconcileReadRequired===true,
      no_historical_reconciliation:document.getElementById('review-updated').disabled
        &&document.getElementById('save').disabled
        &&/unknown/.test(document.getElementById('save-observation').textContent),
      no_postattempt_GET:(()=>{const t=window.__s03Trace,i=t.findIndex(e=>e.path==='/api/services');
        return !t.slice(i+1).some(e=>e.path==='/api/configuration');})()})""")
    await cdp.evaluate("document.getElementById('save').click();document.getElementById('review-updated').click()")
    lost_facts["duplicate_fenced"] = len(await trace(cdp)) == 1 and all(gate.values())
    lost_facts["truthful_uncertain"] = await cdp.evaluate("""window.__s03.visible(document.getElementById('save-observation'))
      &&/not confirmed/.test(document.getElementById('save-observation').textContent)""")
    if mode == "different":
        fixture.control.store.edit_service(expected_revision=fixture.control.store.snapshot()["revision"],
            service_id="browser-service", port=8003, endpoint_ids=["UK:a", "UK:d"])
    unreadable_fenced = True
    if mode == "unreadable":
        fixture.fail_configuration = True
        await refresh(cdp)
        unreadable_fenced = (await preserved(cdp, expected, base)
            and await cdp.evaluate("draft.reconcileReadRequired===true&&document.getElementById('review-updated').disabled&&document.getElementById('save').disabled")
            and len(await trace(cdp)) == 1)
        fixture.fail_configuration = False
    fresh_read = await refresh(cdp)
    fresh_revision = fixture.control.store.snapshot()["revision"]
    observed = await cdp.evaluate("""(()=>{
      const r=snapshot.services.find(s=>s.service_id==='browser-service');
      return {port:r.port,members:r.endpoint_ids,incarnation:r.incarnation,
        protocol:snapshot.identity_protocol,notice:document.getElementById('save-observation').textContent,
        visible:window.__s03.visible(document.getElementById('save-observation'))};
    })()""")
    expected_port = 8003 if mode == "different" else 8002
    expected_ids = ["UK:a", "UK:d"] if mode == "different" else ["UK:a", "UK:c"]
    reconciliation = dict(actual_fresh_read=fresh_read and unreadable_fenced,
        observed_exact_target=observed["port"] == expected_port and exact_set(observed["members"], expected_ids)
            and observed["incarnation"] == base["incarnation"] and observed["protocol"] == "incarnation-v1",
        truthful_no_causality=observed["visible"] and ("different" if mode == "different" else "matching") in observed["notice"]
            and "does not prove which request caused it" in observed["notice"],
        no_duplicate=len(await trace(cdp)) == 1)
    await compare_open(cdp)
    await choose_conflicts(cdp)
    before_accept = fixture.state.config_path.read_bytes()
    await click(cdp, "#conflict-accept")
    accepted = dict(expected, revision=fresh_revision)
    reconciliation["explicit_new_intent"] = (await preserved(cdp, accepted, base)
        and len(await trace(cdp)) == 1 and fixture.state.config_path.read_bytes() == before_accept)
    await submit(cdp)
    reconciliation["explicit_new_intent_saved_exact"] = (
        (await trace(cdp))[-1] == {"path": "/api/services", "method": "PUT", "status": 200}
        and len(await trace(cdp)) == 2 and final_body(fixture.saves[-1]["body"], accepted, base)
        and persisted(fixture, accepted) and not fixture.requests and await protocol_ok(cdp))
    reconciliation["postattempt_gate"] = gate
    reconciliation["unreadable_fenced"] = unreadable_fenced
    reconciliation["observed"] = observed
    reconciliation["actual_final_body"] = fixture.saves[-1]["body"]
    return {"lost_response_fence": lost_facts, "uncertain_reconciliation": reconciliation}, set()


async def final_identity(cdp, fixture, expected, base):
    """Actual canonical HTTP/server controls; parent _replace hold remains separate."""
    store = fixture.control.store
    old = base["incarnation"]
    async def request(method, body=None, version=True):
        # No auth/header values are returned or logged.
        return await cdp.evaluate(f"""(async()=>{{
          const headers={{'X-Nexus-Session':session,'X-Nexus-CSRF':csrf,'Content-Type':'application/json'}};
          if({json.dumps(version)})headers['X-Nexus-Configuration-Protocol']='incarnation-v1';
          const r=await fetch({json.dumps('/api/configuration' if method == 'GET' else '/api/services')},
            {{method:{json.dumps(method)},headers,...({json.dumps(body)}===null?{{}}:
              {{body:JSON.stringify({json.dumps(body)})}})}});
          return {{status:r.status,body:await r.json()}};
        }})()""")
    plain = await request("GET", version=False)
    initial = await request("GET")
    checks = {"default_shape": "identity_protocol" not in plain["body"]
        and all("incarnation" not in s for s in plain["body"]["services"]),
        "versioned_proof": initial["body"]["identity_protocol"] == "incarnation-v1"}
    original = fixture.state.config_path.read_bytes()
    revision = store.snapshot()["revision"]
    body = dict(expected_revision=revision, service_id="browser-service", port=8002,
                endpoint_ids=["UK:a", "UK:c"], region="UK")
    statuses = []
    for token in (None, "bad", "f"*32):
        b = dict(body)
        if token is not None:
            b["expected_incarnation"] = token
        statuses.append((await request("PUT", b))["status"])
        assert fixture.state.config_path.read_bytes() == original
    checks["missing_malformed_foreign_fenced"] = statuses == [400, 400, 409]
    stable_before = store.management_snapshot()
    try:
        store.edit_service(expected_revision=revision, service_id="browser-service",
                           port=8010, expected_incarnation=old)
    except Exception as error:
        from nexus.management.configuration import ConfigurationError
        assert isinstance(error, ConfigurationError)
    stable_after = store.management_snapshot()
    checks["unchanged_failed_validation_no_rotation"] = stable_before == stable_after
    store.remove_service(expected_revision=revision, service_id="browser-service")
    await refresh(cdp)  # Actual observed deletion must become sticky.
    store.create_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                         port=8001, endpoint_ids=["UK:a", "UK:b"], region="UK")
    for _ in range(2):
        store.edit_service(expected_revision=store.snapshot()["revision"], service_id="browser-service",
                           port=8001, endpoint_ids=["UK:a", "UK:b"])
    reincarnated = store.management_snapshot()
    new = next(s["incarnation"] for s in reincarnated["services"] if s["service_id"] == "browser-service")
    original = fixture.state.config_path.read_bytes()
    stale = await request("PUT", dict(body, expected_revision=reincarnated["revision"], expected_incarnation=old))
    checks["higher_revision_samefield_old_proof_rejected"] = (
        new != old and stale["status"] == 409 and stale["body"].get("reason") == "service_identity_changed"
        and fixture.state.config_path.read_bytes() == original)
    await refresh(cdp)
    checks["sticky_UI_identity_hold"] = (await preserved(cdp, expected, base)
        and await cdp.evaluate("draft.targetLost===true&&document.getElementById('save').disabled&&document.getElementById('review-updated').disabled"))
    current = store.snapshot()["revision"]
    duplicate = await request("POST", dict(body, expected_revision=current, service_id="peer-service", expected_incarnation=None))
    collision = await request("PUT", dict(body, expected_revision=current, port=8010, expected_incarnation=new))
    (fixture.state.profiles_path / "UK/c.ovpn").unlink()
    missing = await request("PUT", dict(body, expected_revision=current, expected_incarnation=new))
    checks["collision_missing_no_write"] = (duplicate["status"] == collision["status"] == missing["status"] == 400
        and fixture.state.config_path.read_bytes() == original)
    # Observed malformed external read followed by exact-byte restore cannot
    # resurrect trust. This is NOT the parent's distinct _replace CAS race.
    fixture.state.config_path.write_bytes(b"{")
    failed = await request("GET", version=False)
    fixture.state.config_path.write_bytes(original)
    fresh = await request("GET")
    restored = next(s["incarnation"] for s in fresh["body"]["services"] if s["service_id"] == "browser-service")
    checks["malformed_default_read_restore_invalidated"] = failed["status"] >= 400 and restored != new
    checks["no_activation"] = not fixture.requests
    return {"identity_second_race": dict(no_recreate=checks["sticky_UI_identity_hold"],
        collision_rejected=checks["collision_missing_no_write"], fresh_missing_rejected=missing["status"] == 400,
        second_race409=None, explicit_identity_resolution=checks["higher_revision_samefield_old_proof_rejected"],
        critical_server_checks=checks)}, {"identity_second_race"}


async def final_second_race(cdp, fixture, expected, base):
    store = fixture.control.store
    store.edit_service(expected_revision=expected["revision"], service_id="browser-service",
                       port=8003, endpoint_ids=["UK:a", "UK:d"])
    fixture.saves.clear()
    await submit(cdp)
    await compare_open(cdp)
    await choose_conflicts(cdp, "latest")
    await click(cdp, "#conflict-accept")
    accepted_revision = store.snapshot()["revision"]
    chosen = dict(expected, port="8003", members=["UK:a", "UK:d"], revision=accepted_revision)
    assert await value(cdp) == chosen
    assert await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))") == base
    store.edit_service(expected_revision=accepted_revision, service_id="browser-service",
                       port=8001, endpoint_ids=["UK:a", "UK:b"])
    latest_bytes = fixture.state.config_path.read_bytes()
    await submit(cdp)
    facts = {"second409_no_write": (await trace(cdp)) == [
        {"path": "/api/services", "method": "PUT", "status": 409},
        {"path": "/api/services", "method": "PUT", "status": 409}]
        and fixture.state.config_path.read_bytes() == latest_bytes
        and await value(cdp) == chosen}
    facts["visible_effective_base_semantics"] = await cdp.evaluate("""(()=>{
      const root=document.getElementById('conflict-review'),h=window.__s03;
      const fields=[...root.querySelectorAll('fieldset')];
      const p=fields.find(e=>e.querySelector('legend').textContent==='Local port');
      const ids=fields.find(e=>e.querySelector('legend').textContent==='Exact endpoint membership');
      const t=e=>[...e.querySelectorAll('p')].filter(h.visible).map(n=>n.textContent);
      return h.visible(root)&&[
        'Original base (context only): 8001','Comparison base (last accepted saved settings): 8003',
        'Your draft: 8003','Latest saved: 8001','Latest saved change','Proposed: 8001'].every(s=>t(p).includes(s))
        &&['Original base (context only): UK:a, UK:b',
        'Comparison base (last accepted saved settings): UK:a, UK:d','Your draft: UK:a, UK:d',
        'Latest saved: UK:a, UK:b','Latest saved change','Proposed: UK:a, UK:b',
        'Latest additions from comparison base: UK:b · removals: UK:d'].every(s=>t(ids).includes(s))
        &&p.querySelectorAll('input[type=radio]').length===0
        &&ids.querySelectorAll('input[type=radio]').length===0;
    })()""")
    facts["immutable_B"] = await cdp.evaluate("JSON.parse(JSON.stringify(draft.base))") == base
    facts["no_auto_save"] = len(await trace(cdp)) == 2 and not fixture.requests
    facts["protocol"] = await protocol_ok(cdp)
    return {"second_race_semantics": facts}, set()


async def final_exercise(cdp, fixture, output, case):
    if case == "final-compare":
        return await prem_metadata_compare(cdp, fixture, output, fenced=True)
    if case == "final-safety":
        await start(cdp)
    expected, base = await prepare(cdp, fixture)
    await final_protocol(cdp, base)
    try:
        if case == "final-safety":
            facts, absent = await conflict(cdp, fixture, expected, base, fenced=True)
            facts.pop("explicit_review_CAS")
            absent = set()
        elif case.startswith("final-lost-"):
            facts, absent = await final_lost(cdp, fixture, expected, base, case.removeprefix("final-lost-"))
        elif case == "final-identity":
            facts, absent = await final_identity(cdp, fixture, expected, base)
        elif case == "final-second-race":
            facts, absent = await final_second_race(cdp, fixture, expected, base)
        elif case == "final-confirmed":
            # Reuse unchanged original oracle with strict new actual body proof
            # recorded separately; original exact-body expectation retained.
            facts, absent = await confirmed(cdp, fixture, expected, base, fenced=True)
            facts["confirmed_refresh_failure"]["mandatory_body"] = final_body(fixture.saves[-1]["body"], expected, base)
        else:
            facts, absent = await auth(cdp, fixture, expected, base)
        results = {n: None if n in absent else all(v is True for v in f.values())
                   if n == "second_race_semantics" else assess(n, f) for n, f in facts.items()}
        report = dict(case=case, facts=facts, results=results, base=base, intended=expected,
            actual_HTTP=await trace(cdp), observed_bodies=fixture.saves,
            protocols=await cdp.evaluate("window.__s05Protocols"),
            scope="Candidate4 unaffected scope; identity acceptance HOLD parent _replace finding")
        if case != "final-identity":
            assert all(v is True for v in results.values()), "Missing final critical actual proof"
        if case.startswith("final-lost-"):
            assert facts["uncertain_reconciliation"]["explicit_new_intent_saved_exact"] is True
        if case == "final-identity":
            assert all(facts["identity_second_race"]["critical_server_checks"].values())
        if case == "final-confirmed":
            assert facts["confirmed_refresh_failure"]["mandatory_body"] is True and await protocol_ok(cdp)
        return {k: v for k, v in results.items() if v is not None}, []
    finally:
        if "report" not in locals():
            report = dict(case=case, result="INCOMPLETE", base=base, intended=expected,
                          actual_HTTP=await trace(cdp))
        (output / "independent-stage05-final.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())


async def affected_replace(cdp, fixture, output, mode):
    """Three installed HTTP/file-fault boundaries only; no unchanged UI rerun."""
    import os
    import runpy
    import sys
    import pytest
    facts = {}
    report = dict(scope="Candidate5 affected replacement observation only", mode=mode, facts=facts)
    try:
        if mode == "mismatch":
            oracle = Path("G:/NexusQualification/ux-independent-stage05-v1/candidate5/original_replace_oracle.py")
            assert hashlib.sha256(oracle.read_bytes()).hexdigest() == "6aa1704f8bf250986bfc21ac1d9bad427d297a52a66b4a5917a43325d3d50ba9"
            functions = runpy.run_path(str(oracle))
            directory = fixture.state.directory / "exact-parent-oracle"
            directory.mkdir()
            # Execute the original function/body unchanged with actual installed
            # ConfigurationStore and real pytest.MonkeyPatch, not pytest totals.
            functions["test_observed_replace_race_then_restore_cannot_resurrect_identity"](
                directory, pytest.MonkeyPatch())
            facts["unchanged_parent_oracle_actual"] = True
        expected, base = await prepare(cdp, fixture)
        await final_protocol(cdp, base)
        store = fixture.control.store
        path = store.path
        original = path.read_bytes()
        old_tokens = dict(store._incarnations)
        old_trust = store._identity_revision
        original_replace = store._replace
        replace_code = original_replace.__func__.__code__
        real_read = type(path).read_bytes
        real_replace = os.replace
        real_record = store._record_identity
        calls = {"boundary_faults": 0, "replace_attempts": 0, "identity_records": 0}
        observed_failure = {}

        def read_bytes(candidate):
            if (candidate == path and sys._getframe(1).f_code is replace_code
                    and calls["boundary_faults"] == 0 and mode != "unchanged-io"):
                calls["boundary_faults"] += 1
                if mode == "mismatch":
                    path.write_bytes(original + b" ")
                else:
                    raise PermissionError("Synthetic exact owned final-read failure")
            return real_read(candidate)

        def replace(source, destination):
            if Path(destination) == path and mode == "unchanged-io" and calls["boundary_faults"] == 0:
                calls["boundary_faults"] += 1
                raise OSError("Synthetic unchanged-file replacement failure")
            return real_replace(source, destination)

        def record(*args, **kwargs):
            calls["identity_records"] += 1
            return real_record(*args, **kwargs)

        def replace_boundary(content, revision):
            calls["replace_attempts"] += 1
            try:
                return original_replace(content, revision)
            except Exception:
                # Sample INSIDE failure, before UI's possible automatic fresh
                # read/projection. No proof is minted by this failed txn.
                observed_failure.update(token_map_unchanged=store._incarnations == old_tokens,
                    no_identity_mint=calls["identity_records"] == 0,
                    trust_invalidated=store._identity_revision is None,
                    unchanged_trust_retained=store._identity_revision == old_trust,
                    file_not_committed=real_read(path) == (
                        original + b" " if mode == "mismatch" else original))
                raise

        with pytest.MonkeyPatch.context() as patch:
            patch.setattr(type(path), "read_bytes", read_bytes)
            patch.setattr(os, "replace", replace)
            patch.setattr(store, "_record_identity", record)
            patch.setattr(store, "_replace", replace_boundary)
            await submit(cdp)
        initial_HTTP = await trace(cdp)
        facts["one_failed_attempt_no_retry"] = (
            len(initial_HTTP) == len(fixture.saves) == 1
            and initial_HTTP[0].get("status") == (409 if mode == "mismatch" else 400)
            and calls["replace_attempts"] == calls["boundary_faults"] == 1
            and final_body(fixture.saves[0]["body"], expected, base))
        facts["no_commit_or_failed_txn_mint"] = (
            observed_failure.get("token_map_unchanged") is True
            and observed_failure.get("no_identity_mint") is True
            and observed_failure.get("file_not_committed") is True)
        facts["original_B_D_preserved_after_failure"] = await preserved(cdp, expected, base)
        report.update(base=base, intended=expected, in_failure=observed_failure,
                      boundary_calls=calls, initial_HTTP=initial_HTTP)
        if mode == "unchanged-io":
            facts["genuine_unchanged_failure_retains_proof"] = (
                observed_failure["unchanged_trust_retained"]
                and path.read_bytes() == original
                and next(s["incarnation"] for s in store.management_snapshot()["services"]
                         if s["service_id"] == "browser-service") == base["incarnation"])
            facts["explicit_retry_available_not_automatic"] = await cdp.evaluate(
                "window.__s03.visible(document.getElementById('save'))&&!document.getElementById('save').disabled")
            await submit(cdp)
            facts["separate_explicit_retry_exact_persistence"] = (
                len(await trace(cdp)) == len(fixture.saves) == 2
                and (await trace(cdp))[-1] == {"path": "/api/services", "method": "PUT", "status": 200}
                and final_body(fixture.saves[-1]["body"], expected, base)
                and persisted(fixture, expected)
                and next(s["incarnation"] for s in store.management_snapshot()["services"]
                         if s["service_id"] == "browser-service") == base["incarnation"])
        else:
            facts["observed_uncertainty_invalidates_trust"] = observed_failure["trust_invalidated"]
            path.write_bytes(original)  # Own exact synthetic original-byte restore.
            await refresh(cdp)
            projection = store.management_snapshot()
            new = next(s["incarnation"] for s in projection["services"] if s["service_id"] == "browser-service")
            facts["fresh_projection_not_resurrected"] = new != base["incarnation"]
            facts["B_D_sticky_hold_after_restore"] = (await preserved(cdp, expected, base)
                and await cdp.evaluate("draft.targetLost===true&&document.getElementById('save').disabled&&document.getElementById('review-updated').disabled"))
            await cdp.evaluate("document.getElementById('save').click()")
            facts["native_fence_no_retry"] = len(await trace(cdp)) == 1
            body = dict(expected_revision=projection["revision"], service_id="browser-service", port=8002,
                        endpoint_ids=["UK:a", "UK:c"], region="UK", expected_incarnation=base["incarnation"])
            probe = await cdp.evaluate(f"""(async()=>{{
              const r=await fetch('/api/services',{{method:'PUT',headers:{{'Content-Type':'application/json',
                'X-Nexus-Session':session,'X-Nexus-CSRF':csrf,'X-Nexus-Configuration-Protocol':'incarnation-v1'}},
                body:JSON.stringify({json.dumps(body)})}});
              return {{status:r.status,body:await r.json()}};
            }})()""")
            facts["fresh_CAS_old_proof_identity409_no_write"] = (
                probe["status"] == 409 and probe["body"].get("reason") == "service_identity_changed"
                and path.read_bytes() == original and await preserved(cdp, expected, base))
            report.update(fresh_proof=new, fresh_revision=projection["revision"], probe_status=probe["status"],
                          probe_reason=probe["body"].get("reason"), actual_probe_body=body)
        facts["mandatory_protocol_and_no_activation"] = await protocol_ok(cdp) and not fixture.requests
        report.update(actual_HTTP=await trace(cdp), actual_bodies=fixture.saves,
                      result="PASS" if all(v is True for v in facts.values()) else "FAIL")
        assert all(v is True for v in facts.values()), "Affected replacement proof incomplete"
        return {"affected_replace_" + mode: True}, []
    finally:
        (output / "independent-stage05-replace.json").write_bytes((json.dumps(report, indent=2) + "\n").encode())


async def exercise(cdp, fixture, output, case, baseline):
    if case.startswith("affected-replace-"):
        if baseline:
            raise AssertionError("Affected artifact replay is not baseline")
        return await affected_replace(cdp, fixture, output, case.removeprefix("affected-replace-"))
    if case.startswith("final-"):
        if baseline:
            raise AssertionError("Final replay is not baseline")
        return await final_exercise(cdp, fixture, output, case)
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
    parser.add_argument("--case", choices=(*CASES, "premetadata-compare", "final-safety", "final-compare",
        "final-identity", "final-second-race", "final-lost-match", "final-lost-different",
        "final-lost-unreadable", "final-confirmed", "final-auth",
        "affected-replace-mismatch", "affected-replace-unreadable", "affected-replace-unchanged-io"), required=True)
    parser.add_argument("--baseline", action="store_true")
    args = parser.parse_args()

    async def selected(cdp, fixture, output):
        return await exercise(cdp, fixture, output, args.case, args.baseline)

    print(asyncio.run(asyncio.wait_for(run(args, fixture_class=ReviewFixture, exercise_case=selected), 180)))
