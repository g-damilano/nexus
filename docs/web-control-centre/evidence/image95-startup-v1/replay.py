"""Counted versioned binding over the accepted subnet19 startup driver."""
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "compose-subnet-v1/replay.py"
raw = PRIOR.read_bytes()
assert sha256(raw).hexdigest() == "9f7c0924c05878c422eaf4df594081de8299782c677cfa83d9a288cf373fc355"
namespace = {"__name__": "frozen_subnet_template", "__file__": str(PRIOR)}
exec(compile(raw, str(PRIOR), "exec"), namespace)
text, helper = namespace["text"], namespace["NEW_HELPER"].decode()
assert sha256(text.encode()).hexdigest() == "61c3fb00b963b95f10fdbf2aea33234b07e537333cffccae8db1eb543fe038c3"
assert sha256(helper.encode()).hexdigest() == "244142925e00e532a9f30546fd3ccebb684f9f8eb4ceb3226c1cb8a5444239d4"

SOURCE = "ffc4882a1bb62390f2a4e0f5731e97ac0f62517d"
CORE = "ca671da0ec42319e247b31bf14e9c7678bc8e2f14e5824fb9c56c66b3895c7e3"
WRAPPER = "f47f1e39c05ccc91c74d824311f8f98b4e4012341220ac7bca79e3f70f5cfe91"
GENERATOR = "8693f130262dd1c6b7e1cd47010931a7c08f8ad31668457e59a6cd05fc8f70e6"
IMAGE = "sha256:9c24a361aa53601788b0ddf3439ca8e1ab72e0411c893652f5a0f8ceff5cfc14"
SUBNET = "10.254.253.16/28"
OUTPUT = "G:/NexusQualification/image95-management-private-v1"


def once(value, before, after):
    assert value.count(before) == 1, "Frozen binding count changed"
    return value.replace(before, after, 1)


for before, after in (
    ("f287d88a2848b1ea112a8753182fa0d12a3bc1e0", SOURCE),
    ("8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023", CORE),
    ("f5e48b19c8e473cf2a019028dd56fa86565b594893d1eec4ae0fd5879331e8c6", WRAPPER),
    ("02105c7d93d84b39dfe4ecbda83647f9e9b6f2cd949c8f8992761464b15eb3f5", GENERATOR),
    ("sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1", IMAGE),
    ("G:/NexusQualification/compose-port-startup-subnet-private-v1", OUTPUT),
    ("G:/NexusQualification/compose-artifact-private-v1/corrected/build/nexus_router-0.1.0-py3-none-any.whl",
     "G:/NexusQualification/state-recreation-installed-v2/artifacts/nexus_router-0.1.0-py3-none-any.whl"),
    ('ARTIFACT = WHEEL.with_name("expected.json")',
     'ARTIFACT = Path("G:/NexusQualification/image95-startup-v1/artifact95.json")'),
    ('namespace["WHEEL_SHA256"]', 'namespace["NATIVE95_WHEEL_SHA256"]'),
):
    text = once(text, before, after)

for before, after in (
    (r"G:\NexusQualification\compose-port-startup-subnet-private-v1", OUTPUT.replace("/", "\\")),
    ("8bcd0865fd7d11d8f4d6eb17d3fe98d14ca9e28865dc3095dc219654382c5023", CORE),
    ("f5e48b19c8e473cf2a019028dd56fa86565b594893d1eec4ae0fd5879331e8c6", WRAPPER),
    ("sha256:ef1bf3777a6f9dbd8532eca081881c494ec74ac02a0d94263d53dda34e450cf1", IMAGE),
):
    helper = once(helper, before, after)
assert helper.count("10.254.253.0/28") == 3
helper = helper.replace("10.254.253.0/28", SUBNET)
NEW_HELPER = helper.encode()

if __name__ == "__main__":
    if sys.argv[1:] == ["--binding-inspection"]:
        compile(text, "<bound-image95-startup>", "exec")
        print("BINDING_INSPECTION_PASS", sha256(text.encode()).hexdigest(), sha256(NEW_HELPER).hexdigest())
    else:
        exec(compile(text, __file__, "exec"), {
            "__name__": "__main__", "__file__": __file__,
            "SUBNET": SUBNET, "NEW_HELPER": NEW_HELPER,
        })
