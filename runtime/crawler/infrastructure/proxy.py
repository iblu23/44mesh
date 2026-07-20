"""runtime/crawler/infrastructure/proxy.py
Proxy configuration and round-robin rotation.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import itertools
import os
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


@dataclass
class ProxyConfig:
    """A single proxy endpoint with optional auth."""

    server: str
    username: Optional[str] = None
    password: Optional[str] = None
    scheme: str = "http"

    def __post_init__(self) -> None:
        if "://" not in self.server:
            self.server = f"{self.scheme}://{self.server}"
        parsed = urlparse(self.server)
        if parsed.scheme:
            self.scheme = parsed.scheme

    def to_dict(self) -> Dict[str, Any]:
        return {
            "server": self.server,
            "username": self.username,
            "password": self.password,
            "scheme": self.scheme,
        }

    def clone(self, **overrides: Any) -> "ProxyConfig":
        data = self.to_dict()
        data.update(overrides)
        return ProxyConfig(**data)

    @staticmethod
    def from_string(proxy_str: str) -> "ProxyConfig":
        parsed = urlparse(proxy_str)
        return ProxyConfig(
            server=f"{parsed.scheme}://{parsed.netloc}",
            username=parsed.username,
            password=parsed.password,
            scheme=parsed.scheme or "http",
        )

    @staticmethod
    def from_dict(proxy_dict: Dict[str, Any]) -> "ProxyConfig":
        return ProxyConfig(
            server=proxy_dict["server"],
            username=proxy_dict.get("username"),
            password=proxy_dict.get("password"),
            scheme=proxy_dict.get("scheme", "http"),
        )

    @staticmethod
    def from_env(env_var: str = "PROXIES") -> List["ProxyConfig"]:
        raw = os.environ.get(env_var, "").strip()
        if not raw:
            return []
        items = [p.strip() for p in raw.split(",") if p.strip()]
        return [ProxyConfig.from_string(item) for item in items]


class ProxyRotationStrategy(ABC):
    """Abstract proxy rotation strategy."""

    def __init__(self, proxies: Optional[List[ProxyConfig]] = None) -> None:
        self._proxies: List[ProxyConfig] = list(proxies or [])

    @property
    def proxies(self) -> List[ProxyConfig]:
        return list(self._proxies)

    def add_proxies(self, proxies: List[ProxyConfig]) -> None:
        self._proxies.extend(proxies)

    @abstractmethod
    def get_next_proxy(self) -> Optional[ProxyConfig]:
        ...

    @abstractmethod
    def get_session_proxy(self, session_id: str) -> Optional[ProxyConfig]:
        ...

    def get_active_sessions(self) -> Dict[str, ProxyConfig]:
        return {}


class RoundRobinProxyStrategy(ProxyRotationStrategy):
    """Round-robin rotation with sticky sessions."""

    def __init__(self, proxies: Optional[List[ProxyConfig]] = None) -> None:
        super().__init__(proxies)
        self._cycle = itertools.cycle(self._proxies) if self._proxies else None
        self._sessions: Dict[str, ProxyConfig] = {}

    def add_proxies(self, proxies: List[ProxyConfig]) -> None:
        super().add_proxies(proxies)
        self._cycle = itertools.cycle(self._proxies) if self._proxies else None

    def get_next_proxy(self) -> Optional[ProxyConfig]:
        if not self._cycle:
            return None
        return next(self._cycle, None)

    def get_session_proxy(self, session_id: str) -> Optional[ProxyConfig]:
        if session_id in self._sessions:
            return self._sessions[session_id]
        proxy = self.get_next_proxy()
        if proxy is not None:
            self._sessions[session_id] = proxy
        return proxy

    def get_active_sessions(self) -> Dict[str, ProxyConfig]:
        return dict(self._sessions)

    def release_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)
