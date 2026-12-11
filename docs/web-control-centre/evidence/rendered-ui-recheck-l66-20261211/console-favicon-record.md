# L66 console record + favicon observation (checks 3, 4)

## Console (check 4)

Console capture (browse `console` start → in-page reload → settle → read → stop):

- **0 entries. Zero console messages, zero errors, zero warnings** across the full
  page load (all 9 network exchanges above). Capture ran from before `location.reload()`
  through page settle; the buffer was drained clean.
- Delta vs L48 check 9 ("1 minor error: `favicon.ico` → 401 on load; no other errors"):
  the single favicon 401 console error is GONE. Target met: no errors attributable
  to the two fixes — in fact, no console output at all.
- Capture stopped afterwards (per tool guidance: console capture is opt-in because
  pages can detect the runtime stream).

## Favicon observation (check 3)

- `<link rel="icon">` present in served DOM: `{ rel: "icon", href: "/nexus-mark.svg",
  resolved: "http://127.0.0.1:18775/nexus-mark.svg" }` (see `dom-captures.md`).
- Network: the icon resource was requested twice during reload, both **200
  `image/svg+xml`** (596 bytes); **no `/favicon.ico` request was provoked** by Chrome
  158 in this run.
- Server-side probe (separate HTTP client, no browser): `GET /favicon.ico` still
  returns **401** `Local login required.` — the route was deliberately NOT made public
  (L57 chose option (a): eliminate the provoked request, not widen the public surface).
  `GET /nexus-mark.svg` → 200 `image/svg+xml`. Consistent with L57's design note.
- Browser caveat from L57 (Safari may still implicitly probe `/favicon.ico` → 401
  there): **not tested in this lane** — the connected browser is Chrome 158 only.
  The Chrome observation stands: no probe, no 401, no console error. Whether the
  favicon actually renders in the tab UI was not visually confirmed (background agent
  tab; the network record is the evidence of honoring).
