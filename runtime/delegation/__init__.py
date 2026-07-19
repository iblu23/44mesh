"""
runtime/delegation/
Hierarchical Agent Delegation with bounded recursion.

Provides:
- DelegationEngine: depth-limited recursive task decomposition
- DelegationContext: bounds enforcement (depth, cycle, budget)
- DelegationTree: observability structure for delegation chains
"""

from runtime.delegation.context import DelegationContext
from runtime.delegation.engine import DelegationEngine
from runtime.delegation.exceptions import (
    DelegationBudgetExhaustedError,
    DelegationCycleError,
    DelegationDepthExceededError,
    DelegationError,
    DelegationTimeoutError,
)
from runtime.delegation.tree import DelegationNode, DelegationTree

__all__ = [
    "DelegationEngine",
    "DelegationContext",
    "DelegationNode",
    "DelegationTree",
    "DelegationError",
    "DelegationCycleError",
    "DelegationDepthExceededError",
    "DelegationBudgetExhaustedError",
    "DelegationTimeoutError",
]

__version__ = "3.0.0"
