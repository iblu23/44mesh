"""runtime/crawler/infrastructure/ssl_cert.py
SSL certificate inspection (lazy ssl import).

System 38: Web Crawl Engine
"""

from __future__ import annotations

import socket
import ssl
from typing import Any, Dict, Optional


class SSLCertificate(dict):
    """A dict-subclass representing a peer's SSL certificate.

    Adapts crawl4ai's SSLCertificate: dict-of-attrs plus accessor
    properties for the common fields. `from_url` does a one-shot TLS
    handshake to pull the cert without sending HTTP.
    """

    def __init__(self, cert_info: Dict[str, Any]) -> None:
        super().__init__()
        for k, v in cert_info.items():
            self[k] = self._decode(v)

    @staticmethod
    def _decode(data: Any) -> Any:
        if isinstance(data, bytes):
            try:
                return data.decode("utf-8", errors="replace")
            except Exception:
                return data.decode("latin-1", errors="replace")
        if isinstance(data, dict):
            return {k: SSLCertificate._decode(v) for k, v in data.items()}
        if isinstance(data, list):
            return [SSLCertificate._decode(v) for v in data]
        return data

    @classmethod
    def from_url(cls, url: str, timeout: int = 10) -> Optional["SSLCertificate"]:
        from urllib.parse import urlparse

        parsed = urlparse(url)
        host = parsed.hostname
        if not host:
            return None
        port = parsed.port or 443
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        try:
            with socket.create_connection((host, port), timeout=timeout) as sock:
                with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                    cert = ssock.getpeercert(True)
                    if not cert:
                        return None
                    parsed_dict = ssl.DER_cert_to_PEM_cert(cert)
                    return cls({"pem": parsed_dict, "host": host, "port": port})
        except Exception:
            return None

    @property
    def issuer(self) -> Dict[str, str]:
        return dict(self.get("issuer", {}))

    @property
    def subject(self) -> Dict[str, str]:
        return dict(self.get("subject", {}))

    @property
    def valid_from(self) -> str:
        return str(self.get("notBefore", ""))

    @property
    def valid_until(self) -> str:
        return str(self.get("notAfter", ""))

    @property
    def fingerprint(self) -> str:
        return str(self.get("fingerprint", ""))

    def to_json(self, filepath: Optional[str] = None) -> Optional[str]:
        import json
        text = json.dumps(self, default=str)
        if filepath:
            with open(filepath, "w") as f:
                f.write(text)
            return None
        return text
