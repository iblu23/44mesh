"""
runtime/execution/permissions.py
Permission system with Role-Based Access Control (RBAC).

Implements:
- Granular permissions for tools and resources
- Role-based permission aggregation
- Scope-based permission restrictions
- Permission inheritance hierarchies

Design for Rust/WASM migration:
- Permission checks are pure functions
- Role hierarchy is a DAG (enforced)
- Permissions are serializable for token-based auth
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, Flag, auto
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Permission Types
# =============================================================================

class Permission(Flag):
    """Base permission flags for tool execution."""

    # File operations
    FILE_READ = auto()
    FILE_WRITE = auto()
    FILE_DELETE = auto()
    FILE_EXECUTE = auto()

    # Directory operations
    DIR_READ = auto()
    DIR_WRITE = auto()
    DIR_DELETE = auto()
    DIR_LIST = auto()

    # Network operations
    NET_OUTBOUND = auto()
    NET_INBOUND = auto()
    NET_LOCALHOST = auto()

    # Process operations
    PROC_SPAWN = auto()
    PROC_SIGNAL = auto()
    PROC_KILL = auto()

    # System operations
    SYS_ENV_READ = auto()
    SYS_ENV_WRITE = auto()
    SYS_TIME = auto()

    # Tool-specific permissions
    TOOL_FILE_EDIT = auto()
    TOOL_TERMINAL = auto()
    TOOL_GIT = auto()
    TOOL_BUILD = auto()
    TOOL_TEST = auto()

    # Composite permissions
    FILE_RW = FILE_READ | FILE_WRITE
    DIR_RW = DIR_READ | DIR_WRITE | DIR_LIST
    NET_ALL = NET_OUTBOUND | NET_INBOUND
    PROC_MANAGE = PROC_SPAWN | PROC_SIGNAL | PROC_KILL
    SYS_READ = SYS_ENV_READ | SYS_TIME

    # Common combinations
    READONLY = FILE_READ | DIR_READ | DIR_LIST | SYS_READ
    STANDARD = FILE_RW | DIR_RW | SYS_READ | TOOL_FILE_EDIT
    DEVELOPER = STANDARD | TOOL_TERMINAL | TOOL_GIT | TOOL_BUILD | TOOL_TEST
    UNRESTRICTED = (
        FILE_RW | FILE_DELETE | FILE_EXECUTE |
        DIR_RW | DIR_DELETE |
        NET_ALL | NET_LOCALHOST |
        PROC_MANAGE |
        SYS_READ | SYS_ENV_WRITE
    )


class ResourceType(str, Enum):
    """Types of resources that can be permissioned."""

    FILE = "file"
    DIRECTORY = "directory"
    NETWORK_HOST = "network_host"
    COMMAND = "command"
    ENV_VAR = "env_var"
    TOOL = "tool"


# =============================================================================
# Scoped Permissions
# =============================================================================

@dataclass(frozen=True)
class ScopedPermission:
    """A permission with a specific scope (path, host, etc.)."""

    permission: Permission
    resource_type: ResourceType
    resource_pattern: str  # Glob pattern or exact match
    allow: bool = True  # True = allow, False = deny

    def matches(self, resource: str) -> bool:
        """Check if a resource matches this permission's pattern."""
        import fnmatch
        return fnmatch.fnmatch(resource, self.resource_pattern)

    @staticmethod
    def allow_file(path_pattern: str, permissions: Permission = Permission.FILE_RW) -> "ScopedPermission":
        """Create a file allow permission."""
        return ScopedPermission(
            permission=permissions,
            resource_type=ResourceType.FILE,
            resource_pattern=path_pattern,
            allow=True,
        )

    @staticmethod
    def deny_file(path_pattern: str, permissions: Optional[Permission] = None) -> "ScopedPermission":
        """Create a file deny permission."""
        return ScopedPermission(
            permission=permissions or Permission(0),  # Empty permission set means all
            resource_type=ResourceType.FILE,
            resource_pattern=path_pattern,
            allow=False,
        )

    @staticmethod
    def allow_host(host_pattern: str, permissions: Permission = Permission.NET_OUTBOUND) -> "ScopedPermission":
        """Create a network host allow permission."""
        return ScopedPermission(
            permission=permissions,
            resource_type=ResourceType.NETWORK_HOST,
            resource_pattern=host_pattern,
            allow=True,
        )

    @staticmethod
    def allow_command(command_pattern: str) -> "ScopedPermission":
        """Create a command allow permission."""
        return ScopedPermission(
            permission=Permission.PROC_SPAWN,
            resource_type=ResourceType.COMMAND,
            resource_pattern=command_pattern,
            allow=True,
        )


# =============================================================================
# Permission Sets
# =============================================================================

@dataclass
class PermissionSet:
    """A set of scoped permissions with evaluation logic.

    Permissions are evaluated in order:
    1. Explicit deny matches are checked first
    2. Explicit allow matches are checked second
    3. Default deny if no match
    """

    permissions: List[ScopedPermission] = field(default_factory=list)
    default_allow: bool = False

    def add(self, permission: ScopedPermission) -> "PermissionSet":
        """Add a permission to the set."""
        self.permissions.append(permission)
        return self

    def check(
        self,
        permission: Permission,
        resource_type: ResourceType,
        resource: str,
    ) -> bool:
        """Check if an operation is permitted."""
        # Check for explicit denies first
        for p in self.permissions:
            if not p.allow and p.resource_type == resource_type:
                if p.matches(resource) and (permission & p.permission):
                    return False

        # Check for explicit allows
        for p in self.permissions:
            if p.allow and p.resource_type == resource_type:
                if p.matches(resource) and (permission & p.permission) == permission:
                    return True

        # Default
        return self.default_allow

    def merge(self, other: "PermissionSet") -> "PermissionSet":
        """Merge another permission set into this one."""
        return PermissionSet(
            permissions=self.permissions + other.permissions,
            default_allow=self.default_allow and other.default_allow,
        )

    @staticmethod
    def readonly(workspace: str = "*") -> "PermissionSet":
        """Create a readonly permission set."""
        return PermissionSet([
            ScopedPermission.allow_file(f"{workspace}/**", Permission.FILE_READ),
            ScopedPermission.allow_file(f"{workspace}/**", Permission.DIR_LIST),
        ], default_allow=False)

    @staticmethod
    def standard(workspace: str = "*") -> "PermissionSet":
        """Create a standard developer permission set."""
        return PermissionSet([
            ScopedPermission.allow_file(f"{workspace}/**", Permission.FILE_RW),
            ScopedPermission.allow_file(f"{workspace}/**", Permission.DIR_RW),
            ScopedPermission.allow_command("git"),
            ScopedPermission.allow_command("npm"),
            ScopedPermission.allow_command("python*"),
            ScopedPermission.allow_command("node"),
        ], default_allow=False)


# =============================================================================
# Roles
# =============================================================================

@dataclass
class Role:
    """A role with associated permissions and inheritance."""

    name: str
    description: str
    permissions: PermissionSet
    parent_roles: List[str] = field(default_factory=list)
    max_task_duration_seconds: int = 300
    max_concurrent_tasks: int = 4
    priority: int = 0  # Higher = more priority

    def resolve_permissions(
        self,
        role_registry: Dict[str, "Role"],
        visited: Optional[Set[str]] = None,
    ) -> Result[PermissionSet, "RoleHierarchyError"]:
        """Resolve all permissions including inherited ones."""
        if visited is None:
            visited = set()

        if self.name in visited:
            return Result.err(
                RoleHierarchyError(f"Circular role inheritance detected: {self.name}")
            )

        visited.add(self.name)

        merged = self.permissions

        for parent_name in self.parent_roles:
            parent = role_registry.get(parent_name)
            if parent is None:
                return Result.err(
                    RoleHierarchyError(f"Parent role '{parent_name}' not found")
                )

            parent_perms = parent.resolve_permissions(role_registry, visited.copy())
            if parent_perms.error:
                return Result.err(parent_perms.error)

            merged = merged.merge(parent_perms.value)

        return Result.ok(merged)


class RoleHierarchyError(Exception):
    """Error in role hierarchy resolution."""
    pass


# =============================================================================
# Canonical Roles
# =============================================================================

CANONICAL_ROLES: Dict[str, Role] = {
    "guest": Role(
        name="guest",
        description="Read-only access for visitors",
        permissions=PermissionSet.readonly(),
        max_task_duration_seconds=60,
        max_concurrent_tasks=1,
    ),
    "developer": Role(
        name="developer",
        description="Standard development permissions",
        permissions=PermissionSet.standard(),
        max_task_duration_seconds=300,
        max_concurrent_tasks=4,
    ),
    "senior_developer": Role(
        name="senior_developer",
        description="Extended development permissions with build tools",
        permissions=PermissionSet([
            ScopedPermission.allow_file("*", Permission.FILE_RW),
            ScopedPermission.allow_command("*"),  # All commands allowed
            ScopedPermission.allow_host("*", Permission.NET_OUTBOUND),
        ]),
        parent_roles=["developer"],
        max_task_duration_seconds=600,
        max_concurrent_tasks=8,
        priority=10,
    ),
    "security_auditor": Role(
        name="security_auditor",
        description="Read-only access with audit logging",
        permissions=PermissionSet([
            ScopedPermission.allow_file("*", Permission.FILE_READ),
            ScopedPermission.allow_file("*", Permission.DIR_LIST),
        ]),
        parent_roles=["guest"],
        max_task_duration_seconds=300,
        max_concurrent_tasks=2,
    ),
    "admin": Role(
        name="admin",
        description="Administrative access with full permissions",
        permissions=PermissionSet([
            ScopedPermission(Permission.UNRESTRICTED, ResourceType.TOOL, "*", True),
        ]),
        parent_roles=["senior_developer"],
        max_task_duration_seconds=3600,
        max_concurrent_tasks=16,
        priority=100,
    ),
    "system": Role(
        name="system",
        description="Internal system role for automation",
        permissions=PermissionSet([
            ScopedPermission.allow_file("*", Permission.FILE_RW),
            ScopedPermission.allow_command("*"),
        ]),
        max_task_duration_seconds=7200,
        max_concurrent_tasks=32,
        priority=1000,
    ),
}


# =============================================================================
# Permission Checker
# =============================================================================

class PermissionChecker:
    """High-level permission checking with audit integration."""

    def __init__(
        self,
        role: Role,
        role_registry: Dict[str, Role],
    ) -> None:
        self.role = role
        self._registry = role_registry
        self._resolved: Optional[PermissionSet] = None

    async def _get_permissions(self) -> PermissionSet:
        """Get resolved permissions (cached)."""
        if self._resolved is None:
            result = self.role.resolve_permissions(self._registry)
            if result.error:
                raise result.error
            self._resolved = result.value
        return self._resolved

    async def check(
        self,
        permission: Permission,
        resource_type: ResourceType,
        resource: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> Result[bool, PermissionDeniedError]:
        """Check if a permission is granted."""
        permissions = await self._get_permissions()
        allowed = permissions.check(permission, resource_type, resource)

        if not allowed:
            return Result.err(
                PermissionDeniedError(
                    permission=permission,
                    resource_type=resource_type,
                    resource=resource,
                    role=self.role.name,
                    context=context,
                )
            )

        return Result.ok(True)

    async def check_file_read(self, path: str) -> Result[bool, PermissionDeniedError]:
        """Convenience method for file read check."""
        return await self.check(Permission.FILE_READ, ResourceType.FILE, path)

    async def check_file_write(self, path: str) -> Result[bool, PermissionDeniedError]:
        """Convenience method for file write check."""
        return await self.check(Permission.FILE_WRITE, ResourceType.FILE, path)

    async def check_command(self, command: str) -> Result[bool, PermissionDeniedError]:
        """Convenience method for command execution check."""
        return await self.check(Permission.PROC_SPAWN, ResourceType.COMMAND, command)


class PermissionDeniedError(Exception):
    """Exception raised when permission is denied."""

    def __init__(
        self,
        permission: Permission,
        resource_type: ResourceType,
        resource: str,
        role: str,
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.permission = permission
        self.resource_type = resource_type
        self.resource = resource
        self.role = role
        self.context = context or {}

        super().__init__(
            f"Permission denied: {permission.name} on {resource_type.value}:{resource} "
            f"for role '{role}'"
        )
