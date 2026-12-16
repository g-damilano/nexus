"""V10 public /status styling packet — static CSS contract (bounded, 2026-12-14).

Text-only inspection of the two style.css copies: no DOM engine, no browser,
no network, no rendered visual acceptance (H9/H12 remain held). Asserts the
appended public-status segment is prefix-scoped to the renderer's body.ps10
class contract, the prefix byte-pin history is preserved except for the single
coordinator-authorized rail active-background rule (teal -> action, contrast
repair), the src/nexus mirror is byte-identical, only canonical tokens are
used (no palette redefinition, no raw hex, no external resources or fonts),
the target layout/accessibility contract (1080px centred content, 760/400
breakpoints, three-track component rows for the renderer's three summary
children, native details disclosure with chevron rotation, visible focus,
skip link, reduced motion, min-width:0 wrapping) is present, and the .ps10
base carries its own body margin reset. Preview-only chrome (scenario
selects, waveform traces, sample tables, fictional services, static dates)
must appear nowhere.

Boundary adjudication (2026-12-15): the original ``_segment`` extractor
("everything after the frozen pin") over-reached into the adjudicated
append-only service-styles tail. ``_segment`` now returns EXACTLY the
original public-status segment (the exact ``[prefix_len:public_segment_end]``
range of the file's own EOL custody contract), so the legacy semantic assertions below keep their original coverage and
scope; the tail after the committed head is verified by its own additive
byte-identity oracle instead of being folded into the public segment. Every
byte of the committed head (17398 LF / 17616 CRLF bytes: prefix + public
segment) is pinned exactly as committed in its own EOL contract.

EOL portability correction (2026-12-15, append-only): the byte pins above
were originally authored against the CRLF working-tree geometry only. The
direct-literal probe (TEMP ``v10-service-eol-probe-20261215``,
FINAL_EVIDENCE.json / probe_evidence.json) proved the staged git index blob
(LF, 19127 bytes) fails every CRLF-geometry pin while the disk blob (CRLF,
19362 bytes) satisfies them. The pins are now TWO exact custody contracts
(LF and CRLF), literals computed programmatically from the actual
HEAD/index/disk binaries — never hand-typed, never derived by normalizing
data to make a hash pass. The contract is chosen from the file's consistent
whole-file EOL form; raw bytes are validated against it BEFORE any decode;
bare-CR or mixed forms have no contract and are rejected. Windows-qualified
static proof only — not Linux runtime approval.

Control-collection adjudication (2026-12-15, append-only): the second
adjudicated append (``/* V10 control collection styles */``) lands after the
protected base. The ``total_len``/``total_sha256`` literals above are
RE-SCOPED — UNCHANGED values, new meaning — as the PROTECTED_BASE prefix pin
(bytes ``[0:base_len]``), not the new file EOF: ``_validate_custody``
verifies the raw base prefix against those literals and the old
prefix/head/public/service-workspace-tail pins exactly within it. The bytes
appended after ``base_len`` are verified separately: the unique collection
marker must sit exactly at the boundary, rules strictly scoped under
``.nx .nx-v10-service-collection``, no token redefinition, no raw hex, no
external resources, no empty junk tail. Both exact EOL representations carry
the authorized append (POSITIVE fixtures); changed base, changed public
segment, unscoped selectors, junk and mixed EOL forms are rejected
(NEGATIVE fixtures). No blind normalization or hash update was performed.

Editor-append adjudication (2026-12-15, append-only; V10 endpoint-editor
STAGE B): the custody model extends from "EOF = protected base + collection
append" to EXPLICIT REGISTERED SEGMENTS — the collection segment (required,
marker exactly at the base boundary, root ``.nx .nx-v10-service-collection``)
and the editor segment (optional, marker at a line start after the collection
marker, root ``.nx .nx-v10-service-editor``). Each segment is validated
separately with the existing ``_rules`` scanner: exact marker count and order,
root scoping with no cross-root borrowing, no ``.ps10``, no id selectors, no
token redefinition, no raw hex, no external resources, no trailing junk. The
old collection bytes are untouched: ``[19362:22592]`` CRLF is preserved
byte-exact (``4d78258f...``), the whole pre-append file is the exact CRLF
prefix of the new file (``25d5a184...`` at 22592 bytes), and the HEAD LF blob
(``2efdb4f6...`` at 22323 bytes) is the exact CR-removed derivation of that
prefix. This extends the test's own ownership of the append ledger; it is not
an H12 refreeze and no live/browser acceptance is claimed.

Provider-append adjudication (2026-12-15, append-only; V10 providers STAGE B):
the registered-segment registry becomes an explicit ORDERED tuple --
collection (required), editor (optional), providers (optional, marker at a
line start strictly after the editor marker, root ``.nx .nx-v10-service-
providers``). An optional marker may never appear without its predecessor
(providers-without-editor is rejected); duplicate markers, unregistered
markers, root lookalikes, cross-feature rules, ``.ps10``, unscoped selectors,
trailing junk and mixed bare CR are rejected. Each segment now ends at the
NEXT registered marker instead of at EOF, so a later segment can never borrow
an earlier root. The pre-provider file (26587 CRLF bytes, ``0e445174...``) is
the exact byte prefix of the new file (30903 CRLF bytes, ``32ddbb2d...``),
and the HEAD LF blob (26275 bytes, ``3cedecb0...``) is the exact prefix of
the new canonical LF derivation (30539 bytes, ``f7c5e4d8...``). The 19362/
19127 base pins and every prior semantic assertion are UNCHANGED; this is
source custody only, not render acceptance (H9 held).
"""
import hashlib
import re
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC_CSS = ROOT / "src/nexus/management/static/style.css"
MIRROR_CSS = ROOT / "nexus/management/static/style.css"

# The single coordinator-authorized prefix rule change (2026-12-14 repair):
# EXACTLY ONE rule inside the prefix — the rail active background
# var(--nx-teal) -> var(--nx-action). Contains no newlines, so it is valid
# identically in both EOL representations below.
AUTH_RULE_OLD = (b'.nx .nx-v10-item[aria-current="page"] '
                 b'{background:var(--nx-teal);font-weight:650;'
                 b'box-shadow:inset 3px 0 var(--nx-selected)}')
AUTH_RULE_NEW = (b'.nx .nx-v10-item[aria-current="page"] '
                 b'{background:var(--nx-action);font-weight:650;'
                 b'box-shadow:inset 3px 0 var(--nx-selected)}')

PUBLIC_MARK = "/* V10 public /status styling packet"
TAIL_MARKER = b"/* V10 selected-service workspace styles */"
COLLECTION_MARKER = b"/* V10 control collection styles */"
EDITOR_MARKER = b"/* V10 service editor layout styles */"
PROVIDERS_MARKER = b"/* V10 provider workspace styles */"
NAV_MARKER = b"/* V10 navigation header repair styles */"

# Explicit ORDERED registry of the adjudicated append segments (marker, root,
# label). Collection is REQUIRED exactly at the protected-base boundary; the
# editor, providers and navigation-header segments are OPTIONAL but strictly
# ordered after their predecessor -- a later registered marker may never
# appear without its predecessor present (providers-without-editor is
# rejected), and every marker must be unique and at a line start. Each segment
# ends where the NEXT registered marker begins (never at EOF), so a later
# segment can never borrow an earlier root. The navigation-header entry
# (2026-12-16 navigation header repair) is the LAST registered segment: its
# boundary is the file EOF, computed from the registry, never assumed.
REGISTERED_SEGMENTS = (
    (COLLECTION_MARKER, ".nx .nx-v10-service-collection", "control-collection"),
    (EDITOR_MARKER, ".nx .nx-v10-service-editor", "service-editor"),
    (PROVIDERS_MARKER, ".nx .nx-v10-service-providers", "provider-workspace"),
    (NAV_MARKER, ".nx .nx-v10-shell", "navigation-header"),
)

# ---------------------------------------------------------------------------
# Two exact EOL custody contracts (2026-12-15 portability correction,
# re-scoped by the 2026-12-15 control-collection adjudication).
#
# LF   = git representation: index blob 3c9b625c..., 19127 bytes; the
#        HEAD-committed head is 17398 bytes, an exact prefix of it.
# CRLF = Windows working-tree representation: 19362 bytes on disk (both
#        copies byte-identical); committed head 17616 bytes.
#
# base_len/base_sha256 are the PROTECTED_BASE prefix pin — the literals that
# formerly described the whole file (total_len/total_sha256), with their
# values UNCHANGED and their meaning re-scoped to bytes [0:base_len] so the
# authorized control-collection append can land after the base without any
# hash rewrite. All other literals (prefix, prefix-history, committed head,
# public segment, adjudicated service-workspace tail) keep their exact
# committed values and are validated within the base.
#
# Every literal below was computed programmatically from the ACTUAL binaries
# (pin_gen.py, TEMP v10-service-eol-probe-20261215) — never hand-typed, never
# derived by normalizing data to make a hash pass. Representation proof
# recorded there: index_LF == disk_CRLF with every CR removed, byte-exact.
# ---------------------------------------------------------------------------

CUSTODY_LF = {
    "name": "LF",
    "base_len": 19127,
    "base_sha256": "891de166a32ac5a8ac2624ac5e448d39cc7a8c6bfd0ad0970bc0b54f81bf2ac4",
    "prefix_len": 6207,
    "prefix_sha256": "ff1a791fad685212915f8e549cbc977a98e45622820fff630a7f48c591007423",
    "hist_prefix_len": 6205,
    "hist_prefix_sha256": "dbf12f486529223245cf81e53995b61ce451a6378ee45b9838485ba8824d4b68",
    "public_segment_end": 17398,
    "public_segment_sha256": "62afb55fc8a0bad276547967cf77dbcbf1b06af44423195727df27a32535b21f",
    "head_sha256": "6c549b9252085a52881155268e03216919bcd4b01e8e92c20831e1bbbbf9a9fc",
    "tail_len": 1729,
    "tail_sha256": "d6edb52e2123d060d3e86d4229174a78b93dbf11e1ef78b90a7ac7f9634286d9",
}

CUSTODY_CRLF = {
    "name": "CRLF",
    "base_len": 19362,
    "base_sha256": "19d8ad91910f441fdcc0d825a5d1a16129036aee22c0b200bc166b39b6047ccf",
    "prefix_len": 6289,
    "prefix_sha256": "54056d820c79c566de4e5e981d520a6fd7e3b2bcb2a8551b2d917773b8aebe6c",
    "hist_prefix_len": 6287,
    "hist_prefix_sha256": "6df676ba8966764ec82588e2f0976122f58da6c710866f524504269f23c89d53",
    "public_segment_end": 17616,
    "public_segment_sha256": "6a03e5bb9e2382bc2b1303c170e8dd0db83c96c6a213ee8c95aed82c98919241",
    "head_sha256": "7537bb38d230cc34fd22c22efe60bb891a6bc5814a7b3aba2f08e8d8c88f01dd",
    "tail_len": 1746,
    "tail_sha256": "241e71b7da8976f241d477bd99a9df3c4a419ea9217ee2244c1675a1b22d5bf5",
}

CONTRACTS = (CUSTODY_LF, CUSTODY_CRLF)


class CustodyError(ValueError):
    """Raw bytes do not exactly satisfy the selected EOL custody contract."""


def _custody_spec(data: bytes) -> dict:
    """Choose the exact contract from the file's consistent whole-file EOL.

    Only two forms have a contract: pure LF (git representation) and pure
    CRLF (Windows working-tree representation). A bare CR or a mixed form
    has NO contract and is rejected — never guessed, never normalized into
    a passing representation.
    """
    lf = data.count(b"\n")
    crlf = data.count(b"\r\n")
    if data.count(b"\r") != crlf:
        raise CustodyError("bare CR present: no exact custody contract exists")
    if crlf and lf == crlf:
        return CUSTODY_CRLF
    if lf and not crlf:
        return CUSTODY_LF
    raise CustodyError("inconsistent whole-file EOL form: no exact custody contract")


def _validate_custody(data: bytes, spec: dict) -> None:
    """Validate RAW bytes against the chosen contract — before any decode.

    Exact byte checks only: the protected-base prefix (the former whole-file
    total length/SHA pins, re-scoped — bytes [0:base_len] must equal the old
    totals exactly), prefix, prefix-history boundary and hash (the authorized
    rule reversed — the documented history reconstruction, checked against
    its own exact pin), committed head, public segment, the adjudicated
    service-workspace tail WITHIN the base, tail-marker uniqueness, and the
    registered append segments AFTER the base (collection required at the
    boundary, editor optional at a line start, each strictly scoped to its own
    root, no junk). No data.replace is ever used to make a hash pass.
    """
    def check(ok: bool, what: str) -> None:
        if not ok:
            raise CustodyError("%s custody mismatch: %s" % (spec["name"], what))

    check(len(data) >= spec["base_len"], "file shorter than protected base (%d)" % len(data))
    check(hashlib.sha256(data[:spec["base_len"]]).hexdigest() == spec["base_sha256"],
          "protected-base SHA-256")
    check(len(data) >= spec["prefix_len"], "file shorter than prefix boundary")
    check(hashlib.sha256(data[:spec["prefix_len"]]).hexdigest() == spec["prefix_sha256"],
          "prefix SHA-256")
    base = data[:spec["base_len"]]
    rebuilt = base.replace(AUTH_RULE_NEW, AUTH_RULE_OLD, 1)
    mark = PUBLIC_MARK.encode("utf-8")
    check(rebuilt.count(mark) == 1 and rebuilt.index(mark) == spec["hist_prefix_len"],
          "prefix-history boundary")
    check(hashlib.sha256(rebuilt[:spec["hist_prefix_len"]]).hexdigest()
          == spec["hist_prefix_sha256"], "prefix-history SHA-256")
    check(len(data) >= spec["public_segment_end"], "file shorter than committed head")
    check(hashlib.sha256(data[:spec["public_segment_end"]]).hexdigest() == spec["head_sha256"],
          "committed-head SHA-256")
    check(hashlib.sha256(data[spec["prefix_len"]:spec["public_segment_end"]]).hexdigest()
          == spec["public_segment_sha256"], "public-segment SHA-256")
    tail = data[spec["public_segment_end"]:spec["base_len"]]
    check(len(tail) == spec["tail_len"], "tail length %d" % len(tail))
    check(hashlib.sha256(tail).hexdigest() == spec["tail_sha256"], "tail SHA-256")
    check(data.count(TAIL_MARKER) == 1, "tail marker not unique")
    _validate_registered_appends(data, spec, check)


def _validate_segment(segment: bytes, root: str, check, what: str) -> None:
    """Validate ONE registered append segment with the existing scanner.

    ``root`` is the segment's exact selector root (``.nx .nx-v10-service-...``):
    every rule selector must BE the root or be a strict descendant of it —
    root-plus-space. A sibling hook of another registered segment is never
    accepted by prefix coincidence. Also enforces: valid UTF-8, no ``.ps10``,
    no custom-property definitions, no raw hex, no external resources,
    balanced braces, at least one rule, no empty selectors, no id selectors,
    and no junk after the final rule. Failures raise CustodyError via check().
    """
    try:
        text = segment.decode("utf-8")
    except UnicodeDecodeError:
        check(False, "%s is not valid UTF-8" % what)
        return
    check(".ps10" not in text, "public-segment selector leaked into %s" % what)
    stripped = _strip_comments(text)
    check(not re.search(r"--[\w-]+\s*:", stripped),
          "custom-property definition in %s" % what)
    check(not re.search(r"#[0-9a-fA-F]{3,8}\b", stripped), "raw hex in %s" % what)
    for token in EXTERNAL_RESOURCES:
        check(token not in text, "external resource in %s: %s" % (what, token))
    check(stripped.count("{") == stripped.count("}"), "unbalanced braces in %s" % what)
    rules = _rules(stripped)
    check(rules, "%s declares no rules" % what)
    for sel, _body in rules:
        check(sel, "empty selector in %s" % what)
        for part in sel.split(","):
            part = part.strip()
            check(part == root or part.startswith(root + " "),
                  "unscoped selector in %s: %r" % (what, part))
            check("#" not in part, "id selector in %s: %r" % (what, part))
    check(not stripped[stripped.rindex("}") + 1:].strip(),
          "junk after the final rule in %s" % what)


def _validate_registered_appends(data: bytes, spec: dict, check) -> None:
    """Validate the registered append segments after the protected base.

    Ordered-registry model (providers extension, 2026-12-15): the bytes after
    ``base_len`` are walked through REGISTERED_SEGMENTS in order -- collection
    (REQUIRED, marker exactly at the base boundary, root
    ``.nx .nx-v10-service-collection``), then editor (OPTIONAL, root
    ``.nx .nx-v10-service-editor``) and providers (OPTIONAL, root
    ``.nx .nx-v10-service-providers``). Every optional marker must be unique
    in the file, sit at a line start, and follow its predecessor; an absent
    predecessor forbids every later registered marker (providers-without-
    editor is rejected). Each present segment is validated separately against
    its OWN root with the existing ``_rules`` scanner and ENDS WHERE THE NEXT
    REGISTERED MARKER BEGINS -- never at EOF -- so no later segment can borrow
    an earlier root, and no old segment byte is reinterpreted. Marker order
    and uniqueness are checked before any segment scan.
    """
    appended = data[spec["base_len"]:]
    check(appended.startswith(COLLECTION_MARKER),
          "control-collection append does not begin with its marker at the base boundary")
    check(data.count(COLLECTION_MARKER) == 1, "collection marker not unique")
    offsets = []
    prev_off = len(COLLECTION_MARKER)
    for i, (marker, _root, label) in enumerate(REGISTERED_SEGMENTS):
        if i == 0:
            continue  # collection is REQUIRED and already checked at the boundary
        check(data.count(marker) <= 1, "%s marker duplicated" % label)
        off = appended.find(marker)
        if off == -1:
            # Absent optional segment: no later registered marker may exist
            # (the registry is strictly ordered).
            for later, _later_root, later_label in REGISTERED_SEGMENTS[i + 1:]:
                check(later not in appended,
                      "%s marker present without its predecessor segment" % later_label)
            break
        check(off > prev_off, "%s marker must follow its predecessor marker" % label)
        check(appended[off - 1:off] == b"\n", "%s marker must sit at a line start" % label)
        offsets.append(off)
        prev_off = off
    bounds = [spec["base_len"]] + [spec["base_len"] + off for off in offsets] + [len(data)]
    for (marker, root, label), lo, hi in zip(REGISTERED_SEGMENTS, bounds, bounds[1:]):
        _validate_segment(data[lo:hi], root, check, "%s append" % label)

# Canonical tokens the public segment must resolve colours/layout through.
CANONICAL_TOKENS = (
    "--nx-canvas", "--nx-surface", "--nx-navy", "--nx-line", "--nx-text",
    "--nx-muted", "--nx-action", "--nx-focus",
    "--nx-success", "--nx-success-bg",
    "--nx-warning", "--nx-warning-bg",
    "--nx-danger", "--nx-danger-bg",
    "--nx-info", "--nx-info-bg",
    "--nx-neutral", "--nx-neutral-bg",
    "--nx-control", "--nx-radius", "--nx-radius-sm", "--nx-type-xs",
    "--nx-type-sm", "--nx-type-body", "--nx-motion",
)

# Preview-only classes/markup and demo vocabulary that must not appear in the
# served stylesheet (the renderer never emits them; styling them would be
# fake-fixture surface).
FORBIDDEN_DEMO = (
    "ps-demo", "ps-wave", "ps-trace", "ps-trace-caption", "ps-checks",
    "ps-key", "ps10Scenario", "ps10-active", "publicStatus10",
    "ps10-status-link", "ps10-access-panel", "ps10-open-link",
    "Proxy service", "Design preview", "Illustrative", "scenario",
    "December", "UTC", "latency", "minmax(160px,.9fr)",
)

EXTERNAL_RESOURCES = (
    "http://", "https://", "@import", "@font-face", "url(", ".woff", ".ttf",
    "cdn", "fonts.google",
)


def _segment(data: bytes) -> str:
    """The original public-status segment — the exact slice for the file's
    contract, with the raw bytes validated against that contract first.

    Bytes [prefix_len:public_segment_end] of the validated raw file. NOT
    everything-to-EOF: the append-only service-styles tail after the
    committed head is outside the public segment (adjudication 2026-12-15,
    unchanged) and is verified by test_adjudicated_tail_byte_identity below.
    """
    spec = _custody_spec(data)
    _validate_custody(data, spec)
    return data[spec["prefix_len"]:spec["public_segment_end"]].decode("utf-8")


# ---------------------------------------------------------------------------
# Representation fixtures: the two exact representations as raw exact bytes.
# The CRLF copy is the actual working-tree file; the LF copy is derived ONLY
# for representation purposes (every CR removed) and pinned to the exact LF
# contract, whose literals were computed from the actual git index blob — so
# the derivation is proven equal to the index representation without any
# runtime git dependency. The production assertions below always validate raw
# exact bytes; they never use this derivation.
# ---------------------------------------------------------------------------


def _fixture_pair():
    """Both exact representations OF THE AUTHORIZED APPEND state: the CRLF
    working-tree file and its CR-removed LF derivation, each validated against
    its own contract (protected base + control-collection append). The LF
    derivation is proven byte-exact against the LF contract's base literals
    (computed from the actual git index blob), so no runtime git dependency
    is needed; production assertions always validate raw exact bytes."""
    crlf = SRC_CSS.read_bytes()
    assert MIRROR_CSS.read_bytes() == crlf, "disk copies must be byte-identical"
    lf = crlf.replace(b"\r\n", b"\n")
    _validate_custody(lf, CUSTODY_LF)
    _validate_custody(crlf, CUSTODY_CRLF)
    return lf, crlf


def _mutable_offset(data, lo, hi):
    """First byte in [lo, hi) that is not part of an EOL form."""
    for offset in range(lo, hi):
        if data[offset] not in (0x0D, 0x0A):
            return offset
    raise AssertionError("no mutable byte in range")


def test_custody_contracts_accept_both_exact_representations():
    """Each representation, copied to its own temp file and read back, is
    accepted by its own exact contract and yields the exact public slice."""
    lf, crlf = _fixture_pair()
    with tempfile.TemporaryDirectory() as tmp:
        for data, spec in ((lf, CUSTODY_LF), (crlf, CUSTODY_CRLF)):
            path = Path(tmp) / ("style-%s.css" % spec["name"].lower())
            path.write_bytes(data)
            loaded = path.read_bytes()
            assert loaded == data, "temp copy must be byte-exact"
            assert _custody_spec(loaded) is spec
            _validate_custody(loaded, spec)
            segment = loaded[spec["prefix_len"]:spec["public_segment_end"]].decode("utf-8")
            assert segment.startswith(PUBLIC_MARK), "public segment must start at the mark"
            assert segment.strip(), "public segment must be non-empty"


def test_custody_contracts_reject_the_other_representation():
    """A representation validated against the WRONG contract fails exactly —
    the CRLF-geometry pins must not pass LF bytes, and vice versa (the
    original portability defect, now proven in both directions)."""
    lf, crlf = _fixture_pair()
    for data, spec in ((lf, CUSTODY_CRLF), (crlf, CUSTODY_LF)):
        try:
            _validate_custody(data, spec)
        except CustodyError:
            continue
        raise AssertionError("%s contract wrongly accepted the other representation" % spec["name"])


def test_custody_contracts_reject_single_byte_mutations():
    """One mutated byte in the prefix or the public segment — in EITHER
    representation — fails that representation's exact custody. The EOL form
    is untouched, so the same contract is still selected."""
    lf, crlf = _fixture_pair()
    for data, spec in ((lf, CUSTODY_LF), (crlf, CUSTODY_CRLF)):
        for offset in (_mutable_offset(data, 0, spec["prefix_len"]),
                       _mutable_offset(data, spec["prefix_len"], spec["public_segment_end"])):
            mutated = bytearray(data)
            mutated[offset] ^= 0x01
            mutated = bytes(mutated)
            assert _custody_spec(mutated) is spec, "mutation must not change the EOL form"
            try:
                _validate_custody(mutated, spec)
            except CustodyError:
                continue
            raise AssertionError("single-byte mutation at %d passed %s custody" % (offset, spec["name"]))


def test_custody_contracts_reject_mixed_and_bare_cr_eol():
    """A bare CR or a mixed LF/CRLF whole-file form has no contract: mode
    selection itself must reject it, in either direction."""
    lf, crlf = _fixture_pair()
    forms = (
        crlf.replace(b"\r\n", b"\n", 1),   # one LF line inside a CRLF file
        crlf.replace(b"\r\n", b"\r", 1),   # one bare-CR line ending
        lf.replace(b"\n", b"\r\n", 1),     # one CRLF line inside an LF file
    )
    for data in forms:
        try:
            _custody_spec(data)
        except CustodyError:
            continue
        raise AssertionError("inconsistent whole-file EOL form must have no contract")


def _strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def _rules(css: str):
    """Yield (selector, body) for every declaration block, descending into
    @media blocks. The segment is one rule per line with consistent nesting,
    so a plain scanner suffices; no CSS engine is involved."""
    out = []
    stack = []  # (selector, open_index)
    buf = []
    for i, ch in enumerate(css):
        if ch == "{":
            stack.append(("".join(buf).strip(), i))
            buf = []
        elif ch == "}":
            sel, opening = stack.pop()
            body = css[opening + 1:i]
            buf = []  # declaration bodies never leak into the next selector
            if sel.startswith("@media") or sel.startswith("@supports"):
                out.extend(_rules(body))
            else:
                out.append((sel, body))
        else:
            buf.append(ch)
    return out


def test_style_mirror_is_byte_identical():
    assert SRC_CSS.read_bytes() == MIRROR_CSS.read_bytes()


def test_preexisting_style_prefix_is_byte_preserved():
    data = SRC_CSS.read_bytes()
    spec = _custody_spec(data)
    _validate_custody(data, spec)
    assert len(data) >= spec["prefix_len"]
    assert hashlib.sha256(data[:spec["prefix_len"]]).hexdigest() == spec["prefix_sha256"]
    segment = _segment(data)
    assert segment.startswith("/*")  # the append begins with its own comment
    assert segment.strip()


def test_every_public_rule_is_prefix_scoped_to_ps10():
    data = SRC_CSS.read_bytes()
    segment = _strip_comments(_segment(data))
    rules = _rules(segment)
    assert rules, "the public-status segment declares no rules"
    for sel, _body in rules:
        assert sel, "empty selector"
        for part in sel.split(","):
            part = part.strip()
            assert part.startswith(".ps10"), f"unscoped selector: {part!r}"
            assert ".nx" not in part, f"management-app leak: {part!r}"
            assert "#" not in part, f"id selector in public segment: {part!r}"


def test_segment_never_targets_the_management_app():
    segment = _segment(SRC_CSS.read_bytes())
    assert ".nx" not in segment


def test_no_demo_or_preview_chrome_anywhere_in_the_file():
    text = SRC_CSS.read_text(encoding="utf-8")
    for token in FORBIDDEN_DEMO:
        assert token not in text, f"preview/demo surface leaked into style.css: {token!r}"


def test_no_external_resources_or_fonts():
    segment = _segment(SRC_CSS.read_bytes())
    for token in EXTERNAL_RESOURCES:
        assert token not in segment, f"external resource reference: {token!r}"


def test_canonical_tokens_only_with_no_redefinition_or_hex():
    segment = _segment(SRC_CSS.read_bytes())
    stripped = _strip_comments(segment)
    # No custom-property definitions at all: no --nx redefinition, no new
    # palette/theme variables introduced by this packet.
    assert not re.search(r"--[\w-]+\s*:", stripped), "custom property defined"
    # No raw hex colours (whole-file pin also enforced by the visual contract).
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", segment), "raw hex colour"
    for token in CANONICAL_TOKENS:
        assert f"var({token})" in segment, f"canonical token unused: {token}"


def test_target_layout_contract():
    segment = _segment(SRC_CSS.read_bytes())
    # Centred 1080px content column; nav brand row above it.
    assert "max-width:1080px" in segment
    assert ".ps10 .ps-nav" in segment and ".ps10 .ps-brand" in segment
    # Quiet border, white panels, light canvas.
    assert "background:var(--nx-canvas)" in segment
    assert "background:var(--nx-surface)" in segment
    assert "border:1px solid var(--nx-line)" in segment
    # Unknown-tone hero is the base hero; every projected tone is expressed.
    assert ".ps10 .ps-hero" in segment
    for tone in ("ok", "warn", "bad", "maintenance", "unknown"):
        assert f".ps10 .ps-hero.{tone}" in segment, f"hero tone {tone} missing"
        assert f".ps10 .ps-state.{tone}" in segment, f"state tone {tone} missing"
        assert f".ps10 .ps-count.{tone}" in segment, f"count tone {tone} missing"
    # Three summary children (name, state, chevron) -> three desktop tracks;
    # the preview's four-track waveform layout must not be present.
    assert "grid-template-columns:minmax(175px,1fr) minmax(160px,1fr) 20px" in segment
    # Breakpoints and wrapping.
    assert "@media (max-width:760px)" in segment
    assert "@media (max-width:400px)" in segment
    assert "grid-template-columns:minmax(0,1fr) minmax(0,1fr) 18px" in segment
    assert segment.count("min-width:0") >= 4, "long-string wrapping guards missing"
    assert "overflow-wrap:anywhere" in segment
    # Incidents and footer sections are styled.
    assert ".ps10 .ps-history" in segment and ".ps10 .ps-incident" in segment
    assert ".ps10 .ps-footer" in segment
    # 44px interactive targets via the canonical control token.
    assert "min-height:var(--nx-control)" in segment


def test_native_disclosure_focus_and_reduced_motion():
    segment = _segment(SRC_CSS.read_bytes())
    # Native details/summary disclosure, marker removed, chevron rotation.
    assert "list-style:none" in segment
    assert "::-webkit-details-marker" in segment
    assert ".ps10 .ps-component[open] .ps-chevron" in segment
    assert "transform:rotate(90deg)" in segment
    # Visible focus for links and summaries (native elements, no JS).
    assert ":focus-visible" in segment
    assert "outline:3px solid var(--nx-focus)" in segment
    assert ".ps10 .ps-component summary:focus-visible" in segment
    # Skip link lands on the main region and is visible on focus.
    assert ".ps10 .ps-skip" in segment
    assert "position:absolute" in segment
    assert ".ps10 .ps-skip:focus" in segment
    # Reduced motion honoured for the disclosure animation.
    assert "@media (prefers-reduced-motion:reduce)" in segment
    assert "transition:none" in segment
    # Decorative SVG dimensions are set; currentColor drives the strokes.
    assert ".ps10 .ps-hero-icon svg" in segment
    assert ".ps10 .ps-chevron" in segment
    assert "background:currentColor" in segment


def test_hidden_state_and_status_semantics_are_kept():
    segment = _segment(SRC_CSS.read_bytes())
    assert "[hidden]" in segment and "display:none!important" in segment
    # The dot never stands alone: tone colour rides with textual state rules.
    assert ".ps10 .ps-state" in segment


def test_prefix_history_single_authorized_rule_change():
    """The original prefix pin is preserved except for the one coordinator-
    authorized rule: rail active background teal -> action (+2 bytes).
    Checked in the file's own EOL contract; the reconstruction reverses
    exactly that rule and nothing else."""
    data = SRC_CSS.read_bytes()
    spec = _custody_spec(data)
    _validate_custody(data, spec)
    # Undo the authorized rule; the historical prefix pin must reappear.
    assert data.count(AUTH_RULE_NEW) == 1
    rebuilt = data.replace(AUTH_RULE_NEW, AUTH_RULE_OLD, 1)
    assert rebuilt.index(PUBLIC_MARK.encode("utf-8")) == spec["hist_prefix_len"]
    assert hashlib.sha256(rebuilt[:spec["hist_prefix_len"]]).hexdigest() == spec["hist_prefix_sha256"]
    # And forward: the historical prefix plus that single rule is the current
    # prefix, byte-exactly (no other prefix bytes changed).
    assert rebuilt[:spec["hist_prefix_len"]].replace(AUTH_RULE_OLD, AUTH_RULE_NEW, 1) == data[:spec["prefix_len"]]
    assert hashlib.sha256(data[:spec["prefix_len"]]).hexdigest() == spec["prefix_sha256"]


def test_ps10_base_resets_body_margin():
    """Regression (static, not render acceptance): the renderer's real body
    class is ps10, and the components.css margin:0 reset is scoped to .nx
    only — without its own reset the browser default 8px outer margin would
    break the full-width brand bar and canvas. The .ps10 base rule therefore
    carries margin:0 and min-width:0 itself."""
    server = (ROOT / "src/nexus/management/server.py").read_text(encoding="utf-8")
    assert '<body class="ps10">' in server, "renderer body class contract changed"
    components = (ROOT / "src/nexus/management/static/components.css").read_text(encoding="utf-8")
    assert ".ps10" not in components, "components.css must not target the public body"
    assert ".nx {color:var(--nx-text);background:var(--nx-canvas);font:400 var(--nx-type-body)/1.5 var(--nx-font);margin:0;min-width:0" in components
    base = [line for line in _segment(SRC_CSS.read_bytes()).splitlines()
            if line.startswith(".ps10 {")]
    assert len(base) == 1, "exactly one .ps10 base rule"
    assert "margin:0" in base[0] and "min-width:0" in base[0], "body reset missing on .ps10 base"


def _wcag_contrast(hex_a: str, hex_b: str) -> float:
    """Pure WCAG 2.x relative-luminance contrast math; no browser, no render."""
    def channel(c):
        c /= 255.0
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    def luminance(h):
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)
    la, lb = luminance(hex_a), luminance(hex_b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def test_rail_active_background_contrast_repair():
    """The nav rail's active item keeps white body text (--nx-surface) on a
    token background. The lighter accent --nx-teal (#398B83) fails 4.5:1 with
    white and is forbidden for ordinary white text by the design README; the
    authorized repair uses the canonical dark --nx-action (#276B65). Pure
    math, not browser proof."""
    tokens = (ROOT / "src/nexus/management/static/tokens.css").read_text(encoding="utf-8")
    teal = re.search(r"--nx-teal:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    action = re.search(r"--nx-action:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    surface = re.search(r"--nx-surface:\s*#([0-9A-Fa-f]{6})", tokens).group(1)
    assert teal.upper() == "398B83" and action.upper() == "276B65"
    assert _wcag_contrast(surface, teal) < 4.5, "old teal background should fail AA with white"
    assert _wcag_contrast(surface, action) >= 4.5, "repaired background must meet AA with white"
    css = SRC_CSS.read_text(encoding="utf-8")
    # Positive: the active background is the canonical dark action token.
    assert AUTH_RULE_NEW.decode("utf-8") in css
    # Negative oracle: the lighter teal is never the white-text active
    # background anywhere in the file.
    assert 'aria-current="page"] {background:var(--nx-teal)' not in css
    # No token redefinition was introduced by the repair.
    assert not re.search(r"--nx-(teal|action)\s*:", css)


def test_overflow_comment_is_intent_not_render_claim():
    """The narrow-layout comment states wrapping intent and records that it
    is not render-verified (H9 held); no rendered 'never overflows' claim."""
    segment = _segment(SRC_CSS.read_bytes())
    assert "never overflows" not in segment, "unverified render claim in comment"
    assert "wraps without horizontal overflow down to 320px" in segment
    assert "not render-verified" in segment


def test_skip_link_meets_44px_control_target():
    """The protected 44px interactive-target token applies to the skip link
    as well (no waiver for it): the existing rule carries
    min-height:var(--nx-control) with a proper inline-flex display box, the
    focus offscreen/show behaviour is preserved, and the accessible href
    lands on the renderer's main region in the existing DOM."""
    segment = _segment(SRC_CSS.read_bytes())
    base = [line for line in segment.splitlines()
            if line.startswith(".ps10 .ps-skip {")]
    assert len(base) == 1, "exactly one .ps10 .ps-skip base rule"
    rule = base[0]
    assert "min-height:var(--nx-control)" in rule, "44px control token missing on skip link"
    assert "display:inline-flex" in rule and "align-items:center" in rule, \
        "inline-flex display box missing on skip link"
    assert "#" not in rule, "raw hex in skip rule"
    # Focus offscreen/show behaviour preserved (revealed by :focus top shift).
    assert "top:-100px" in rule
    assert ".ps10 .ps-skip:focus {top:var(--nx-space-4)}" in segment
    # Accessible href against the existing rendered DOM (read-only renderer).
    server = (ROOT / "src/nexus/management/server.py").read_text(encoding="utf-8")
    assert '<a href="#ps10Main" class="ps-skip">' in server
    assert 'id="ps10Main" tabindex="-1"' in server


def test_adjudicated_tail_byte_identity():
    """Adjudication 2026-12-15 (additive oracle): the committed head
    (17398 LF / 17616 CRLF bytes) is preserved exactly as committed — prefix pin, public-segment pin and
    whole-head pin all hold — and the append-only tail begins with the unique
    explicit marker and carries strictly scoped .nx-v10-service rules only
    (no .ps10 selectors, no global .nx overrides, no token redefinitions, no
    raw hex, no external resources). The legacy public tests above keep their
    original assertions against the original segment scope."""
    data = SRC_CSS.read_bytes()
    spec = _custody_spec(data)
    _validate_custody(data, spec)
    assert len(data[:spec["public_segment_end"]]) == spec["public_segment_end"]
    assert hashlib.sha256(data[:spec["public_segment_end"]]).hexdigest() == spec["head_sha256"]
    assert hashlib.sha256(data[:spec["prefix_len"]]).hexdigest() == spec["prefix_sha256"]
    assert hashlib.sha256(data[spec["prefix_len"]:spec["public_segment_end"]]).hexdigest() \
        == spec["public_segment_sha256"]
    tail = data[spec["public_segment_end"]:]
    assert tail.startswith(TAIL_MARKER), "tail does not begin with the adjudicated marker"
    assert data.count(TAIL_MARKER) == 1, "tail marker is not unique in the file"
    text = tail.decode("utf-8")
    assert ".ps10" not in text, "public-segment selector leaked into the tail"
    stripped = _strip_comments(text)
    # Re-scoped 2026-12-16 (navigation header repair): the tail now also
    # carries the registered navigation-header segment, rooted at
    # ``.nx .nx-v10-shell`` -- the allowed roots come from the shared
    # registry, never re-declared here. Every prior assertion is unchanged.
    allowed_roots = (".nx .nx-v10-service-",) + tuple(
        root + " " for _marker, root, _label in REGISTERED_SEGMENTS)
    for sel, _body in _rules(stripped):
        assert sel, "empty selector in tail"
        for part in sel.split(","):
            part = part.strip()
            assert part.startswith(allowed_roots), f"non-scoped selector in tail: {part!r}"
    assert not re.search(r"--[\w-]+\s*:", stripped), "custom-property definition in tail"
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b", stripped), "raw hex in tail"
    for token in EXTERNAL_RESOURCES:
        assert token not in text, f"external resource in tail: {token!r}"
    assert MIRROR_CSS.read_bytes() == data, "mirror must carry the identical tail"


def test_collection_append_both_formats_authorized_positive():
    """POSITIVE fixture (2026-12-15 control-collection adjudication, extended
    2026-12-15 for the STAGE B editor segment): both exact representations —
    the CRLF working-tree file and its CR-removed LF derivation — each select
    their own contract by the whole-file EOL form, validate against it, and
    carry the authorized appends: the unique collection marker sits exactly at
    the protected-base boundary, the unique editor marker sits at a line start
    after it, and both segments pass their own strict scoped-rule validation.
    The pre-STAGE-B state (collection segment only, no editor marker) remains
    valid — the editor segment is optional in the ledger."""
    lf, crlf = _fixture_pair()
    for data, spec in ((lf, CUSTODY_LF), (crlf, CUSTODY_CRLF)):
        assert _custody_spec(data) is spec, "whole-file EOL form must select its contract"
        _validate_custody(data, spec)
        assert len(data) > spec["base_len"], "the authorized append must be present"
        assert data.count(COLLECTION_MARKER) == 1, "collection marker must be unique"
        assert data[spec["base_len"]:].startswith(COLLECTION_MARKER), \
            "collection marker must sit exactly at the protected-base boundary"
        assert data.count(EDITOR_MARKER) == 1, "editor marker must be unique"
        editor_off = data.index(EDITOR_MARKER)
        assert editor_off > spec["base_len"], "editor marker must follow the base boundary"
        assert data[editor_off - 1:editor_off] == b"\n", "editor marker must sit at a line start"
        assert data[spec["base_len"]:editor_off].startswith(COLLECTION_MARKER), \
            "the collection segment must precede the editor marker"
    # The collection-only state (editor marker absent) still validates in both
    # representations: the registered editor segment is optional.
    collection_only = crlf[:crlf.index(EDITOR_MARKER)].rstrip()
    assert EDITOR_MARKER not in collection_only, "collection-only state must carry no editor marker"
    for data, spec in ((collection_only.replace(b"\r\n", b"\n"), CUSTODY_LF),
                       (collection_only, CUSTODY_CRLF)):
        _validate_custody(data, spec)


def test_collection_append_negatives_are_rejected():
    """NEGATIVE fixtures (2026-12-15 control-collection adjudication): a
    changed protected base, a changed public segment inside it, an unscoped
    selector in the append, trailing junk after the final rule, an empty
    collection append, and a mixed whole-file EOL form are all rejected —
    never normalized into a passing representation."""
    lf, crlf = _fixture_pair()
    spec = CUSTODY_CRLF

    def rejected(mutated, target_spec=spec):
        try:
            _validate_custody(mutated, target_spec)
        except CustodyError:
            return
        raise AssertionError("negative fixture was wrongly accepted")

    # (a) changed base byte inside the prefix (below the collection marker).
    off = _mutable_offset(crlf, 0, spec["prefix_len"])
    mutated = bytearray(crlf)
    mutated[off] ^= 0x01
    assert _custody_spec(bytes(mutated)) is spec, "mutation must not change the EOL form"
    rejected(bytes(mutated))

    # (b) changed public-segment byte inside the protected base.
    off = _mutable_offset(crlf, spec["prefix_len"], spec["public_segment_end"])
    mutated = bytearray(crlf)
    mutated[off] ^= 0x01
    assert _custody_spec(bytes(mutated)) is spec, "mutation must not change the EOL form"
    rejected(bytes(mutated))

    # (c) unscoped selector in the collection append (public-body class).
    junk = COLLECTION_MARKER + b"\r\n.ps10 .x {color:red}\r\n"
    rejected(crlf[:spec["base_len"]] + junk)

    # (d) trailing junk after the final rule in the append.
    rejected(crlf[:spec["base_len"]] + crlf[spec["base_len"]:] + b"junk tail\r\n")

    # (e) empty collection append: marker only, no rules.
    rejected(crlf[:spec["base_len"]] + COLLECTION_MARKER + b"\r\n")

    # (f) mixed whole-file EOL: one bare-LF line inside the CRLF append has
    # no contract and is rejected before any base pin is consulted.
    mixed = crlf + b"/* V10 control collection styles */\r\n.nx .nx-v10-service-x {display:block}\n"
    try:
        _custody_spec(mixed)
    except CustodyError:
        pass
    else:
        raise AssertionError("mixed whole-file EOL form must have no contract")

    # --- STAGE B editor-segment negatives (2026-12-15) ---
    editor_off = crlf.index(EDITOR_MARKER)

    # (g) cross-root leak: the editor segment carries a collection-rooted
    # rule — each segment is scoped to its OWN root, never borrowed.
    wrong_root = (crlf[:editor_off] + EDITOR_MARKER +
                  b"\r\n.nx .nx-v10-service-collection .nx-x {display:block}\r\n")
    rejected(wrong_root)

    # (h) editor marker duplicated (marker-count oracle).
    rejected(crlf + b"\r\n" + EDITOR_MARKER + b"\r\n")

    # (i) editor marker embedded mid-line (not at a line start).
    embedded = crlf[:editor_off - 2] + EDITOR_MARKER + crlf[editor_off + len(EDITOR_MARKER):]
    rejected(embedded)

    # (j) unscoped selector inside the editor segment (no root at all).
    unscoped_editor = (crlf[:editor_off] + EDITOR_MARKER +
                       b"\r\n.nx-v10-editor-columns {display:grid}\r\n")
    rejected(unscoped_editor)

    # (k) public-body selector inside the editor segment.
    public_editor = (crlf[:editor_off] + EDITOR_MARKER +
                     b"\r\n.ps10 .ps-x {color:red}\r\n")
    rejected(public_editor)


def test_providers_append_both_formats_authorized_positive():
    """POSITIVE fixture (2026-12-15, V10 providers STAGE B): both exact
    representations -- the CRLF working-tree file and its CR-removed LF
    derivation -- each carry the third registered append. The unique
    providers marker sits at a line start strictly after the editor marker;
    the EXACT segment slice is taken through the file's own
    ``REGISTERED_SEGMENTS`` registry (marker start to the next registered
    boundary) and judged STRUCTURALLY against its OWN root in both raw
    whole-file EOL forms: namespace scoping with no cross-root borrowing,
    canonical tokens only, no ``.ps10``, no raw hex, no token redefinition,
    no external resources, no id selectors, balanced non-empty rules, no
    trailing junk. The immutable prefix proofs are retained with their
    values UNCHANGED: the HEAD LF blob (26275 bytes, ``3cedecb0...``) is the
    exact prefix of the canonical LF derivation, and the whole pre-provider
    file (26587 CRLF bytes, ``0e445174...``) is the exact byte prefix of the
    working-tree file. Source custody only; no render acceptance is claimed
    (H9 held).

    Fixture re-scope (2026-12-15, post-typography adjudication): this fixture
    originally ALSO pinned the whole current file at its Stage-B EOF
    (30903 CRLF / ``32ddbb2d...``; 30539 LF / ``f7c5e4d8...``). That was an
    accidental whole-file snapshot freeze, not a protected contract: the
    coordinator-authorized typography fidelity repair correctly changed the
    providers segment's font/hierarchy while every byte before the providers
    segment stayed unchanged, so a whole-file EOF pin can only go stale at
    the next authorized append or force an unjustified literal rewrite. The
    EOF length/hash assertions are RETRACTED as policy; the current
    whole-file totals are recorded as OBSERVATIONS in the receipt appendix
    (v10-providers-20261215.md, fixture-fix section), never asserted here.
    The replacement is stronger where it matters -- every providers-segment
    byte is judged by its own registered root -- and locks no current
    composition: a bounded legal whitespace variation INSIDE the providers
    segment still passes the same guards, while a single mutated byte in the
    old public head is still rejected."""
    lf, crlf = _fixture_pair()
    head_blob_len = 26275
    head_blob_sha256 = "3cedecb0526795d4ea66b106bf4ac2ab391f977839e52a01be53f86ad64e9126"
    pre_provider_len = 26587
    pre_provider_sha256 = "0e445174308fa7c5e26893beff0a7e1cc8b54d69a103c72ad54bdab1c903191b"

    def require(ok, msg):
        if not ok:
            raise AssertionError(msg)

    # The providers entry (marker, root, label) is taken from the file's own
    # registry -- never re-declared here -- so the judgment stays bound to
    # the registered namespace contract.
    p_marker, p_root, p_label = next(
        entry for entry in REGISTERED_SEGMENTS if entry[0] == PROVIDERS_MARKER)

    for data, spec in ((lf, CUSTODY_LF), (crlf, CUSTODY_CRLF)):
        assert _custody_spec(data) is spec, "whole-file EOL form must select its contract"
        _validate_custody(data, spec)
        assert data.count(p_marker) == 1, "providers marker must be unique"
        p_off = data.index(p_marker)
        assert data[p_off - 1:p_off] == b"\n", "providers marker must sit at a line start"
        e_off = data.index(EDITOR_MARKER)
        assert p_off > e_off, "providers marker must follow the editor marker"
        assert data[spec["base_len"]:e_off].startswith(COLLECTION_MARKER), \
            "the collection segment must precede the editor marker"
        # EXACT segment slice through the registry: marker start to the next
        # registered-marker boundary after it (EOF is the boundary of the
        # LAST entry -- computed, never assumed), so no segment can extend
        # past its own boundary and borrow or extend into a neighbour.
        later = [data.find(m) for m, _r, _l in REGISTERED_SEGMENTS
                 if data.find(m) > p_off]
        segment = data[p_off:min(later) if later else len(data)]
        assert segment.strip(), "providers append must be non-empty"
        # Structural/root/property judgment of the exact slice: scoped to its
        # OWN root, canonical tokens only, no .ps10, no raw hex, no token
        # redefinition, no external resources, no id selectors, balanced
        # non-empty rules, no trailing junk.
        _validate_segment(segment, p_root, require, p_label)
    # HEAD blob is the exact prefix of the new canonical LF derivation.
    assert len(lf) > head_blob_len
    assert hashlib.sha256(lf[:head_blob_len]).hexdigest() == head_blob_sha256
    # The whole pre-provider file is the exact byte prefix of the new file.
    assert hashlib.sha256(crlf[:pre_provider_len]).hexdigest() == pre_provider_sha256
    # Whole-file EOF totals are deliberately NOT asserted here (retracted
    # freeze; receipt observations only). The two bounded checks below prove
    # the re-scope is sound in both directions.
    # (i) Bounded LEGAL variation inside the providers segment: one extra
    # blank CRLF line right after the marker. Composition/whitespace-only,
    # inside the registered segment, whole-file EOL form untouched -- the
    # same guards accept it, so no current composition is locked.
    p_line_end = crlf.index(b"\r\n", crlf.index(PROVIDERS_MARKER)) + 2
    varied = crlf[:p_line_end] + b"\r\n" + crlf[p_line_end:]
    assert _custody_spec(varied) is CUSTODY_CRLF, "variation must not change the EOL form"
    _validate_custody(varied, CUSTODY_CRLF)
    # (ii) A single mutated byte in the OLD PUBLIC HEAD (below the prefix
    # boundary) still fails that representation's exact custody -- the
    # protected prefix is judged byte-exactly, unchanged by this re-scope.
    off = _mutable_offset(crlf, 0, CUSTODY_CRLF["prefix_len"])
    mutated = bytearray(crlf)
    mutated[off] ^= 0x01
    mutated = bytes(mutated)
    assert _custody_spec(mutated) is CUSTODY_CRLF, "mutation must not change the EOL form"
    try:
        _validate_custody(mutated, CUSTODY_CRLF)
    except CustodyError:
        pass
    else:
        raise AssertionError("single-byte mutation in the old public head must be rejected")


def test_providers_append_negatives_are_rejected():
    """NEGATIVE fixtures (2026-12-15, V10 providers STAGE B): the ordered
    registry rejects -- providers-without-editor (a later marker may never
    appear without its predecessor), a duplicated providers marker, an
    unregistered marker (rules beneath it are judged against the preceding
    registered root, never a new root), a root lookalike (prefix coincidence
    without the space boundary), cross-feature rules, ``.ps10``, an unscoped
    selector, trailing junk, and a mixed bare-CR EOL form. None is normalized
    into a passing representation."""
    lf, crlf = _fixture_pair()
    spec = CUSTODY_CRLF

    def rejected(mutated, target_spec=spec):
        try:
            _validate_custody(mutated, target_spec)
        except CustodyError:
            return
        raise AssertionError("negative fixture was wrongly accepted")

    editor_off = crlf.index(EDITOR_MARKER)
    providers_off = crlf.index(PROVIDERS_MARKER)

    # (l) providers marker without its predecessor: the editor segment is
    # absent, so the strictly ordered registry rejects the providers marker.
    no_editor = crlf[:editor_off] + crlf[providers_off:]
    assert EDITOR_MARKER not in no_editor, "fixture must not carry the editor marker"
    rejected(no_editor)

    # (m) providers marker duplicated (marker-count oracle).
    rejected(crlf + b"\r\n" + PROVIDERS_MARKER + b"\r\n")

    # (n) unregistered marker: its rules are judged against the preceding
    # registered root (provider-workspace) and rejected -- an unregistered
    # marker can never introduce a new root.
    unregistered = (crlf[:providers_off] + PROVIDERS_MARKER +
                    b"\r\n/* V10 unregistered probe */\r\n"
                    b".nx .nx-v10-probe .x {display:block}\r\n")
    rejected(unregistered)

    # (o) root lookalike: ``-extra`` continuation is prefix coincidence, not
    # the space boundary -- rejected.
    lookalike = (crlf[:providers_off] + PROVIDERS_MARKER +
                 b"\r\n.nx .nx-v10-service-providers-extra .x {display:block}\r\n")
    rejected(lookalike)

    # (p) cross-feature leak: an editor-rooted rule inside the providers
    # segment -- each segment is scoped to its OWN root, never borrowed.
    cross = (crlf[:providers_off] + PROVIDERS_MARKER +
             b"\r\n.nx .nx-v10-service-editor .x {display:block}\r\n")
    rejected(cross)

    # (q) public-body selector inside the providers segment.
    public = (crlf[:providers_off] + PROVIDERS_MARKER +
              b"\r\n.ps10 .x {color:red}\r\n")
    rejected(public)

    # (r) unscoped selector inside the providers segment (no root at all).
    unscoped = (crlf[:providers_off] + PROVIDERS_MARKER +
                b"\r\n.nx-v10-provider-row {display:grid}\r\n")
    rejected(unscoped)

    # (s) trailing junk after the final providers rule.
    rejected(crlf + b"junk tail\r\n")

    # (t) mixed bare-CR EOL form inside the providers segment: no contract
    # exists and it is rejected before any base pin is consulted.
    mixed = (crlf[:providers_off] + PROVIDERS_MARKER +
             b"\r\n.nx .nx-v10-service-providers .x {display:block}\n")
    try:
        _custody_spec(mixed)
    except CustodyError:
        pass
    else:
        raise AssertionError("mixed whole-file EOL form must have no contract")


# ---------------------------------------------------------------------------
# Navigation-header append (2026-12-16, V10 navigation header repair)
# ---------------------------------------------------------------------------

def test_navigation_header_append_is_registered_and_scoped():
    """POSITIVE fixture (2026-12-16, V10 navigation header repair): the
    registered navigation-header segment -- marker start to the file EOF as
    the LAST registered entry (boundary computed from the registry, never
    assumed) -- is judged against its OWN root ``.nx .nx-v10-shell`` in both
    exact representations: namespace scoping with no cross-root borrowing,
    canonical tokens only, no ``.ps10``, no raw hex, no token redefinition,
    no external resources, no id selectors, balanced non-empty rules, no
    trailing junk. Prefix proof: the pre-append file (31033 CRLF bytes,
    ``25dc0a81...``) is the exact byte prefix of the current CRLF file --
    the append-only prefix grew, the protected bytes never moved. No
    whole-file EOF total is pinned (retracted policy); the post-append
    totals are observations, never assertions. Source custody only; no
    render acceptance is claimed (H9 held)."""
    lf, crlf = _fixture_pair()
    pre_append_len = 31033
    pre_append_sha256 = "25dc0a8105d7d79dd8b11e406218e62e39d4699797a69aafedc98efd3dd2c4a0"

    def require(ok, msg):
        if not ok:
            raise AssertionError(msg)

    # The navigation entry is taken from the file's own registry -- never
    # re-declared here -- so the judgment stays bound to the registered root.
    _marker, n_root, n_label = next(
        entry for entry in REGISTERED_SEGMENTS if entry[0] == NAV_MARKER)

    for data, spec in ((lf, CUSTODY_LF), (crlf, CUSTODY_CRLF)):
        assert _custody_spec(data) is spec, "whole-file EOL form must select its contract"
        _validate_custody(data, spec)
        assert data.count(NAV_MARKER) == 1, "navigation marker must be unique"
        n_off = data.index(NAV_MARKER)
        p_off = data.index(PROVIDERS_MARKER)
        assert n_off > p_off, "navigation marker must follow the providers marker"
        assert data[n_off - 1:n_off] == b"\n", "navigation marker must sit at a line start"
        # LAST registered entry: the segment runs to EOF -- computed here,
        # never assumed -- and no registered marker may follow it.
        later = [data.find(m) for m, _r, _l in REGISTERED_SEGMENTS
                 if data.find(m) > n_off]
        assert not later, "no registered marker may follow the navigation segment"
        segment = data[n_off:]
        assert segment.strip(), "navigation append must be non-empty"
        _validate_segment(segment, n_root, require, n_label)
    # Prefix proof: the pre-append file is the exact byte prefix (CRLF form;
    # the LF derivation keeps its own contract literals unchanged).
    assert len(crlf) >= pre_append_len
    assert hashlib.sha256(crlf[:pre_append_len]).hexdigest() == pre_append_sha256


def test_navigation_header_append_negatives_are_rejected():
    """NEGATIVE fixtures (2026-12-16, V10 navigation header repair): each
    mutation of the navigation segment is rejected by the same registered
    guards -- an unregistered marker can never introduce a new root (its
    rules are judged against the providers root), a root lookalike is prefix
    coincidence without the space boundary, a shell-rooted rule may not be
    replaced by a global ``.nx`` rule or a ``.ps10`` public rule, a
    navigation marker without its providers predecessor is rejected, trailing
    junk after the final rule is rejected, and a duplicated marker is
    rejected. None is normalized into a passing form."""
    lf, crlf = _fixture_pair()
    spec = CUSTODY_CRLF

    def rejected(mutated, target_spec=spec):
        try:
            _validate_custody(mutated, target_spec)
        except CustodyError:
            return
        raise AssertionError("negative fixture was wrongly accepted")

    providers_off = crlf.index(PROVIDERS_MARKER)
    nav_off = crlf.index(NAV_MARKER)

    # (u) unregistered marker after the providers segment: its rules are
    # judged against the providers root and rejected -- an unregistered
    # marker can never introduce the navigation root.
    unregistered = (crlf[:nav_off] + b"/* V10 unregistered nav probe */\r\n"
                    b".nx .nx-v10-shell .x {display:block}\r\n")
    rejected(unregistered)

    # (v) root lookalike: ``-extra`` continuation is prefix coincidence, not
    # the space boundary -- rejected.
    lookalike = (crlf[:nav_off] + NAV_MARKER +
                 b"\r\n.nx .nx-v10-shell-extra .x {display:block}\r\n")
    rejected(lookalike)

    # (w) global ``.nx`` rule inside the navigation segment: the segment is
    # scoped to its OWN shell root, never to the app scope.
    global_nx = (crlf[:nav_off] + NAV_MARKER +
                 b"\r\n.nx .x {display:block}\r\n")
    rejected(global_nx)

    # (x) public-body selector inside the navigation segment.
    public = (crlf[:nav_off] + NAV_MARKER +
              b"\r\n.ps10 .x {color:red}\r\n")
    rejected(public)

    # (y) navigation marker without its providers predecessor: the registry
    # is strictly ordered, so a later marker may never appear without the
    # segment before it.
    no_providers = crlf[:providers_off] + NAV_MARKER + crlf[nav_off + len(NAV_MARKER):]
    assert PROVIDERS_MARKER not in no_providers, "fixture must not carry the providers marker"
    rejected(no_providers)

    # (z) trailing junk after the final navigation rule (the segment ends at
    # EOF, so junk at EOF lands inside it).
    rejected(crlf + b"junk nav tail\r\n")

    # (aa) duplicated navigation marker (marker-count oracle).
    rejected(crlf[:nav_off] + NAV_MARKER + crlf[nav_off:])