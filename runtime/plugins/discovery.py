"""
runtime/plugins/discovery.py
Plugin discovery and auto-loading mechanisms.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import logging
import pkgutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Type

from runtime.plugins.plugin_base import Plugin, PluginRegistry, PluginType

logger = logging.getLogger(__name__)


class PluginDiscovery:
    """Discovers and loads plugins from various sources."""

    def __init__(self, registry: PluginRegistry) -> None:
        self.registry = registry
        self._loaded_modules: Set[str] = set()

    def discover_from_entry_points(self, group: str = "alien.plugins") -> int:
        """Discover plugins from setuptools entry points."""
        count = 0
        try:
            for entry_point in importlib.metadata.entry_points(group=group):
                try:
                    plugin_class = entry_point.load()
                    if issubclass(plugin_class, Plugin) and plugin_class is not Plugin:
                        if self.registry.register(plugin_class):
                            count += 1
                            logger.info(f"Loaded plugin from entry point: {entry_point.name}")
                except Exception as e:
                    logger.error(f"Failed to load plugin from entry point {entry_point.name}: {e}")
        except Exception as e:
            logger.warning(f"Entry point discovery failed: {e}")
        return count

    def discover_from_package(self, package_name: str, recursive: bool = True) -> int:
        """Discover plugins from a Python package."""
        count = 0
        try:
            package = importlib.import_module(package_name)
            package_path = getattr(package, "__path__", [])

            for finder, name, is_pkg in pkgutil.iter_modules(package_path):
                full_name = f"{package_name}.{name}"
                if full_name in self._loaded_modules:
                    continue

                try:
                    module = importlib.import_module(full_name)
                    count += self._discover_in_module(module)
                    self._loaded_modules.add(full_name)

                    if recursive and is_pkg:
                        count += self.discover_from_package(full_name, recursive)
                except Exception as e:
                    logger.debug(f"Could not import {full_name}: {e}")
        except Exception as e:
            logger.error(f"Package discovery failed for {package_name}: {e}")
        return count

    def discover_from_path(self, path: Path, package_prefix: str = "") -> int:
        """Discover plugins from a filesystem path."""
        count = 0
        if not path.exists():
            return 0

        for py_file in path.rglob("*.py"):
            if py_file.name.startswith("_"):
                continue

            try:
                # Convert file path to module name
                rel_path = py_file.relative_to(path)
                module_parts = list(rel_path.with_suffix("").parts)
                if package_prefix:
                    module_name = f"{package_prefix}.{'.'.join(module_parts)}"
                else:
                    module_name = ".".join(module_parts)

                if module_name in self._loaded_modules:
                    continue

                module = importlib.import_module(module_name)
                count += self._discover_in_module(module)
                self._loaded_modules.add(module_name)
            except Exception as e:
                logger.debug(f"Could not load plugin from {py_file}: {e}")
        return count

    def _discover_in_module(self, module) -> int:
        """Discover plugin classes in a module."""
        count = 0
        for name, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, Plugin) and obj is not Plugin and obj.__module__ == module.__name__:
                if self.registry.register(obj):
                    count += 1
                    logger.info(f"Discovered plugin: {name} from {module.__name__}")
        return count


import inspect


def auto_discover_plugins(
    registry: Optional[PluginRegistry] = None,
    packages: Optional[List[str]] = None,
    entry_point_group: str = "alien.plugins",
) -> PluginRegistry:
    """Convenience function to auto-discover all plugins."""
    if registry is None:
        registry = PluginRegistry()

    discovery = PluginDiscovery(registry)

    # Built-in packages
    default_packages = [
        "runtime.plugins.validation_plugins",
        "runtime.plugins.seo_plugins",
        "runtime.plugins.cwv_plugins",
    ]

    for pkg in default_packages:
        discovery.discover_from_package(pkg)

    # Additional packages
    if packages:
        for pkg in packages:
            discovery.discover_from_package(pkg)

    # Entry points
    discovery.discover_from_entry_points(entry_point_group)

    return registry


def create_default_registry() -> PluginRegistry:
    """Create a registry with all built-in plugins registered."""
    registry = PluginRegistry()

    # Register validation plugins
    from runtime.plugins.validation_plugins import register_validation_plugins
    register_validation_plugins(registry)

    # Register SEO plugins
    from runtime.plugins.seo_plugins import register_seo_plugins
    register_seo_plugins(registry)

    # Register CWV plugins
    from runtime.plugins.cwv_plugins import register_cwv_plugins
    register_cwv_plugins(registry)

    return registry