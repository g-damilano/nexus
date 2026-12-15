# V10 providers integration evidence (2026-12-15, staging packet)

Staging-packet evidence for the V10 providers + CSS/typography increment on HEAD c4c142ee8b469725568a1aab49074e677d034a22.
All content authored ASCII-only; all hashes computed fresh from disk bytes; no chat-transcribed values.

## Contents
- campaign-argv.json - canonical 15-file pytest campaign argv (interpreter/repo literals aliased to public aliases; literal-to-alias map kept in session-local temp only).
- campaign-stdout.bin - RAW campaign stdout (599 bytes): '365 passed in 1.44s', 'Offline guard blocked events: []'. Verified to carry no user-path literals.
- campaign-stderr-sanitized.bin - campaign stderr with the single python-install prefix literal replaced by an alias; otherwise byte-faithful (pre-existing pytest-asyncio deprecation warning only).
- campaign-returncode.txt - native exit code 0.
- harness-main-107-summary.txt / harness-workspace-429-summary.txt - fresh node harness result summaries (107/107 and 429/429, exit 0, mechanical pass-line counts, 0 FAIL lines). Full raw outputs remain in session-local temp.
- pins-and-provenance.json - machine pins, campaign record, provenance records (not retro-approved), observations O-1..O-4, unchanged holds.

## Not included (by design)
No producer raw directories, no source attachment staging, no backups, no native logs, no user paths in metadata.
Cited-unchanged harness runs (repair 59/59, residual 39/39, marker-owner 46/46, negative probe 40/40) were NOT rerun; their validity basis is byte-identical harness diffs plus re-verified app.js/index.html pins.

## Holds
H9 render/real-browser qualification, H12, H02, asset-503, native-prefix, Linux, runtime/live, GUI, full design acceptance, deploy: OPEN. No G17 or human acceptance by inference. This packet is staging + evidence only; outcome STAGED_AWAITING_COORDINATOR.
