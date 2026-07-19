"""
runtime/model_router/provider_config.py
Multi-provider configuration management for the Model Intelligence Router.
Enhanced with free-tier metadata, rate limits, fallback chains, and
per-key quota tracking (from freellmapi).
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, List, Optional

from runtime.model_router.rate_tracker import get_rate_tracker, RateTracker

_PROVIDERS: Dict[str, Any] = {}
_ACTIVE_PROVIDER = "openai"
_ACTIVE_MODEL: Optional[str] = None
_DEFAULT_PROVIDER = "openai"

_PROVIDERS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "providers.json")
_CREDENTIALS_PATH = os.path.join(os.path.expanduser("~"), ".31mesh", "credentials")

_FALLBACK_CHAIN: List[str] = []
_CUSTOM_ORDER: List[str] = []
_STRATEGY: str = "balanced"


def load_providers(path: Optional[str] = None) -> Dict[str, Any]:
    global _PROVIDERS
    p = path or _PROVIDERS_PATH
    try:
        with open(p, "r") as f:
            _PROVIDERS = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        _PROVIDERS = {
            "openai": {
                "base_url": "https://api.openai.com/v1",
                "key_var": "OPENAI_API_KEY",
                "models": [{"name": "gpt-4o-mini", "alias": "GPT-4o Mini", "capabilities": ["chat", "tools"]}],
                "default_model": "gpt-4o-mini",
                "rate_limits": {"rpm": 500, "rpd": 10000, "tpm": 200000, "tpd": 2000000},
            }
        }
    _init_fallback_chain()
    return _PROVIDERS


def _init_fallback_chain() -> None:
    global _FALLBACK_CHAIN
    if _CUSTOM_ORDER:
        _FALLBACK_CHAIN = _CUSTOM_ORDER
    else:
        free_first = [name for name, cfg in _PROVIDERS.items() if cfg.get("free_tier")]
        paid = [name for name, cfg in _PROVIDERS.items() if not cfg.get("free_tier")]
        _FALLBACK_CHAIN = free_first + paid


def get_fallback_chain() -> List[str]:
    return _FALLBACK_CHAIN


def set_fallback_chain(chain: List[str]) -> None:
    global _FALLBACK_CHAIN, _CUSTOM_ORDER
    _CUSTOM_ORDER = chain
    _FALLBACK_CHAIN = chain


def get_strategy() -> str:
    return _STRATEGY


def set_strategy(strategy: str) -> None:
    global _STRATEGY
    if strategy in ("priority", "balanced", "smartest", "fastest", "reliable", "custom"):
        _STRATEGY = strategy


def get_provider(provider: Optional[str] = None) -> str:
    return provider or _ACTIVE_PROVIDER


def set_active_provider(provider: str) -> None:
    global _ACTIVE_PROVIDER
    if provider in _PROVIDERS:
        _ACTIVE_PROVIDER = provider


def get_model(provider: Optional[str] = None) -> str:
    p = provider or _ACTIVE_PROVIDER
    if _ACTIVE_MODEL:
        return _ACTIVE_MODEL
    cfg = get_provider_config(p)
    return cfg.get("default_model", "")


def set_active_model(model: str) -> None:
    global _ACTIVE_MODEL
    _ACTIVE_MODEL = model


def get_provider_config(provider: Optional[str] = None) -> Dict[str, Any]:
    p = provider or _ACTIVE_PROVIDER
    return _PROVIDERS.get(p, _PROVIDERS.get(_DEFAULT_PROVIDER, {}))


def get_api_key(provider: Optional[str] = None) -> str:
    p = provider or _ACTIVE_PROVIDER
    cfg = get_provider_config(p)
    key_var = cfg.get("key_var", "")
    if not key_var:
        return ""
    try:
        from runtime.security.credential_vault import CredentialVault
        return CredentialVault.get_key(key_var)
    except ImportError:
        return os.getenv(key_var, "")


def save_api_key(provider: str, api_key: str) -> None:
    cfg = get_provider_config(provider)
    key_var = cfg.get("key_var", "")
    if not key_var:
        return
    try:
        from runtime.security.credential_vault import CredentialVault
        CredentialVault.store_key(key_var, api_key)
    except ImportError:
        pass


def list_providers() -> List[str]:
    return list(_PROVIDERS.keys())


def list_free_providers() -> List[str]:
    return [name for name, cfg in _PROVIDERS.items() if cfg.get("free_tier")]


def list_paid_providers() -> List[str]:
    return [name for name, cfg in _PROVIDERS.items() if not cfg.get("free_tier")]


def list_models(provider: Optional[str] = None) -> List[Dict[str, Any]]:
    cfg = get_provider_config(provider)
    return cfg.get("models", [])


def get_base_url(provider: Optional[str] = None) -> str:
    cfg = get_provider_config(provider)
    return cfg.get("base_url", "")


def get_default_headers(provider: Optional[str] = None) -> Dict[str, str]:
    return {
        "User-Agent": "31Mesh-Router/1.0",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    }


def get_rate_limits(provider: Optional[str] = None) -> Dict[str, int]:
    cfg = get_provider_config(provider)
    return cfg.get("rate_limits", {"rpm": 60, "rpd": 1000, "tpm": 100000, "tpd": 1000000})


def is_free_tier(provider: Optional[str] = None) -> bool:
    cfg = get_provider_config(provider)
    return cfg.get("free_tier", False)


def is_anonymous(provider: Optional[str] = None) -> bool:
    cfg = get_provider_config(provider)
    return cfg.get("anonymous", False)


def is_local(provider: Optional[str] = None) -> bool:
    cfg = get_provider_config(provider)
    return cfg.get("local", False)


def register_keys_with_rate_tracker(tracker: RateTracker) -> None:
    for provider_name, cfg in _PROVIDERS.items():
        key_var = cfg.get("key_var", "")
        api_key = os.getenv(key_var, "")
        if not api_key and not cfg.get("anonymous"):
            continue
        key_hash = _simple_hash(api_key) if api_key else "anonymous"
        rl = cfg.get("rate_limits", {})
        for model in cfg.get("models", []):
            model_name = model.get("name", "")
            tracker.register_key(
                provider=provider_name,
                model=model_name,
                key_hash=key_hash,
                rpm=rl.get("rpm", 60),
                rpd=rl.get("rpd", 1000),
                tpm=rl.get("tpm", 100000),
                tpd=rl.get("tpd", 1000000),
            )


def _simple_hash(value: str) -> str:
    import hashlib
    return hashlib.sha256(value.encode()).hexdigest()[:16]


def get_provider_models_map() -> Dict[str, List[Dict[str, Any]]]:
    result = {}
    for name, cfg in _PROVIDERS.items():
        result[name] = cfg.get("models", [])
    return result


def initialize() -> None:
    load_providers()
    cred_dir = os.path.dirname(_CREDENTIALS_PATH)
    if not os.path.exists(cred_dir):
        os.makedirs(cred_dir, exist_ok=True)
    sp = os.getenv("MESH_ACTIVE_PROVIDER")
    if sp and sp in _PROVIDERS:
        set_active_provider(sp)
    sm = os.getenv("MESH_ACTIVE_MODEL")
    if sm:
        set_active_model(sm)
    ss = os.getenv("MESH_ROUTING_STRATEGY")
    if ss:
        set_strategy(ss)
    try:
        tracker = get_rate_tracker()
        register_keys_with_rate_tracker(tracker)
    except Exception:
        pass
