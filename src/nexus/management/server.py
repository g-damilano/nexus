"""Same-origin, authenticated loopback management, independent of VPN runtime."""
from __future__ import annotations

import asyncio
import base64
import binascii
import hashlib
import hmac
import ipaddress
import json
from datetime import datetime, timezone
from html import escape as _html_escape
from pathlib import Path
import re
import tempfile
import time
from urllib.parse import urlsplit

from aiohttp import web

from nexus.utilities.profile_inventory import ProfileInventory
from nexus.utilities.vpn_registry import VPNRegistry
from .bootstrap import BootstrapState, insecure_lan_scope
from .admin_auth import AdminAuthentication
from .accounts import AccountStore
from .configuration import ConfigurationError, ConfigurationStore, RevisionConflict, IdentityConflict, IDENTITY_PROTOCOL
from .profile_library import (
    MAX_PROFILE_BYTES, MAX_BATCH_REQUEST, ProfileBatchError, ProfileLibrary, import_profile_batch,
)
from .service_control import ControlError, ManagedServiceControl
from .qualification_fence import ATTESTATION_HEADER, check_operation
from .inventory_review import InventoryReviewOrchestrator, SessionAuthorityLost
from .status_projection import project_public_status
from .diagnostics import ServiceDiagnostics
from .diagnostic_history import DiagnosticHistoryStore
from .history_recovery import HistoryRecovery
from .events import EventRequestError, ManagementEvents, safe_service
from .provider_setup import ProviderSetup, ProviderSetupError
from nexus.providers.library import ProviderLibrary, ProviderLibraryError
from nexus.providers.catalog import CatalogError, catalog as load_provider_catalog
from nexus.providers.catalog_update import evaluate_catalog_update
from nexus.providers.acquisition import ARCHIVE_LIMIT, PROFILE_LIMIT
from nexus.providers.custom_injection import (
    PROFILE_LIMIT as CUSTOM_INJECTION_PROFILE_LIMIT,
    qualify_custom_profile as _qualify_custom_profile,
)
from nexus.providers.http_transport import (
    HttpProviderTransport, OperatorConsentV1, _allowed_hosts_from_catalog,
)


COOKIE = "nexus_management_session"
SESSION_HEADER = "X-Nexus-Session"
SESSION_SECONDS = 8 * 60 * 60
MAX_PROFILE_BASE64 = 4 * ((MAX_PROFILE_BYTES + 2) // 3)
MAX_PROFILE_REQUEST = MAX_PROFILE_BASE64 + 8 * 1024
# Catalog-aware custom injection slice: bounded request cap for the base64
# profile body, mirroring the upload-profile derivation (4 * ceil(limit/3)
# base64 characters plus 8 KiB of JSON envelope).
MAX_CUSTOM_INJECTION_REQUEST = 4 * ((CUSTOM_INJECTION_PROFILE_LIMIT + 2) // 3) + 8 * 1024
# Catalog update evaluation route (slice 9): the candidate catalog cap mirrors
# catalog.py's private _MAX_BYTES (64 KiB), defined locally like slice 6 did
# with PROFILE_LIMIT; the request bound adds the base64 derivation
# (4 * ceil(limit/3) characters) plus 8 KiB of JSON envelope.
CATALOG_UPDATE_LIMIT = 64 * 1024
MAX_CATALOG_UPDATE_REQUEST = 4 * ((CATALOG_UPDATE_LIMIT + 2) // 3) + 8 * 1024
STATIC = Path(__file__).with_name("static")
# Provider catalog slice 1: the bundled metadata-only ledger ships inside the
# packaged source tree; tests patch this constant to exercise the 503 path.
PROVIDER_CATALOG_ROOT = Path(__file__).resolve().parents[1] / "providers"


class ConsentError(ValueError):
    """Fixed nonsecret provider-transport consent refusal (slice 3).

    Reasons are a closed set of fixed strings; they never carry provider ids,
    URLs, credentials or caller text. The protect middleware maps this to a
    fixed 400 response. Like CatalogError it subclasses ValueError, so its
    clause must precede the generic 400 clause there.
    """

    def __init__(self, reason):
        self.reason = reason
        super().__init__(reason)


def _consent_source_usable(source):
    """Second-gate source check mirroring the transport's narrower contract.

    True only for an https URL with a hostname, no userinfo, no non-default
    port and no IP literal. The strict catalog reader already enforces
    https-only and no whitespace; this defensive gate matches
    nexus.providers.http_transport._allowed_hosts_from_catalog so a consented
    provider can never select an unusable or off-allowlist source.
    """
    try:
        parsed = urlsplit(source)
    except ValueError:
        return False
    if parsed.scheme != "https" or "@" in parsed.netloc:
        return False
    host = parsed.hostname
    if not host:
        return False
    try:
        port = parsed.port
    except ValueError:
        return False
    if port is not None and port != 443:
        return False
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return True
    return False

ASSETS = {
    "app.js": "text/javascript",
    "style.css": "text/css",
    "tokens.css": "text/css",
    "components.css": "text/css",
    "nexus-mark.svg": "image/svg+xml",
    "icons.svg": "image/svg+xml",
}


# V10 public-status HTML slice: bounded Accept negotiation plus pure escaped
# server rendering of the closed public projection. No new route, asset,
# module, session, store, configuration or probe access; the JSON
# representation and its body stay byte-identical.
MAX_ACCEPT_CHARS = 8192
MAX_ACCEPT_RANGES = 32

# Bounded Accept grammar only (not a general HTTP negotiation library).
# RFC 7231 token characters for media ranges, including the "*" wildcard;
# qvalue grammar ("0"|"1") ["." 0*3DIGIT] with the [0,1] value range applied
# after parsing. Signs, exponents, leading-dot decimals and >3 decimal places
# are malformed and fall closed to JSON.
_MEDIA_TOKEN_RE = re.compile(r"[\w!#$%&'*+.^_`|~-]+/[\w!#$%&'*+.^_`|~-]+")
_QVALUE_RE = re.compile(r"[01](\.[0-9]{0,3})?")
# RFC 9110 parameter grammar for parameters on media ranges OTHER than the two
# negotiation-relevant types (text/html, application/json), e.g. the real
# Chrome "application/signed-exchange;v=b3;q=0.7" range. Parameter names and
# unquoted values are RFC tokens; quoted values are validated as RFC 9110
# quoted-strings with proper escapes and are never silently ignored. Any
# malformed segment still falls closed to JSON; the relevant ranges keep
# rejecting every non-q parameter (charset et al. stay fail-closed).
_PARAM_TOKEN_RE = re.compile(r"[A-Za-z0-9!#$%&'*+\-.^_`|~]+")
# RFC 9110 qdtext: HTAB / SP / %x21 / %x23-5B / %x5D-7E / obs-text.
_QDTEXT_RE = re.compile(r"[\t\x20\x21\x23-\x5B\x5D-\xFF]")
# RFC 9110 quoted-pair escape target: HTAB / SP / VCHAR / obs-text.
_QUOTED_PAIR_RE = re.compile(r"[\t\x20\x21-\x7E\x80-\xFF]")


def _split_accept_segment(segment):
    """Split one media-range segment on ';', respecting RFC 9110
    quoted-strings so a quoted value may contain ';'. Returns the raw parts,
    or None when the segment is malformed: an unterminated quoted-string, a
    backslash outside a quoted-string, or a control character (C0 other than
    HTAB, or DEL) anywhere in the segment."""
    for char in segment:
        code = ord(char)
        if (code < 0x20 and char != "\t") or code == 0x7F:
            return None
    parts = []
    part = []
    in_quotes = False
    index = 0
    while index < len(segment):
        char = segment[index]
        if in_quotes:
            if char == "\\":
                if (index + 1 >= len(segment)
                        or not _QUOTED_PAIR_RE.fullmatch(segment[index + 1])):
                    return None
                part.append(char)
                part.append(segment[index + 1])
                index += 2
                continue
            if char == '"':
                in_quotes = False
            elif not _QDTEXT_RE.fullmatch(char):
                return None
            part.append(char)
            index += 1
            continue
        if char == '"':
            in_quotes = True
        elif char == "\\":
            return None  # Backslash outside a quoted-string is malformed.
        elif char == ";":
            parts.append("".join(part))
            part = []
            index += 1
            continue
        part.append(char)
        index += 1
    if in_quotes:
        return None  # Unterminated quoted-string.
    parts.append("".join(part))
    return parts


def _valid_parameter_value(value):
    """RFC 9110 parameter value: a non-empty token, or a well-formed,
    properly terminated quoted-string. Surrounding whitespace is already
    stripped; anything else (empty, control residue, bad escape, trailing
    content after the closing quote) is malformed."""
    if value.startswith('"'):
        index = 1
        while index < len(value):
            char = value[index]
            if char == "\\":
                if (index + 1 >= len(value)
                        or not _QUOTED_PAIR_RE.fullmatch(value[index + 1])):
                    return False
                index += 2
                continue
            if char == '"':
                return index == len(value) - 1  # Closing quote must end it.
            if not _QDTEXT_RE.fullmatch(char):
                return False
            index += 1
        return False  # Unterminated quoted-string.
    return bool(_PARAM_TOKEN_RE.fullmatch(value))

_STATUS_COMPONENT_LABELS = {
    "management": ("Management", "Serving process"),
    "routing_ingress": ("Routing ingress", "Public routing evidence"),
    "routing_egress": ("Routing egress", "Public routing evidence"),
    "dns": ("DNS", "Name resolution"),
}

# Closed display vocabulary: text and semantic tone class per component state.
_STATUS_STATE_DISPLAY = {
    "operational": ("Operational", "ok"),
    "degraded": ("Degraded", "warn"),
    "outage": ("Outage", "bad"),
    "maintenance": ("Maintenance", "maintenance"),
    "unconfigured": ("Not configured", "unknown"),
    "unknown": ("Unknown — no observation", "unknown"),
}

_STATUS_EVIDENCE_LABELS = {
    "observed": "Observed by the serving process.",
    "unavailable": "No observation has been collected.",
    "stale": "The most recent observation is stale.",
}

_STATUS_FRESHNESS_LABELS = {
    "unavailable": "No observations are available.",
    "unknown": "Observation freshness is unknown.",
    "unverified": "Observation recency is unverified.",
    "stale": "The most recent observation is stale.",
    "historical": "Only historical observations are available.",
}

# Truthful per-component expanded text; keys are (component, state) pairs from
# the closed projection vocabulary. Anything else falls back to the generic
# unknown statement. No demo services, dates, samples or latencies.
_STATUS_EXPANDED_TEXT = {
    ("management", "operational"): (
        "The management serving process is responding to this request. This is "
        "the only component observed here, and it does not measure VPN routing "
        "health."),
    ("routing_ingress", "unknown"): (
        "No routing ingress observations are collected on this public surface. "
        "The state remains unknown; absent evidence never appears as healthy."),
    ("routing_egress", "unknown"): (
        "No routing egress observations are collected on this public surface. "
        "The state remains unknown; absent evidence never appears as healthy."),
    ("dns", "unconfigured"): (
        "DNS is not configured for this installation, so no name-resolution "
        "component is published."),
    ("dns", "unknown"): (
        "No DNS observations are collected on this public surface. The state "
        "remains unknown; absent evidence never appears as healthy."),
}
_STATUS_DEFAULT_EXPANDED = (
    "No public observation is available for this component. Its state remains "
    "unknown; absent evidence never appears as healthy.")

_STATUS_MONTHS = (
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December")

_STATUS_CHEVRON = (
    '<svg class="ps-chevron" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true"><path d="m9 18 6-6-6-6"/></svg>')

_STATUS_HERO_ICON = (
    '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 1 1 3 3v2m0 3h.01"/></svg>')


def _accept_prefers_html(accept):
    """Bounded fail-closed Accept negotiation for /status content selection.

    Default stays JSON for a missing header, wildcards, malformed or oversized
    headers (>8192 chars) and more than 32 comma ranges. HTML is selected only
    for an explicit ``text/html`` range with q>0 that is not outweighed by an
    explicit ``application/json`` range (listed JSON without q means q=1);
    an unlisted JSON is not explicit. Equal q values choose HTML.
    ``application/xhtml+xml`` alone is never HTML (no XML output). Any segment
    that does not parse strictly makes the whole header fall back to JSON:
    empty segment, media token outside the RFC token grammar, control
    character, q outside ("0"|"1") ["." 0*3DIGIT] or outside [0,1], duplicate
    q, unknown parameter, malformed quoted-string, or a repeated media type
    carrying contradictory q values (deterministic: identical repeats are
    tolerated, conflicts are malformed).

    The two negotiation-relevant ranges keep the strict rule: ``text/html``
    and ``application/json`` accept ONLY a q parameter, so ``charset=utf-8``
    and any other parameter stay fail-closed. Any OTHER media range (the real
    Chrome ``application/signed-exchange;v=b3;q=0.7`` included) additionally
    accepts RFC 9110 parameters in any order, with token or properly escaped
    quoted-string values; malformed ones still fall closed to JSON. Only the
    selected representation changes: the projected payload, sanitization and
    authentication posture are identical for both representations.
    """
    if not accept or len(accept) > MAX_ACCEPT_CHARS:
        return False
    ranges = accept.split(",")
    if len(ranges) > MAX_ACCEPT_RANGES:
        return False
    seen = {}
    for segment in ranges:
        parts = _split_accept_segment(segment)
        if parts is None:
            return False
        parts = [part.strip() for part in parts]
        if not parts[0] or not _MEDIA_TOKEN_RE.fullmatch(parts[0]):
            return False
        media = parts[0].lower()
        strict = media in ("text/html", "application/json")
        quality = 1.0
        seen_quality = False
        for parameter in parts[1:]:
            if not parameter or "=" not in parameter:
                return False
            key, _, value = parameter.partition("=")
            value = value.strip()
            if key.strip().lower() == "q":
                if seen_quality or not value or not _QVALUE_RE.fullmatch(value):
                    return False
                quality = float(value)
                if not 0.0 <= quality <= 1.0:
                    return False
                seen_quality = True
                continue
            if strict or not _PARAM_TOKEN_RE.fullmatch(key):
                return False  # Relevant ranges: q only; others: token names.
            if not _valid_parameter_value(value):
                return False
        if media in seen and seen[media] != quality:
            return False  # Duplicate explicit range with contradictory q.
        seen[media] = quality
    html_q = seen.get("text/html")
    json_q = seen.get("application/json")
    if html_q is None or html_q <= 0.0:
        return False
    return json_q is None or html_q >= json_q


def _status_minute_label(stamp):
    """UTC minute label for a valid projection minute, else None.

    Mirrors the projection's own bound (int, 0..10**12, minute-aligned) and
    adds the datetime range check so an out-of-range minute is never formatted.
    """
    if type(stamp) is not int or not 0 <= stamp <= 10**12 or stamp % 60 != 0:
        return None
    try:
        moment = datetime.fromtimestamp(stamp, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return (f"{moment.day} {_STATUS_MONTHS[moment.month - 1]} {moment.year}"
            f" · {moment.hour:02d}:{moment.minute:02d} UTC")


def render_public_status_html(payload):
    """Pure escaped rendering of one closed public projection payload.

    Reads only the payload produced by ``project_public_status`` for this
    request: no diagnostics, store, session, configuration, probes, history or
    fallback sources. Zero JavaScript, zero inline CSS; the page links the
    existing canonical assets and uses native <details>/<summary> disclosure.
    Only the four closed component names are published; unknown or non-string
    component entries are ignored without echoing, and unknown/non-string
    state or evidence map to the fixed unknown/unavailable statements without
    raising. Escaping is defense-in-depth, never authorization to publish an
    unexpected label. The overall state stays unknown per the current public
    contract; the management component means the serving process only, never
    VPN or routing health.
    """
    if not isinstance(payload, dict):
        payload = {}
    request_path = payload.get("request_path")
    if not isinstance(request_path, dict):
        request_path = {}
    components = payload.get("components")
    if not isinstance(components, list):
        components = []

    freshness = request_path.get("freshness")
    freshness_label = (_STATUS_FRESHNESS_LABELS.get(freshness)
                       if isinstance(freshness, str) else None)
    if freshness_label is None:
        freshness_label = _STATUS_FRESHNESS_LABELS["unknown"]
    minute_label = _status_minute_label(request_path.get("last_observed_minute"))
    snapshot_label = (f"Last observation · {minute_label}" if minute_label
                      else "Observation time unavailable")

    previous = request_path.get("incidents")
    previous = previous.get("previous") if isinstance(previous, dict) else None
    if previous == "request_issue_observed":
        previous_state = ("Passive request issue observed", "warn")
        previous_text = ("A passive request issue was observed in this process's "
                         "request history. This is not a confirmed outage, and no "
                         "scope, cause or duration is established.")
    else:
        # Includes "unknown" and every unexpected value: never echoed.
        previous_state = ("No information", "unknown")
        previous_text = ("No previous incident information is published. Absence "
                         "of a notice does not establish availability.")

    rows = []
    counts = {}
    published = set()
    for entry in components:
        if not isinstance(entry, dict):
            continue
        name = entry.get("component")
        # Closed allowlist: exactly the component vocabulary project_public_status
        # publishes. Unknown or non-string names are ignored WITHOUT echoing
        # (escaping is not authorization to publish a label). A repeated name is
        # ignored after its first valid occurrence, so counts never inflate.
        if type(name) is not str or name not in _STATUS_COMPONENT_LABELS:
            continue
        if name in published:
            continue
        published.add(name)
        label, role = _STATUS_COMPONENT_LABELS[name]
        state = entry.get("state")
        evidence = entry.get("evidence")
        # Unknown/non-string state and evidence map to the fixed unknown /
        # unavailable statements. Type guards run before any dict lookup so
        # unhashable values (list/dict) can never raise.
        if type(state) is str and state in _STATUS_STATE_DISPLAY:
            state_text, tone = _STATUS_STATE_DISPLAY[state]
            counts[state] = counts.get(state, 0) + 1
        else:
            state_text, tone = _STATUS_STATE_DISPLAY["unknown"]
        expanded = _STATUS_DEFAULT_EXPANDED
        if type(state) is str:
            expanded = _STATUS_EXPANDED_TEXT.get((name, state),
                                                _STATUS_DEFAULT_EXPANDED)
        if type(evidence) is str and evidence in _STATUS_EVIDENCE_LABELS:
            evidence_label = _STATUS_EVIDENCE_LABELS[evidence]
        else:
            evidence_label = _STATUS_EVIDENCE_LABELS["unavailable"]
        rows.append(
            '<details class="ps-component">'
            f'<summary><span class="ps-comp-name"><strong>{_html_escape(label)}'
            f'</strong><small>{_html_escape(role)}</small></span>'
            f'<span class="ps-state {_html_escape(tone)}">'
            f'<i class="ps-dot" aria-hidden="true"></i>{_html_escape(state_text)}</span>'
            f'{_STATUS_CHEVRON}</summary>'
            f'<div class="ps-expanded"><p>{_html_escape(expanded)}</p>'
            f'<p class="ps-disclaimer">Evidence: {_html_escape(evidence_label)}</p>'
            '</div></details>')

    count_labels = {"operational": "operational", "degraded": "degraded",
                    "outage": "outage", "maintenance": "maintenance",
                    "unconfigured": "not configured", "unknown": "unknown"}
    count_tones = {"operational": "ok", "degraded": "warn", "outage": "bad",
                   "maintenance": "maintenance", "unconfigured": "unknown",
                   "unknown": "unknown"}
    overview = "".join(
        f'<span class="ps-count {count_tones[state]}">'
        f'<i class="ps-dot" aria-hidden="true"></i>{counts[state]} '
        f'{count_labels[state]}</span>'
        for state in count_labels if state in counts)

    body = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Nexus — Service status</title>
<link rel="icon" href="/nexus-mark.svg">
<link rel="stylesheet" href="/tokens.css">
<link rel="stylesheet" href="/components.css">
<link rel="stylesheet" href="/style.css">
</head>
<body class="ps10">
<a href="#ps10Main" class="ps-skip">Skip to service status</a>
<header class="ps-nav">
<div class="ps-wrap">
<div class="ps-brand"><span class="ps-mark"><img src="/nexus-mark.svg" alt="" width="38" height="38"></span><span>Nexus</span><span class="ps-brand-status">Status</span></div>
<a class="ps-admin" href="/">Management</a>
</div>
</header>
<main class="ps-wrap ps-main" id="ps10Main" tabindex="-1">
<div class="ps-intro">
<div>
<h1>Nexus service status</h1>
<p>Public service status and incident notices. No sign-in required.</p>
</div>
<div class="ps-snapshot"><strong>{_html_escape(snapshot_label)}</strong>{_html_escape(freshness_label)}</div>
</div>
<section class="ps-hero unknown" role="status" aria-live="polite">
<span class="ps-hero-icon">{_STATUS_HERO_ICON}</span>
<div class="ps-hero-content">
<h2>Service status unknown</h2>
<p>This public surface publishes sanitized, memory-only request metadata. VPN and routing availability is unknown: no passive request establishes routing health. The management component is operational because this serving process answered this HTTP request; that is a delivery fact, not a VPN or routing health claim.</p>
{f'<div class="ps-overview">{overview}</div>' if overview else ''}
</div>
</section>
<section class="ps-section" aria-labelledby="ps10Components">
<div class="ps-heading">
<div><h2 id="ps10Components">Service components</h2><p>Public component evidence · expand each component for details</p></div>
<span class="ps-disclaimer">Passive observations only</span>
</div>
<div class="ps-components">
{''.join(rows) if rows else '<p class="ps-empty">No public components are published.</p>'}
</div>
<p class="ps-disclaimer">Component states describe this public surface only. Absence of observations never appears as a healthy result, and the management component reflects only the serving process, not VPN health.</p>
</section>
<section class="ps-section" aria-labelledby="ps10Incidents">
<div class="ps-heading">
<div><h2 id="ps10Incidents">Incidents</h2><p>Current and previous public notices</p></div>
</div>
<div class="ps-history">
<article class="ps-incident">
<div class="ps-incident-head"><h3>Current incidents</h3><span class="ps-state unknown"><i class="ps-dot" aria-hidden="true"></i>Unknown</span></div>
<p>No verified current incident information is published. Current service availability is unknown.</p>
</article>
<article class="ps-incident">
<div class="ps-incident-head"><h3>Previous request history</h3><span class="ps-state {_html_escape(previous_state[1])}"><i class="ps-dot" aria-hidden="true"></i>{_html_escape(previous_state[0])}</span></div>
<p>{_html_escape(previous_text)}</p>
</article>
</div>
</section>
<footer class="ps-footer">
<span><strong>Nexus</strong> · Service status</span>
<p>Public route: <code>/status</code> · No panel login required. Only intentionally published labels, observation categories and incident notices appear here. Network exposure is an installation decision.</p>
</footer>
</main>
</body>
</html>"""
    return body


def _log_query_fields(value, fields):
    return (type(value) is dict and len(value) == len(fields)
            and all(type(key) is str for key in value) and set(value) == fields)


def _log_query_stamp(value):
    if (type(value) is not str or len(value) != 27
            or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z", value) is None):
        raise ValueError
    stamp = datetime.fromisoformat(value[:-1] + "+00:00")
    if not 1970 <= stamp.year <= 9998:
        raise ValueError
    return stamp


def _log_query_request(body):
    if not _log_query_fields(body, {"from_utc", "to_utc", "severity", "limit", "export"}):
        raise ValueError
    if (type(body["severity"]) is not str or body["severity"] != "error"
            or type(body["limit"]) is not int or not 1 <= body["limit"] <= 64
            or type(body["export"]) is not bool):
        raise ValueError
    lower = None if body["from_utc"] is None else _log_query_stamp(body["from_utc"])
    upper = None if body["to_utc"] is None else _log_query_stamp(body["to_utc"])
    if lower is not None and upper is not None and lower > upper:
        raise ValueError
    return lower, upper


def _log_query_result(snapshot, body, lower, upper):
    """Validate/copy the one qualified capture; never inspect the source ring."""
    from nexus.observability.runtime_logs import _MESSAGE
    metadata = {
        "coverage", "retention", "state", "attach_generation", "capacity", "snapshot_limit",
        "truncated", "oldest_sequence", "latest_sequence", "evicted", "discarded_on_attach",
        "rejected", "ignored", "observer_failures",
    }
    if not _log_query_fields(snapshot, metadata | {"rows"}):
        raise ValueError
    for name, expected in (
        ("coverage", "connection_executor_attempt_failure_only"),
        ("retention", "volatile_attach_window_not_continuous_or_durable_audit"),
    ):
        if type(snapshot[name]) is not str or snapshot[name] != expected:
            raise ValueError
    if type(snapshot["state"]) is not str or snapshot["state"] not in {"attached", "detached"}:
        raise ValueError
    for name, low, high in [
        ("capacity", 256, 256), ("snapshot_limit", 64, 64), ("truncated", 0, 192),
        *((name, 0, (1 << 63) - 1) for name in (
            "attach_generation", "evicted", "discarded_on_attach", "rejected", "ignored", "observer_failures")),
    ]:
        if type(snapshot[name]) is not int or not low <= snapshot[name] <= high:
            raise ValueError
    rows = snapshot["rows"]
    if type(rows) is not list or len(rows) > 64:
        raise ValueError
    oldest, latest = snapshot["oldest_sequence"], snapshot["latest_sequence"]
    if not rows:
        if oldest is not None or latest is not None or snapshot["truncated"] != 0:
            raise ValueError
    elif (type(oldest) is not int or type(latest) is not int
          or not 1 <= oldest <= latest <= (1 << 63) - 1 or snapshot["attach_generation"] == 0):
        raise ValueError
    fields = {"timestamp", "attempt", "dry_run", "execution_context", "severity", "kind",
              "message", "source", "scope", "sequence", "attach_generation"}
    matched, previous = [], 0
    for row in rows:
        if not _log_query_fields(row, fields):
            raise ValueError
        for name, low, high in (
            ("attempt", 1, 2147483647), ("sequence", 1, (1 << 63) - 1),
            ("attach_generation", 1, (1 << 63) - 1),
        ):
            if type(row[name]) is not int or not low <= row[name] <= high:
                raise ValueError
        if (type(row["dry_run"]) is not bool or row["sequence"] <= previous
                or row["attach_generation"] != snapshot["attach_generation"]):
            raise ValueError
        for name, expected in (
            ("severity", "error"), ("kind", "executor_attempt_failure"), ("message", _MESSAGE),
            ("source", "connection_executor"), ("scope", "runtime_retry_log_only_not_health"),
            ("execution_context", "dry_run_test" if row["dry_run"] else "non_dry_run_not_live_proof"),
        ):
            if type(row[name]) is not str or row[name] != expected:
                raise ValueError
        stamp = _log_query_stamp(row["timestamp"])
        previous = row["sequence"]
        if (lower is None or lower <= stamp) and (upper is None or stamp <= upper):
            matched.append(dict(row))
    if rows and (
        rows[-1]["sequence"] != latest or rows[0]["sequence"] < oldest
        or (len(rows) < 64 and (snapshot["truncated"] != 0 or rows[0]["sequence"] != oldest))
    ):
        raise ValueError
    selected = matched[-body["limit"]:]
    return {
        "contract": "nexus.runtime-log-query/1", "rows": selected,
        "query": {key: body[key] for key in ("from_utc", "to_utc", "severity", "limit")},
        "query_coverage": "retrieved_snapshot64_only_not_complete_window_or_history",
        "retrieved_count": len(rows), "matched_count": len(matched), "returned_count": len(selected),
        "query_truncated": len(matched) - len(selected),
        "source_snapshot": {key: value for key, value in snapshot.items() if key != "rows"},
    }


class Management:
    def __init__(self, state: BootstrapState, port: int, control_factory=None, *, runtime_log_source=None):
        if runtime_log_source is not None:
            from nexus.observability.runtime_logs import RuntimeLogSource
            if type(runtime_log_source) is not RuntimeLogSource:
                raise TypeError("A qualified RuntimeLogSource instance is required.")
        # Borrowed source: its explicit owner controls attachment and teardown.
        self.runtime_log_source = runtime_log_source
        self.state = state
        self.origin = f"http://127.0.0.1:{port}"
        self.host = f"127.0.0.1:{port}"
        self.store = ConfigurationStore(state.config_path)
        self.accounts = AccountStore(self.store, state.key_path)
        self.control = (
            ManagedServiceControl(self.store, state.profiles_path)
            if control_factory is None
            else control_factory(self.store, state.profiles_path)
        )
        if self.control.store is not self.store:
            raise ValueError("Service control must use the canonical configuration store.")
        self.diagnostics = getattr(getattr(self.control, "adapter", None), "diagnostics", None) or ServiceDiagnostics(None)
        try:
            self.diagnostics.attach_store(DiagnosticHistoryStore(
                state, clock=lambda: self.diagnostics.clock()))
        except Exception:
            self.diagnostics.storage_state = "unavailable"
        self.sessions: dict[str, tuple[float, str]] = {}
        # Bounded review-session orchestration (v3.1 §2.3): digest-keyed slots,
        # CAS expected-id protocol, saved impact; process-local only. The
        # canonical login expiry is the only session clock: the digest-keyed
        # authority callback lets every recheck see external admin
        # revoke/expiry without any raw-token retention.
        self.inventory_review = InventoryReviewOrchestrator(
            config_store=self.store, authority=self.session_expiry_by_digest)
        admin = AdminAuthentication(state.directory)
        self.admin = admin if admin.configured else None
        if self.admin is not None:
            self.admin.load()
        self.password_checks = asyncio.Semaphore(2)
        self.initialisation_job = None
        self.login_failures = 0
        self.login_blocked_until = 0.0
        self.events = ManagementEvents()
        # Provider HTTP transport seam (slice 3; per-provider URL mapping
        # slice 4): in-memory, per-process only. Records operator consent and
        # one transport per allowed provider; nothing is fetched automatically,
        # no fetch is enabled by this record, and a process restart returns
        # both to their empty initial state (no persistence, no disk write).
        self.provider_transport_consent = None
        self.provider_transports = {}

    def event_service(self, value, snapshot=None):
        """Only a canonical authorized identity, never a requested-name fallback."""
        try:
            if not safe_service(value):
                return None
            rows = (snapshot if snapshot is not None else self.store.snapshot())["services"]
            return next((row["service_id"] for row in rows
                         if row["service_id"] == value and safe_service(row["service_id"])), None)
        except Exception:
            return None

    def record_event(self, context, status):
        # Local evidence failure cannot change an HTTP result or invoke control.
        try:
            outcome = context.get("outcome", "uncertain")
            if status is not None and status >= 400:
                outcome = "failed" if status >= 500 else "rejected"
            elif status is None:
                outcome = "uncertain"
            self.events.record(context["operation"], outcome, status,
                service_id=context.get("service_id"), action=context.get("action"))
        except Exception:
            self.events.delivery_failures += 1

    @staticmethod
    def control_event_result(event, result, execute):
        """Observation must not reject or reshape an existing control response."""
        try:
            if not execute:
                event["outcome"] = ("allowed" if result.get("allowed") is True else
                                    "blocked" if result.get("allowed") is False else "uncertain")
                return
            row = next((row for row in result.get("services", [])
                        if row.get("service_id") == event["service_id"]), {})
            observed = row.get("observed") or {}
            applied = (event["service_id"] is not None
                and result.get("outcome") == "completed"
                and observed.get("execution_scope") == "live"
                and ((event["action"] in {"start", "reconnect"}
                      and row.get("runtime_applied") is True
                      and observed.get("lifecycle") == "active"
                      and observed.get("current_admission") == "active")
                     or (event["action"] == "stop"
                         and observed.get("lifecycle") == "stopped"
                         and observed.get("current_admission") == "inactive")))
            event["outcome"] = "applied" if applied else "uncertain"
        except Exception:
            event["outcome"] = "uncertain"

    def session(self, request: web.Request) -> tuple[float, str] | None:
        # Cookies are shared across ports on a loopback host. Accept an explicit
        # header only; the browser keeps this capability in origin-scoped storage.
        token = request.headers.get(SESSION_HEADER, "")
        if self.admin is not None:
            return self.admin.session(token)
        digest = hashlib.sha256(token.encode()).hexdigest()
        session = self.sessions.get(digest)
        if session and session[0] > time.time():
            return session
        self.sessions.pop(digest, None)
        return None

    def session_expiry_by_digest(self, digest: str) -> float | None:
        """Canonical login expiry (epoch seconds) for a session DIGEST.

        None when the canonical store says revoked/expired/unknown —
        including external admin revokes, because the admin store is re-read
        from its persisted file. Digest-only: raw tokens are never consulted
        or retained here. This is the inventory review authority callback.
        """
        if self.admin is not None:
            try:
                row = self.admin.load()["sessions"].get(digest)
            except Exception:
                return None  # canonical store unreadable: fail closed
            if row and row["expires"] > time.time():
                return row["expires"]
            return None
        session = self.sessions.get(digest)
        if session and session[0] > time.time():
            return session[0]
        self.sessions.pop(digest, None)
        return None

    def provider_inventory(self):
        """Fresh INTERNAL static/hash records; never supplied by HTTP clients."""
        return ProfileInventory(
            VPNRegistry(regions_dir=self.state.profiles_path, dry_run=True),
            allow_managed_auth=True,
        ).snapshot()

    def inventory(self) -> list[dict]:
        # Fresh registry and fresh static evidence; never trusts cached live state.
        inventory = ProfileInventory(
            VPNRegistry(regions_dir=self.state.profiles_path, dry_run=True),
            allow_managed_auth=True,
        )
        # Metadata only: account availability must never gate inventory or Stop.
        configured = set()
        account_known = False
        try:
            metadata = self.accounts.snapshot()
            account_known = metadata["state"] in {"managed", "unconfigured"}
            configured = {
                row["endpoint_id"] for row in metadata["accounts"]
                if row["configured"] is True
            }
        except Exception:
            pass
        return [{
            "endpoint_id": record.endpoint_id,
            "region": record.region,
            "status": record.status,
            "connectivity": record.connectivity,
            "credential_requirement": record.credential_requirement,
            "account_state": (
                "configured" if record.endpoint_id in configured and account_known
                else "required" if account_known and record.credential_requirement == "managed_account"
                else "unknown"
            ),
            "reasons": list(record.reasons),
            "checked_at": record.checked_at.isoformat(),
        } for record in inventory.snapshot()]

    def service_status(self) -> dict:
        """Expose missing observations honestly, separately from desired intent."""
        snapshot = self.store.snapshot()
        projection = {
            "management": "available",
            "runtime_observation": "not_collected",
            "services": [{
                "service_id": service["service_id"],
                "port": service["port"],
                "desired_revision": service["desired_revision"],
                "recorded_applied_revision": service["recorded_applied_revision"],
                "configured_address": service["configured_address"],
                "availability": "unknown",
                "last_observation": None,
                "history": [],
                "incidents": [],
                "observation_coverage": "not_collected",
                "reason": "No runtime availability observations have been collected.",
            } for service in snapshot["services"]],
        }
        diagnostics = self.diagnostics
        if diagnostics is not None:
            try:
                if diagnostics._retention():
                    diagnostics._persist()
            except Exception:
                diagnostics.storage_state = "unavailable"
            for row, service in zip(projection["services"], snapshot["services"]):
                try:
                    row.update(diagnostics.snapshot(service, snapshot["revision"],
                        historical_only=diagnostics is not getattr(
                            getattr(self.control, "adapter", None), "diagnostics", None)))
                except Exception:
                    row["reason"] = "Runtime diagnostics unavailable; availability unknown."
            projection["runtime_observation"] = (
                "retained_passive_request_history"
                if any(row["history"] or row["incidents"] for row in projection["services"])
                else "not_collected")
        return projection


def create_app(state: BootstrapState, *, port: int = 8765, control_factory=None,
                runtime_log_source=None, runtime_log_backend=None,
                insecure_lan_address=None, insecure_lan_network=None,
                provider_setup_factory=None,
                container_relay: bool = False, container_first_setup: bool = False) -> web.Application:
    """Build management for the exact 127.0.0.1:port origin; CLI binds loopback.

    Loopback remains default. An explicit insecure LAN scope permits plaintext
    HTTP on one private address and client network; forwarded headers remain
    untrusted. This exception is not HTTPS or internet-management support.
    container_relay marks the Docker raw-relay transport, where every peer
    looks loopback. Fresh browser password setup then requires the explicit
    installer-supplied container_first_setup assertion (loopback-only host
    publication); it stays closed by default. The assertion is not a secret
    and never expires; configured instances keep normal password sign-in.
    control_factory is a trusted Python embedding hook, never a request option.
    runtime_log_source is a borrowed, explicitly attached source owned by the
    embedder. Management never changes its logging subscription or lifecycle.
    runtime_log_backend explicitly opts into application-owned source lifecycle;
    the embedder must supply an already configured canonical Loguru backend.
    """
    if runtime_log_source is not None and runtime_log_backend is not None:
        raise ValueError("Choose a borrowed source or an owned backend, not both.")
    if type(container_relay) is not bool or type(container_first_setup) is not bool:
        raise ValueError("Container transport flags must be true or false.")
    if container_first_setup and not container_relay:
        raise ValueError("Container first setup requires the container relay transport.")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError("Management port must be from 1 to 65535.")
    lan_address, lan_network = insecure_lan_scope(insecure_lan_address, insecure_lan_network)
    allowed_hosts = {f"127.0.0.1:{port}"}
    if lan_address:
        allowed_hosts.add(f"{lan_address}:{port}")
    owned_source = None
    if runtime_log_backend is not None:
        from nexus.observability.runtime_logs import RuntimeLogSource
        owned_source = RuntimeLogSource()
        runtime_log_source = owned_source
    manager = Management(state, port, control_factory, runtime_log_source=runtime_log_source)
    manager.provider_setup = (
        ProviderSetup(ProviderLibrary(), manager.accounts) if provider_setup_factory is None
        else provider_setup_factory(manager.accounts))
    if type(manager.provider_setup) is not ProviderSetup or manager.provider_setup.accounts is not manager.accounts:
        raise ValueError("Provider setup must use the canonical account authority.")
    if manager.provider_setup.acquisition is not None:
        # Mandatory backend roots cannot be omitted by an injected acquisition plan.
        manager.provider_setup.acquisition.protect_roots(
            ProviderLibrary().root, manager.provider_setup.library.root,
            state.directory, state.profiles_path)

    @web.middleware
    async def protect(request: web.Request, handler):
        event = None
        try:
            if request.remote is not None:
                peer = ipaddress.ip_address(request.remote)
                if not peer.is_loopback and (lan_network is None or peer not in lan_network):
                    raise web.HTTPForbidden(text="Remote management is not supported for this client.")
            if any(name in request.headers for name in ("Forwarded", "X-Forwarded-For", "X-Forwarded-Host", "X-Forwarded-Proto")):
                raise web.HTTPForbidden(text="Reverse-proxy management is not supported.")
            # Authority/capability headers must have one interpretation. get()
            # alone selects the first occurrence, including mixed-case repeats.
            if any(len(request.headers.getall(name, ())) > 1 for name in (
                "Host", "Origin", "Sec-Fetch-Site", SESSION_HEADER, "X-Nexus-CSRF",
            )):
                raise web.HTTPBadRequest(text="Repeated security headers are not accepted.")
            # No URL carries credentials; access logging is also disabled at CLI.
            if request.query_string:
                raise web.HTTPBadRequest(text="Query parameters are not accepted.")
            host = request.headers.get("Host")
            if host not in allowed_hosts:
                raise web.HTTPForbidden(text="Use the configured management address.")
            expected_origin = f"http://{host}"
            # Loopback origin is local authority, not an alternative LAN hostname.
            if (host == manager.host and request.remote is not None
                    and not ipaddress.ip_address(request.remote).is_loopback):
                raise web.HTTPForbidden(text="Use the configured LAN management address.")
            origin = request.headers.get("Origin")
            if origin is not None and origin != expected_origin:
                raise web.HTTPForbidden(text="Cross-origin access is not permitted.")
            if request.headers.get("Sec-Fetch-Site") not in (None, "same-origin", "none"):
                raise web.HTTPForbidden(text="Cross-site access is not permitted.")
            # Password-first fresh setup: a brand-new instance creates its
            # administrator password in the browser first-run screen with no
            # bootstrap token and no prior session. Admission is local-only:
            # never in LAN mode, and behind the container relay only with the
            # explicit installer local-owner assertion (loopback-only host
            # publication). Every shared gate above still applies: peer,
            # forwarded headers, repeats, query, exact Host/Origin and
            # Sec-Fetch-Site. Configured instances never reopen setup.
            fresh_setup = False
            if (request.method == "POST" and request.path == "/api/admin/initialise"
                    and manager.admin is None
                    and not AdminAuthentication(state.directory).configured):
                if lan_network is not None:
                    raise web.HTTPForbidden(text="First-run setup is not available on LAN HTTP.")
                if container_relay and not container_first_setup:
                    raise web.HTTPForbidden(text="Container first-run setup requires the installer local-owner assertion.")
                fresh_setup = True
            # ND-08 (spec Sec. 0.6, lines 79-85): /status is the mandated
            # login-free sanitized surface; explicit route addition with the
            # same posture as /health, never a silent surface change.
            public = (
                request.path in {"/", "/health", "/status", "/api/login", "/api/auth"}
                or request.path.removeprefix("/") in ASSETS
            )
            # Already-public status reads must not load private auth or retire
            # sessions. All shared admission above and non-GET gates stay intact.
            status_read = request.path == "/status" and request.method in {"GET", "HEAD"}
            session = None if status_read else manager.session(request)
            if not public and session is None and not fresh_setup:
                raise web.HTTPUnauthorized(text="Local login required.")
            if request.method not in {"GET", "HEAD"}:
                if origin != expected_origin:
                    raise web.HTTPForbidden(text="A same-origin browser request is required.")
                # CSRF stays mandatory for every mutation except the fresh
                # first-run claim admitted above, which has no session yet.
                if request.path != "/api/login" and not fresh_setup:
                    csrf = request.headers.get("X-Nexus-CSRF", "")
                    if session is None or not hmac.compare_digest(csrf, session[1]):
                        raise web.HTTPForbidden(text="Reload the page before saving.")
            # ND-05 routing-scope fence: refusal precedes the event ring and the
            # operation handlers; only fixed reason codes, never caller text.
            refusal = check_operation(
                request.method, request.path,
                request.headers.getall(ATTESTATION_HEADER, ()))
            if refusal is not None:
                raise web.HTTPForbidden(
                    text=json.dumps({"error": "Routing scope attestation is required.",
                                    "reason": refusal.reason}),
                    content_type="application/json",
                )
            # Only these real authenticated operation boundaries are instrumented.
            # No auth/CSRF failure, GET, export or arbitrary route enters the ring.
            operation = {
                ("POST", "/api/services"): "create",
                ("PUT", "/api/services"): "edit",
                ("POST", "/api/service-control/plan"): "plan",
                ("POST", "/api/service-control/action"): "action",
            }.get((request.method, request.path))
            if operation is not None:
                event = {"operation": operation}
                request["management_event"] = event
            response = await handler(request)
        except asyncio.CancelledError:
            if event is not None:
                manager.record_event(event, None)
            raise
        except web.HTTPException as exc:
            response = exc
        except ControlError as exc:
            response = web.json_response(
                {**exc.details, "error": exc.reason, "reason": exc.reason},
                status=exc.status,
            )
        except ProviderSetupError as exc:
            response = web.json_response({"error": exc.reason, "reason": exc.reason}, status=exc.status)
        except ProviderLibraryError:
            response = web.json_response({"error": "Provider library unavailable.",
                                         "reason": "provider_library_unavailable"}, status=503)
        except CatalogError:
            # CatalogError subclasses ValueError, so this must precede the
            # generic 400 clause below; fixed nonsecret reason only.
            response = web.json_response({"error": "Provider catalog unavailable.",
                                         "reason": "provider_catalog_unavailable"}, status=503)
        except ConsentError as exc:
            # Also a ValueError subclass: same ordering rule. Fixed nonsecret
            # reason only; never provider ids, URLs or caller text.
            response = web.json_response({"error": "Provider transport consent rejected.",
                                         "reason": exc.reason}, status=400)
        except IdentityConflict as exc:
            response = web.json_response({"error": str(exc), "reason": "service_identity_changed"}, status=409)
        except RevisionConflict as exc:
            response = web.json_response({"error": str(exc)}, status=409)
        except ConfigurationError as exc:
            response = web.json_response({"error": str(exc)}, status=400)
        except (ValueError, TypeError, KeyError):
            response = web.json_response({"error": "Invalid management request."}, status=400)
        except Exception:
            # Never echo raw exceptions, request bodies, paths or secret-bearing config.
            response = web.json_response({"error": "Management could not complete the operation."}, status=500)
        if event is not None:
            manager.record_event(event, response.status)
        response.headers.update({
            "Cache-Control": "no-store",
            "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self'; connect-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'",
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "Referrer-Policy": "no-referrer",
        })
        return response

    app = web.Application(middlewares=[protect], client_max_size=16 * 1024)

    async def document(request):
        if manager.provider_setup.durable or manager.provider_setup.acquisition is not None:
            raise web.HTTPServiceUnavailable(text="Durable binding is backend-only; truthful Settings presentation is not yet qualified.")
        return web.Response(body=(STATIC / "index.html").read_bytes(), content_type="text/html")

    async def asset(request):
        if manager.provider_setup.durable or manager.provider_setup.acquisition is not None:
            raise web.HTTPServiceUnavailable(text="Durable binding is backend-only; Settings assets are unavailable.")
        name = request.path.removeprefix("/")
        if name not in ASSETS:
            raise web.HTTPNotFound()
        return web.Response(
            body=(STATIC / name).read_bytes(),
            content_type=ASSETS[name],
        )

    async def health(request):
        return web.json_response({"management": "available"})

    async def status(request):
        """Login-free memory-only passive metadata; current health stays unknown."""
        observation = None
        try:
            diagnostics = manager.diagnostics
            observation = diagnostics.observation_view(
                wall=diagnostics.clock(), monotonic=diagnostics.monotonic())
        except Exception:
            pass  # No config/binding/history fallback, probes or private errors.
        payload = project_public_status(observation, dns_configured=None)
        # Content negotiation selects the representation only; both stay on the
        # one projected payload, so availability and privacy are identical.
        # Vary: Accept applies to both representations.
        if _accept_prefers_html(request.headers.get("Accept")):
            return web.Response(
                text=render_public_status_html(payload),
                content_type="text/html", charset="utf-8",
                headers={"Vary": "Accept"})
        return web.json_response(payload, headers={"Vary": "Accept"})

    async def login(request):
        if time.time() < manager.login_blocked_until:
            raise web.HTTPTooManyRequests(text="Wait one minute before trying local login again.")
        body = await _json(request)
        if manager.admin is not None:
            password = body.get("password")
            remember = body.get("remember", False)
            if type(remember) is not bool:
                raise web.HTTPBadRequest(text="Remember this device must be true or false.")
            valid_shape = (isinstance(password, str) and 8 <= len(password) <= 256
                           and not any(character in password for character in "\r\n\0"))
            if valid_shape:
                try:
                    valid_shape = len(password.encode("utf-8")) <= 1024
                except UnicodeError:
                    valid_shape = False
            if manager.password_checks.locked():
                raise web.HTTPTooManyRequests(text="Sign-in is busy. Try again shortly.")
            valid = False
            if valid_shape:
                await manager.password_checks.acquire()
                job = asyncio.create_task(asyncio.to_thread(manager.admin.verify, password))
                def finished(task):
                    # Cancelling a client cannot cancel an already-running scrypt.
                    # Keep its admission charged until that actual worker finishes.
                    manager.password_checks.release()
                    if not task.cancelled():
                        task.exception()
                job.add_done_callback(finished)
                valid = await asyncio.shield(job)
            if not valid:
                manager.login_failures += 1
                if manager.login_failures >= 5:
                    manager.login_blocked_until = time.time() + 60
                    manager.login_failures = 0
                raise web.HTTPUnauthorized(text="Incorrect administrator password.")
            manager.login_failures = 0
            raw, csrf = manager.admin.issue(remember)
            return web.json_response({"authenticated": True, "csrf": csrf, "session": raw})
        # Unconfigured instances have no credential to verify: first-run
        # setup creates the administrator password at /api/admin/initialise.
        # No bootstrap token is accepted, and legacy token files are never
        # read. The login rate bound guards the password verifier, which does
        # not exist yet, so this refusal is not charged to the counter.
        raise web.HTTPUnauthorized(text="Administrator password setup is required. Create it on the first-run screen.")

    async def session(request):
        # Sessions exist only after the administrator password is configured:
        # first-run setup creates it directly and returns its own session.
        return web.json_response({"authenticated": True, "csrf": manager.session(request)[1]})

    async def auth_mode(request):
        if manager.admin is not None:
            return web.json_response({"mode": "password", "remember_days": 30})
        return web.json_response({"mode": "setup", "remember_days": 0})

    async def initialise_admin(request):
        store = AdminAuthentication(state.directory)
        if manager.admin is not None or store.configured:
            raise web.HTTPConflict(text="Administrator setup is already complete. Sign in normally.")
        if manager.initialisation_job is not None and not manager.initialisation_job.done():
            raise web.HTTPConflict(text="Administrator setup is already in progress.")
        body = await _json(request)
        password, confirmation = body.get("password"), body.get("confirmation")
        remember = body.get("remember", False)
        if type(remember) is not bool:
            raise web.HTTPBadRequest(text="Remember this device must be true or false.")
        if (not isinstance(password, str) or not 8 <= len(password) <= 256
                or any(character in password for character in "\r\n\0")
                or password != confirmation):
            raise web.HTTPBadRequest(text="Enter and confirm an administrator password of 8–256 characters.")
        try:
            if len(password.encode("utf-8")) > 1024:
                raise ValueError()
        except (UnicodeError, ValueError):
            raise web.HTTPBadRequest(text="The administrator password is not valid.") from None
        if manager.password_checks.locked():
            raise web.HTTPTooManyRequests(text="Sign-in is busy. Try again shortly.")
        # Recheck after body parsing: another request may have started meanwhile.
        if manager.initialisation_job is not None and not manager.initialisation_job.done():
            raise web.HTTPConflict(text="Administrator setup is already in progress.")
        await manager.password_checks.acquire()
        caller = asyncio.current_task()
        cancelled = asyncio.Event()
        async def initialise():
            record = await asyncio.to_thread(store.prepare_password, password)
            transport = request.transport
            if (cancelled.is_set() or caller.cancelling()
                    or transport is None or transport.is_closing() is True):
                return None
            if store.configured:
                raise web.HTTPConflict(text="Administrator setup is already complete. Sign in normally.")
            # Fresh first-run setup has no prior session or CSRF to compare:
            # local admission (loopback peer posture, exact Host/Origin,
            # Sec-Fetch-Site, no forwarded headers, container local-owner
            # policy) was enforced by the middleware before this handler ran.
            # Commit is synchronous after the final cancellation check.
            # Promote authority first: uncertain writes can never restore tokens.
            manager.admin = store
            store._commit_password(record, create_only=True)
            manager.sessions.clear()
            # v3.1 §2.3 purge hook: admin initialisation invalidates all review
            # slots; live owners are never evicted.
            manager.inventory_review.purge_all()
            manager.provider_setup.cancel_owner("", others=True)
            if hasattr(manager, "history_recovery"):
                manager.history_recovery.cancel()
            raw, csrf = store.issue(remember)
            return {"authenticated": True, "csrf": csrf, "session": raw}
        job = asyncio.create_task(initialise())
        manager.initialisation_job = job
        def finished(task):
            manager.password_checks.release()
            if manager.initialisation_job is task:
                manager.initialisation_job = None
            if not task.cancelled():
                task.exception()
        job.add_done_callback(finished)
        try:
            result = await asyncio.shield(job)
        except asyncio.CancelledError:
            cancelled.set()
            raise
        if result is None:
            raise web.HTTPConflict(text="Administrator setup was cancelled before saving.")
        return web.json_response(result)

    async def logout(request):
        raw = request.headers.get(SESSION_HEADER, "")
        manager.provider_setup.cancel_owner(hashlib.sha256(raw.encode()).hexdigest())
        manager.accounts.cancel_reviews(hashlib.sha256(raw.encode()).hexdigest())
        # v3.1 §2.3 purge hook: logout revokes this session's review slot;
        # the orchestrator revokes by digest and purges invalid slots.
        manager.inventory_review.revoke(raw)
        if manager.admin is not None:
            manager.admin.revoke(raw)
        else:
            manager.sessions.pop(hashlib.sha256(raw.encode()).hexdigest(), None)
        if hasattr(manager, "history_recovery"):
            manager.history_recovery.cancel()
        return web.json_response({"authenticated": False})

    async def revoke_other_sessions(request):
        if manager.admin is None:
            raise web.HTTPBadRequest(text="Administrator password access is not configured.")
        revoked = manager.admin.revoke(request.headers.get(SESSION_HEADER, ""), others=True)
        manager.provider_setup.cancel_owner(
            hashlib.sha256(request.headers.get(SESSION_HEADER, "").encode()).hexdigest(), others=True)
        manager.accounts.cancel_reviews(
            hashlib.sha256(request.headers.get(SESSION_HEADER, "").encode()).hexdigest(), others=True)
        # v3.1 §2.3 purge hook: revoke-others revokes every other review slot.
        manager.inventory_review.revoke_others(request.headers.get(SESSION_HEADER, ""))
        return web.json_response({"revoked": revoked})

    async def provider_setup(request):
        owner = hashlib.sha256(request.headers.get(SESSION_HEADER, "").encode()).hexdigest()
        if request.method == "GET":
            return web.json_response(manager.provider_setup.snapshot(owner))
        body = await _json(request, strict_constants=True)
        operation = body.get("operation")
        fields = {"operation", "provider_id", "expected_revision"}
        if operation == "credentials":
            fields |= {"username", "password"}
        elif operation == "saved_credentials":
            fields |= {"expected_configuration_revision"}
        elif operation == "sample":
            fields |= {"consent"}
        elif operation not in {"complete", "cancel"}:
            raise ProviderSetupError("invalid_provider_operation", 400)
        if set(body) != fields:
            raise ProviderSetupError("invalid_provider_fields", 400)
        caller = asyncio.current_task()
        def authorized():
            fresh = manager.session(request)
            transport = request.transport
            return bool(fresh and hmac.compare_digest(request.headers.get("X-Nexus-CSRF", ""), fresh[1])
                        and not caller.cancelling() and transport is not None
                        and transport.is_closing() is not True)
        if not authorized():
            raise ProviderSetupError("provider_authorization_ended", 401)
        args = (owner, body["provider_id"], body["expected_revision"])
        if operation == "credentials":
            result = manager.provider_setup.stage(*args, body["username"], body["password"])
        elif operation == "saved_credentials":
            # No await under the store RLock: stage_saved rechecks all authority
            # after this control-lock wait and carries the original lookup CAS.
            async with manager.control.lock:
                result, staged = manager.provider_setup.stage_saved(
                    *args, body["expected_configuration_revision"], authorized=authorized)
            try:
                if not authorized():
                    raise ProviderSetupError("provider_authorization_ended", 401)
                return web.json_response(result)
            except asyncio.CancelledError:
                manager.provider_setup.discard_saved(owner, body["provider_id"], staged)
                raise
            except ProviderSetupError:
                manager.provider_setup.discard_saved(owner, body["provider_id"], staged)
                raise
            except Exception:
                manager.provider_setup.discard_saved(owner, body["provider_id"], staged)
                raise ProviderSetupError("provider_saved_account_unconfirmed", 503) from None
        elif operation == "sample":
            result = await manager.provider_setup.verify(*args, consent=body["consent"], authorized=authorized)
        elif operation == "complete":
            if manager.provider_setup.acquisition is not None:
                try:
                    result = await manager.provider_setup.acquire(
                        *args, authorized=authorized, lock=manager.control.lock)
                except asyncio.CancelledError:
                    manager.provider_setup.cancel_owner(owner)
                    raise
            elif manager.provider_setup.durable:
                try:
                    async with manager.control.lock:
                        # All draft/session/proof checks happen after the await.
                        result = manager.provider_setup.complete(
                            *args, authorized=authorized, inventory=manager.provider_inventory)
                except asyncio.CancelledError:
                    manager.provider_setup.cancel_owner(owner)
                    raise
            else:
                result = manager.provider_setup.complete(*args, authorized=authorized)
        else:
            result = manager.provider_setup.cancel(*args)
        if not authorized():
            if operation == "complete" and (manager.provider_setup.durable or manager.provider_setup.acquisition is not None):
                manager.provider_setup.completion_delivery_failed(owner, body["provider_id"])
                raise ProviderSetupError("provider_completion_unconfirmed", 503)
            raise ProviderSetupError("provider_authorization_ended", 401)
        try:
            return web.json_response(result)
        except Exception:
            if operation == "complete" and (manager.provider_setup.durable or manager.provider_setup.acquisition is not None):
                manager.provider_setup.completion_delivery_failed(owner, body["provider_id"])
                raise ProviderSetupError("provider_completion_unconfirmed", 503) from None
            raise

    async def provider_library(request):
        """Authenticated read seam: safe catalogue rows plus the library version."""
        library = manager.provider_setup.library
        rows = library.catalogue()  # Fully validates the index and every manifest.
        try:
            raw = (library.root / "index.json").read_bytes()
            if len(raw) > 64 * 1024:
                raise ValueError
            index = json.loads(raw)
            version = index["library_version"] if isinstance(index, dict) else None
        except (AttributeError, OSError, ValueError, KeyError, TypeError, ProviderLibraryError):
            raise ProviderLibraryError("collection_unavailable_or_changed") from None
        if not isinstance(version, str):
            raise ProviderLibraryError("collection_unavailable_or_changed")
        return web.json_response({"providers": rows, "library_version": version})

    async def provider_catalog(request):
        """Authenticated read seam: metadata-only service ledger.

        Bundled catalog.json only — no network, no .ovpn bytes. CatalogError
        propagates to the protect middleware, which maps it to the fixed 503
        provider_catalog_unavailable response.
        """
        value = load_provider_catalog(PROVIDER_CATALOG_ROOT)
        return web.json_response({"services": value["services"], "catalog_version": value["catalog_version"]})

    async def provider_custom_injection(request):
        """Authenticated + CSRF static pre-qualification of an operator .ovpn.

        Memory-only: the base64 profile is decoded, statically qualified
        against the bundled catalog entry and returned as a fixed metadata
        projection (digest, verdict, credential requirement/match, fixed
        reason). Nothing is persisted, transported or fetched; the response
        never echoes profile bytes, inline content or credentials. Refusals
        are fixed nonsecret reasons mapped to 400 by protect; a missing or
        changed catalog is the fixed 503 via CatalogError. This handler is
        deliberately placed outside the provider-transport consent region:
        the slice-3 purity scan over that region owns the consent handlers,
        and this route's no-echo contract is enforced by its own tests.
        """
        if request.headers.get("Content-Encoding", "identity").strip().lower() != "identity":
            raise ConsentError("content_encoding_not_supported")
        try:
            body = await _json(request.clone(client_max_size=MAX_CUSTOM_INJECTION_REQUEST),
                               strict_constants=True)
        except web.HTTPRequestEntityTooLarge:
            raise ConsentError("profile_too_large") from None
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType):
            raise ConsentError("invalid_request_body") from None
        if set(body) != {"provider_id", "profile"}:
            raise ConsentError("invalid_custom_injection_fields")
        provider_id = body["provider_id"]
        encoded = body["profile"]
        if type(provider_id) is not str or not provider_id or type(encoded) is not str:
            raise ConsentError("invalid_custom_injection_fields")
        value = load_provider_catalog(PROVIDER_CATALOG_ROOT)
        rows = {row["id"]: row for row in value["services"]}
        entry = rows.get(provider_id)
        if entry is None:
            raise ConsentError("unknown_provider")
        try:
            # validate=True rejects padding/whitespace/invalid characters;
            # binascii.Error subclasses ValueError.
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            raise ConsentError("invalid_base64") from None
        if len(content) > CUSTOM_INJECTION_PROFILE_LIMIT:
            raise ConsentError("profile_too_large")
        qualification = _qualify_custom_profile(entry, content)
        return web.json_response({
            "provider_id": qualification.provider_id,
            "catalog_version": value["catalog_version"],
            "sha256": qualification.sha256,
            "static_valid": qualification.static_valid,
            "credential_requirement": qualification.credential_requirement,
            "credential_type": qualification.credential_type,
            "credential_type_match": qualification.credential_type_match,
            "reason": qualification.reason,
        })

    async def provider_catalog_update(request):
        """Authenticated + CSRF evaluation of an operator-submitted candidate catalog.

        Evaluation only: the base64 candidate catalog.json is written to an
        ephemeral tempfile.TemporaryDirectory (the only filesystem write in
        this route; the directory is removed when the request ends) and
        evaluated through the slice-8 evaluate_catalog_update seam against
        the bundled catalog. Applying an update remains a custody act (a
        reviewed commit), never a runtime operation. The response never
        echoes candidate content (names, websites, notes, URLs or raw file
        bytes) - fixed report fields only. Refusals are fixed nonsecret
        ConsentError reasons mapped to 400 by protect; a broken bundled
        catalog propagates CatalogError to protect's fixed 503 (same as
        provider_catalog). This handler is deliberately placed outside the
        provider-transport consent region so the slice-3 purity scan contract
        is untouched.
        """
        if request.headers.get("Content-Encoding", "identity").strip().lower() != "identity":
            raise ConsentError("content_encoding_not_supported")
        try:
            body = await _json(request.clone(client_max_size=MAX_CATALOG_UPDATE_REQUEST),
                               strict_constants=True)
        except web.HTTPRequestEntityTooLarge:
            raise ConsentError("candidate_too_large") from None
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType):
            raise ConsentError("invalid_request_body") from None
        if set(body) != {"candidate"}:
            raise ConsentError("invalid_catalog_update_fields")
        encoded = body["candidate"]
        if type(encoded) is not str:
            raise ConsentError("invalid_catalog_update_fields")
        try:
            # validate=True rejects padding/whitespace/invalid characters;
            # binascii.Error subclasses ValueError.
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            raise ConsentError("invalid_base64") from None
        if len(content) > CATALOG_UPDATE_LIMIT:
            raise ConsentError("candidate_too_large")
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "catalog.json").write_bytes(content)
            report = evaluate_catalog_update(tmp)
        return web.json_response({
            "accepted": report.accepted,
            "current_version": report.current_version,
            "candidate_version": report.candidate_version,
            "added": list(report.added),
            "removed": list(report.removed),
            "changed": [{"service_id": item.service_id, "fields": list(item.fields)}
                        for item in report.changed],
            "distribution_changes": [{"service_id": item.service_id, "old": item.old,
                                      "new": item.new}
                                     for item in report.distribution_changes],
            "refusal_reason": report.refusal_reason,
        })

    async def provider_transport(request):
        """Authenticated read seam: provider transport wiring state (slice 3).

        Read-only: no network, no transport construction, no consent change.
        Reports whether a consent record exists for this process and the
        catalog-derived host allowlist; fetch stays disabled until separate
        authority. CatalogError propagates to protect (fixed 503).
        """
        consent = manager.provider_transport_consent
        hosts = []
        if consent is not None:
            # Fixed-503 gate: the strict catalog reader raises CatalogError
            # (mapped to 503 by protect) before the transport-side host
            # derivation, which would otherwise raise AcquisitionError.
            load_provider_catalog(PROVIDER_CATALOG_ROOT)
            hosts = sorted(_allowed_hosts_from_catalog(PROVIDER_CATALOG_ROOT))
        return web.json_response({
            "wired": True,
            "fetch_enabled": False,
            "consent": None if consent is None else {
                "operator_confirmed": True,
                "allowed_provider_ids": list(consent.allowed_provider_ids),
            },
            # With a recorded consent the host allowlist is read live from the
            # bundled catalog; a missing catalog is the fixed 503 via protect.
            # Without consent the seam reports an empty allowlist and never
            # touches the catalog.
            "allowed_hosts": hosts,
            "caps": {"profile_limit": PROFILE_LIMIT, "archive_limit": ARCHIVE_LIMIT},
        })

    async def provider_transport_consent(request):
        """Authenticated + CSRF consent record for the provider HTTP seam.

        Strict fixed-reason validation against the bundled catalog. On success
        constructs one HttpProviderTransport per allowed provider, each bound
        to its own catalog source URL, with the real aiohttp session factory
        (the factory is never called here — no fetch is performed or enabled)
        and stores consent plus the per-provider transports in memory for this
        process only. Nothing is persisted. Refusals are fixed nonsecret
        ConsentError reasons mapped to 400 by protect; a missing catalog is
        the fixed 503.
        """
        body = await _json(request, strict_constants=True)
        if set(body) != {"operator_confirmed", "allowed_provider_ids"}:
            raise ConsentError("invalid_consent_fields")
        if body["operator_confirmed"] is not True:
            raise ConsentError("operator_confirmation_required")
        ids = body["allowed_provider_ids"]
        if type(ids) is not list or not ids or len(ids) > 64:
            raise ConsentError("invalid_consent_fields")
        if any(type(pid) is not str or not pid for pid in ids) or len(set(ids)) != len(ids):
            raise ConsentError("invalid_consent_fields")
        value = load_provider_catalog(PROVIDER_CATALOG_ROOT)
        rows = {row["id"]: row for row in value["services"]}
        for pid in ids:
            row = rows.get(pid)
            if row is None:
                raise ConsentError("unknown_provider")
            source = row["ovpn"]["source"]
            if not source or not _consent_source_usable(source):
                raise ConsentError("provider_source_unavailable")
        consent = OperatorConsentV1(True, tuple(ids))
        # Per-provider artifact URL mapping (slice 4): one transport per
        # allowed provider, each bound to its OWN catalog source URL (the
        # loop above already refused any id whose source is empty or unusable).
        # Honest disclosure: these catalog ovpn.source values are official
        # page/directory pointers from the bundled catalog, NOT verified
        # direct artifact endpoints; direct-artifact verification is a
        # follow-on. This mapping replaces slice 3's single-placeholder
        # stand-in. Fetch remains disabled (fetch_enabled stays False), the
        # session factory is never called here, and nothing is persisted.
        manager.provider_transports = {
            pid: HttpProviderTransport(
                consent=consent, catalog_root=PROVIDER_CATALOG_ROOT,
                sample_url=rows[pid]["ovpn"]["source"],
                release_url=rows[pid]["ovpn"]["source"])
            for pid in ids
        }
        manager.provider_transport_consent = consent
        return web.json_response({
            "ok": True,
            "allowed_provider_ids": list(consent.allowed_provider_ids),
            "allowed_hosts": sorted(_allowed_hosts_from_catalog(PROVIDER_CATALOG_ROOT)),
            "caps": {"profile_limit": PROFILE_LIMIT, "archive_limit": ARCHIVE_LIMIT},
        })

    async def inventory(request):
        return web.json_response({"endpoints": manager.inventory(), "live_verification": "not_run"})

    async def inventory_baseline(request):
        """v3.1 §2.1/§2.2: capture with the settled expected-id CAS protocol."""
        caller = asyncio.current_task()
        try:
            body = await _json(request, strict_constants=True)
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType):
            raise ControlError(400, "invalid_inventory_baseline_fields") from None
        if set(body) != {"expected_baseline_id"}:
            raise ControlError(400, "invalid_inventory_baseline_fields")
        expected = body["expected_baseline_id"]
        if expected is not None and not (
            isinstance(expected, str) and len(expected) <= 64
            and expected.isascii() and expected
        ):
            raise ControlError(400, "inventory_baseline_id_invalid")

        def authority():
            # Session/CSRF recheck after the body await (a yield point).
            # Returns the canonical session tuple (expiry epoch, csrf).
            if caller is not None and caller.cancelling():
                raise asyncio.CancelledError
            fresh = manager.session(request)
            transport = request.transport
            if (caller is None or fresh is None
                    or not hmac.compare_digest(request.headers.get("X-Nexus-CSRF", ""), fresh[1])
                    or transport is None or transport.is_closing() is not False):
                raise web.HTTPUnauthorized(text="Local login required.")
            return fresh

        fresh = authority()
        token = request.headers[SESSION_HEADER]
        owner = hashlib.sha256(token.encode()).hexdigest()
        try:
            # The review slot inherits the ACTUAL canonical login expiry —
            # no independent TTL clock (D1).
            manager.inventory_review.ensure_slot(token, owner, expires_at=fresh[0])
            result = await manager.inventory_review.capture(
                token, expected, manager.state.profiles_path)
            try:
                authority()
            except web.HTTPUnauthorized:
                # Final authority failure (CSRF rotation / transport close)
                # AFTER publication: withdraw ONLY this publication using the
                # exact token+publication identity; a newer replacement is
                # preserved. The handler's own 401 propagates unchanged —
                # withdrawal corrects stored state; it is never delivery proof.
                manager.inventory_review.withdraw_if_exact(
                    token, result["baseline_id"])
                raise
            try:
                return web.json_response(result)
            except (TypeError, ValueError):
                # Final serialize failure: roll back ONLY the just-published
                # baseline; a newer baseline published meanwhile is preserved.
                manager.inventory_review.withdraw_if_exact(
                    token, result["baseline_id"])
                raise
        except SessionAuthorityLost:
            # Canonical authority lost mid-flight: canonical 401, never a
            # consumer reason code and never 409 baseline state (D1/D3).
            raise web.HTTPUnauthorized(text="Local login required.") from None
        except asyncio.CancelledError:
            raise
        finally:
            manager.inventory_review.release_slot(token, owner)

    async def inventory_changes(request):
        """v3.1 §2.1/§2.4/§6: immutable comparison/recheck before response."""
        caller = asyncio.current_task()
        try:
            body = await _json(request, strict_constants=True)
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType):
            raise ControlError(400, "invalid_inventory_changes_fields") from None
        if set(body) != {"baseline_id"}:
            raise ControlError(400, "invalid_inventory_changes_fields")
        baseline_id = body["baseline_id"]
        if not (isinstance(baseline_id, str) and len(baseline_id) <= 64
                and baseline_id.isascii() and baseline_id):
            raise ControlError(400, "inventory_baseline_id_invalid")

        def authority():
            # Returns the canonical session tuple (expiry epoch, csrf).
            if caller is not None and caller.cancelling():
                raise asyncio.CancelledError
            fresh = manager.session(request)
            transport = request.transport
            if (caller is None or fresh is None
                    or not hmac.compare_digest(request.headers.get("X-Nexus-CSRF", ""), fresh[1])
                    or transport is None or transport.is_closing() is not False):
                raise web.HTTPUnauthorized(text="Local login required.")
            return fresh

        fresh = authority()
        token = request.headers[SESSION_HEADER]
        owner = hashlib.sha256(token.encode()).hexdigest()
        try:
            # The review slot inherits the ACTUAL canonical login expiry —
            # no independent TTL clock (D1).
            manager.inventory_review.ensure_slot(token, owner, expires_at=fresh[0])
            result = await manager.inventory_review.changes(
                token, baseline_id, manager.state.profiles_path)
            authority()
            return web.json_response(result)
        except SessionAuthorityLost:
            # Canonical authority lost mid-flight: canonical 401, never a
            # consumer reason code and never 409 baseline state (D1).
            raise web.HTTPUnauthorized(text="Local login required.") from None
        except asyncio.CancelledError:
            raise
        finally:
            manager.inventory_review.release_slot(token, owner)

    async def upload_profile(request):
        # This route is reached only after authentication, origin and CSRF checks.
        # Other legacy routes retain the application's 16 KiB body limit.
        def response(outcome, reasons=(), profile=None, *, status=400):
            safe_profile = None if profile is None else {
                key: profile[key] for key in
                ("endpoint_id", "region", "status", "connectivity")
            }
            if safe_profile is not None and profile.get("credential_requirement") == "managed_account":
                safe_profile["credential_requirement"] = "managed_account"
            return web.json_response({
                "outcome": outcome, "reasons": list(reasons),
                "profile": safe_profile, "live_verification": "not_run",
                "runtime_applied": False,
            }, status=status)

        if request.headers.get("Content-Encoding", "identity").strip().lower() != "identity":
            return response("rejected", ("content_encoding_not_supported",))
        try:
            body = await _json(request.clone(client_max_size=MAX_PROFILE_REQUEST))
        except web.HTTPRequestEntityTooLarge:
            return response("rejected", ("profile_too_large",), status=413)
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType) as exc:
            return response("rejected", ("invalid_request_body",), status=exc.status)
        required = {"region", "filename", "content_base64"}
        if not required <= set(body) or set(body) - (required | {"credential_mode"}) or not all(
            isinstance(body[key], str) for key in ("region", "filename", "content_base64")
        ):
            return response("rejected", ("invalid_upload_fields",))
        if "credential_mode" in body and body["credential_mode"] != "managed":
            return response("rejected", ("invalid_upload_fields",))
        encoded = body["content_base64"]
        if len(encoded) > MAX_PROFILE_BASE64:
            return response("rejected", ("profile_too_large",), status=413)
        try:
            content = base64.b64decode(encoded, validate=True)
        except (ValueError, binascii.Error):
            return response("rejected", ("invalid_base64",))
        if len(content) > MAX_PROFILE_BYTES:
            return response("rejected", ("profile_too_large",), status=413)
        result = ProfileLibrary(
            state.profiles_path, allow_managed_auth="credential_mode" in body,
        ).import_profile(
            body["region"], body["filename"], content,
        )
        status = {"imported": 201, "conflict": 409, "validation_hold": 422, "rejected": 400}
        return response(
            result["outcome"], result["reasons"], result["profile"],
            status=status[result["outcome"]],
        )

    async def upload_profile_batch(request):
        # Same existing middleware authority; only this route gets the batch cap.
        def rejected(reason, status=400):
            return web.json_response({
                "outcome": "rejected", "reasons": [reason], "results": [],
                "live_verification": "not_run", "runtime_applied": False,
            }, status=status)

        if request.headers.get("Content-Encoding", "identity").strip().lower() != "identity":
            return rejected("content_encoding_not_supported")
        try:
            body = await _json(request.clone(client_max_size=MAX_BATCH_REQUEST), strict_constants=True)
        except web.HTTPRequestEntityTooLarge:
            return rejected("batch_too_large", 413)
        except (web.HTTPBadRequest, web.HTTPUnsupportedMediaType) as exc:
            return rejected("invalid_request_body", exc.status)
        try:
            result = import_profile_batch(state.profiles_path, body)
        except ProfileBatchError as exc:
            return rejected(str(exc), exc.status)
        return web.json_response(result)

    def identity_protocol(request):
        declared = request.headers.get("X-Nexus-Configuration-Protocol")
        if declared is not None and declared != IDENTITY_PROTOCOL:
            raise ConfigurationError("Unsupported configuration protocol.")
        return declared is not None

    async def configuration(request):
        return web.json_response(manager.store.management_snapshot()
            if identity_protocol(request) else manager.store.snapshot())

    async def advanced_pool_settings(request):
        if request.method == "GET":
            return web.json_response(manager.store.advanced_pool_snapshot())
        body = await _json(request, strict_constants=True)
        if (not {"expected_revision", "region"} <= set(body)
                or set(body) - {"expected_revision", "region", "main", "rotation_interval"}):
            raise ValueError
        async with manager.control.lock:
            result = manager.store.edit_advanced_pool_settings(**body)
        # Saving is desired-only; no store-local rollback capability on HTTP.
        return web.json_response(result["snapshot"])

    def account_metadata(snapshot):
        # Explicit projection: trusted credential loading is never an HTTP API.
        return {
            "configuration_revision": snapshot["configuration_revision"],
            "account_revision": snapshot["account_revision"],
            "accounts": [
                {"endpoint_id": row["endpoint_id"], "configured": row["configured"] is True}
                for row in snapshot["accounts"]
            ],
            "state": snapshot["state"],
            "live_verification": "not_run",
            "runtime_applied": False,
        }

    async def accounts(request):
        return web.json_response(account_metadata(manager.accounts.snapshot()))

    async def save_accounts(request):
        body = await _json(request)
        if set(body) != {"expected_revision", "endpoint_ids", "username", "password"}:
            raise ValueError
        members = body["endpoint_ids"]
        if (
            not isinstance(body["expected_revision"], str)
            or not isinstance(members, list) or not 1 <= len(members) <= 128
            or not all(isinstance(member, str) for member in members)
            or len(set(members)) != len(members)
        ):
            raise ConfigurationError("Select one to 128 unique explicit endpoints.")
        async with manager.control.lock:
            current = {record["endpoint_id"] for record in manager.inventory()}
            if any(member not in current for member in members):
                raise ConfigurationError("Selected account endpoints are missing. Refresh inventory before saving.")
            result = manager.accounts.save(**body)
        return web.json_response(account_metadata(result))

    async def account_review(request):
        caller = asyncio.current_task()
        operation = request.path.rsplit("/", 1)[-1]
        try:
            if request.headers.get("Content-Encoding", "identity") != "identity":
                raise web.HTTPUnsupportedMediaType(text="Compressed account reviews are not accepted.")
            body = await _json(request, strict_constants=True)
            fields = {
                "preview": {"expected_revision", "endpoint_ids"},
                "confirm": {"preview_token", "acknowledge", "username", "password"},
                "cancel": {"preview_token"},
            }[operation]
            if set(body) != fields or (operation != "preview"
                    and not manager.accounts.review_token_valid(body["preview_token"])):
                raise ValueError
        except (web.HTTPBadRequest, ValueError, TypeError, KeyError):
            raise ControlError(400, "invalid_account_review_fields") from None

        def authority():
            if caller is not None and caller.cancelling():
                raise asyncio.CancelledError
            fresh = manager.session(request)
            transport = request.transport
            if (caller is None or fresh is None
                    or not hmac.compare_digest(request.headers.get("X-Nexus-CSRF", ""), fresh[1])
                    or transport is None or transport.is_closing() is not False):
                raise web.HTTPUnauthorized(text="Local login required.")
            return (hashlib.sha256(request.headers[SESSION_HEADER].encode()).hexdigest(),
                    fresh[0], hashlib.sha256(fresh[1].encode()).hexdigest())

        session = authority()
        owner, accounts_owner = session[0], manager.accounts
        def authorized():
            if authority() != session:
                raise web.HTTPUnauthorized(text="Local login required.")
        def scope():
            if (manager.accounts is not accounts_owner or accounts_owner.store is not manager.store
                    or manager.control.store is not manager.store):
                raise ControlError(409, "account_review_changed")
            return (id(manager.state), accounts_owner.review_scope(
                manager.state.identity_path, manager.state.profiles_path))

        captured, invoked = None, False
        try:
            async with manager.control.lock:
                authorized()  # All subsequent store work is synchronous under its RLock.
                if operation == "preview":
                    result, captured = accounts_owner.preview_change(
                        owner, session, body["expected_revision"], body["endpoint_ids"],
                        inventory=manager.provider_inventory, scope=scope, authorized=authorized)
                elif operation == "confirm":
                    result = accounts_owner.confirm_change(
                        owner, session, body["preview_token"], body["acknowledge"],
                        body["username"], body["password"],
                        inventory=manager.provider_inventory, scope=scope, authorized=authorized)
                    invoked = True
                    result = {
                        "contract": "nexus.account-change-review/1", "outcome": "saved_desired_only",
                        "account_state": account_metadata(result),
                        "runtime_applied": False, "live_verification": "not_run",
                    }
                else:
                    result = accounts_owner.cancel_review(owner, session, body["preview_token"])
            response = web.json_response(result)
            authorized()
            if captured is not None:
                with accounts_owner.store._lock:
                    if accounts_owner._review is not captured:
                        raise ControlError(409, "account_review_changed")
                    accounts_owner._review_fresh(captured)
            return response
        except asyncio.CancelledError:
            if captured is not None:
                accounts_owner.discard_review(captured)
            raise
        except Exception as error:
            if captured is not None:
                accounts_owner.discard_review(captured)
            if invoked:
                raise ControlError(503, "account_change_unconfirmed") from None
            if isinstance(error, (ControlError, web.HTTPException)):
                raise
            raise ControlError(503, "account_review_unavailable") from None
        finally:
            body = None  # No review state retains the submitted credential pair.

    async def service_status(request):
        return web.json_response(manager.service_status())

    async def runtime_logs(request):
        # Authentication is enforced by protect before this read. No raw logger,
        # configuration, control, file or management-event access occurs here.
        if manager.runtime_log_source is not None:
            try:
                response = web.json_response(manager.runtime_log_source.snapshot(64))
                if request.path == "/api/runtime-logs/export":
                    response.headers["Content-Disposition"] = (
                        'attachment; filename="nexus-runtime-retry-logs.json"')
                return response
            except Exception:
                pass  # No exception text or failed-record logging.
        return web.json_response({
            "error": "Runtime log source unavailable.",
            "state": "unavailable",
            "coverage": "connection_executor_attempt_failure_only",
        }, status=503)

    async def runtime_log_query(request):
        caller = asyncio.current_task()
        try:
            if request.headers.get("Content-Encoding", "identity") != "identity":
                raise ValueError
            body = await _json(request, strict_constants=True)
            lower, upper = _log_query_request(body)
        except (web.HTTPBadRequest, ValueError, TypeError, KeyError):
            return web.json_response({"error": "Invalid runtime log query.",
                                      "reason": "invalid_runtime_log_query"}, status=400)

        def check_authority():
            if caller is not None and caller.cancelling():
                raise asyncio.CancelledError
            fresh = manager.session(request)
            transport = request.transport
            if (caller is None or fresh is None
                    or not hmac.compare_digest(request.headers.get("X-Nexus-CSRF", ""), fresh[1])
                    or transport is None or transport.is_closing() is not False):
                raise web.HTTPUnauthorized(text="Local login required.")

        def unavailable():
            return web.json_response({
                "error": "Runtime log source unavailable.", "state": "unavailable",
                "coverage": "connection_executor_attempt_failure_only",
            }, status=503)

        check_authority()
        from nexus.observability.runtime_logs import RuntimeLogSource
        source = manager.runtime_log_source
        success = False
        try:
            if type(source) is not RuntimeLogSource:
                response = unavailable()
            else:
                snapshot = source.snapshot(64)
                response = web.json_response(_log_query_result(snapshot, body, lower, upper))
                success = True
        except Exception:
            response = unavailable()
        # No await since the single source capture. These checks protect delivery,
        # not source lifecycle: same-source drift keeps the captured metadata.
        check_authority()
        if manager.runtime_log_source is not source:
            return unavailable()
        if success and body["export"]:
            response.headers["Content-Disposition"] = (
                'attachment; filename="nexus-runtime-retry-log-query.json"')
        return response

    async def events(request):
        try:
            filters = {}
            prefix = "x-nexus-events-"
            for name in request.headers:
                if name.lower().startswith(prefix):
                    key = name.lower()[len(prefix):]
                    if key in filters or len(request.headers.getall(name)) != 1:
                        raise EventRequestError
                    filters[key] = request.headers[name]
            # Reading retained evidence must not depend on current configuration.
            # Only a valid service filter needs fresh canonical membership.
            services = ()
            if "service" in filters:
                if set(filters) - manager.events.HEADERS or not safe_service(filters["service"]):
                    raise EventRequestError
                try:
                    services = {row["service_id"] for row in manager.store.snapshot()["services"]
                                if safe_service(row["service_id"])}
                except Exception:
                    raise web.HTTPServiceUnavailable(
                        text="Management event service filter context unavailable.") from None
            page = manager.events.page(filters, services=services)
        except EventRequestError:
            raise web.HTTPBadRequest(text="Invalid management event filters.") from None
        headers = {}
        if request.path == "/api/events/export":
            headers["Content-Disposition"] = 'attachment; filename="nexus-management-events.json"'
        return web.json_response(page, headers=headers)

    def recovery():
        if not hasattr(manager, "history_recovery"):
            manager.history_recovery = HistoryRecovery(state, manager.diagnostics, manager.store)
        return manager.history_recovery

    async def history_backup(request):
        if await _json(request) != {}:
            raise ValueError
        return web.json_response(recovery().backup(), headers={
            "Content-Disposition": 'attachment; filename="nexus-history.nxbak"'})

    async def history_preview(request):
        if request.headers.get("Content-Encoding", "identity").strip().lower() != "identity":
            raise web.HTTPUnsupportedMediaType(text="Compressed backups are not accepted.")
        body = await _json(request.clone(client_max_size=HistoryRecovery.MAX_TRANSFER + 1024))
        if set(body) != {"backup"}:
            raise ValueError
        operator = hashlib.sha256(request.headers[SESSION_HEADER].encode()).hexdigest()
        return web.json_response(recovery().preview(body["backup"], operator))

    async def history_confirm(request):
        body = await _json(request)
        if set(body) != {"preview_token"}:
            raise ValueError
        operator = hashlib.sha256(request.headers[SESSION_HEADER].encode()).hexdigest()
        return web.json_response(recovery().confirm(body["preview_token"], operator))

    async def history_cancel(request):
        if await _json(request) != {}:
            raise ValueError
        recovery().cancel()
        return web.json_response({"cancelled": True, "runtime_applied": False})

    async def history_archives(request):
        from .archive_custody import ArchiveCustody
        body = await _json(request)
        route = request.match_info["operation"]
        fields = {"list": set(), "export": {"archive_id"},
                  "preview": {"export_token", "saved_copy_confirmed"}, "confirm": {"preview_token"}}
        if route not in fields or set(body) != fields[route]:
            raise ValueError
        owner = recovery()
        if not hasattr(owner, "archive_custody"):
            owner.archive_custody = ArchiveCustody(owner)
        custody = owner.archive_custody
        operator = hashlib.sha256(request.headers[SESSION_HEADER].encode()).hexdigest()
        if route == "list":
            value = custody.inventory()
        elif route == "export":
            value = custody.export(body["archive_id"], operator)
        elif route == "preview":
            value = custody.preview(body["export_token"], operator, body["saved_copy_confirmed"])
        else:
            value = custody.confirm(body["preview_token"], operator)
        return web.json_response(value)

    async def service_control(request):
        return web.json_response(manager.control.snapshot())

    async def control_request(request, *, execute):
        body = await _json(request)
        required = {
            "service_id", "action", "expected_configuration_revision",
            "expected_control_revision",
        }
        allowed = required | ({"impact_token"} if execute else set())
        if not required <= set(body) or set(body) - allowed:
            raise ValueError
        if (
            not isinstance(body["service_id"], str)
            or not isinstance(body["action"], str)
            or body["action"] not in {"start", "stop", "reconnect"}
            or not isinstance(body["expected_configuration_revision"], str)
            or isinstance(body["expected_control_revision"], bool)
            or not isinstance(body["expected_control_revision"], int)
            or body["expected_control_revision"] < 0
            or ("impact_token" in body and not isinstance(body["impact_token"], str))
        ):
            raise ValueError
        event = request["management_event"]
        event["service_id"] = manager.event_service(body["service_id"])
        event["action"] = body["action"]
        operation = manager.control.act if execute else manager.control.plan
        result = await operation(**body)
        manager.control_event_result(event, result, execute)
        return web.json_response(result)

    async def plan_control(request):
        return await control_request(request, execute=False)

    async def act_control(request):
        return await control_request(request, execute=True)

    async def save_service(request):
        body = await _json(request)
        event = request["management_event"]
        event["service_id"] = manager.event_service(body.get("service_id"))
        fenced = identity_protocol(request)
        allowed = {"expected_revision", "service_id", "port", "endpoint_ids", "region"}
        if fenced:
            allowed.add("expected_incarnation")
            if "expected_incarnation" not in body:
                raise ConfigurationError("The declared protocol requires an original identity precondition.")
            if request.method == "POST":
                if body.pop("expected_incarnation") is not None:
                    raise ConfigurationError("A new service must explicitly request a new identity.")
            elif not manager.store.valid_incarnation(body["expected_incarnation"]):
                raise ConfigurationError("A valid original service incarnation is required.")
        if set(body) - allowed or not {"expected_revision", "service_id", "port", "endpoint_ids"} <= set(body):
            raise ValueError
        members = body["endpoint_ids"]
        if not isinstance(members, list) or not members or not all(isinstance(x, str) for x in members):
            raise ConfigurationError("Select at least one explicit endpoint.")
        async with manager.control.lock:
            current = {record["endpoint_id"]: record for record in manager.inventory()}
            if any(member not in current or current[member]["status"] != "static_valid" for member in members):
                raise ConfigurationError("Selected endpoints are missing or blocked. Refresh inventory before saving.")
            if int(body["port"]) == port:
                raise ConfigurationError("The management port cannot also be a service listener.")
            with manager.store._lock:
                if request.method == "POST":
                    result = manager.store.create_service(**body)
                else:
                    result = manager.store.edit_service(**body)
                projection = manager.store.management_snapshot() if fenced else result["snapshot"]
                event["service_id"] = manager.event_service(body["service_id"], result["snapshot"])
                event["outcome"] = "saved"
        # Browser does not expose store-local rollback capabilities in this slice.
        return web.json_response(projection)

    async def cleanup(application):
        await manager.control.shutdown()

    if owned_source is None:
        app.on_cleanup.append(cleanup)
    else:
        async def runtime_log_lifecycle(application):
            try:
                owned_source.attach(runtime_log_backend)
            except Exception:
                owned_source.close()
                raise
            try:
                yield
            finally:
                try:
                    await cleanup(application)
                finally:
                    owned_source.close()

        app.cleanup_ctx.append(runtime_log_lifecycle)
    app.router.add_get("/", document)
    for name in ASSETS:
        app.router.add_get(f"/{name}", asset)
    app.router.add_get("/health", health)
    app.router.add_get("/status", status)
    app.router.add_post("/api/login", login)
    app.router.add_post("/api/admin/initialise", initialise_admin)
    app.router.add_get("/api/auth", auth_mode)
    app.router.add_get("/api/session", session)
    app.router.add_post("/api/logout", logout)
    app.router.add_post("/api/sessions/revoke-others", revoke_other_sessions)
    app.router.add_get("/api/inventory", inventory)
    app.router.add_post("/api/inventory/baseline", inventory_baseline)
    app.router.add_post("/api/inventory/changes", inventory_changes)
    app.router.add_post("/api/profiles", upload_profile)
    app.router.add_post("/api/profiles/batch", upload_profile_batch)
    app.router.add_get("/api/configuration", configuration)
    app.router.add_get("/api/advanced/pool-settings", advanced_pool_settings)
    app.router.add_put("/api/advanced/pool-settings", advanced_pool_settings)
    app.router.add_get("/api/accounts", accounts)
    app.router.add_put("/api/accounts", save_accounts)
    app.router.add_post("/api/accounts/preview", account_review)
    app.router.add_post("/api/accounts/confirm", account_review)
    app.router.add_post("/api/accounts/cancel", account_review)
    app.router.add_get("/api/provider-setup", provider_setup)
    app.router.add_post("/api/provider-setup", provider_setup)
    app.router.add_get("/api/provider-library", provider_library)
    app.router.add_get("/api/provider-catalog", provider_catalog)
    app.router.add_get("/api/provider-transport", provider_transport)
    app.router.add_post("/api/provider-transport/consent", provider_transport_consent)
    app.router.add_post("/api/provider-custom-injection", provider_custom_injection)
    app.router.add_post("/api/provider-catalog-update", provider_catalog_update)
    app.router.add_get("/api/status", service_status)
    app.router.add_get("/api/runtime-logs", runtime_logs)
    app.router.add_get("/api/runtime-logs/export", runtime_logs)
    app.router.add_post("/api/runtime-logs/query", runtime_log_query)
    app.router.add_get("/api/events", events)
    app.router.add_get("/api/events/export", events)
    app.router.add_post("/api/history/backup", history_backup)
    app.router.add_post("/api/history/preview", history_preview)
    app.router.add_post("/api/history/confirm", history_confirm)
    app.router.add_post("/api/history/cancel", history_cancel)
    app.router.add_post("/api/history/archives/{operation:list|export|preview|confirm}", history_archives)
    app.router.add_get("/api/service-control", service_control)
    app.router.add_post("/api/service-control/plan", plan_control)
    app.router.add_post("/api/service-control/action", act_control)
    app.router.add_post("/api/services", save_service)
    app.router.add_put("/api/services", save_service)
    return app


async def _json(request: web.Request, *, strict_constants: bool = False) -> dict:
    if request.content_type != "application/json":
        raise web.HTTPUnsupportedMediaType(text="Use a JSON request body.")
    try:
        def unique_object(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate request field")
                result[key] = value
            return result
        def reject_constant(_value):
            raise ValueError("Invalid JSON constant")
        body = await request.json(loads=lambda text: json.loads(
            text, object_pairs_hook=unique_object,
            parse_constant=reject_constant if strict_constants else None))
    except (ValueError, UnicodeError):
        raise web.HTTPBadRequest(text="Invalid request body.") from None
    if not isinstance(body, dict):
        raise web.HTTPBadRequest(text="A request object is required.")
    return body


def main(argv: list[str] | None = None) -> int:
    """Console entry point; bootstrap owns startup and loopback-only binding."""
    from .bootstrap import main as bootstrap_main
    return bootstrap_main(argv)


if __name__ == "__main__":
    import sys
    sys.exit(main())
