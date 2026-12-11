# Account review — scope-drift consumption clarification

Versioned addendum to `account-change-review-contract-20261211.md` at
`a20e4193`. Preserve the original frozen document and reviewer counterexample.
This resolves §6's pre-take scope wording versus §7's consumed-drift rule.

After shared admission, strict request-shape/token validation and the control-lock
wait, recheck current authorization and caller/transport. Under the canonical
AccountStore RLock:

1. Match the pending slot's purpose, authenticated owner/session authority and
   bounded token. Wrong owner/session/token or absent slot cannot consume another
   review. No client-supplied scope selects a different account/store authority.
2. Take that matching slot once, clearing it before subsequent acknowledgement,
   secret, expiry, canonical scope, revision, inventory and impact validation.
3. Canonical scope drift discovered for the taken plan returns
   `409 account_review_changed`, consumes the attempt, and makes zero saves.
   No scope refresh, fallback store/root/key, reinstallation or automatic retry.

“Scope” here is the captured canonical instance/account/config/key/profile-root
identity, not the caller's authorization. Failed authorization remains a pre-take
refusal; only a matching authenticated plan can reach canonical drift validation.
Purpose mismatch likewise does not authorize consuming an unrelated slot.

The §6 instruction to check scope before matching/taking is superseded only to
this extent. Final scope/CAS/inventory/auth/time guards immediately before save,
phase-specific uncertainty after save invocation, cancel behavior and all other
contract boundaries remain unchanged. No source implementation, test execution,
secret retention, runtime action or acceptance is authorized by this addendum.
