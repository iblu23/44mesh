"""
runtime/plugins/registry.py
Main plugin registry with auto-discovery capabilities.
"""

from __future__ import annotations

import importlib
import importlib.util
import logging
import pkgutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Type

from runtime.plugins.plugin_base import (
    Plugin,
    PluginRegistry,
    PluginType,
    PluginMetadata,
    register_plugin,
    get_plugin_registry,
)

logger = logging.getLogger(__name__)


class AutoDiscoveryRegistry(PluginRegistry):
    """Extended registry with auto-discovery capabilities."""

    def __init__(self) -> None:
        super().__init__()
        self._discovered_paths: Set[str] = set()
        self._entry_point_groups: List[str] = [
            "alien.validation.plugins",
            "alien.seo.plugins",
            "alien.cwv.plugins",
            "alien.security.plugins",
            "alien.compliance.plugins",
            "alien.plugins",
        ]

    def discover_from_packages(
        self,
        package_names: Optional[List[str]] = None,
        include_subpackages: bool = True,
    ) -> int:
        """Discover plugins from Python packages."""
        if package_names is None:
            package_names = [
                "runtime.validation",
                "runtime.seo",
                "runtime.performance.cwv",
                "runtime.plugins",
            ]

        count = 0
        for pkg_name in package_names:
            count += self._discover_package(pkg_name, include_subpackages)
        return count

    def _discover_package(self, package_name: str, include_subpackages: bool) -> int:
        """Discover plugins in a package."""
        count = 0
        try:
            if package_name in self._discovered_paths:
                return 0
            self._discovered_paths.add(package_name)

            package = importlib.import_module(package_name)
            for _, module_name, is_pkg in pkgutil.iter_modules(
                package.__path__, package_name + "."
            ):
                if is_pkg and include_subpackages:
                    count += self._discover_package(module_name, include_subpackages)
                else:
                    module = importlib.import_module(module_name)
                    count += self._scan_module(module)
        except Exception as e:
            logger.warning(f"Failed to discover plugins in {package_name}: {e}")
        return count

    def _scan_module(self, module) -> int:
        """Scan a module for Plugin subclasses."""
        count = 0
        try:
            for name, obj in vars(module).items():
                if (
                    isinstance(obj, type)
                    and issubclass(obj, Plugin)
                    and obj is not Plugin
                ):
                    # Skip base plugin classes
                    if obj.__name__ in (
                        "ValidationPlugin",
                        "SEOPlugin",
                        "CWVPlugin",
                        "SecurityPlugin",
                        "CompliancePlugin",
                    ):
                        continue
                    if self.register(obj):
                        count += 1
        except Exception as e:
            logger.warning(f"Error scanning module {module.__name__}: {e}")
        return count

    def discover_from_entry_points(self) -> int:
        """Discover plugins from setuptools entry points."""
        count = 0
        for group in self._entry_point_groups:
            try:
                eps = importlib.metadata.entry_points()
                for ep in eps.get(group, []):
                    try:
                        plugin_class = ep.load()
                        if self.register(plugin_class):
                            count += 1
                    except Exception as e:
                        logger.warning(f"Failed to load plugin from entry point {ep}: {e}")
            except Exception as e:
                logger.warning(f"Failed to read entry points for {group}: {e}")
        return count

    def discover_from_paths(self, paths: List[str]) -> int:
        """Discover plugins from filesystem paths."""
        count = 0
        for path_str in paths:
            path = Path(path_str)
            if not path.exists():
                logger.warning(f"Plugin path does not exist: {path_str}")
                continue

            # Add to sys.path if directory
            if path.is_dir() and str(path) not in sys.path:
                sys.path.insert(0, str(path))

            # Find Python files
            for py_file in path.rglob("*.py"):
                if py_file.name.startswith("_"):
                    continue
                module_name = self._file_to_module_name(py_file, path)
                if module_name:
                    try:
                        module = importlib.import_module(module_name)
                        count += self._scan_module(module)
                    except Exception as e:
                        logger.debug(f"Could not load plugin from {py_file}: {e}")
        return count

    def _file_to_module_name(self, file_path: Path, base_path: Path) -> Optional[str]:
        """Convert file path to module name."""
        try:
            relative = file_path.relative_to(base_path)
            parts = list(relative.with_suffix("").parts)
            return ".".join(parts)
        except ValueError:
            return None

    def auto_discover(self) -> Dict[str, int]:
        """Run full auto-discovery."""
        results = {
            "packages": self.discover_from_packages(),
            "entry_points": self.discover_from_entry_points(),
            "paths": 0,
        }
        results["total"] = sum(results.values())
        logger.info(f"Auto-discovery complete: {results}")
        return results

    def initialize_all(self, config: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
        """Initialize all discovered plugins with config."""
        results = {}
        for name, info in self._plugins.items():
            if info.metadata and info.metadata.enabled:
                try:
                    plugin = info.plugin_class(config=config.get(name) if config else None)
                    if plugin.initialize():
                        info.instance = plugin
                        results[name] = True
                    else:
                        results[name] = False
                except Exception as e:
                    logger.error(f"Failed to initialize plugin {name}: {e}")
                    results[name] = False
        return results


# Global registry instance
_registry: Optional[AutoDiscoveryRegistry] = None


def get_registry() -> AutoDiscoveryRegistry:
    """Get the global plugin registry with auto-discovery."""
    global _registry
    if _registry is None:
        _registry = AutoDiscoveryRegistry()
    return _registry


def initialize_plugins(config: Optional[Dict[str, Any]] = None) -> Dict[str, bool]:
    """Initialize all plugins with optional configuration."""
    registry = get_registry()
    registry.auto_discover()
    return registry.initialize_all(config)


def shutdown_plugins() -> None:
    """Shutdown all plugins."""
    registry = get_registry()
    registry.shutdown_all()


def list_plugins() -> List[Dict[str, Any]]:
    """List all registered plugins."""
    return get_registry().list_plugins()