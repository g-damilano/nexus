"""In-memory credentials store complying with the Nexus specification."""
from __future__ import annotations

from dataclasses import dataclass
from threading import RLock
from typing import Dict, Optional, Tuple


@dataclass(frozen=True)
class Credentials:
    username: str
    password: str


class CredentialsStore:
    """Simple in-memory credential store with an extensible interface."""

    def __init__(self, *, dry_run: bool = True) -> None:
        self._store: Dict[str, Credentials] = {}
        self._lock = RLock()
        self.dry_run = dry_run

    def set_dry_run(self, value: bool) -> None:
        self.dry_run = value

    def set_credentials(self, vpn_endpoint: str, username: str, password: str) -> None:
        with self._lock:
            self._store[vpn_endpoint] = Credentials(username=username, password=password)

    def get_credentials(self, vpn_endpoint: str) -> Optional[Tuple[str, str]]:
        with self._lock:
            creds = self._store.get(vpn_endpoint)
            if creds:
                return creds.username, creds.password

            # Fallback: allow prefix matches before any suffix metadata (e.g. "Region:ip")
            if ":" in vpn_endpoint:
                prefix = vpn_endpoint.split(":", 1)[0].strip()
                if prefix:
                    fallback = self._store.get(prefix)
                    if fallback:
                        return fallback.username, fallback.password

            # Fallback: wildcard entry shared across regions
            wildcard = self._store.get("*")
            if wildcard:
                return wildcard.username, wildcard.password

            return None

    def list_credentials(self) -> Dict[str, Credentials]:
        with self._lock:
            return dict(self._store)


default_credentials_store = CredentialsStore()
