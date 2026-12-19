"""ND-05 product-side pin: the shipped app.js api() must send the routing-scope
attestation header exactly once on exactly the fenced operations, so real-browser
mutations are not refused 403 routing_scope_attestation_missing.

Deterministic source-level assertions only; no browser. Mirror equality of the
two app.js copies is pinned separately in test_management_composition.py and is
not duplicated here. The fence itself (qualification_fence.py, server.py) must
stay untouched: these tests pin the product side against its constants.
"""
import re
from pathlib import Path

from nexus.management.qualification_fence import (
    ATTESTATION_HEADER,
    FENCED_OPERATIONS,
    FENCE_CONTRACT,
)


STATIC = Path(__file__).resolve().parents[1] / "src/nexus/management/static"

# Extract function sections the same way test_management_composition.py does:
# from the declaration line up to the next top-level function declaration.
FUNCTION_BOUNDARY = re.compile(r"^(?:async )?function ", re.M)
# A ["POST", "/path"]-shaped pair literal; quote style and spacing are free.
PAIR_LITERAL = re.compile(r"""\[\s*["'](POST|PUT)["']\s*,\s*["']([^"']+)["']\s*\]""")


def api_section():
    text = (STATIC / "app.js").read_text(encoding="utf-8")
    start = re.search(r"^(?:async )?function api\(", text, re.M)
    assert start, "api() must exist in the shipped app.js"
    following = FUNCTION_BOUNDARY.search(text, start.end())
    assert following, "api() must be followed by another function declaration"
    return text[start.start():following.start()]


def header_region(section):
    """The api() fetch() header construction: from `headers:` to `body:`."""
    match = re.search(r"headers:\s*(.*?)\n\s*body:", section, re.S)
    assert match, "api() must build a fetch headers object before its body"
    return match.group(1)


def test_api_header_region_references_fence_header_and_contract_value():
    region = header_region(api_section())
    assert ATTESTATION_HEADER in region, (
        "api() must reference the ND-05 attestation header name")
    assert FENCE_CONTRACT in region, (
        "api() must reference the fence contract value verbatim")


def test_api_attestation_header_injected_exactly_once():
    section = api_section()
    region = header_region(section)
    # One single headers-object entry: no duplicate injection in the region,
    # and no second injection anywhere else inside api().
    assert region.count(ATTESTATION_HEADER) == 1
    assert region.count(FENCE_CONTRACT) == 1
    assert section.count(ATTESTATION_HEADER) == 1


def test_api_fenced_pair_condition_matches_fence_constants():
    region = header_region(api_section())
    pairs = {(method, path) for method, path in PAIR_LITERAL.findall(region)}
    # The pair table in the product must equal the fence's operation set exactly:
    # no fenced operation dropped, no non-fenced operation attested.
    assert pairs == set(FENCED_OPERATIONS)
    # The condition must evaluate the live request method and path, not a
    # constant, so only the matching requests carry the header.
    assert re.search(r"\bmethod\b", region), "condition must test the request method"
    assert re.search(r"\bpath\b", region), "condition must test the request path"
