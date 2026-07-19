"""
runtime/plugins/__init__.py
Plugin architecture package exports.
"""

from runtime.plugins.plugin_base import (
    Plugin,
    PluginType,
    PluginMetadata,
    ValidationPlugin,
    SEOPlugin,
    CWVPlugin,
    PluginInfo,
    PluginRegistry,
)

from runtime.plugins.validation_plugins import register_validation_plugins
from runtime.plugins.seo_plugins import register_seo_plugins
from runtime.plugins.cwv_plugins import register_cwv_plugins
from runtime.plugins.discovery import (
    PluginDiscovery,
    auto_discover_plugins,
    create_default_registry,
)
from runtime.plugins.registry import (
    PluginRegistry as Registry,
    initialize_plugins,
    shutdown_plugins,
    list_plugins,
)

__all__ = [
    "Plugin",
    "PluginType",
    "PluginMetadata",
    "ValidationPlugin",
    "SEOPlugin",
    "CWVPlugin",
    "PluginInfo",
    "PluginRegistry",
    "Registry",
    "register_validation_plugins",
    "register_seo_plugins",
    "register_cwv_plugins",
    "PluginDiscovery",
    "auto_discover_plugins",
    "create_default_registry",
    "initialize_plugins",
    "shutdown_plugins",
    "list_plugins",
]

__version__ = "2026.07.10"