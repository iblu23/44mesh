"""Runtime import bundles - grouped lazy imports for ALIEN subsystems."""

from typing import Any

from .cognitive import load_cognitive_modules
from .infrastructure import load_infrastructure_modules
from .growth import load_growth_modules
from .polish import load_polish_modules
from .orchestrator import load_orchestrator_modules
from .hermes import load_hermes_modules
from .design_dna import load_design_dna_modules


def load_all_heavy_imports() -> dict[str, Any]:
    """Load all heavy runtime modules. Returns combined dict of loaded symbols."""
    result: dict[str, Any] = {}
    result.update(load_cognitive_modules())
    result.update(load_infrastructure_modules())
    result.update(load_growth_modules())
    result.update(load_polish_modules())
    result.update(load_orchestrator_modules())
    result.update(load_hermes_modules())
    result.update(load_design_dna_modules())
    return result
