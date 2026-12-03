# Installed developer candidate — actual loopback browser replay

Date: 2026-12-03. Windows 11 AMD64, Python 3.12.10, in-app Chromium.
Scope: an isolated wheel target and private temporary synthetic state. No real
VPN profiles/accounts, external endpoint requests, tunnel commands, host
provisioning, production deployment or release publication.

## Artifact and actual outcome

The header-session wheel
`ae1dc6986adb53567b904cc8e66cd19b48b33fa505c50daada171dbabfc2f9b5`
was installed with `pip install --no-deps --target <isolated-target> <wheel>`.
The existing test environment supplied dependencies; this is **not** a clean-host
installation. Import precedence was pinned to the installed target, not source
or root mirror. The console-equivalent `server.main()` ran on `127.0.0.1:19765`
with a new temporary state directory.

Observed:
1. Actual `/health` returned HTTP 200, `{"management":"available"}`.
2. Protected login shell rendered. One-time local token authenticated through
   the actual form; no token appears in these retained artifacts.
3. Empty inventory and empty configuration rendered; save was disabled. No JSON
   was created manually for bootstrap.
4. Four **synthetic** test profiles were staged by the developer, not imported
   through the product. Three were statically accepted; a script-bearing profile
   was visibly blocked and disabled. All connectivity stayed unverified.
5. Selected `East:alpha` and `West:gamma`, leaving `East:beta` unselected. Created
   `browser-fixture` at port 19081. Actual POST `/api/services` returned 200.
6. The service card showed desired revision 1, exact mixed membership and
   unapplied/unverified state. Edited only the port to 19082; PUT returned 200,
   desired revision became 2, and exact membership remained unchanged.
7. Actual file readback matched
   [saved synthetic configuration](round06-browser-saved-configuration.json).
   No proxy listener or VPN was started.
8. Browser capability was present in origin-scoped sessionStorage. New login
   responses issue no cookie (in-process response/CookieJar controls), and browser
   fetch omits cookies. Script-visible cookie inspection is not proof about an
   arbitrary HttpOnly cookie jar.
9. Sign out returned the login view and removed the origin-scoped capability.
   The temporary server was stopped and owned browser tabs were closed.

Retained [actual rendered service screenshot](round06-browser-service.jpeg):
SHA-256 `1d04fcb89456be6fa65d28805e559e2592926597f8f947336b7b189840ed6b6a`.
Only synthetic service/profile labels are visible; no login token or key.

## Negative evidence and repairs

- An earlier cookie candidate was rejected by security review and stopped.
  Its immutable build hashes remain separately marked superseded.
- Two early navigation attempts preceded listener readiness and received
  connection refusal. A later actual health response established the changed
  prerequisite before browser continuation.
- One management process used a 120-second background timeout and was terminated
  by the harness during the scenario, producing “Failed to fetch”. Reran with
  an explicitly bounded one-hour development lifetime, then stopped it after
  testing. This was harness lifetime configuration, not a fabricated app pass.
- Chromium pointer actions on a small checkbox twice returned
  `DOM.getNodeForLocation` failure. Fresh snapshots showed partial form state;
  keyboard Tab/Space/Enter completed the selection/save. No blind duplicate save
  or direct API substitution was used. Broad pointer/usability acceptance remains
  open; keyboard completion is observed, not human satisfaction.
- Browser console exposed an invalid HTML `pattern` under Chromium's `/v`
  semantics: an unescaped literal hyphen. Escaped it in both source mirrors.
  Actual browser validation of the corrected pattern returned true for
  `browser-fixture`/`a:b`, false for `bad space`/`-starts`. Added a narrow permanent
  source regression guard. The expected unauthenticated `/api/session` request
  returned 401; it was not an uncaught application exception.

The screenshot and create/edit sequence precede that one-line pattern correction.
The corrected final wheel was rebuilt with SHA-256
`623d3451d84bd2bd4c67cc89d86d9d968f360655c7d8e2598acd21c7e461ee4f`;
its entry point/assets and absence of private runtime file extensions were
inspected. The complete sequence was **not** redundantly repeated on that final
wheel. The behavior delta has separate browser-pattern evidence and a source
regression test. Do not claim bit-identical final-wheel full-flow replay.

## Qualification ceiling

Functional tasks completed for management-only saved configuration. Operator
task time and subjective cognitive burden were not measured; automation/tool
inspection time is not a human benchmark. Group tri-state/search, complete
guided import/accounts, lifecycle, diagnostics, installation recovery, upgrade,
migration and software/state rollback remain required.

No claim of a usable VPN routing service, supported Windows/Linux installer,
clean Docker volume, remote-management security, full accessibility, live
connectivity or product convergence. The source is recoverable through the
feature checkpoint; local developer wheel files are not published release
artifacts or promised durable binary custody.
