"""
Context budget partitioning for the 128K context window.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class ContextBudgetConfig:
    """Token budget allocation across context sources."""
    total: int = 128_000

    system_rules: int = 8_000
    pre_computation: int = 12_000
    probe_results: int = 2_000
    tool_results: int = 32_000
    agent_context: int = 8_000
    user_conversation: int = 48_000
    memory_recall: int = 4_000
    reserved: int = 14_000

    @property
    def allocated(self) -> int:
        return (
            self.system_rules
            + self.pre_computation
            + self.probe_results
            + self.tool_results
            + self.agent_context
            + self.user_conversation
            + self.memory_recall
            + self.reserved
        )

    @property
    def available(self) -> int:
        return self.total - self.allocated

    def validate(self) -> bool:
        return self.allocated <= self.total


DEFAULT_BUDGET = ContextBudgetConfig()
