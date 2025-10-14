# utils/credentials_store.py
import os
from pathlib import Path

CREDENTIALS_DIR = Path(__file__).parent / "credentials"
CREDENTIALS_DIR.mkdir(exist_ok=True)

def write_credentials(vpn_id: str, username: str, password: str) -> str:
    """
    Write VPN credentials to a file (0600) and return the path.
    """
    cred_file = CREDENTIALS_DIR / f"{vpn_id}.auth"
    with open(cred_file, "w") as f:
        f.write(f"{username}\n{password}\n")
    os.chmod(cred_file, 0o600)
    return str(cred_file)
