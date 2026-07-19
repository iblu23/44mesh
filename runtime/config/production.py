"""
runtime/config/production.py
Production configuration management.

System 4.4: Production Readiness - Configuration
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class ConfigValue:
    """Configuration value with metadata."""

    key: str
    value: Any
    source: str  # env, file, vault, default
    is_sensitive: bool = False
    description: str = ""


class ProductionConfig:
    """
    Production configuration management.

    Features:
    - Environment-based config
    - Secret management
    - Feature flags
    - Rate limiting config
    """

    def __init__(self, env_prefix: str = "ALIEN_") -> None:
        self._env_prefix = env_prefix
        self._values: Dict[str, ConfigValue] = {}
        self._feature_flags: Dict[str, bool] = {}
        self._rate_limits: Dict[str, int] = {}

    def load_from_env(self) -> None:
        """Load configuration from environment variables."""
        for key, value in os.environ.items():
            if key.startswith(self._env_prefix):
                config_key = key[len(self._env_prefix):].lower()

                # Try to parse value
                parsed_value = self._parse_value(value)

                self._values[config_key] = ConfigValue(
                    key=config_key,
                    value=parsed_value,
                    source="env",
                    is_sensitive="secret" in config_key or "password" in config_key,
                )

    def _parse_value(self, value: str) -> Any:
        """Parse string value to appropriate type."""
        # Try bool
        if value.lower() in ("true", "1", "yes"):
            return True
        if value.lower() in ("false", "0", "no"):
            return False

        # Try int
        try:
            return int(value)
        except ValueError:
            pass

        # Try float
        try:
            return float(value)
        except ValueError:
            pass

        # Return as string
        return value

    def get(
        self,
        key: str,
        default: Any = None,
        required: bool = False,
    ) -> Any:
        """Get configuration value."""
        if key in self._values:
            return self._values[key].value

        if required:
            raise KeyError(f"Required config missing: {key}")

        return default

    def get_int(self, key: str, default: int = 0) -> int:
        """Get integer config value."""
        value = self.get(key, default)
        if isinstance(value, int):
            return value
        try:
            return int(value)
        except (ValueError, TypeError):
            return default

    def get_bool(self, key: str, default: bool = False) -> bool:
        """Get boolean config value."""
        value = self.get(key, default)
        if isinstance(value, bool):
            return value
        return str(value).lower() in ("true", "1", "yes")

    def set(self, key: str, value: Any, source: str = "code") -> None:
        """Set configuration value."""
        self._values[key] = ConfigValue(
            key=key,
            value=value,
            source=source,
        )

    def get_all(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Get all configuration values."""
        result = {}
        for key, config in self._values.items():
            if config.is_sensitive and not include_sensitive:
                result[key] = "***REDACTED***"
            else:
                result[key] = config.value
        return result

    def setup_rate_limits(
        self,
        limits: Dict[str, int],
    ) -> None:
        """Configure rate limits."""
        self._rate_limits.update(limits)

    def get_rate_limit(self, key: str) -> int:
        """Get rate limit for a key."""
        return self._rate_limits.get(key, 100)

    def setup_feature_flags(
        self,
        flags: Dict[str, bool],
    ) -> None:
        """Configure feature flags."""
        self._feature_flags.update(flags)

    def is_feature_enabled(self, flag_name: str) -> bool:
        """Check if a feature flag is enabled."""
        return self._feature_flags.get(flag_name, False)

    def enable_feature(self, flag_name: str) -> None:
        """Enable a feature flag."""
        self._feature_flags[flag_name] = True

    def disable_feature(self, flag_name: str) -> None:
        """Disable a feature flag."""
        self._feature_flags[flag_name] = False


class SecretManager:
    """
    Secret management interface.

    Supports:
    - Environment variable secrets
    - File-based secrets
    """

    def __init__(self) -> None:
        self._secrets: Dict[str, str] = {}
        self._providers: Dict[str, Any] = {}

    def load_from_env(self, prefix: str = "SECRET_") -> None:
        """Load secrets from environment."""
        for key, value in os.environ.items():
            if key.startswith(prefix):
                secret_name = key[len(prefix):].lower()
                self._secrets[secret_name] = value

    def load_from_file(self, file_path: str, format: str = "env") -> Result[int, Exception]:
        """Load secrets from file."""
        try:
            count = 0

            with open(file_path, "r") as f:
                if format == "env":
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and "=" in line:
                            key, value = line.split("=", 1)
                            self._secrets[key.strip().lower()] = value.strip().strip('"\'')
                            count += 1

            return Result.ok(count)

        except Exception as e:
            return Result.err(e)

    def get(self, secret_name: str) -> Optional[str]:
        """Get a secret value."""
        return self._secrets.get(secret_name)

    def set(self, secret_name: str, value: str) -> None:
        """Set a secret value."""
        self._secrets[secret_name] = value

    def has_secret(self, secret_name: str) -> bool:
        """Check if a secret exists."""
        return secret_name in self._secrets


class FeatureFlags:
    """
    Feature flag management.

    Simple in-memory feature flag system.
    """

    def __init__(self) -> None:
        self._flags: Dict[str, bool] = {}
        self._overrides: Dict[str, bool] = {}  # User-specific overrides

    def define(self, flag_name: str, default: bool = False) -> None:
        """Define a new feature flag."""
        if flag_name not in self._flags:
            self._flags[flag_name] = default

    def is_enabled(self, flag_name: str, user_id: Optional[str] = None) -> bool:
        """Check if flag is enabled (optionally for a specific user)."""
        # Check user override
        if user_id:
            user_key = f"{flag_name}:{user_id}"
            if user_key in self._overrides:
                return self._overrides[user_key]

        return self._flags.get(flag_name, False)

    def enable(self, flag_name: str) -> bool:
        """Enable a feature flag globally."""
        if flag_name in self._flags:
            self._flags[flag_name] = True
            return True
        return False

    def disable(self, flag_name: str) -> bool:
        """Disable a feature flag globally."""
        if flag_name in self._flags:
            self._flags[flag_name] = False
            return True
        return False

    def enable_for_user(self, flag_name: str, user_id: str) -> None:
        """Enable flag for specific user."""
        self._overrides[f"{flag_name}:{user_id}"] = True

    def disable_for_user(self, flag_name: str, user_id: str) -> None:
        """Disable flag for specific user."""
        self._overrides[f"{flag_name}:{user_id}"] = False

    def list_flags(self) -> Dict[str, bool]:
        """List all feature flags and their states."""
        return self._flags.copy()
