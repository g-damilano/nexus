"""CLI helpers for generating keys and encrypting credentials."""
from __future__ import annotations

import argparse
import sys

from nexus.utilities.secrets import encrypt_secret, generate_key


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Nexus secret management helpers")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("generate-key", help="Generate a new Fernet key")

    encrypt_parser = sub.add_parser("encrypt", help="Encrypt a secret using a Fernet key")
    encrypt_parser.add_argument("key", help="Fernet key (base64) or path to a file containing it")
    encrypt_parser.add_argument("secret", help="Secret value to encrypt")

    return parser


def _load_key(value: str) -> str:
    try:
        path = open(value, "r", encoding="utf-8")
    except OSError:
        return value
    with path:
        return path.read().strip()


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.command == "generate-key":
        print(generate_key())
        return 0

    if args.command == "encrypt":
        key = _load_key(args.key)
        print(encrypt_secret(args.secret, key))
        return 0

    parser.error("unknown command")
    return 1


if __name__ == "__main__":
    sys.exit(main())

