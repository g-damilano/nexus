import json, hashlib, os, glob, subprocess, time, http.client

COMMIT = "decee4ac32bb4596bd26e1b6044e80218da3b03c"
WHEEL_PREFIX = "d5af"
PKG_PREFIX = "e777"
LOCAL_BLOB = {
    "nexus/management/server.py": "ee3d5e2303fcaee9786d300c4727088e29f1f20e20ddf8a280f1eaee1e5104f8",
    "nexus/management/bootstrap.py": "9b28dc544ad13c9508c0d7d5837dffe351a410256d4e46316943c54ae4657532",
    "nexus/management/status_projection.py": "5655e53600a1ca537de66927b32641f9910649129775765e2a5ed02247480f38",
    "nexus/management/static/app.js": "7feede708126e3e71441c01b80a2311be6696a7d9b9c4f6da74b74acf23cde7a",
    "nexus/management/static/index.html": "c2206d4d4cba0c743f2af91474426c4e53693dccc4346dba4c28311d163319de",
    "nexus/management/static/style.css": "0a7ec838c72e9b24ac70b226caeb98c85f7b98fb6cf4e369c8981ecd6be4da94",
    "nexus/management/static/tokens.css": "f8e6d7365a6c68106492e869632857db3524ff078f47431f4acda60b26c64863",
    "nexus/management/static/components.css": "9544e5b5a831de89c8a855486e6dac26b131b0918d33bd2465228b583a3a2c20",
    "nexus/management/static/icons.svg": "926cfacddec327d29ceb1fd2281cfcf61ed8afcdd5aeb6ac1759b2cb5c2d5cb1",
    "nexus/management/static/nexus-mark.svg": "ea2e79bd2ff36c4dc32621984df03c146b617ad2e870d4b0566aab48516824ff",
}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def sh(args, timeout=30):
    p = subprocess.run(args, capture_output=True, timeout=timeout)
    return p.returncode, p.stdout.decode("utf-8", "replace").strip()

R = {}

# ---- Phase A: read-only facts ----
rc, ver = sh(["dpkg-query", "-W", "-f=${Version}", "nexus-server"])
rc2, dst = sh(["dpkg-query", "-W", "-f=${Status}", "nexus-server"])
R["dpkg"] = {"version": ver, "status": dst}

args = ["systemctl", "show", "nexus-management.service"]
for p in ("User", "Group", "MainPID", "FragmentPath", "ActiveState", "SubState", "ExecStart", "WorkingDirectory"):
    args += ["--property=" + p]
rc, out = sh(args)
sysd = {}
for line in out.splitlines():
    if "=" in line:
        k, v = line.split("=", 1)
        sysd[k] = v
execstart = sysd.get("ExecStart", "")
# sanitize: executable + module arg only
sanitized = []
if execstart.startswith("{ path="):
    path = execstart.split("path=", 1)[1].split(";", 1)[0].strip()
    sanitized.append("exe=" + path)
# no argv beyond module name; drop state-dir/port/other args (safe, no secrets needed)
sysd["ExecStartSanitized"] = " ".join(sanitized) or "(unparsed)"
R["systemd"] = sysd

# releases
relroot = "/opt/nexus/releases"
rels = sorted(os.listdir(relroot)) if os.path.isdir(relroot) else []
R["releases"] = rels
target = None
manifests = {}
for name in rels:
    mj = os.path.join(relroot, name, "installation.json")
    if os.path.isfile(mj):
        try:
            m = json.load(open(mj))
        except Exception:
            m = {"parse_error": True}
        manifests[name] = {
            "wheel_sha256": m.get("wheel_sha256"),
            "wheel_source_commit": m.get("wheel_source_commit"),
            "wheel_filename": m.get("wheel_filename"),
            "package_sha256": m.get("package_sha256") or m.get("package_identity"),
            "keys": sorted(m.keys()),
        }
        if isinstance(m.get("wheel_sha256"), str) and m["wheel_sha256"].startswith(WHEEL_PREFIX) \
           and m.get("wheel_source_commit") == COMMIT:
            target = (name, m)
R["manifests"] = manifests

checks = {}
checks["target_release_found"] = target is not None
checks["wheel_sha_prefix_d5af"] = bool(target) and target[1]["wheel_sha256"].startswith(WHEEL_PREFIX)
checks["wheel_source_commit_exact"] = bool(target) and target[1]["wheel_source_commit"] == COMMIT
# package identity prefix e777 (whichever field carries it)
pkgid = None
if target:
    for k in ("package_sha256", "package_identity", "artifact_sha256"):
        v = target[1].get(k)
        if isinstance(v, str) and v.startswith(PKG_PREFIX):
            pkgid = k
            break
checks["package_identity_e777"] = pkgid is not None
R["package_identity_field"] = pkgid

wheel_ok = False
wheel_members = {}
if target:
    rdir = os.path.join(relroot, target[0])
    whls = glob.glob(os.path.join(rdir, "*.whl"))
    fname = target[1].get("wheel_filename")
    if len(whls) == 1 and (not fname or os.path.basename(whls[0]) == fname):
        wb = open(whls[0], "rb").read()
        checks["wheel_bytes_match_manifest_sha"] = sha(wb) == target[1]["wheel_sha256"]
        if checks["wheel_bytes_match_manifest_sha"]:
            import zipfile, io
            with zipfile.ZipFile(io.BytesIO(wb)) as z:
                for member, _exp in LOCAL_BLOB.items():
                    try:
                        wheel_members[member] = sha(z.read(member))
                    except KeyError:
                        wheel_members[member] = None
            checks["wheel_all_members_present"] = all(v for v in wheel_members.values())
            wheel_ok = checks["wheel_all_members_present"]

# installed site-packages
installed = {}
if target:
    rdir = os.path.join(relroot, target[0])
    spats = glob.glob(os.path.join(rdir, "venv", "lib", "python*", "site-packages", "nexus"))
    R["site_packages_dirs"] = spats
    if len(spats) == 1:
        pkg = spats[0]
        for member in LOCAL_BLOB:
            rel = member.split("nexus/", 1)[1]
            p = os.path.join(pkg, rel)
            installed[member] = sha(open(p, "rb").read()) if os.path.isfile(p) else None

cmp_vs_wheel = {m: (installed.get(m) is not None and wheel_ok and installed[m] == wheel_members.get(m)) for m in LOCAL_BLOB}
cmp_vs_localblob = {m: installed.get(m) == LOCAL_BLOB[m] for m in LOCAL_BLOB}
checks["installed_matches_wheel_all"] = wheel_ok and all(cmp_vs_wheel.values())
checks["installed_matches_local_blob_all"] = all(cmp_vs_localblob.values())
R["installed_vs_wheel"] = cmp_vs_wheel
R["installed_vs_local_blob"] = cmp_vs_localblob
R["installed_hashes"] = installed
R["wheel_member_hashes"] = wheel_members

# state dir + backup manifest booleans
st = None
try:
    st = os.stat("/var/lib/nexus-management")
except OSError:
    pass
checks["state_dir_exists"] = st is not None
checks["state_dir_uid_983"] = bool(st) and st.st_uid == 983
# backup archive
broot = "/var/backups"
bk = sorted(glob.glob(os.path.join(broot, "nexus-replace-*")))
R["backup_roots"] = [os.path.basename(x) for x in bk]
opdir = None
for b in bk:
    cand = glob.glob(os.path.join(b, "**", "op-1797355080117"), recursive=True)
    if cand:
        opdir = cand[0]
        break
checks["backup_op_dir_present"] = opdir is not None
R["backup_op_dir_basename"] = os.path.basename(opdir) if opdir else None
# boolean-only state comparison vs backup copy (no dumps)
if opdir and st:
    live_state = "/var/lib/nexus-management"
    # find state backup inside opdir
    sb = glob.glob(os.path.join(opdir, "**", "state"), recursive=True)
    checks["state_backup_present"] = bool(sb)
    if sb:
        # compare file sets + hashes booleans only
        def tree(h):
            d = {}
            for root, _dirs, files in os.walk(h):
                for f in files:
                    p = os.path.join(root, f)
                    try:
                        d[os.path.relpath(p, h)] = sha(open(p, "rb").read())
                    except OSError:
                        d[os.path.relpath(p, h)] = None
            return d
        lt, bt = tree(live_state), tree(sb[0])
        checks["state_files_match_backup"] = lt == bt
        checks["state_file_count"] = len(lt)

# unit + drop-in pin
R["unit_fragment"] = sysd.get("FragmentPath")
dropin_dir = "/etc/systemd/system/nexus-management.service.d"
checks["dropin_dir_exists"] = os.path.isdir(dropin_dir)
if os.path.isdir(dropin_dir):
    R["dropin_files"] = sorted(os.listdir(dropin_dir))

# ports
def port_free(port):
    with socket.socket() as s:
        try:
            s.bind(("0.0.0.0", port))
            return True
        except OSError:
            return False
import socket
checks["port_8766_free"] = port_free(8766)
# 8765 unrelated record: just report listener presence, no action
R["port_8765_listening"] = not port_free(8765)

R["checks"] = checks
all_code_ok = checks["target_release_found"] and checks["wheel_sha_prefix_d5af"] and checks["wheel_source_commit_exact"] \
    and checks["package_identity_e777"] and checks["wheel_bytes_match_manifest_sha"] and checks["installed_matches_wheel_all"]
service_inactive = sysd.get("ActiveState") == "inactive"

# ---- Phase B: gated controlled start (only if ALL code checks pass AND service inactive) ----
probes = []
if all_code_ok and service_inactive:
    rc, _ = sh(["systemctl", "start", "nexus-management.service"], timeout=60)
    checks["start_rc"] = rc
    deadline = time.monotonic() + 20
    active = False
    pid = sysd.get("MainPID")
    while time.monotonic() < deadline:
        rc, out = sh(["systemctl", "show", "nexus-management.service", "--property=ActiveState", "--property=MainPID"])
        kv = dict(l.split("=", 1) for l in out.splitlines() if "=" in l)
        if kv.get("ActiveState") == "active" and kv.get("MainPID", "0") != "0":
            active = True
            pid = kv.get("MainPID")
            break
        time.sleep(1)
    R["post_start"] = {"active": active, "main_pid": pid}
    if active:
        paths = [
            ("/health", None),
            ("/api/inventory", "application/json"),
            ("/status", "text/html"),
            ("/status", "application/json"),
            ("/app.js", None), ("/style.css", None), ("/tokens.css", None),
            ("/components.css", None), ("/icons.svg", None), ("/nexus-mark.svg", None),
            ("/", "text/html"),
        ]
        for path, accept in paths:
            try:
                c = http.client.HTTPConnection("127.0.0.1", 8766, timeout=5)
                headers = {"Host": "127.0.0.1:8766"}
                if accept:
                    headers["Accept"] = accept
                c.request("GET", path, headers=headers)
                resp = c.getresponse()
                body = resp.read(65536)
                rec = {"path": path, "accept": accept, "status": resp.status,
                       "ctype": resp.getheader("Content-Type"),
                       "body_sha256": sha(body), "body_len": len(body)}
                if resp.status == 401:
                    low = body.lower()
                    rec["reason"] = "local_login_required_marker" if b"local login required" in low else "401_no_local_login_marker"
                c.close()
            except Exception as e:
                rec = {"path": path, "accept": accept, "error": type(e).__name__}
            probes.append(rec)
        R["probes"] = probes
elif all_code_ok and not service_inactive:
    checks["skipped_start_service_not_inactive"] = True
else:
    checks["skipped_start_code_checks_failed"] = True

print(json.dumps(R, indent=1, sort_keys=True))