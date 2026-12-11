"""Shared public-data admission, not runtime compatibility or live authority."""
import re
import shlex

from cryptography import x509


def public_profile(raw):
    """Conservative public-data gate, not an OpenVPN compatibility validator."""
    if not raw or len(raw) > 128 * 1024:
        raise ValueError("profile_size_rejected")
    text = raw.decode("utf-8")
    if "PRIVATE KEY" in text or "\0" in text:
        raise ValueError("private_material_rejected")
    block = None
    content = []
    seen = set()
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith(("#", ";")):
            continue
        if line in {"<ca>", "<crl-verify>"} and block is None:
            name = line[1:-1]
            if name in seen:
                raise ValueError("duplicate_public_block")
            block = name
            content = []
            seen.add(name)
            continue
        if block is not None and line == f"</{block}>":
            body = "\n".join(content).strip()
            marker = "CERTIFICATE" if block == "ca" else "X509 CRL"
            pieces = re.findall(
                rf"-----BEGIN {marker}-----.*?-----END {marker}-----", body, re.S)
            if not pieces or re.sub(r"\s+", "", body) != re.sub(r"\s+", "", "".join(pieces)):
                raise ValueError("invalid_public_block")
            for piece in pieces:
                try:
                    if block == "ca":
                        x509.load_pem_x509_certificate(piece.encode("ascii"))
                    else:
                        x509.load_pem_x509_crl(piece.encode("ascii"))
                except (ValueError, UnicodeError):
                    raise ValueError("invalid_public_certificate_or_crl") from None
            block = None
            continue
        if block is not None:
            if line.startswith("<"):
                raise ValueError("inline_material_rejected")
            content.append(line)
            continue
        if line.startswith("<"):
            raise ValueError("inline_material_rejected")
        option, *args = shlex.split(line)
        option = option.removeprefix("--")
        flags = {"client", "nobind", "persist-key", "persist-tun", "tls-client",
                 "disable-occ", "remote-random", "auth-nocache", "pull", "route-nopull",
                 "mute-replay-warnings", "auth-user-pass"}
        if option in flags and not args:
            continue
        if option == "dev" and args in (["tun"], ["tap"]):
            continue
        protocols = {"udp", "udp4", "udp6", "tcp-client", "tcp4-client", "tcp6-client"}
        if option == "proto" and len(args) == 1 and args[0] in protocols:
            continue
        if (option == "remote" and 1 <= len(args) <= 3
                and re.fullmatch(r"[A-Za-z0-9_.:-]+", args[0])
                and (len(args) < 2 or (args[1].isascii() and args[1].isdigit()
                                      and len(args[1]) <= 5 and 1 <= int(args[1]) <= 65535))
                and (len(args) < 3 or args[2] in protocols)):
            continue
        if option == "remote-cert-tls" and args == ["server"]:
            continue
        if option == "compress" and (not args or args in [
                ["stub"], ["stub-v2"], ["lzo"], ["lz4"], ["lz4-v2"]]):
            continue  # Data admission only, not runtime compression approval.
        if (option == "resolv-retry" and len(args) == 1
                and (args[0] == "infinite" or (args[0].isascii() and args[0].isdigit()
                                              and len(args[0]) <= 10))):
            continue
        if (option in {"port", "verb", "mute", "tun-mtu", "mssfix", "reneg-sec"}
                and len(args) == 1 and args[0].isascii() and args[0].isdigit()
                and len(args[0]) <= 10 and int(args[0]) <= 2147483647
                and (option != "port" or 1 <= int(args[0]) <= 65535)
                and (option != "verb" or int(args[0]) <= 11)):
            continue
        if option in {"tls-version-min", "tls-version-max"} and args in [
                ["1.0"], ["1.1"], ["1.2"], ["1.3"]]:
            continue
        ciphers = {"AES-128-CBC", "AES-192-CBC", "AES-256-CBC",
                   "AES-128-GCM", "AES-256-GCM", "CHACHA20-POLY1305"}
        if (option in {"cipher", "data-ciphers", "data-ciphers-fallback"}
                and len(args) == 1 and all(value.upper() in ciphers for value in args[0].split(":"))):
            continue
        if option == "auth" and len(args) == 1 and args[0].upper() in {"SHA1", "SHA256", "SHA384", "SHA512"}:
            continue
        raise ValueError("unreviewed_directive_or_arguments")
    if block is not None or "ca" not in seen:
        raise ValueError("inline_ca_required")
