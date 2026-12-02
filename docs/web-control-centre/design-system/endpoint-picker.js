/* Nexus endpoint picker: presentation and explicit draft membership only. */
(function () {
  'use strict';
  const labels = Object.freeze({
    ready: 'Ready', static_valid: 'Profile valid — connectivity unverified',
    blocked: 'Blocked', missing: 'Missing', stale: 'Check outdated',
    failed: 'Check failed', unchecked: 'Not tested', checking: 'Checking'
  });
  const node = (tag, text, cls) => {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (cls) el.className = cls;
    return el;
  };
  const checkbox = (label, checked, disabled, mixed, change, key) => {
    const wrap = node('label', undefined, 'nx-check');
    const input = node('input');
    input.type = 'checkbox'; input.checked = checked; input.disabled = disabled;
    input.indeterminate = mixed; input.dataset.focusKey = key;
    input.addEventListener('change', () => change(input.checked));
    wrap.append(input, node('span', label));
    return wrap;
  };
  function normalize(records) {
    if (!Array.isArray(records)) throw new TypeError('Inventory must be an array');
    const map = new Map();
    for (const r of records) {
      if (!r || typeof r.id !== 'string' || !r.id.trim() || map.has(r.id)) {
        throw new TypeError('Inventory requires unique nonempty endpoint IDs');
      }
      const state = Object.hasOwn(labels, r.state) ? r.state : 'unchecked';
      // A ready label requires an explicit, current backend authorization to select.
      // The browser cannot verify a tunnel, calculate freshness or grant eligibility.
      const eligible = state === 'ready' && r.eligible === true;
      map.set(r.id, {id: r.id, region: typeof r.region === 'string' && r.region.trim() ? r.region : 'Unclassified',
        label: typeof r.label === 'string' && r.label.trim() ? r.label : r.id,
        state: state === 'ready' && !eligible ? 'unchecked' : state, eligible});
    }
    return map;
  }
  function mountEndpointPicker(root, {records = [], selectedIds = [], onChange = () => {}} = {}) {
    if (!Array.isArray(selectedIds) || selectedIds.some(x => typeof x !== 'string' || !x.trim())) {
      throw new TypeError('Selection requires an array of endpoint IDs');
    }
    let inventory = normalize(records);
    const selected = new Set(selectedIds), expanded = new Set();
    let query = '', showUnavailable = false;
    const selection = () => ({endpointIds: [...selected],
      ineligibleIds: [...selected].filter(id => !inventory.get(id)?.eligible),
      allSelectedReady: selected.size > 0 && [...selected].every(id => inventory.get(id)?.eligible)});
    function set(ids, checked) {
      for (const id of ids) {
        if (!checked) selected.delete(id);
        else if (inventory.get(id)?.eligible) selected.add(id);
      }
      render(); onChange(selection());
    }
    const searchLabel = node('label', 'Search locations or endpoints', 'nx-field');
    const search = node('input', undefined, 'nx-input'); search.type = 'search';
    searchLabel.append(search);
    const controls = node('div', undefined, 'nx-tight');
    const listing = node('div', undefined, 'nx-stack');
    const summary = node('div', undefined, 'nx-selected nx-tight');
    summary.setAttribute('aria-live', 'polite'); summary.setAttribute('aria-atomic', 'true');
    const note = node('p', 'Selection is a draft. Only the server can verify and activate a service.', 'nx-muted');
    root.replaceChildren(searchLabel, controls, listing, summary, note);
    search.addEventListener('input', () => { query = search.value.trim().toLowerCase(); render(); });
    function render() {
      const focusKey = root.contains(document.activeElement) ? document.activeElement.dataset.focusKey : undefined;
      controls.replaceChildren(); listing.replaceChildren(); summary.replaceChildren();
      const all = [...inventory.values()];
      const ready = all.filter(r => r.eligible).map(r => r.id);
      const n = ready.filter(id => selected.has(id)).length;
      controls.append(checkbox('Select all ready endpoints (all locations)', ready.length > 0 && n === ready.length,
        ready.length === 0, n > 0 && n < ready.length, v => set(ready, v), 'all'));
      controls.append(checkbox('Show unavailable and unverified endpoints', showUnavailable, false, false,
        v => {showUnavailable = v; render();}, 'unavailable'));
      const groups = new Map();
      for (const record of all) {
        if (!groups.has(record.region)) groups.set(record.region, []);
        groups.get(record.region).push(record);
      }
      for (const [region, members] of groups) {
        const eligible = members.filter(r => r.eligible).map(r => r.id);
        const count = eligible.filter(id => selected.has(id)).length;
        const visible = members.filter(r => (r.eligible || showUnavailable || selected.has(r.id)) &&
          (!query || [r.region, r.label, r.id].some(x => x.toLowerCase().includes(query))));
        if (!visible.length) continue;
        const section = node('section', undefined, 'nx-region');
        const header = node('div', undefined, 'nx-row nx-between');
        const groupCheck = checkbox(`Select all ready endpoints in ${region} (${count}/${eligible.length})`,
          eligible.length > 0 && count === eligible.length, eligible.length === 0,
          count > 0 && count < eligible.length, v => set(eligible, v), `group:${region}`);
        groupCheck.classList.add('nx-grow');
        const toggle = node('button', region, 'nx-btn nx-btn-quiet'); toggle.type = 'button';
        const open = expanded.has(region) || !!query;
        toggle.setAttribute('aria-expanded', String(open));
        toggle.setAttribute('aria-label', `${open ? 'Collapse' : 'Expand'} ${region}`);
        toggle.dataset.focusKey = `expand:${region}`;
        if (query) { toggle.disabled = true; toggle.title = 'Search expands matching locations'; }
        toggle.addEventListener('click', () => { if (expanded.has(region)) expanded.delete(region); else expanded.add(region); render(); });
        header.append(groupCheck, toggle); section.append(header);
        if (open) {
          const children = node('div', undefined, 'nx-indent nx-tight');
          for (const r of visible) {
            const row = node('div', undefined, 'nx-row nx-between');
            const check = checkbox(r.label, selected.has(r.id), !r.eligible && !selected.has(r.id), false,
              v => set([r.id], v), `endpoint:${r.id}`); check.classList.add('nx-grow');
            const state = node('span', labels[r.state], `nx-state ${r.eligible ? 'nx-operational' : 'nx-unknown'}`);
            row.append(check, state); children.append(row);
          }
          section.append(children);
        }
        listing.append(section);
      }
      if (!listing.children.length) listing.append(node('p', ready.length === 0 && !showUnavailable && !query ?
        'No verified endpoints are ready. Show unverified endpoints to inspect the inventory.' : 'No matching endpoints.', 'nx-muted'));
      const result = selection();
      summary.append(node('h3', `${selected.size} endpoints selected`));
      if (result.ineligibleIds.length) {
        summary.append(node('p', `${result.ineligibleIds.length} selected endpoints are no longer eligible. Review or remove them before activation.`, 'nx-muted'));
      }
      // The review always contains all chosen IDs, including absent and filtered IDs.
      for (const id of selected) {
        const record = inventory.get(id);
        const row = node('div', undefined, 'nx-row nx-between');
        row.append(node('span', record ? `${record.region} — ${record.label}` : `${id} — Missing`, 'nx-grow'));
        const remove = node('button', 'Remove', 'nx-btn nx-btn-quiet'); remove.type = 'button';
        remove.setAttribute('aria-label', `Remove ${id}`); remove.dataset.focusKey = `remove:${id}`;
        remove.addEventListener('click', () => set([id], false)); row.append(remove); summary.append(row);
      }
      if (focusKey) {
        const target = [...root.querySelectorAll('[data-focus-key]')].find(e => e.dataset.focusKey === focusKey && !e.disabled);
        (target || search).focus();
      }
    }
    render();
    return Object.freeze({getSelection: selection, replaceInventory(records) {
      inventory = normalize(records); render(); onChange(selection());
    }});
  }
  window.NexusEndpointPicker = Object.freeze({mount: mountEndpointPicker});
})();
