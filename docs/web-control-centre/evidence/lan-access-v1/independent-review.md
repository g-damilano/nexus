# Independent review — explicit LAN HTTP activation

**Decision: ACCEPT_SCOPED_LAN_HTTP_ACTIVATION_WITH_RETAINED_HOLDS.**

Independent static source/evidence review against base `e62a5b424678c793ea1bc98eae73bcb4043a627f`. No independent runtime replay, live host inspection, tests or credential access performed.

## Accepted scope

- Explicit exact-private-address/client-CIDR HTTP mode; secure loopback default and authentication/Host/Origin/CSRF boundaries retained.
- Recorded nonroot activation with exact owned listeners, preserved state and95 application files:93 unchanged plus two reviewed modules.
- Recorded single scoped UFW allow,42 prior saved rules unchanged.
- Eleven actual direct-client reachability/refusal cases; protected configuration401.
- Final recorded candidate/state/dpkg and unrelated workload preservation, with preexisting unstable records separately classified.

Earlier preflight/observer HOLDs, failed rollback verification and initial client timeout are preserved. Separate reconciliation does not turn the failed rollback verifier into PASS.

## Retained holds

HTTP is plaintext and does not protect credentials/sessions from interception. No HTTPS, authenticated browser handoff, internet security, general updater/rollback, reboot/crash, live VPN, human/native-method or whole-product acceptance. No additional execution or browser-family retry requested.

## Reviewed custody

SHA256:

- Candidate archive: `2b934e27082348c24826c118bd9cc4925fd8ca28135eb148b751f42b7b52ce96`.
- LF bootstrap, equal across mirrors: `dc77e406a24d58680910925a240e27845984fabe3b2030364b8d016c48424401`.
- LF server, equal across mirrors: `32d5e2e58adc9aec70655781b463d115deed5e62d6c70bc9e28039f01e46e607`.
- LAN test file, raw reviewed bytes: `6259ad59a8d684647c691aba274a3a27cd68aa72ce6eef8c24a4174ecad34407`.
- Receipt: `6464421768b1de7447ea07bd32e4297c5d4ddd782997cf9438931fbd0e8ffebc`.
- Results: `b9776d0698b09923105d824c9b99036f292ac87c6ef5add96cb081aba5555f26`.
- Final preservation: `44e2ce1ba69349b483e3dc21c0511b249aba27802e2ecafa6345a89207265fc5`.
- Source test summary: `4ffb04150250375223a313e636e38088616e52ea733a9b4e2b035336c5568cac`.

The final summary retains81 PASS/1SKIP and separately records42 PASS for existing security/entry-boundary files, with empty guards. These are reported source-test results, not reviewer execution or authenticated LAN acceptance.

No secrets, private actors/backups, raw host logs or private host/workload identities identified in the inspected public receipt/evidence. Exact commit scope, remote readback and documentation-only default-branch publication require coordinator verification.
