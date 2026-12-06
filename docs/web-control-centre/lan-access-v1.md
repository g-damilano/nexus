# LAN access — explicit HTTP exception; HTTPS scoped separately

Base `e62a5b424678c793ea1bc98eae73bcb4043a627f`, 2026-12-06.
Author approved optional LAN HTTPS requirements with deployment deferred, then
explicitly requested HTTP activation after disclosure of plaintext credential/
session exposure. That later authorization is a trusted-LAN exception, not a
change to the secure default or permission for internet management.

## Product scope and source

The [deployment specification](DEPLOYMENT-SPECIFICATION.md) now scopes optional
LAN HTTPS: stable identity/address, private-CA client trust versus an owned domain
and DNS validation, private keys, renewal, origin/authentication controls and
real-client acceptance. Certificate path and TLS architecture remain open.
No HTTPS implementation, certificate issuance, DNS procurement or trust
distribution is authorized or claimed by this increment.

For the explicitly requested HTTP exception:

- `bootstrap.py` requires both `--insecure-lan-address` and
  `--insecure-lan-network`: one exact RFC1918 IPv4 interface address and matching
  strict private client CIDR. Reject public/wildcard/link-local/hostname/IPv6,
  missing values, network/broadcast endpoints and conflicting container/recovery
  modes before preparing storage.
- Bind the selected address plus existing loopback, not all host interfaces.
  Print the plaintext warning and allowed network. No access logging.
- `server.py` permits only loopback or the explicit client network and the exact
  configured Host/port. Origin must match that request's permitted Host.
  LAN clients cannot claim the loopback authority. Authentication, session/CSRF,
  duplicate security headers, cross-site checks, query rejection and refusal of
  forwarded headers remain. No proxy rewrite or authentication bypass.
- Both historical `nexus/` and packaged `src/nexus/` copies have equal normalized
  source bytes. Loopback defaults, application/schema, credentials, routing and
  runtime control semantics remain unchanged.

## Source validation

Supported local Python, `safe_pytest`, packaged `src/nexus` imports:

- Fresh original management server/bootstrap baseline:26 pass/1 skipped/1.36s.
- Initial LAN candidate:41 pass/1 failed/1 skipped/1.44s. New fixture omitted JSON
  Content-Type and real login correctly returned415. Fix the fixture, not the
  production media-type/authentication guard.
- Corrected management/LAN population:42 pass/1 skipped/1.32s.
- Final population including CLI bind/warning, existing native package and browser
  helper contracts: **81 pass/1 skipped/1.74s**, offline guard[].
  Existing POSIX-on-Windows skip, pytest-asyncio fixture-scope and aiohttp
  NotAppKey warnings retained. These are not actual LAN/browser acceptance.
- Additional existing security/entry-boundary population: **42 pass/1.48s**,
  guard[], same warnings. Separate, nonoverlapping test-file population.

## Bounded deployment design

Do not modify the dpkg-owned retained release or claim the first-install-only
package has become a qualified updater. Freeze a version-addressed full canonical
application candidate from the exact retained95 wheel, replacing only the two
reviewed modules;93 application files remain byte-identical. Add one isolated
root-owned launcher, using the existing venv interpreter with `-I -B` and an exact
root-owned candidate import path. No dependency/package upgrade, network download
or wheel-custody allowlist relaxation.

Candidate archive SHA256:
`2b934e27082348c24826c118bd9cc4925fd8ca28135eb148b751f42b7b52ce96`.
This is a temporary explicit deployment adapter, not a public release, wheel,
general updater or new control plane.

Before activation, require the original exact service command/nonroot identity,
absence of foreign overrides, actual interface/prefix, frozen archive population/
hashes and current-runtime positive/negative request preflight as the service
user. Snapshot unrelated services/containers. Stop only Nexus, preserve a private
state archive and verify critical file hashes before installing the owned service
override. Retain rollback to the untouched loopback release; never merge,
overwrite or rotate configuration/encryption keys.

One necessary management restart invalidates old in-memory sessions and issues
the normal expiring one-time login credential. This is an authorized access-mode
change, not a browser retry/reissue workaround. Existing browser-family HOLD is
not cleared or retried. No live VPN, unrelated stop, firewall/router/UPnP change,
all-interface exposure or internet-management qualification.

## Actual outcome and frontier

First actual adapter execution stops in its runtime preflight before any service
stop or override: the service-user test inherits SSH's root working directory,
and the existing logger's default log destination denies `nexus_debug.log`.
No missing dependency or failed request assertion is observed. Production already
sets its private log directory. Preserve that preflight HOLD and candidate.
Correct only the preflight environment: service-owned temporary working/log
directory before application import. Use fresh attempt custody without
overwriting the first result. This earns no application/activation acceptance.

The second adapter preflight passes all four actual-runtime cases. Its verifier
then fails because a helper named `http` shadows the imported `http.client`
module. The recovery stops the candidate and restores the original service, but
the same defective observer prevents rollback verification: retain the actual
rollback HOLD. A separate read-only reconciliation verifies the active nonroot
original module/arguments, no LAN flags/overrides, loopback health200, unchanged
critical file hashes and zero unrelated workload changes. Preserve its empty
owned drop-in directory and failed override, never delete foreign state.

After two non-product holds, coordinator/independent review is required before
another invocation. Correct the originating observer with an explicitly imported
`HTTPConnection`, not a weaker readiness oracle. Definition-only local checks
reproduce the original error and prove corrected constructor/status/bytes/close
behavior without sockets or host changes. The first such local check cannot
import POSIX-only `pwd` on Windows and earns no execution credit; the scoped
check excludes that unused import. Preserve original attempts, use fresh custody,
and stop further adapter expansion if the next bounded continuation fails.

Third corrected adapter execution: **PASS_LAN_HTTP_ACTIVATED**. Four installed-
runtime preflight cases, nonroot service, exact owned loopback/LAN listeners,
unchanged critical state,95 application files/two changed modules,38 unrelated
service PIDs and stable observations across61 containers unchanged;11 preexisting
unstable records retained separately. No rollback on this successful attempt.
Historical v2 recovery verification remains HOLD with separate reconciliation,
not a retroactive rollback test PASS.

The first direct Windows-to-LAN check times out before any HTTP response.
Read-only diagnosis establishes an active UFW default-incoming-deny policy and
no8766 rule; the application listener alone does not satisfy network exposure.
The explicit HTTP activation request covers one narrow IPv4 TCP allow on the
actual LAN interface, from the actual /24 client network to the exact server
address/8766, not other ports or changed defaults. Preserve firewall configuration
privately and require unchanged existing-rule population plus the exact one new
scope; no service restart, router/UPnP, forwarding or firewall reset.

**PASS_SCOPED_LAN_UFW_ALLOW_ADDED:** all42 existing UFW command rules unchanged,
one exact IPv4 TCP LAN rule added, no other port/default-policy/service restart
change. **PASS_ACTUAL_DIRECT_LAN_HTTP_GUARDS:** actual separate Windows client
receives health/login/script200 and protected configuration401. Wrong Host,
claimed loopback Host, foreign/loopback Origin, forged forwarding and cross-site
requests403; duplicate Host400. Eleven actual request cases; no login code read,
login submission, authenticated browser or runtime action.

Final post-firewall preservation replay: unrelated PIDs/stable containers unchanged,
candidate95 files plus isolated launcher exact, critical state equal to the
private backup, original dpkg package unchanged. See
[actual redacted results](evidence/lan-access-v1/results.json),
[final preservation](evidence/lan-access-v1/final-preservation.json) and
[source test command](evidence/lan-access-v1/scoped-tests.json).

The requested LAN HTTP page is reachable; authentication remains required. HTTP
does not protect credentials or sessions against LAN interception. No claim of
authenticated browser handoff, HTTPS, reboot, general update/rollback, internet
security or VPN readiness. Local/SSH recovery remains available; restoring the
untouched original release requires removing only the reviewed owned override
and its exact UFW allow rule under controlled maintenance, not a broad reset.

VALIDATE_EXECUTION_APPROACH: select the explicit native LAN transport change over
a proxy bypass or unrelated redesign; preserve current dependencies/state and
preflight the changed request/bind family. HTTPS stays a separate requirement,
not a reason to issue certificates now. Actual active/wait/provider/token cost
UNKNOWN; no efficiency, full-native-method or human-acceptance claim. G00/G17 and
broader update/rollback/security/accessibility/live gates remain separate.
