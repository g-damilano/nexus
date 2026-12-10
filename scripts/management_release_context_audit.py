"""Pure S1 release build-context audit declaration and read-only evaluator.

L27 obligations map §3 item S1 (ND-03 support): compare docker/management.Dockerfile
COPY inputs and docker/management.Dockerfile.dockerignore against a fixture
inventory of user config/secrets/regions/logs. Pure text parsing of the two files
plus fixture evaluation: this module never runs docker, never inspects a host,
never opens a socket, never echoes secret values, and claims no build, image or
release authority. Fixture-only conflict/unknown output: unknown never becomes
OK, malformed input fails closed. Image-level docker build/run qualification and
all live gates stay out of scope (§4 HOLD). Collectors/inventory providers are
thin and injectable; the module itself performs no collection.
"""
from __future__ import annotations

CONTRACT = "nexus.management-release-context-audit/1"

# Fixture inventory domains (S1): user config, secrets, regions, logs.
FIXTURE_DOMAINS = ("user_config", "secrets", "regions", "logs")

AUDIT_DOMAINS = ("copy_inputs_allowlisted", "fixture_inventory_screened", "cmd_exec_form")


def parse_dockerfile(text):
    """Extract COPY sources and the exec-form ENTRYPOINT/CMD bodies from Dockerfile text.

    Returns {"copy_sources": [...], "entrypoint": str|None, "cmd": str|None}, or
    None when the input is not text (fail closed). Line continuations are joined;
    COPY flags (--chown=..., --from=...) are stripped; the final token of a COPY
    is the destination. ENTRYPOINT/CMD values are kept verbatim (exec-form only).
    """
    if not isinstance(text, str):
        return None
    # Join line continuations.
    logical_lines: list[str] = []
    buf = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.endswith("\\"):
            buf += line[:-1] + " "
            continue
        logical_lines.append(buf + line)
        buf = ""
    if buf:
        logical_lines.append(buf)

    copy_sources: list[str] = []
    entrypoint = None
    cmd = None
    for line in logical_lines:
        keyword, _, rest = line.partition(" ")
        keyword = keyword.upper()
        if keyword == "COPY":
            tokens = [t for t in rest.split() if not t.startswith("--")]
            if len(tokens) >= 2:
                copy_sources.extend(tokens[:-1])
        elif keyword == "ENTRYPOINT" and rest.strip().startswith("["):
            entrypoint = rest.strip()
        elif keyword == "CMD" and rest.strip().startswith("["):
            cmd = rest.strip()
    return {"copy_sources": copy_sources, "entrypoint": entrypoint, "cmd": cmd}


def parse_dockerignore(text):
    """Classify dockerignore text as allowlist (bare ** exclude-all plus ! re-includes)
    or blocklist style, keeping patterns verbatim.

    Returns {"allowlist": bool, "exclude_all": bool, "patterns": [...]}, or None
    when the input is not text (fail closed).
    """
    if not isinstance(text, str):
        return None
    patterns: list[str] = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        patterns.append(line)
    exclude_all = "**" in patterns
    has_reinclude = any(p.startswith("!") for p in patterns)
    allowlist = exclude_all and has_reinclude
    return {"allowlist": allowlist, "exclude_all": exclude_all, "patterns": patterns}


def _glob_to_regex(pattern: str) -> str:
    """Translate a dockerignore pattern to a conservative anchored regex.

    '*' matches within one path segment; '**' matches across segments; '?' matches
    one non-separator character. Trailing '/' patterns cover the directory tree.
    """
    out = []
    i = 0
    n = len(pattern)
    while i < n:
        ch = pattern[i]
        if ch == "*":
            if pattern[i + 1 : i + 2] == "*":
                out.append(".*")
                i += 2
                # Collapse a '**/' prefix so it also matches zero directories.
                if pattern[i : i + 1] == "/":
                    out.append("/")
                    i += 1
                    if out[-2:] == ["/", "/"]:
                        out.pop()
                continue
            out.append("[^/]*")
        elif ch == "?":
            out.append("[^/]")
        else:
            out.append("\\" + ch if ch in ".+^$()[]{}|\\" else ch)
        i += 1
    return "^" + "".join(out) + "$"


def _pattern_matches(pattern: str, path: str) -> bool:
    """Return True when the dockerignore pattern matches the context-relative path."""
    import re

    pat = pattern.lstrip("!")
    negated = pattern.startswith("!")
    if pat.endswith("/"):
        # Directory pattern: covers the directory itself and everything under it.
        base = pat[:-1]
        return bool(_compile(base).match(path)) or path.startswith(base + "/")
    return bool(_compile(pat).match(path))


_COMPILED: dict[str, "re.Pattern"] = {}


def _compile(regex_source: str):
    import re

    compiled = _COMPILED.get(regex_source)
    if compiled is None:
        compiled = re.compile(_glob_to_regex(regex_source))
        _COMPILED[regex_source] = compiled
    return compiled


def _included(ignore, path: str) -> bool:
    """Whether a context-relative path would enter the build context.

    Allowlist style: included only when a '!' re-include pattern matches.
    Blocklist style: included unless an exclusion pattern matches.
    """
    if ignore["allowlist"]:
        return any(
            p.startswith("!") and _pattern_matches(p, path) for p in ignore["patterns"]
        )
    return not any(
        not p.startswith("!") and _pattern_matches(p, path) for p in ignore["patterns"]
    )


def _covers_source(ignore, source: str) -> bool:
    """Whether any pattern covers a COPY source (the source itself or its tree)."""
    src = source.rstrip("/") or source
    if ignore["allowlist"]:
        for p in ignore["patterns"]:
            if not p.startswith("!"):
                continue
            pat = p.lstrip("!").rstrip("/")
            if pat == src or pat == source or source.startswith(pat + "/"):
                return True
        return False
    # Blocklist: a source is usable when not excluded.
    return not _included(ignore, source)


def _cmd_tokens(cmd):
    """Split an exec-form CMD body into argument tokens, or None if unparseable."""
    import json

    body = cmd.strip()
    if not (body.startswith("[") and body.endswith("]")):
        return None
    try:
        tokens = json.loads(body)
    except ValueError:
        return None
    if not isinstance(tokens, list) or not all(isinstance(t, str) for t in tokens):
        return None
    return tokens


def audit_release_context(dockerfile_text, dockerignore_text, inventory):
    """Evaluate the management release build context purely; fail closed.

    dockerfile_text/dockerignore_text: raw file text (None/malformed -> BLOCKED).
    inventory: list of {"path": str, "domain": str in FIXTURE_DOMAINS}; malformed
    entries or unknown domains -> UNKNOWN (never silently dropped).

    Per-domain statuses: OK / CONFLICT / UNKNOWN. Any conflict yields
    CONFLICT/release_context_conflicts_found; otherwise any unknown yields
    UNKNOWN/insufficient_context_input; otherwise PASS_SCOPED/
    build_context_audit_passed_scoped. No result ever grants build, image or
    release authority; fixture evidence never qualifies the image-level
    docker build/run gate (§4 HOLD).
    """
    result = {
        "contract": CONTRACT,
        "outcome": "BLOCKED",
        "code": "invalid_audit_input",
        "build_authorized": False,
        "image_qualified": False,
        "release_authorized": False,
        "daemon_inspection_authorized": False,
        "domains": {d: "UNKNOWN" for d in AUDIT_DOMAINS},
        "conflicts": [],
        "unknowns": [],
    }
    if not isinstance(dockerfile_text, str) or not isinstance(dockerignore_text, str):
        return result
    if not isinstance(inventory, list):
        return result

    parsed = parse_dockerfile(dockerfile_text)
    ignore = parse_dockerignore(dockerignore_text)
    if parsed is None or ignore is None:
        return result

    domains = dict(result["domains"])
    conflicts: list[str] = []
    unknowns: list[str] = []

    # Domain 1: COPY inputs must be usable under the dockerignore semantics.
    if not parsed["copy_sources"]:
        domains["copy_inputs_allowlisted"] = "UNKNOWN"
        unknowns.append("copy_inputs_no_copy_instruction")
    elif ignore["allowlist"]:
        if not ignore["exclude_all"] or not any(p.startswith("!") for p in ignore["patterns"]):
            domains["copy_inputs_allowlisted"] = "CONFLICT"
            conflicts.append("allowlist_missing_exclude_all")
        else:
            uncovered = [s for s in parsed["copy_sources"] if not _covers_source(ignore, s)]
            if uncovered:
                domains["copy_inputs_allowlisted"] = "CONFLICT"
                conflicts.append("copy_source_not_covered_by_allowlist")
            else:
                domains["copy_inputs_allowlisted"] = "OK"
    else:
        # Blocklist: only 'COPY .' whole-tree sources are auditable here; a
        # blocklist cannot prove per-domain exclusion, so coverage stays UNKNOWN.
        domains["copy_inputs_allowlisted"] = "UNKNOWN"
        unknowns.append("blocklist_coverage_unprovable_from_text")

    # Domain 2: fixture inventory screening (conflict/unknown only).
    screened_ok = True
    malformed = False
    for entry in inventory:
        if not isinstance(entry, dict):
            malformed = True
            continue
        path, domain = entry.get("path"), entry.get("domain")
        if not isinstance(path, str) or not path or domain not in FIXTURE_DOMAINS:
            malformed = True
            continue
        if _included(ignore, path):
            screened_ok = False
            conflicts.append(f"fixture_{domain}_in_build_context")
    if malformed:
        domains["fixture_inventory_screened"] = "UNKNOWN"
        unknowns.append("malformed_inventory_entry")
    elif not screened_ok:
        domains["fixture_inventory_screened"] = "CONFLICT"
    else:
        domains["fixture_inventory_screened"] = "OK"

    # Domain 3: exec-form CMD; pytest default is the historical L20 gap class.
    if parsed["cmd"] is None:
        domains["cmd_exec_form"] = "UNKNOWN"
        unknowns.append("cmd_not_exec_form_or_absent")
    else:
        tokens = _cmd_tokens(parsed["cmd"])
        if tokens is None:
            domains["cmd_exec_form"] = "UNKNOWN"
            unknowns.append("cmd_unparseable")
        elif any(t == "pytest" or t.endswith("/pytest") for t in tokens):
            domains["cmd_exec_form"] = "CONFLICT"
            conflicts.append("cmd_runs_pytest")
        else:
            domains["cmd_exec_form"] = "OK"

    if conflicts:
        return dict(
            result, outcome="CONFLICT", code="release_context_conflicts_found",
            domains=domains, conflicts=sorted(set(conflicts)),
        )
    if unknowns:
        return dict(
            result, outcome="UNKNOWN", code="insufficient_context_input",
            domains=domains, unknowns=sorted(set(unknowns)),
        )
    return dict(result, outcome="PASS_SCOPED", code="build_context_audit_passed_scoped",
                domains=domains)