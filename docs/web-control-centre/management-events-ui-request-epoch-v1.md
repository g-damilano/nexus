# A07 UI candidate4 — canonical request-session revocation

Parent steering: overlapping readers need protection at the shared api401
boundary, not only successful DOM assignment. Candidate3's event reads already
checked captured owner/context before signedOut; its shared normal api401 branch
still used global state unconditionally. Source-grounded risk, not an invented
executed source3 A401 failure. New minimal policy:

1. Capture session when issuing a request.
2. On actual401, call existing signedOut **only** if that captured session is
   still current. A late old-A401 cannot revoke newly authenticated B.
3. Then discard event responses whose owner/context changed.
4. A current-B401 revokes B even when the viewer context changed while waiting;
   do not hide expiry behind a paused/hidden/edited-filter guard.
5. Retain post-body epoch checks for old-A200 and export download/data assignment.

No second auth writer/verifier, synthetic permission, always-ignore401 or new
auth storage. Existing signedOut remains sole local revocation/secret/draft
cleanup authority. Shared config/control/history api call contracts and all16
qualified A01/editor/history spans remain intact. Fixed event-header extension
cannot override Session, CSRF or incarnation protocol.

## Actual prior functional proof and retained history

Frozen UI candidate3 `759847a3538889e7bd54e5136def35b2bb18261e` completed
**10/10 actual installed aiohttp/Chrome semantic tasks**, three320/1440/1920
layout captures, zero guard/blocked-page/page-error events. Keyboard before-state
was visible/current/unpaused/focused, complete native Enter paused with focus
retained. This establishes the earlier incomplete key stimulus was not delivered
as the tested native activation, not a reason to weaken the pause requirement.
Original candidate1 wrong retained-filter expectation and candidate2 incomplete
keyboard cohort remain preserved; no retrospective ten-case promotion.

Candidate4 adds two actual A/B semantic tasks to that12-case early population:
real A valid, actual authenticated backend logout, real shared-api A401 held
**after server response**, current-A signout via original UI, own-fixture
prepare_state token reissue/public login as B, release A401, real B session GET
proof and intact B UI; then actual B expiry plus held B event401, edit viewer
context/search/time with dirty draft/account inputs, release current401 and
assert log/draft/secrets/timer cleanup with no replay. No session-dict/login
verifier patch or fake API response. Existing late-A200 and export case remains.
No raw token/session/cookie/digest values exported in facts or traces.

Exact served seven raw asset hashes are verified from actual Chrome HTTP fetch
before/after, alongside installed93/all5/source custody. This is a custody
control, not a thirteenth product task. First historical unavailable oracle
remains recorded as failed; only its affected semantic assertion is updated
after functional proof, never hidden old copy or weakened secret/timer checks.

New source/API adapter and actual task source freeze before run, new candidate4
artifact/cohort; backend core unchanged. Prior10 facts do not prove new A/B cases.
Parent independent backend18/72facts/9controls has a separate child-cleanup/
WinError32 hold; do not modify/relabel that artifact or integrate this prototype.
No broad/full/Docker/native/runtime collector/owner/main/push work.
Management-only functionality, not full D02/A07, actual200%/human/live/install/
native/whole-product acceptance; holds remain separate.
