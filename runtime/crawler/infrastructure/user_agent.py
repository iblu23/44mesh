"""runtime/crawler/infrastructure/user_agent.py
User-agent generator (offline, deterministic-ish).

System 38: Web Crawl Engine
"""

from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple


_CHROME_VERSIONS = ["120.0.0.0", "121.0.0.0", "122.0.0.0", "123.0.0.0", "124.0.0.0"]
_FIREFOX_VERSIONS = ["121.0", "122.0", "123.0", "124.0"]
_PLATFORMS = [
    ("Windows NT 10.0", "Win64", "x64"),
    ("Macintosh; Intel Mac OS X 10_15_7", "", ""),
    ("X11; Linux x86_64", "", ""),
    ("X11; Ubuntu; Linux x86_64", "", ""),
]
_MOBILE_PLATFORMS = [
    ("iPhone; CPU iPhone OS 17_2 like Mac OS X", "iPhone", ""),
    ("Linux; Android 14; Pixel 8", "Pixel 8", ""),
]


class UAGen(ABC):
    """Abstract user-agent generator."""

    @abstractmethod
    def generate(self, **kwargs: object) -> str:
        ...


class ValidUAGenerator(UAGen):
    """Pick a user-agent from a built-in allowlist (no network)."""

    POOL: List[str] = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:123.0) Gecko/20100101 Firefox/123.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    ]

    def generate(self, **kwargs: object) -> str:
        return random.choice(self.POOL)


class OnlineUAGenerator(UAGen):
    """Fetch a UA from a remote service — stubbed (no network in here)."""

    def generate(self, **kwargs: object) -> str:
        return ValidUAGenerator().generate()


class UserAgentGenerator:
    """Compose a user-agent string from platform/browser/device hints.

    Adapts crawl4ai's UserAgentGenerator: supports desktop vs mobile,
    random browser selection (Chrome/Firefox/Safari), and client-hints
    generation. No network access required.
    """

    def __init__(self) -> None:
        self._valid = ValidUAGenerator()

    def generate(
        self,
        device_type: str = "desktop",
        os_type: Optional[str] = None,
        browser_type: str = "chrome",
        **kwargs: object,
    ) -> str:
        if device_type == "mobile":
            platform = random.choice(_MOBILE_PLATFORMS)
            ua = (
                f"Mozilla/5.0 ({platform[0]}) AppleWebKit/537.36 "
                f"(KHTML, like Gecko) Chrome/{random.choice(_CHROME_VERSIONS)} Mobile Safari/537.36"
            )
            return ua

        if os_type and os_type.lower() == "linux":
            ua = (
                f"Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                f"(KHTML, like Gecko) Chrome/{random.choice(_CHROME_VERSIONS)} Safari/537.36"
            )
            return ua

        if browser_type == "firefox":
            platform = random.choice(_PLATFORMS)
            ua = (
                f"Mozilla/5.0 ({platform[0]}; rv:{random.choice(_FIREFOX_VERSIONS)}) "
                f"Gecko/20100101 Firefox/{random.choice(_FIREFOX_VERSIONS)}"
            )
            return ua

        if browser_type == "safari":
            ua = (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15"
            )
            return ua

        return self._valid.generate()

    def generate_with_client_hints(self, **kwargs: object) -> Tuple[str, str]:
        ua = self.generate(**kwargs)
        hints = self.generate_client_hints(ua)
        return ua, hints

    def get_browser_stack(self, num_browsers: int = 1) -> List[str]:
        return [self.generate() for _ in range(num_browsers)]

    @staticmethod
    def parse_user_agent(user_agent: str) -> Dict[str, str]:
        import re

        info: Dict[str, str] = {"browser": "unknown", "os": "unknown", "device": "desktop"}
        if "Firefox/" in user_agent:
            info["browser"] = "firefox"
        elif "Chrome/" in user_agent:
            info["browser"] = "chrome"
        elif "Safari/" in user_agent:
            info["browser"] = "safari"
        if "Windows" in user_agent:
            info["os"] = "windows"
        elif "Mac OS X" in user_agent:
            info["os"] = "macos"
        elif "Linux" in user_agent:
            info["os"] = "linux"
        elif "Android" in user_agent:
            info["os"] = "android"
            info["device"] = "mobile"
        elif "iPhone" in user_agent or "iPad" in user_agent:
            info["os"] = "ios"
            info["device"] = "mobile"
        return info

    def generate_client_hints(self, user_agent: str) -> str:
        info = self.parse_user_agent(user_agent)
        brands = []
        if info["browser"] == "chrome":
            brands.append('"Chromium";v="123"')
            brands.append('"Not.A/Brand";v="99"')
            brands.append('"Google Chrome";v="123"')
        elif info["browser"] == "firefox":
            brands.append('"Firefox";v="123"')
        else:
            brands.append('"Not.A/Brand";v="99"')
        platform = {"windows": "Windows", "macos": "macOS", "linux": "Linux", "android": "Android", "ios": "iOS"}.get(info["os"], "Unknown")
        mobile = "?1" if info["device"] == "mobile" else "?0"
        return f"sec-ch-ua: {', '.join(brands)}, sec-ch-ua-mobile: {mobile}, sec-ch-ua-platform: \"{platform}\""
