"""Repaired source binding over the retained first preflight driver."""
from hashlib import sha256
from pathlib import Path

original = Path(__file__).with_name("replay.py")
raw = original.read_bytes()
assert sha256(raw).hexdigest() == "4cdf91b1c84c8d429116e4489e6009757da3df54ce9d4403924e589947038e31"
text = raw.decode()
for before, after in (
    ("b232853a0717c034a49a91265515e604ef883d4bc955d14c789e663745a22b53",
     "cfda0704ef2436e103c307c412669c001e3d52729efe8cef5c557a29beaaeb81"),
    ("6a852846c2c6eb9a59b252e7999362d7d034129a2c994ddaa2eab11d12a79fe2",
     "0fc91513f9785d0a7f863f658fe927efb6c265962bb7f5b2dee2ef9e163dee67"),
):
    assert text.count(before) == 1
    text = text.replace(before, after, 1)
exec(compile(text, str(original), "exec"), {"__name__": "__main__", "__file__": str(original)})
