"""Browser qualification of a reusable endpoint picker, using synthetic evidence only."""
import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from playwright.sync_api import sync_playwright


def run(root, executable=None):
    files = {n: (root / n).read_bytes() for n in ('endpoint-picker.js', 'components.css', 'tokens.css')}
    blobs = {n: hashlib.sha1(f'blob {len(b)}\0'.encode() + b).hexdigest() for n, b in files.items()}
    css = files['components.css'].decode().replace('@import url("./tokens.css");', files['tokens.css'].decode(), 1)
    html = '<!doctype html><html><head><meta name="viewport" content="width=device-width,initial-scale=1"><style>' + css + '</style></head><body class="nx"><main class="nx-shell"><section class="nx-panel nx-form nx-stack" id="picker"></section></main></body></html>'
    records = [dict(id='UK:a', region='United Kingdom', label='London 01', state='ready', eligible=True),
               dict(id='UK:b', region='United Kingdom', label='London 02', state='ready', eligible=True),
               dict(id='DE:c', region='Germany', label='Frankfurt 01', state='ready', eligible=True),
               dict(id='UK:d', region='United Kingdom', label='Static only', state='static_valid', eligible=True),
               dict(id='DE:e', region='Germany', label='No authorization', state='ready', eligible=False),
               dict(id='DE:f', region='Germany', label='Blocked profile', state='blocked', eligible=False)]
    results = []
    with sync_playwright() as p:
        options = {'headless': True, 'args': ['--disable-background-networking']}
        if executable:
            options['executable_path'] = executable
        browser = p.chromium.launch(**options)
        for width, height in [(320, 700), (360, 800), (768, 1024), (1440, 900)]:
            page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion='reduce')
            network, errors = [], []
            def block(route):
                network.append(route.request.url)
                route.abort()
            page.route('**/*', block)
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.set_content(html)
            page.add_script_tag(content=files['endpoint-picker.js'].decode())
            page.evaluate('''records=>{window.changes=[];window.picker=NexusEndpointPicker.mount(document.getElementById('picker'),{records,onChange:r=>changes.push(r)});}''', records)
            cases = {}
            def check(name, condition):
                cases[name] = bool(condition)
            def state():
                return page.evaluate('picker.getSelection()')
            def group(region):
                return page.get_by_role('checkbox', name=__import__('re').compile('Select all ready endpoints in '+region))
            check('initial_empty', state()=={'endpointIds': [], 'ineligibleIds': [], 'allSelectedReady': False})
            group('United Kingdom').check()
            check('group_selection', state()['endpointIds']==['UK:a','UK:b'])
            page.get_by_role('button', name='Expand United Kingdom').click()
            page.get_by_role('checkbox',name='London 02',exact=True).uncheck()
            check('indeterminate', group('United Kingdom').evaluate('e=>e.indeterminate'))
            check('individual_exclusion', state()['endpointIds']==['UK:a'])
            check('focus_restored', page.evaluate('document.activeElement.dataset.focusKey')=='endpoint:UK:b')
            group('Germany').check()
            check('mixed_regions', set(state()['endpointIds'])=={'UK:a','DE:c'})
            page.get_by_role('searchbox', name='Search locations or endpoints').fill('London 02')
            check('search_retains_hidden_selection', set(state()['endpointIds'])=={'UK:a','DE:c'} and page.get_by_role('button',name='Remove DE:c').count()==1)
            page.get_by_role('searchbox').fill('')
            page.get_by_role('checkbox',name='Show unavailable and unverified endpoints').check()
            page.get_by_role('button',name='Expand Germany').click()
            check('static_not_live_ready', page.get_by_role('checkbox',name='Static only').is_disabled() and page.get_by_text('Profile valid — connectivity unverified',exact=True).count()==1)
            check('backend_eligibility_required', page.get_by_role('checkbox',name='No authorization').is_disabled())
            check('blocked_not_selectable', page.get_by_role('checkbox',name='Blocked profile').is_disabled())
            page.get_by_role('checkbox',name='Select all ready endpoints (all locations)').check()
            check('select_all_excludes_unqualified', set(state()['endpointIds'])=={'UK:a','UK:b','DE:c'})
            changed = [dict(r) for r in records if r['id']!='DE:c']
            changed[0].update(state='stale',eligible=False)
            changed.append(dict(id='UK:new',region='United Kingdom',label='New profile',state='ready',eligible=True))
            page.evaluate('records=>picker.replaceInventory(records)',changed)
            check('refresh_retains_intent_without_widening',set(state()['endpointIds'])=={'UK:a','UK:b','DE:c'} and set(state()['ineligibleIds'])=={'UK:a','DE:c'} and not state()['allSelectedReady'])
            check('missing_selected_visible',page.get_by_text('DE:c — Missing',exact=True).count()==1)
            page.get_by_role('button',name='Remove DE:c').click()
            page.get_by_role('button',name='Remove UK:a').click()
            check('remove_missing_and_stale',state()['endpointIds']==['UK:b'] and state()['allSelectedReady'])
            page.get_by_role('checkbox',name='London 02',exact=True).focus()
            page.keyboard.press('Space')
            check('keyboard_deselect',state()['endpointIds']==[] and not state()['allSelectedReady'])
            page.evaluate('records=>picker.replaceInventory(records)',[dict(id='x',region='Region'*30,label='<img src=x onerror=alert(1)>'+'Endpoint'*30,state='static_valid',eligible=True)])
            page.get_by_role('searchbox').fill('Endpoint')
            check('safe_text_rendering', page.locator('#picker img').count()==0 and page.get_by_text('Profile valid — connectivity unverified',exact=True).count()==1)
            check('long_labels_no_overflow',page.evaluate('document.documentElement.scrollWidth')<=width)
            page.get_by_role('searchbox').fill('')
            check('no_ready_select_all_disabled',page.get_by_role('checkbox',name='Select all ready endpoints (all locations)').is_disabled())
            check('no_network_or_script_errors',not network and not errors)
            results.append({'viewport':[width,height],'cases':cases,'passed':sum(cases.values()),'total':len(cases),'network_requests':len(network),'page_errors':len(errors)})
            page.close()
        chromium = browser.version
        browser.close()
    return {'scope':'Component-only Chromium interaction tests; synthetic server projections, no live eligibility, backend or deployment claims.', 'chromium':chromium,'playwright':version('playwright'),'git_blobs':blobs,'viewports':results,'passed':sum(r['passed'] for r in results),'total':sum(r['total'] for r in results)}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--assets',type=Path,default=Path(__file__).resolve().parent)
    p.add_argument('--chromium')
    p.add_argument('--report',type=Path)
    a=p.parse_args(); r=run(a.assets,a.chromium); output=json.dumps(r,indent=2)+'\n'
    if a.report: a.report.write_text(output,encoding='utf-8')
    print(output,end=''); raise SystemExit(r['passed']!=r['total'])
