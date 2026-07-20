"""runtime/crawler/intelligence/antibot.py
Lightweight antibot detection: structural integrity + blocked signals.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Tuple

_BLOCKED_TITLE_PATTERNS = (
    r"access\s*denied",
    r"are\s*you\s*a\s*robot",
    r"captcha",
    r"please\s*verify",
    r"checking\s*your\s*browser",
    r"ddos\s*protection",
    r"blocked",
    r"403\s*forbidden",
    r"unauthorized\s*request",
)

_BLOCKED_BODY_PATTERNS = (
    r"cf-browser-verification",
    r"cf-challenge-running",
    r"cf-turnstile",
    r"recaptcha",
    r"hcaptcha",
    r"px-captcha",
    r"akamai\b",
    r"imperva",
    r"incapsula",
    r"ddos_protection",
    r"please\s*enable\s*javascript\s*and\s*cookies",
    r"your\s*browser\s*is\s*not\s*supported",
)

_MIN_STRUCTURAL_TOKENS = 20


@dataclass
class AntibotVerdict:
    blocked: bool
    reason: str = ""
    signals: List[str] = field(default_factory=list)


def _looks_like_data(html: str) -> bool:
    stripped = html.lstrip()
    return stripped.startswith(("{", "[", "<?xml", "<!doctype html"))


def _structural_integrity_check(html: str) -> Tuple[bool, str]:
    if not html or len(html) < 200:
        return False, "html_too_short"
    tokens = re.findall(r"<[a-zA-Z!][^>]*>", html)
    if len(tokens) < _MIN_STRUCTURAL_TOKENS:
        return False, "too_few_tags"
    if not _looks_like_data(html):
        return False, "not_html_payload"
    return True, ""


def is_blocked(html: str, status_code: int = 200) -> AntibotVerdict:
    """Heuristic: was this crawl blocked by an antibot wall?

    Combines a status-code check, a structural integrity check, and a
    regex sweep for known challenge strings (Cloudflare, reCAPTCHA,
    Akamai, etc.). Returns an AntibotVerdict with the matched signals.
    """
    signals: List[str] = []
    if status_code in (403, 429, 503):
        signals.append(f"http_{status_code}")
    ok, reason = _structural_integrity_check(html)
    if not ok:
        signals.append(reason)
    lowered = html.lower()
    for pattern in _BLOCKED_TITLE_PATTERNS:
        if re.search(pattern, lowered):
            signals.append(f"title:{pattern}")
    for pattern in _BLOCKED_BODY_PATTERNS:
        if re.search(pattern, lowered):
            signals.append(f"body:{pattern}")
    blocked = bool(signals) and (
        any(s.startswith("http_") for s in signals) or len(signals) >= 2
    )
    return AntibotVerdict(blocked=blocked, reason=";".join(signals), signals=signals)


class AntibotDetector:
    """Stateful antibot detector for a crawl session.

    Tracks consecutive blocked responses per host so the dispatcher can
    back off or rotate proxies when a host starts challengeing the crawler.
    """

    def __init__(self, threshold: int = 3) -> None:
        self.threshold = threshold
        self._blocked_streak: dict[str, int] = {}

    def check(self, url: str, html: str, status_code: int = 200) -> AntibotVerdict:
        from urllib.parse import urlparse

        host = urlparse(url).netloc
        verdict = is_blocked(html, status_code)
        if verdict.blocked:
            self._blocked_streak[host] = self._blocked_streak.get(host, 0) + 1
        else:
            self._blocked_streak[host] = 0
        return verdict

    def host_over_threshold(self, host: str) -> bool:
        return self._blocked_streak.get(host, 0) >= self.threshold

    def reset_host(self, host: str) -> None:
        self._blocked_streak.pop(host, None)
