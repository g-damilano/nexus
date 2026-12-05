"""Three real source-free preflight cases, then one changed-path health journey."""
from hashlib import sha256
from pathlib import Path
import json
import socket
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "image95-startup-v1/replay.py"
raw = PRIOR.read_bytes()
assert sha256(raw).hexdigest() == "5e95b714d11ad307f4d6ae57725eb54bfc31d7482e36b89320dc5afe65dd6de7"
template = {"__name__": "frozen_start95", "__file__": str(PRIOR)}
exec(compile(raw, str(PRIOR), "exec"), template)
text, helper = template["text"], template["NEW_HELPER"].decode()
assert sha256(text.encode()).hexdigest() == "01f0826e41e2b594e746902320e0f3cfd19f38b4b1aa767fc26e30135d330360"
assert sha256(helper.encode()).hexdigest() == "e3ae81f2532292b05d39d9c43a1c1fd3a04b6faf1513c89434a5e9778eb7d4ae"

SOURCE = "5a1f6af9e098864c21323ac9d77b080209634656"
CORE = "da78060a4059e83b271e31e734cb97da14440705caed0ff956a6603daa30463e"
ADAPTER = "78a1002413097e369b9d04c2a8cb5539aaf4fcb357730517fe7a2060db5bad75"
PRODUCER = "341e7ffb23cecf29f6fbb1fdfad2b3acf139ead4f0cc771840b30ae70be84e0b"
SUBNET = "10.254.253.32/28"
OUTPUT = "G:/NexusQualification/installation-preflight-management-private-v1"


def once(value, before, after):
    assert value.count(before) == 1, "Frozen binding count changed"
    return value.replace(before, after, 1)


for before, after in (
    ("ffc4882a1bb62390f2a4e0f5731e97ac0f62517d", SOURCE),
    ("ca671da0ec42319e247b31bf14e9c7678bc8e2f14e5824fb9c56c66b3895c7e3", CORE),
    ("f47f1e39c05ccc91c74d824311f8f98b4e4012341220ac7bca79e3f70f5cfe91", ADAPTER),
    ("8693f130262dd1c6b7e1cd47010931a7c08f8ad31668457e59a6cd05fc8f70e6", PRODUCER),
    ("G:/NexusQualification/image95-management-private-v1", OUTPUT),
    ('and self.guard["connects"] < 19:', 'and self.guard["connects"] < 2:'),
):
    text = once(text, before, after)
before = '''            elif event not in {"socket.bind", "socket.sendto", "socket.gethostbyname",'''
after = '''            elif (event == "socket.bind" and args[0] is getattr(self, "occupied_probe", None)
                  and args[1] == ("127.0.0.1", PORT) and self.guard.get("fixture_port_binds", 0) == 0):
                self.guard["fixture_port_binds"] = 1
                return
            elif event not in {"socket.bind", "socket.sendto", "socket.gethostbyname",'''
text = once(text, before, after)
for before, after in (
    (r"G:\NexusQualification\image95-management-private-v1", OUTPUT.replace("/", "\\")),
    ("ca671da0ec42319e247b31bf14e9c7678bc8e2f14e5824fb9c56c66b3895c7e3", CORE),
    ("f47f1e39c05ccc91c74d824311f8f98b4e4012341220ac7bca79e3f70f5cfe91", ADAPTER),
):
    helper = once(helper, before, after)
assert helper.count("10.254.253.16/28") == 3
helper = helper.replace("10.254.253.16/28", SUBNET)
NEW_HELPER = helper.encode()
bound = {"__name__": "frozen_preflight_journey", "__file__": __file__,
         "SUBNET": SUBNET, "NEW_HELPER": NEW_HELPER}
exec(compile(text, __file__, "exec"), bound)
BaseJourney, require, files = bound["Journey"], bound["require"], bound["files"]
PORT, IMAGE = bound["PORT"], bound["IMAGE"]
ROOT = Path(OUTPUT)


class PreflightJourney(BaseJourney):
    def check_case(self, label, extra, outcome, code, exit_code):
        result = self.ps(ROOT / "derived/Start-NexusComposeCandidate.ps1",
                         ["-CheckPrerequisites", "-EvidenceDirectory",
                          str(ROOT / "creation-evidence"), "-NoBrowser", *extra], label, {exit_code})
        require(result["outcome"] == outcome and result["code"] == code
                and result["creation_authorized"] is False and result["resources_created"] is False
                and result["health_verified"] is False, "preflight_result_mismatch")
        if outcome == "PREREQUISITES_VERIFIED":
            require(result["protected_first_access_verified"] is False
                    and result["plan"]["image"] == IMAGE and result["plan"]["port"] == PORT
                    and result["plan"]["network_subnet"] == SUBNET, "preflight_snapshot_mismatch")
        require(not (ROOT / "creation-evidence").exists(), "preflight_evidence_created")
        self.public["preflight_cases"].append({"name": label, "outcome": outcome, "code": code,
                                               "exit": exit_code, "creation_authorized": False})

    def run(self):
        self.load()  # Existing create-only attempt lock; never resume a consumed lab.
        self.public["preflight_cases"] = []
        self.check_case("preflight-conflict", ["-ApproveCreation"], "BLOCKED", "preflight_creation_conflict", 1)
        self.check_case("preflight-ready", [], "PREREQUISITES_VERIFIED", "snapshot_only_review_then_approve", 0)
        self.occupied_probe = None
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            self.occupied_probe = probe
            try:
                probe.bind(("127.0.0.1", PORT))
                probe.listen(1)
                self.check_case("preflight-occupied", [], "BLOCKED", "prerequisite_port_failed", 1)
            finally:
                self.occupied_probe = None
        require(self.guard.get("fixture_port_binds") == 1, "fixture_port_bind_count")
        self.launch()  # Same canonical approved path, which rechecks shared prerequisites.
        self.request("P", "health", "GET", "/health", 200)
        self.request("P", "protected_boundary", "GET", "/api/configuration", 401)
        self.native("Stop")
        self.final_stopped = True
        require(self.snapshot(False) == self.identity, "final_identity")
        require(len(self.public["http"]) == 2 and self.public["private_reader_calls"] == 0
                and self.public["fixture_state_calls"] == 1, "new_scope_population")
        require(files(ROOT / "original") == self.inputs["original"]
                and files(ROOT / "derived") == self.inputs["derived"], "bundle_bytes_changed")
        self.public.update(status="PASS_SCOPED_PREFLIGHT_AND_STARTUP", phase="complete",
                           http_assertions=2, starts=1, stops=1, final_stopped=True,
                           token_reads=0, login_requests=0, retained_container_volume_network=True,
                           no_app_image_build=True, scope="Three real source-free prereq cases plus shared-path fresh management health/protected boundary/Stop. Not another auth/persistence lab or ordinary protected handoff.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--binding-inspection"]:
        print("BINDING_INSPECTION_PASS", sha256(text.encode()).hexdigest(), sha256(NEW_HELPER).hexdigest())
    elif sys.argv[1:] == ["--prepare"]:
        journey = PreflightJourney()
        try:
            result = journey.prepare()
        except Exception as error:
            result = {"status": "HOLD_PREPARATION", "exception_class": type(error).__name__,
                      "process_phase": journey.public.get("process_phase"), "guard": journey.guard}
        if ROOT.exists():
            (ROOT / "preparation-public-results.json").write_text(json.dumps(result, indent=2) + "\n")
        print(json.dumps(result, indent=2))
        raise SystemExit(0 if result["status"] == "PASS_PREPARATION_ONLY" else 1)
    else:
        require(sys.argv[1:] == ["--run-reviewed-preflight-and-health"], "explicit_mode_required")
        journey = PreflightJourney()
        try:
            journey.run()
        except Exception as error:
            journey.public["exception_class"] = type(error).__name__
            journey.cleanup()
        finally:
            journey.public["guard"] = journey.guard
            (ROOT / "public-results.json").write_text(json.dumps(journey.public, indent=2) + "\n")
            print(json.dumps(journey.public, indent=2))
        raise SystemExit(0 if journey.public["status"] == "PASS_SCOPED_PREFLIGHT_AND_STARTUP" else 1)
