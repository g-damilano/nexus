# Independent guided import review 2 — custody HOLD before execution

**HOLD, not a UI FAIL or PASS.** Preflight stopped before controls and before the required original U07 application replay. No candidate behavior was exercised.

## Precise blocker

The supplied installed artifact contains **172 files under nexus/**: the93 declared package members plus79 CPython3.12 `.pyc` files, with no missing declared members. The first preflight file-set assertion failed. Metadata-only diagnosis confirms those79 caches were already in the supplied artifact and copied unchanged; the reviewer created no bytecode.

`-B` prevents bytecode writes, not loading existing cached code. The supplied93-member manifest establishes source/wheel/install equality for those93 members, but does not establish provenance of the additional executable caches. This is a conservative runtime-custody stop, **not evidence that any cache is stale, harmful, loaded or behaviorally different**. The verifier's exact-file-set policy is stricter than declared-member equality; parent must adjudicate that prerequisite. No deletion, product repair, new install, changed verifier/oracle, rerun or alternate application route followed.

## What actually verified

- Owner22b549de69e31c870108f22c62e946a730ec4d13; product2b459af9a309fe81a3bff222778d40fcfce460c1.
- All3403 raw files match full manifest/Git blob identities, including sealed archive contents. Owner references recovered as binary Git show with both autocrlf=false and eol=lf.
- All93 declared src/root/wheel/installed members match exactly. All five actual installed metadata console entries equal wheel/supplied declarations.
- WheelSHA256 `3e84eae6c771e953b1a279354fec3888f9f1a272149452b6c18df09441bd8d62`.
- Original requirement freeze, original failure packet and driver/evaluator hashes verified. Driver/evaluator and all three original guarded browser framework files byte-unchanged.
- New owned copies only; supplied artifacts and all prior fixture state/browser profiles/logs untouched. Local custody only; no fresh remote readback.

The raw/package/metadata comparisons after the stop were **read-only diagnosis**, not another preflight/application attempt or repaired installation.

## Execution denominator and historical failures

Original eight UI semantic families and12 evaluator controls remain the contract. **Controls NOT_RUN; application runs0; U01–U08 NOT_RUN on this candidate.** No HTTP observer/listener/browser/frame/result atoms existed. Served7 BEFORE and AFTER NOT_OBTAINED; artifact hashes alone are not served-byte proof. Capacity13 and shared cross-route fences remain NOT_RUN here.

Original independent U07 remains19 true subordinate facts/one critical failure, suffix NOT_RUN, served7 AFTER missing. Original packet manifestSHA256 `f52ff76c3b3f32b89742c7a43df0030f96aecb415b38bf52c610bf60d3422f69`. Producer capacity v1 remains6true/1false with missing individual atoms/AFTER; corrected old-artifact13 facts are not current runtime proof. Historical producer success numbers were not adopted.

Backend37/141/482/131/full source cohorts:0 repeated. No A02/viewer transplant or test. No additional agents spawned, source/worktree/branch/index changes, commits or pushes.

## Recovery and scope

Requirements recovered independently before producer rationale from exact AGENTS, handoff, goal and original freeze. Pinned private orchestration bytes hash-verified; native RVR authority recovered separately. Native latest applicability and other method holds remain. Actual work is bounded independent requirements/contract/custody review, not native certification, human acceptance, convergence or G00/G17 closure.

Only existing Python3.12.10, bytecode writes off, owned G: caches/temp and existing dependencies. No app imports, synthetic login, host installation, security/listener/session probes, viewer, Docker/native desktop, VPN, operator files, clipboard, cloud/live/release or zoom retry occurred.

**Next:** parent adjudicates cached-bytecode provenance or separately authorizes exact fresh bytecode-free materialization and recovery after this recorded stop. Do not infer product rejection or qualification. Parent owns publication/feature/main/index; G16 publication not performed by reviewer.

## Packet privacy/provenance

Public packet is an explicit allowlist of this review, qualification facts, adapter freeze, exact command facts and metadata-only verifier source. It excludes raw logs, raw state/profiles, browser profiles, tokens/headers/CSRF, secret canaries, opaque state revisions, identity hashes and private method source. No screenshot exists to redact. Qualification JSON is an authored path-neutral derivative of actual read-only comparisons; it is not raw application evidence. Full copied artifacts, source manifests and private diagnostic file lists remain under the owned review root for parent recovery.
