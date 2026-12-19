# Direct-server deployment receipt — purge, requalify, install (2026-12-20)

Scope: host 192.168.1.16 (Debian 13 trixie, x86_64, systemd 257). Authorized path: purge existing Nexus + requalify for Debian 13 + install (owner decision, 2026-12-19). This receipt records execution and verification; it is not a release publication and not a merge into main.

## 1. Purge phase (purge2)
All nexus-server/nexus-management residuals purged and clean-verified:
- dpkg: no nexus-server entry; `dpkg -l | grep -i nexus` empty.
- Unit: `systemctl status nexus-management.service` → unit not found; no nexus unit files; daemon-reload + reset-failed done.
- User/group: nexus-management (uid 983) removed; no nexus group.
- Paths: /var/lib/nexus-management, /opt/nexus, /tmp deb removed. Packagelist cross-check: all nexus-specific paths GONE; only shared parent dirs remain.
- Ports: 8766 free; 8765 still held by unrelated portfolio-control-tower (docker-proxy) — untouched.
- Evidence: H:\NexusQualification\direct-server-native-v1\purge2-results\

### 1a. Service-count baseline (disclosed, corrected)
The pre-purge preflight had quoted a "48 running services" baseline. That figure is NOT substantiated by any on-disk evidence: an exhaustive search of H:\NexusQualification\direct-server-native-v1\ and the repo docs found no such record. The counting oracle recorded at purge time (`systemctl list-units --type=service --state=running --no-pager | grep -c SERVICE`) returned 0 — uppercase `SERVICE` cannot match lowercase `.service` names (purge2-results\verify-running-count.txt). The only older figure in repo docs is "38 running services" from the Debian-12-era preflight (docs\web-control-centre\native-server-install-v1.md:103, INDEX.md:66) — a different measurement generation, not comparable. Measured true count at purge time: 40, confirmed two ways (LEGEND_COUNT: 40; DOT_SERVICE_GREP: 40 — verify-running-count-investigation.txt; verify-running-list-full.txt ends "40 loaded units listed."). Read-only investigation attributes no delta to the purge: host not rebooted (boot 2026-12-06 21:49 — verify-investigation2-boot.txt); journal since 21:00 shows no system-service stops, only per-SSH-session user-runtime teardowns (verify-investigation2-recent-stops.txt); no nexus unit in any state (verify-investigation2-nexus-all-states.txt). Disposition: the 48 figure is recorded as an unsubstantiated prior claim; all count invariants in this receipt use the measured 40 (post-purge) and 42 (post-install, §3b).

## 2. Requalification phase (manifest-sourced port)
Frozen v1 replay (tests/linux_server_package_replay.py, byte-frozen, unmodified) hardcodes port 8765 and cannot qualify the port-8766 artifact (prior HOLD: actual_listener_owner_unverified — diagnosed oracle assumption, not payload defect). The repo v2 replay (tests/linux_server_package_current_replay.py) could not run as-is: four contract gates reject artifact-v5's builder metadata (purpose "...candidate-v1"; missing proof_sha256/wheel_filename in proof; proof lacks wheel_sha256) — verbatim: requal-p8766-manifest-port-results\asis-v2-attempt-verbatim.txt.

Disposition: minimal manifest-sourced replay variant authored OUTSIDE the repo (v1 frozen file untouched; v2 unmodified). Variant: H:\NexusQualification\direct-server-native-v1\requal-p8766-manifest-port\context\proof\replay.py, sha256 2bad3aa9d6d17d54a51f6d38526f7ab9023797c82c19190e8846aa73a23871de (16058 bytes). Only oracle-relevant change vs frozen v1: management port sourced from manifest.management_port (8766). No check weakened; additive OS-gate evaluation included.

Container qualification result: PASS (exit 0, outcome PASS_NATIVE_DEB_PAYLOAD_AND_INSTALLED_CURRENT_MANAGEMENT). Isolation readback: network=none, readonly=True, user=10001:10001, pids=128, memory=536870912, cpus=1, ports={}, capdrop=ALL, tmpfs /tmp:rw,nosuid,nodev,mode=1777.

Check table (all PASS):
- 95-file member population == proof package_sha256 (proof-derived length)
- preinst accepts debian:13:x86_64 (synthetic eval: debian:12/13 accepted, ubuntu rejected; runtime install→exit 1, upgrade→exit 1)
- maintainer scripts sh -n syntax-clean (preinst/postinst/prerm/postrm)
- dpkg-deb --info/--extract/--control
- override block: 4/4 applicable refused, unrelated not rejected
- wheel digest == manifest wheel_sha256 at release dir
- unit carries --port 8766
- offline venv + pip --no-index install
- health 200 {"management":"available"} on 127.0.0.1:8766 (real app from installed payload)
- protected /api/configuration 401 on 8766
- packaged helper PORT=8766, owned_listener(child.pid)=true over actual listener 0100007F:223E
Observation (not gated): bootstrap-token literal appears only inside the helper's path-reference message.

Artifact custody: nexus-server_0.1.0+candidate.2f22a00b87c2_all.deb, sha256 f4df5c4366fdbb0dfc0db908e93639576e1ed27e2bab7e2b97d833006735cc6e, 288292 bytes; source/transport/package.json/in-container recomputation all match. Qualified wheel: nexus_router-0.1.0-py3-none-any.whl sha256 302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33 (95 files). Evidence: H:\NexusQualification\direct-server-native-v1\requal-p8766-manifest-port-results\

## 3. Install phase (live host)
- Transport: scp, remote sha256 f4df5c43…cc6e + size 288292 exact match (step-02).
- Install: DEBIAN_FRONTEND=noninteractive apt-get install -y /tmp/<deb> → exit 0, 1 newly installed, no dependency repair (step-04).
- Final state: `ii nexus-server 0.1.0+candidate.2f22a00b87c2 all` (step-05).
- Service: nexus-management active (running), enabled (step-06). ExecStart verbatim (step-07):
  /opt/nexus/releases/302b52d1aa21b2b4976c7fd7101c477ae35044ffca00ecd567b6cb9fc1780b33/venv/bin/python -I -m nexus.management.bootstrap --state-dir /var/lib/nexus-management --port 8766
- App verification: UI `/` → 200 (step-08/09); `/api/configuration` → 401; `/api/health` → 401 "Local login required." (auth-gated in this candidate; see §3a).
- Journal: latest boot clean, no errors/tracebacks (step-10).
- State dir: /var/lib/nexus-management drwx------ nexus-management:nexus-management; bootstrap-token/credential.key/instance-id/bootstrap-auth.json/configuration.json all 600, owned nexus-management (uid/gid 983); contents never read (secrets). Release dir matches wheel digest 302b52d1… (step-15/16).
- Helper: /usr/bin/nexus-server-status exit 0; prints management URL, loopback-not-exposed notice, SSH-forward guidance, one-time token PATH (expires 15 min), "No VPN was started." No secret values printed (step-17).
- Cleanup: /tmp deb removed; /tmp/nexus-purge-packagelist.txt left (step-18).
- Invariants: portfolio-control-tower Up 13 days (healthy), 0.0.0.0:8765->8765 intact; docker/firewall/DNS untouched; no reboots; no other apt operations; pre-existing failed units (fail2ban-socket-perms, nextcloud-organiser) left alone.

### 3a. Loopback-only bind (finding, by design)
Unit passes no --host; app binds 127.0.0.1:8766 (ss readback step-11). postinst explicitly states "not publicly exposed … forward local port 8766 … using your SSH connection." LAN reachability from operator machine: NOT reachable by design (curl exit 7, step-12). No firewall/bind change made — a bind change would be new untested production behavior. ND-06 browser journey proceeds via SSH tunnel (documented qualified path). /api/health returning 401 "Local login required" in this candidate is recorded as an observed deviation from the container replay's health-200 endpoint; reconciliation pending (see §4 open items).

### 3b. Service-count post-install (disclosed)
Running count 42 vs 41 expected (40 baseline + nexus-management). Activation-timestamp analysis (step-13): packagekit.service entered 23:34:38 (dbus-activated, triggered by apt install); user@0.service entered 23:36:20 (root SSH session manager). No service manually started/stopped. Full list + timestamps in evidence.

## 4. Open items after this increment
- ND-06 journey legs: remote browser first sign-in (via SSH tunnel), client routing, reboot — status recorded in CURRENT-STATUS.
- /api/health 401 vs container-replay health-200 endpoint reconciliation.
- LAN exposure decision (SSH tunnel is the qualified path for now; any bind change requires requalification).
- G06–G15 remain HOLD until live qualification completes.
- Held items unchanged: H12 full-population reds (10 hash-pin + 8 loguru, pre-existing), nexus_config.json credential literals + history scrubbing (separate authority), native method authority G00/G17, ND-09 reviewer gap, E01/E04 hold substance, producer sealed T6/N216 cohort unreplayable.

This receipt cites evidence outside the repo by path; no secrets, no credentials, no private logs are committed here.