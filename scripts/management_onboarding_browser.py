"""Installed synthetic managed-profile onboarding, using existing CDP/SafetyGuard.

No VPN, proof acquisition, real credentials or additional runtime permissions.
DOM File/DataTransfer upload exercises the handler, not the OS file picker.
"""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from scripts import management_accounts_browser as harness
from scripts.management_control_browser import click


async def exercise(cdp, fixture, output):
    results = {}

    async def check(expression):
        assert await cdp.evaluate(expression), expression

    async def upload(content):
        await cdp.evaluate("""(()=>{
          document.getElementById('import-region').value='north';
          const transfer=new DataTransfer();
          transfer.items.add(new File([%s], 'managed.ovpn', {type:'text/plain'}));
          document.getElementById('import-file').files=transfer.files;
          document.getElementById('import-form').requestSubmit();
        })()""" % json.dumps(content))
        await cdp.settle("!busy")

    content = (
        "client\ndev tun\nproto udp\nremote synthetic.invalid 1194\n"
        "<ca>\nSYNTHETIC\n</ca>\nauth-user-pass\n"
    )
    await cdp.evaluate("""
      window.onboardingOriginalFetch=window.fetch;
      window.onboardingUploadFields=[];
      window.fetch=(url,options)=>{
        if(url==='/api/profiles') window.onboardingUploadFields.push(
          Object.keys(JSON.parse(options.body)).sort().join(','));
        return window.onboardingOriginalFetch(url,options);
      };
    """)
    await click(cdp, "#add-service")
    await click(cdp, '#endpoints input[data-selection-key="endpoint:east:alpha"]')
    await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
    await cdp.evaluate("""
      document.getElementById('service-id').value='onboarding-draft';
      document.getElementById('service-id').dispatchEvent(new Event('input'));
      document.getElementById('profile-import').open=true;
    """)
    await check("!document.getElementById('import-managed-account').checked")
    await upload(content)
    await check("document.getElementById('import-result').textContent.includes('did not retain')")
    await check("window.onboardingUploadFields[0]==='content_base64,filename,region'")
    assert not (fixture.state.profiles_path / "north/managed.ovpn").exists()
    results["unchecked_legacy_hold_no_retention"] = True
    await click(cdp, "#import-managed-account")
    await upload(content + "askpass\n")
    assert not (fixture.state.profiles_path / "north/managed.ovpn").exists()
    results["unsafe_optin_hold"] = True
    await upload(content)
    assert (fixture.state.profiles_path / "north/managed.ovpn").read_text() == content
    await check("document.getElementById('import-result').textContent.includes('Configure endpoint accounts')")
    await check("window.onboardingUploadFields[2]==='content_base64,credential_mode,filename,region'")
    await check("draft.dirty && draft.selected.size===1 && draft.selected.has('east:alpha')")
    await check("accountSelected.size===1 && accountSelected.has('east:alpha')")
    await check("document.getElementById('service-id').value==='onboarding-draft'")
    await check("document.getElementById('library-summary').textContent.includes('1 account setup required')")
    await check("document.body.textContent.includes('account setup required')")
    results["positive_import_preserves_explicit_drafts_no_auto_assignment"] = True
    # Explicitly remove the previous account target before selecting the new one.
    await click(cdp, '#account-endpoints input[data-endpoint-id="east:alpha"]')
    await click(cdp, '#account-endpoints input[data-endpoint-id="north:managed"]')
    await cdp.evaluate("""
      document.getElementById('account-username').value='synthetic-onboarding-user';
      document.getElementById('account-password').value='synthetic-onboarding-password';
      document.getElementById('account-form').requestSubmit();
    """)
    await cdp.settle("!busy")
    await check("!document.getElementById('account-username').value && !document.getElementById('account-password').value")
    await check("document.body.textContent.includes('account configured (encrypted), not authenticated')")
    await check("draft.stale && draft.dirty && draft.selected.has('east:alpha')")
    await check("document.getElementById('save').disabled")
    from nexus.management.server import Management
    manager = Management(fixture.state, int(fixture.base.rsplit(":", 1)[1]))
    assert manager.accounts.snapshot()["accounts"] == [
        {"endpoint_id": "north:managed", "configured": True},
    ]
    raw = fixture.state.config_path.read_text()
    assert "synthetic-onboarding-user" not in raw
    assert "synthetic-onboarding-password" not in raw
    results["explicit_account_encrypted_not_authenticated_stales_draft"] = True
    # Reopen the stale draft deliberately, and explicitly choose exact membership.
    await cdp.evaluate("draft.dirty=false")
    await click(cdp, "#cancel-edit")
    await click(cdp, "#add-service")
    await click(cdp, '#endpoints input[data-selection-key="endpoint:north:managed"]')
    await cdp.evaluate("""
      document.getElementById('service-id').value='onboarded';
      document.getElementById('service-id').dispatchEvent(new Event('input'));
      document.getElementById('service-form').requestSubmit();
    """)
    await cdp.settle("!busy")
    assert manager.store.snapshot()["services"][0]["endpoint_ids"] == ["north:managed"]
    await check("document.querySelector('[data-control-action=\"start\"]').disabled")
    await check("![localStorage,sessionStorage].some(s=>Object.keys(s).some(k=>/synthetic-onboarding/.test(k+s.getItem(k))))")
    results["desired_service_exact_membership_start_disabled_no_secret_storage"] = True
    fixture.captures = await harness.capture_accounts(cdp, output)
    return results


async def run(args):
    # Reuse the existing isolated fixture, CDP launch allowlist and shutdown.
    harness.exercise = exercise
    output = await harness.run(args)
    report_path = output / "report.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["scope"] = (
        "Installed DOM managed-profile upload opt-in/negative holds, explicit encrypted "
        "account setup and exact desired service membership; default Start disabled; "
        "synthetic inputs only, no runtime binding or live qualification"
    )
    report["file_picker_usability"] = "NOT_RUN; DOM File/DataTransfer handler replay"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", required=True, type=Path)
    parser.add_argument("--browser", required=True, type=Path)
    print(asyncio.run(run(parser.parse_args())))
