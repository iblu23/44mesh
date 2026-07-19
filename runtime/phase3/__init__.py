"""
runtime/phase3/
Phase 3 — Memory & Collaboration Architecture.

Provides:
- Phase3Runtime: container for all Phase 3 components
- create_phase3_runtime: factory function
- Phase3Config: configuration
"""

from runtime.phase3.bootstrap import create_phase3_runtime
from runtime.phase3.config import Phase3Config
from runtime.phase3.types import Phase3Runtime

__all__ = [
    "Phase3Runtime",
    "Phase3Config",
    "create_phase3_runtime",
]

__version__ = "3.0.0"
