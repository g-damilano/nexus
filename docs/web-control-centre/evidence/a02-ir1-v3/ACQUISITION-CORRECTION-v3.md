# Pre-browser acquisition correction v3

Original v1 and adapter-seal-v2 remain unchanged. Browser execution count is zero.
V2 evaluator self-controls rejected all N1–N12 and all19 missing fields.

The v2 custody acquisition omitted the source proof's documented archive settings
core.autocrlf=false/core.eol=lf. Git archive therefore exported CRLF on this host.
Retained first failure: AssertionError nexus/__init__.py in NO_CHANGE before candidate
checks; custody-first-failure-v2.json records all six byte hashes and line endings.
Raw Git show root/src, original wheel and installed file agree exactly at1007 bytes;
only v2 exported root/src differ at1035 bytes with28 CRLF. No package defect or
candidate counterexample is established. This is an INVALID acquisition attempt.

Correct acquisition only: custody_v3 invokes the SAME exact-byte package oracle
using command-local archive line-ending settings already documented in the immutable
producer source proof. No decoded newline replacement, permissive equality, source/
wheel/install mutation, oracle weakening, safeguard exception or model/tool bypass.
The same source93/mirror93/wheel93/install93/entry5 sets remain required. It is not
a failed browser/safety guard and does not retry any blocked viewer/session work.
V2 artifacts/failure are preserved; v3 is separately sealed before any replay.
