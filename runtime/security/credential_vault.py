"""
runtime/security/credential_vault.py
Machine-bound API key encryption using hardware ID.
Adapted from HacxGPT-CLI's utils/security.py — System 8 upgrade.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import sys
import subprocess
from pathlib import Path
from typing import Dict, Optional

try:
    from cryptography.fernet import Fernet
    HAS_CRYPTOGRAPHY = True
except ImportError:
    HAS_CRYPTOGRAPHY = False


_CREDENTIALS_DIR = Path(os.path.expanduser("~")) / ".31mesh"
_CREDENTIALS_FILE = _CREDENTIALS_DIR / "credentials"
_cached_key: Optional[bytes] = None


class CredentialVault:
    @staticmethod
    def _get_machine_id() -> str:
        try:
            if sys.platform == "win32":
                cmd = "wmic csproduct get uuid"
                uuid = subprocess.check_output(cmd, shell=True).decode().split("\n")[1].strip()
                if uuid: return uuid
            elif sys.platform == "darwin":
                cmd = "ioreg -rd1 -c IOPlatformExpertDevice | grep -E '(IOPlatformUUID)'"
                uuid = subprocess.check_output(cmd, shell=True).decode().split('"')[-2]
                if uuid: return uuid
            else:
                if os.path.exists("/etc/machine-id"):
                    with open("/etc/machine-id") as f:
                        return f.read().strip()
                if os.path.exists("/var/lib/dbus/machine-id"):
                    with open("/var/lib/dbus/machine-id") as f:
                        return f.read().strip()
        except Exception:
            pass
        import uuid
        return str(uuid.uuid4())

    @classmethod
    def _get_fernet_key(cls) -> bytes:
        global _cached_key
        if _cached_key:
            return _cached_key
        mid = cls._get_machine_id()
        kh = hashlib.sha256(mid.encode()).digest()
        _cached_key = base64.urlsafe_b64encode(kh)
        return _cached_key

    @classmethod
    def encrypt(cls, data: str) -> str:
        if not data or not HAS_CRYPTOGRAPHY:
            return data
        try:
            f = Fernet(cls._get_fernet_key())
            return f.encrypt(data.encode()).decode()
        except Exception:
            return data

    @classmethod
    def decrypt(cls, encrypted_data: str) -> str:
        if not encrypted_data or not HAS_CRYPTOGRAPHY:
            return encrypted_data
        if not encrypted_data.startswith("gAAAA"):
            return encrypted_data
        try:
            f = Fernet(cls._get_fernet_key())
            return f.decrypt(encrypted_data.encode()).decode()
        except Exception:
            return encrypted_data

    @classmethod
    def store_key(cls, key_var: str, api_key: str):
        _CREDENTIALS_DIR.mkdir(parents=True, exist_ok=True)
        creds = cls._load_all()
        creds[key_var] = cls.encrypt(api_key)
        _CREDENTIALS_FILE.write_text(json.dumps(creds, indent=2))
        _CREDENTIALS_FILE.chmod(0o600)

    @classmethod
    def get_key(cls, key_var: str) -> str:
        creds = cls._load_all()
        encrypted = creds.get(key_var, "")
        if encrypted:
            return cls.decrypt(encrypted)
        return os.getenv(key_var, "")

    @classmethod
    def _load_all(cls) -> Dict[str, str]:
        if _CREDENTIALS_FILE.exists():
            try:
                return json.loads(_CREDENTIALS_FILE.read_text())
            except (json.JSONDecodeError, ValueError):
                return {}
        return {}

    @classmethod
    def has_key(cls, key_var: str) -> bool:
        return bool(cls.get_key(key_var))
