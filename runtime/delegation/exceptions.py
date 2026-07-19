"""
runtime/delegation/exceptions.py
Exceptions for the delegation engine.
"""


class DelegationError(Exception):
    """Base exception for delegation errors."""


class DelegationCycleError(DelegationError):
    """Raised when a cycle is detected in the delegation chain."""

    def __init__(self, task_id: str, chain: tuple) -> None:
        self.task_id = task_id
        self.chain = chain
        super().__init__(
            f"Task {task_id} already visited in chain {chain}"
        )


class DelegationDepthExceededError(DelegationError):
    """Raised when the maximum delegation depth is exceeded."""

    def __init__(self, max_depth: int, task_id: str) -> None:
        self.max_depth = max_depth
        self.task_id = task_id
        super().__init__(
            f"Max delegation depth {max_depth} exceeded at task {task_id}"
        )


class DelegationBudgetExhaustedError(DelegationError):
    """Raised when the token budget for delegation is exhausted."""

    def __init__(self, task_id: str, remaining: int) -> None:
        self.task_id = task_id
        self.remaining = remaining
        super().__init__(
            f"Token budget exhausted at task {task_id} (remaining: {remaining})"
        )


class DelegationTimeoutError(DelegationError):
    """Raised when a delegated task times out."""

    def __init__(self, task_id: str, timeout_seconds: int) -> None:
        self.task_id = task_id
        self.timeout_seconds = timeout_seconds
        super().__init__(
            f"Task {task_id} timed out after {timeout_seconds}s"
        )
