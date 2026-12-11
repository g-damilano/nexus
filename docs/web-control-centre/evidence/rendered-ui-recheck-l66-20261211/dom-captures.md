# L66 DOM captures — root render + skip-link focus (checks 1–2)

Browser: Chrome 158 (`chrome-this-computer`, CDP extension relay, same as L48).
Tab: background agent tab, group `l66-recheck`, allowedOrigins `http://127.0.0.1:18775`.

## Navigation caveat (observation, matches L48 §"Navigation constraint")

Direct extension-initiated navigation to `http://127.0.0.1:18775/` returned the
middleware body `Cross-site access is not permitted.` (the `Sec-Fetch-Site` gate at
`src/nexus/management/server.py:291–292` allows only `None`/`same-origin`/`none`).
Resolved by same-origin in-page navigation from the rejection document itself
(`location.assign('/')` from a page already on the origin → `Sec-Fetch-Site: same-origin`,
confirmed in the network capture). Same workaround shape as L48.

## Check 1 — root render (DOM, after in-page navigation)

```json
{
  "url": "http://127.0.0.1:18775/",
  "title": "Nexus · Local management",
  "h1": "Initialise Nexus",
  "signInVisible": true,
  "iconLink": { "rel": "icon", "href": "/nexus-mark.svg", "resolved": "http://127.0.0.1:18775/nexus-mark.svg" },
  "mainTag": "MAIN",
  "mainTabindex": "-1",
  "skipLink": { "href": "#main", "text": "Skip to content" },
  "activeElementBefore": "BODY"
}
```

Accessibility snapshot: heading "Initialise Nexus" level 1; paragraph
"Configure your services without starting VPN routing."; textbox "Installation access
code" [ref=e1]; button "Sign in" [ref=e2]; explanatory paragraph. Screenshot
`l66-01-root-signin.png` (1920×889, 57275 bytes — rendered shell, not the rejection body).

## Check 2 — skip-link focus (L54 verification, before/after)

| Step | `document.activeElement` | `location.hash` |
|---|---|---|
| Initial | `BODY` (id "") | "" |
| After Tab | `A` — text "Skip to content" | "" |
| After Enter | `MAIN` — **id "main"** | "#main" |

`#main` carries `tabindex="-1"` (observed in DOM: `mainTabindex: "-1"`). Focus
actually moved to the `#main` element on skip-link activation — the exact L48 check-6
deviation ("skip link Enter sets `#main` but focus does not move (no `tabindex="-1"`
on main)") is closed in a real browser at this pin. Screenshot after activation:
`l66-02-skip-link-after-focus.png` (1920×889, 58644 bytes).

Note: keyboard activation used here is Tab → Enter (real key events via CDP), the
same method L48 used; an in-page click was not needed.
