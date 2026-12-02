"""Offline Chromium check for the static Nexus design system, not the live product."""
import argparse
import base64
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from playwright.sync_api import sync_playwright


def run(root, executable=None):
    names = ('reference.html', 'components.css', 'tokens.css', 'icons.svg', 'nexus-mark.svg')
    assets = {name: (root / name).read_bytes() for name in names}
    hashes = {name: hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()
              for name, data in assets.items()}
    css = assets['components.css'].decode().replace(
        '@import url("./tokens.css");', assets['tokens.css'].decode(), 1)
    sprite = assets['icons.svg'].decode().replace(
        '<svg ', '<svg style="position:absolute;width:0;height:0;overflow:hidden" ', 1)
    mark = 'data:image/svg+xml;base64,' + base64.b64encode(assets['nexus-mark.svg']).decode()
    markup = (assets['reference.html'].decode()
              .replace('<link rel="stylesheet" href="components.css">', '<style>' + css + '</style>')
              .replace('href="icons.svg#', 'href="#')
              .replace('src="nexus-mark.svg"', 'src="' + mark + '"')
              .replace('<body class="nx nx-reference">', '<body class="nx nx-reference">' + sprite))
    results = []
    with sync_playwright() as p:
        args = {'headless': True, 'args': ['--disable-background-networking']}
        if executable:
            args['executable_path'] = executable
        browser = p.chromium.launch(**args)
        for width, height in [(320,700), (360,800), (768,1024), (1440,900), (1920,1080), (720,450)]:
            page = browser.new_page(viewport={'width': width, 'height': height}, reduced_motion='reduce')
            errors, requests = [], []
            page.on('pageerror', lambda error: errors.append(str(error)))
            def block(route):
                requests.append(route.request.url)
                route.abort()
            page.route('**/*', block)
            page.set_content(markup, wait_until='load')
            data = page.evaluate('''() => ({
                width: innerWidth, scroll: document.documentElement.scrollWidth,
                logo: [...document.images].every(i=>i.complete && i.naturalWidth>0),
                icons: document.querySelectorAll('svg use').length,
                rendered: [...document.querySelectorAll('svg use')].filter(x=>{
                    const b=x.getBBox();return b.width>0&&b.height>0}).length,
                targets: [...document.querySelectorAll('.nx-mode a')].every(x=>x.getBoundingClientRect().height>=44)
            })''')
            page.keyboard.press('Tab')
            data['focus'] = page.evaluate("document.activeElement.matches('.nx-mode a') && getComputedStyle(document.activeElement).outlineWidth==='3px'")
            page.locator('summary').click()
            data['disclosure'] = page.locator('details').evaluate('(e)=>e.open')
            data['expanded_scroll'] = page.evaluate('document.documentElement.scrollWidth')
            page.locator('summary').click()
            page.evaluate('''() => {
                document.querySelector('#control .nx-service h3').textContent='VeryLongServiceNameWithoutBreaks'.repeat(5);
                document.querySelector('#selector .nx-region .nx-grow strong').textContent='RegionWithoutWhitespace'.repeat(5);
                document.querySelector('#control .nx-service .nx-mono').textContent='proxy-'+'longhostname'.repeat(14)+'.example:8001';
            }''')
            data['stress_scroll'] = page.evaluate('document.documentElement.scrollWidth')
            data.update(height=height, page_errors=errors, attempted_network=requests)
            data['pass'] = all((data['scroll']<=width, data['expanded_scroll']<=width,
                                data['stress_scroll']<=width, data['logo'], data['icons']>0,
                                data['icons']==data['rendered'], data['targets'], data['focus'],
                                data['disclosure'], not errors, not requests))
            results.append(data)
            page.close()
        page = browser.new_page(reduced_motion='reduce')
        page.route('**/*', lambda route: route.abort())
        page.set_content(markup, wait_until='load')
        page.evaluate('''() => {const el=document.createElement('div');el.id='test-buttons';
            el.innerHTML='<button class="nx-btn nx-btn-primary">Primary</button><button class="nx-btn nx-btn-danger">Remove</button><button class="nx-btn nx-btn-quiet">Configure</button>';
            document.body.prepend(el)}''')
        def styles(label):
            return page.get_by_role('button', name=label, exact=True).evaluate('''e=>{
                const c=getComputedStyle(e);return {background:c.backgroundColor,color:c.color,border:c.borderColor,transition:c.transitionDuration}}''')
        primary, danger, quiet = (styles(x) for x in ('Primary', 'Remove', 'Configure'))
        page.get_by_role('button', name='Primary', exact=True).hover()
        hovered = styles('Primary')
        semantic = {'primary': primary, 'primary_hover': hovered, 'danger': danger, 'quiet': quiet}
        semantic['pass'] = (primary['background']=='rgb(39, 107, 101)' and primary['color']=='rgb(255, 255, 255)'
                            and hovered['background']=='rgb(32, 86, 80)' and danger['color']=='rgb(182, 63, 72)'
                            and quiet['background']=='rgba(0, 0, 0, 0)' and quiet['border']=='rgba(0, 0, 0, 0)'
                            and all(x['transition']=='0s' for x in (primary, danger, quiet)))
        browser_version = browser.version
        browser.close()
    return {'scope': 'Offline embedded reference only; no actual product, URL navigation, full accessibility or actual browser zoom qualification. 720px is reflow proxy for 1440px/200%.',
            'chromium': browser_version, 'playwright': version('playwright'), 'git_blobs': hashes,
            'viewports': results, 'styles': semantic,
            'pass': all(x['pass'] for x in results) and semantic['pass']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--assets', type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument('--chromium', help='Path to an installed Chromium executable')
    parser.add_argument('--report', type=Path)
    options = parser.parse_args()
    report = run(options.assets, options.chromium)
    text = json.dumps(report, indent=2) + '\n'
    if options.report:
        options.report.write_text(text, encoding='utf-8')
    print(text, end='')
    raise SystemExit(0 if report['pass'] else 1)
