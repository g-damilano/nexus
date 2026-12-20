"""Catalog-aware static pre-qualification of operator-supplied custom .ovpn bytes.

An operator-supplied profile is validated against a bundled catalog service
entry and statically pre-qualified as an injection candidate layered on top of
catalog defaults. This module is memory-only: no network, no execution, no
persistence, no logging. The result never carries file content, inline
certificate/key data or credentials - only a fixed metadata projection.

The directive whitelist and parse discipline are reused from
``nexus.utilities.profile_inventory`` (single source of truth: this module
imports the constants rather than copying them; ``nexus.providers`` imports
nothing from ``nexus.*`` today and ``profile_inventory`` imports nothing from
``nexus.providers``, so there is no cycle). ``static_valid`` means the profile
passed the bounded checks below, NOT OpenVPN/crypto compatibility, credential
availability, tunnel establishment, DNS or traffic verification.

Deliberate divergences from ``profile_inventory._parse``:

* There is no profile directory, so ``_FILES`` directives are validated for
  argument shape only; dependency files are never opened or resolved here.
* ``auth-user-pass`` is always permitted as bare managed-account syntax
  (the equivalent of ``allow_managed_auth=True``); credentials are supplied at
  runtime through the existing inject_credentials seam, never embedded.
* An inline ``<auth-user-pass>`` block is rejected with the fixed reason
  ``inline_credential_unsupported``. ``profile_inventory`` refuses it as
  ``unsupported_inline_syntax`` because ``_INLINE`` carries only the
  certificate-type names ``{ca, cert, key, tls-auth, tls-crypt}``; this module
  keeps that opaque treatment for those names and gives the credential block
  its own honest fixed reason. Every other inline tag outside ``_INLINE``
  stays ``unsupported_inline_syntax``.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import shlex
from typing import Literal

from nexus.utilities.profile_inventory import (
    _DANGEROUS, _FILES, _FLAGS, _INLINE, _NUMBERS, _TOKEN, _TOKENS,
)

# Matches nexus.providers.acquisition.PROFILE_LIMIT; defined locally by design
# (this module must not import acquisition).
PROFILE_LIMIT = 128 * 1024

# Closed credential-type mapping: the runtime requirement a catalog service
# entry implies for an injected profile.
_CREDENTIAL_REQUIREMENT = {
    "username_password": "managed_account",
    "service_credentials": "managed_account",
    "account_id": "none",
    "account_number": "none",
}


class CustomInjectionError(ValueError):
    """Fixed nonsecret custom-injection refusal.

    Reasons are a closed set of fixed strings; they never carry provider ids,
    profile content, inline certificate/key data, credentials or caller text.
    """


@dataclass(frozen=True, slots=True)
class CustomQualification:
    """Fixed metadata projection; never carries profile bytes or secrets."""

    provider_id: str
    sha256: str
    static_valid: bool
    credential_requirement: Literal["none", "managed_account"]
    credential_type: str
    credential_type_match: bool
    reason: str | None


def _parse(data: bytes) -> Literal["none", "managed_account"]:
    """Bounded static parse mirroring profile_inventory's directive discipline.

    Raises only fixed nonsecret CustomInjectionError reasons. Inline blocks
    are opaque: their content is never returned, echoed or logged.
    """
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise CustomInjectionError("unsupported_encoding") from None
    if any(ord(char) < 32 and char not in "\t\r\n" for char in text):
        raise CustomInjectionError("unsupported_control_character")
    block = None
    block_has_data = False
    seen: set[str] = set()
    for raw in text.split("\n"):
        line = raw.strip()
        if block is not None:
            if line == f"</{block}>":
                if not block_has_data:
                    raise CustomInjectionError("empty_inline_block")
                block = None
            elif line.startswith("<"):
                raise CustomInjectionError("unsupported_inline_syntax")
            else:
                block_has_data |= bool(line)
            continue
        if not line or line.startswith(("#", ";")):
            continue
        if not raw.isascii():
            raise CustomInjectionError("unsupported_directive_encoding")
        if line.startswith("<"):
            name = line[1:-1] if line.endswith(">") else ""
            if name == "auth-user-pass":
                # Literal embedded credentials are never accepted; the runtime
                # inject_credentials seam supplies them, never this file.
                raise CustomInjectionError("inline_credential_unsupported")
            if name not in _INLINE or name in seen:
                raise CustomInjectionError("unsupported_inline_syntax")
            seen.add(name)
            block, block_has_data = name, False
            continue
        # OpenVPN and shlex differ on escapes/continuations. Do not guess.
        if "\\" in line:
            raise CustomInjectionError("unsupported_escape_syntax")
        try:
            tokens = shlex.split(line, comments=False, posix=True)
        except ValueError:
            raise CustomInjectionError("unsupported_quoting") from None
        option, *args = tokens
        if option.startswith("--"):
            option = option[2:]
        if option in _DANGEROUS or option.startswith("management"):
            raise CustomInjectionError("unsafe_directive")
        if option in {"auth-user-pass", "askpass"}:
            if option != "auth-user-pass" or args:
                raise CustomInjectionError("unsupported_arguments")
            if option in seen:
                raise CustomInjectionError("duplicate_credential_directive")
            # Continue parsing: managed syntax cannot bypass later safety checks.
        elif option in _FILES:
            # Argument shape only: there is no profile directory here, so
            # dependency files are never opened or resolved in this slice.
            count_ok = len(args) == 1 or (
                option == "tls-auth" and len(args) == 2 and args[1] in {"0", "1"}
            )
            if not count_ok or option in seen:
                raise CustomInjectionError("unsupported_dependency_syntax")
        elif option in _FLAGS:
            if args:
                raise CustomInjectionError("unsupported_arguments")
        elif option == "dev":
            if args not in (["tun"], ["tap"]):
                raise CustomInjectionError("unsupported_device")
        elif option == "proto":
            if len(args) != 1 or args[0] not in {
                "udp", "udp4", "udp6", "tcp-client", "tcp4-client", "tcp6-client",
            }:
                raise CustomInjectionError("unsupported_protocol")
        elif option == "remote":
            if (
                not 1 <= len(args) <= 3 or not _TOKEN.fullmatch(args[0])
                or (len(args) > 1 and not _port(args[1]))
                or (len(args) == 3 and args[2] not in {"udp", "udp4", "udp6", "tcp-client"})
            ):
                raise CustomInjectionError("unsupported_remote")
        elif option in _TOKENS:
            if len(args) != 1 or not _TOKEN.fullmatch(args[0]):
                raise CustomInjectionError("unsupported_arguments")
        elif option in _NUMBERS:
            if (
                len(args) != 1 or not args[0].isascii() or not args[0].isdigit()
                or len(args[0]) > 10 or int(args[0]) > 2147483647
            ):
                raise CustomInjectionError("unsupported_arguments")
            if option == "port" and not _port(args[0]):
                raise CustomInjectionError("unsupported_arguments")
            if option == "verb" and int(args[0]) > 11:
                raise CustomInjectionError("unsupported_arguments")
        elif option in {"tls-version-min", "tls-version-max"}:
            if len(args) != 1 or args[0] not in {"1.0", "1.1", "1.2", "1.3"}:
                raise CustomInjectionError("unsupported_arguments")
        elif option == "resolv-retry":
            if len(args) != 1 or not (
                args[0] == "infinite" or (args[0].isascii() and args[0].isdigit())
            ):
                raise CustomInjectionError("unsupported_arguments")
        elif option == "remote-cert-tls":
            if args != ["server"]:
                raise CustomInjectionError("unsupported_arguments")
        elif option == "key-direction":
            if args not in (["0"], ["1"]):
                raise CustomInjectionError("unsupported_arguments")
        else:
            raise CustomInjectionError("unsupported_directive")
        seen.add(option)
    if block is not None:
        raise CustomInjectionError("unterminated_inline_block")
    if not {"client", "dev", "remote", "ca"} <= seen:
        raise CustomInjectionError("required_client_directive_missing")
    if ("cert" in seen) != ("key" in seen):
        raise CustomInjectionError("certificate_key_pair_incomplete")
    return "managed_account" if "auth-user-pass" in seen else "none"


def _port(value: str) -> bool:
    return value.isascii() and value.isdigit() and len(value) <= 5 and 1 <= int(value) <= 65535


def qualify_custom_profile(entry: dict, data: bytes) -> CustomQualification:
    """Statically qualify operator-supplied ``data`` against catalog ``entry``.

    ``entry`` is one validated catalog service row (id, credential_type, ...).
    The result is a fixed metadata projection: the profile digest, the static
    verdict, the runtime credential requirement implied by the profile and by
    the catalog entry, whether the two agree, and a fixed reason (None when
    fully valid). Profile bytes, inline certificate/key content and credentials
    never appear in the result and are never logged.
    """
    provider_id = entry["id"]
    credential_type = entry["credential_type"]
    mapped = _CREDENTIAL_REQUIREMENT[credential_type]
    digest = sha256(data).hexdigest()
    if len(data) > PROFILE_LIMIT:
        return CustomQualification(
            provider_id, digest, False, "none", credential_type, False,
            "profile_too_large",
        )
    try:
        requirement = _parse(data)
    except CustomInjectionError as exc:
        return CustomQualification(
            provider_id, digest, False, "none", credential_type, False, str(exc),
        )
    match = requirement == mapped
    return CustomQualification(
        provider_id, digest, True, requirement, credential_type, match,
        None if match else "credential_type_mismatch",
    )