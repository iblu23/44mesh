"""
runtime/plugins/plugin_base.py
Plugin architecture for validation, SEO, and CWV analyzers.

System 09/05/10: Plugin-based extensibility for domain systems.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Type, Callable
import importlib
import inspect
import pkgutil
import sys
from pathlib import Path


class PluginType(str, Enum):
    """Types of plugins supported."""

    VALIDATION = "validation"
    SEO = "seo"
    CWV = "cwv"
    SECURITY = "security"
    COMPLIANCE = "compliance"
    CUSTOM = "custom"


@dataclass
class PluginMetadata:
    """Metadata for a plugin."""

    name: str
    version: str
    plugin_type: PluginType
    description: str = ""
    author: str = ""
    entry_point: str = ""
    dependencies: List[str] = field(default_factory=list)
    config_schema: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    priority: int = 0  # Higher = runs first


class Plugin(ABC):
    """Base class for all plugins."""

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        self.config = config or {}
        self._metadata = self._get_metadata()

    @abstractmethod
    def _get_metadata(self) -> PluginMetadata:
        """Return plugin metadata."""
        pass

    @property
    def metadata(self) -> PluginMetadata:
        return self._metadata

    @abstractmethod
    def initialize(self) -> bool:
        """Initialize the plugin. Return True on success."""
        pass

    @abstractmethod
    def shutdown(self) -> None:
        """Cleanup plugin resources."""
        pass

    def get_config_schema(self) -> Dict[str, Any]:
        """Return configuration schema for validation."""
        return self._metadata.config_schema

    def validate_config(self, config: Dict[str, Any]) -> List[str]:
        """Validate plugin configuration. Returns list of errors."""
        errors = []
        schema = self.get_config_schema()
        for key, spec in schema.items():
            if spec.get("required", False) and key not in config:
                errors.append(f"Required config '{key}' is missing")
        return errors


class ValidationPlugin(Plugin):
    """Base class for validation pipeline plugins."""

    @abstractmethod
    def get_stages(self) -> List[Callable]:
        """Return list of validation stage functions/classes."""
        pass

    @abstractmethod
    def get_dependencies(self) -> List[str]:
        """Return stage IDs this plugin depends on."""
        pass


class SEOPlugin(Plugin):
    """Base class for SEO analyzer plugins."""

    @abstractmethod
    def get_checks(self) -> Dict[str, Callable]:
        """Return dict of check_id -> check function."""
        pass


class CWVPlugin(Plugin):
    """Base class for Core Web Vitals plugins."""

    @abstractmethod
    def get_analyzers(self) -> Dict[str, Callable]:
        """Return dict of metric -> analyzer."""
        pass

    @abstractmethod
    def get_budget_defaults(self) -> Dict[str, float]:
        """Return default budget values for CWV metrics."""
        pass


@dataclass
class PluginInfo:
    """Runtime information about a loaded plugin."""

    plugin_class: Type[Plugin]
    instance: Optional[Plugin] = None
    metadata: Optional[PluginMetadata] = None
    load_error: Optional[str] = None


class PluginRegistry:
    """Registry for discovering, loading, and managing plugins."""

    def __init__(self) -> None:
        self._plugins: Dict[str, PluginInfo] = {}
        self._type_index: Dict[PluginType, List[str]] = {t: [] for t in PluginType}
        self._initialized = False

    def register(self, plugin_class: Type[Plugin]) -> bool:
        """Register a plugin class."""
        try:
            # Create temporary instance to get metadata
            instance = plugin_class()
            metadata = instance.metadata
            instance.shutdown()

            name = metadata.name
            if name in self._plugins:
                print(f"Plugin '{name}' already registered, skipping")
                return False

            info = PluginInfo(
                plugin_class=plugin_class,
                metadata=metadata,
            )
            self._plugins[name] = info
            self._type_index[metadata.plugin_type].append(name)
            return True
        except Exception as e:
            print(f"Failed to register plugin {plugin_class}: {e}")
            return False

    def unregister(self, name: str) -> bool:
        """Unregister a plugin."""
        if name in self._plugins:
            info = self._plugins[name]
            if info.instance:
                info.instance.shutdown()
            self._type_index[info.metadata.plugin_type].remove(name)
            del self._plugins[name]
            return True
        return False

    def get_plugin(self, name: str) -> Optional[Plugin]:
        """Get plugin instance by name, initializing if needed."""
        info = self._plugins.get(name)
        if not info:
            return None

        if not info.instance:
            try:
                info.instance = info.plugin_class()
                if not info.instance.initialize():
                    info.load_error = "Initialization failed"
                    info.instance = None
                    return None
            except Exception as e:
                info.load_error = str(e)
                return None

        return info.instance

    def get_plugins_by_type(self, plugin_type: PluginType) -> List[Plugin]:
        """Get all initialized plugins of a specific type."""
        plugins = []
        for name in self._type_index.get(plugin_type, []):
            plugin = self.get_plugin(name)
            if plugin:
                plugins.append(plugin)
        # Sort by priority (higher first)
        plugins.sort(key=lambda p: p.metadata.priority, reverse=True)
        return plugins

    def discover_plugins(
        self,
        package_paths: Optional[List[str]] = None,
        entry_points: Optional[List[str]] = None,
    ) -> int:
        """Discover and register plugins from packages and entry points."""
        count = 0

        # Discover from package paths
        if package_paths:
            for pkg_path in package_paths:
                count += self._discover_from_package(pkg_path)

        # Discover from entry points (setuptools)
        if entry_points:
            for ep_group in entry_points:
                count += self._discover_from_entry_points(ep_group)

        return count

    def _discover_from_package(self, package_name: str) -> int:
        """Discover plugins in a package."""
        count = 0
        try:
            package = importlib.import_module(package_name)
            for _, module_name, is_pkg in pkgutil.iter_modules(package.__path__, package_name + "."):
                if is_pkg:
                    count += self._discover_from_package(module_name)
                else:
                    module = importlib.import_module(module_name)
                    count += self._scan_module(module)
        except Exception as e:
            print(f"Error discovering plugins in {package_name}: {e}")
        return count

    def _scan_module(self, module) -> int:
        """Scan a module for Plugin subclasses."""
        count = 0
        for name, obj in inspect.getmembers(module):
            if (
                inspect.isclass(obj)
                and issubclass(obj, Plugin)
                and obj is not Plugin
                and obj is not ValidationPlugin
                and obj is not SEOPlugin
                and obj is not CWVPlugin
            ):
                if self.register(obj):
                    count += 1
        return count

    def _discover_from_entry_points(self, group: str) -> int:
        """Discover plugins from setuptools entry points."""
        count = 0
        try:
            eps = importlib.metadata.entry_points()
            for ep in eps.get(group, []):
                plugin_class = ep.load()
                if self.register(plugin_class):
                    count += 1
        except Exception as e:
            print(f"Error loading entry points for {group}: {e}")
        return count

    def list_plugins(self) -> List[Dict[str, Any]]:
        """List all registered plugins with their status."""
        result = []
        for name, info in self._plugins.items():
            result.append({
                "name": name,
                "type": info.metadata.plugin_type.value if info.metadata else "unknown",
                "version": info.metadata.version if info.metadata else "unknown",
                "description": info.metadata.description if info.metadata else "",
                "enabled": info.metadata.enabled if info.metadata else False,
                "loaded": info.instance is not None,
                "error": info.load_error,
            })
        return result

    def initialize_all(self) -> Dict[str, bool]:
        """Initialize all enabled plugins."""
        results = {}
        for name, info in self._plugins.items():
            if info.metadata and info.metadata.enabled:
                plugin = self.get_plugin(name)
                results[name] = plugin is not None
        return results

    def shutdown_all(self) -> None:
        """Shutdown all plugin instances."""
        for info in self._plugins.values():
            if info.instance:
                try:
                    info.instance.shutdown()
                except Exception:
                    pass
                info.instance = None


# Global registry instance
_plugin_registry: Optional[PluginRegistry] = None


def get_plugin_registry() -> PluginRegistry:
    """Get the global plugin registry."""
    global _plugin_registry
    if _plugin_registry is None:
        _plugin_registry = PluginRegistry()
    return _plugin_registry


def register_plugin(plugin_class: Type[Plugin]) -> bool:
    """Register a plugin class globally."""
    return get_plugin_registry().register(plugin_class)


def discover_plugins(
    package_paths: Optional[List[str]] = None,
    entry_points: Optional[List[str]] = None,
) -> int:
    """Discover plugins globally."""
    return get_plugin_registry().discover_plugins(package_paths, entry_points)


def get_plugins_by_type(plugin_type: PluginType) -> List[Plugin]:
    """Get all plugins of a type."""
    return get_plugin_registry().get_plugins_by_type(plugin_type)


# Decorator for easy plugin registration
def plugin(plugin_type: PluginType, name: str, version: str = "1.0.0", **metadata):
    """Decorator to register a plugin class."""
    def decorator(cls: Type[Plugin]):
        original_get_metadata = cls._get_metadata

        def new_get_metadata(self) -> PluginMetadata:
            base_meta = original_get_metadata(self)
            return PluginMetadata(
                name=name,
                version=version,
                plugin_type=plugin_type,
                **metadata,
            )

        cls._get_metadata = new_get_metadata
        register_plugin(cls)
        return cls

    return decorator