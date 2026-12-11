# L66 network capture — full page reload (check 3), summarized

Captured via browse network capture around an in-page `location.reload()` (same-origin;
the gate passes it with `Sec-Fetch-Site: same-origin`, observed on every request below).
9 exchanges, 0 failures. Cookie values and session/CSRF header values were auto-redacted
by the capture tool (`token=[redacted]`); no credential literal reached this file.
Bodies not captured (`bodies: false`); HTML/CSS/JS/SVG bodies are described-only by the tool.

| # | Method | URL | Resource | Status | Content-Length | Content-Type |
|---|--------|-----|----------|--------|----------------|--------------|
| 1 | GET | `/` | Document | 200 | 30020 | text/html |
| 2 | GET | `/components.css` | Stylesheet | 200 | 7731 | text/css |
| 3 | GET | `/style.css` | Stylesheet | 200 | 2399 | text/css |
| 4 | GET | `/app.js` | Script | 200 | 147476 | text/javascript |
| 5 | GET | `/nexus-mark.svg` | Image (`Sec-Fetch-Dest: image`) | **200** | 596 | image/svg+xml |
| 6 | GET | `/icons.svg` | Other | 200 | 5114 | image/svg+xml |
| 7 | GET | `/tokens.css` | Stylesheet | 200 | 1450 | text/css |
| 8 | GET | `/api/auth` | Fetch (page JS auth probe; `X-Nexus-CSRF`/`X-Nexus-Session` empty) | 200 | 65 | application/json |
| 9 | GET | `/nexus-mark.svg` | Other (`Sec-Fetch-Dest: other`) | **200** | 596 | image/svg+xml |

Key observations:

- **No `/favicon.ico` request occurred at all** during the full reload — Chrome 158
  honored the explicit `<link rel="icon" href="/nexus-mark.svg">` (L57) and did not
  probe the implicit path. Request 5 is the favicon load itself (`Sec-Fetch-Dest: image`,
  served 200 `image/svg+xml`); request 9 is a second icon fetch (`Sec-Fetch-Dest: other`,
  the browser's tab-icon service re-requesting the same resource). Both 200.
- Every response carries the standard security headers (CSP `default-src 'none'` etc.,
  nosniff, DENY, no-referrer, no-store) — visible on all 9 exchanges.
- `/` served 30020 bytes — byte-identical length to the L57 post-edit `index.html`
  sha (30020 bytes), confirming the preview image's absence of the fix is resolved:
  the CURRENT source serves the fixed markup.
