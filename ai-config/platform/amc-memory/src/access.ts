import type { AccessControls, AccessLevel } from './types';

function hasRoleMatch(required: string[], actorRoles: string[]): boolean {
  if (required.length === 0) {
    return true;
  }
  const actorSet = new Set(actorRoles.map((role) => role.trim().toLowerCase()));
  return required.some((role) => actorSet.has(role.trim().toLowerCase()));
}

export function canAccess(
  accessLevel: AccessLevel,
  accessControls: AccessControls,
  actorRoles: string[],
  hasApproval = false,
): boolean {
  if (accessLevel === 'public') {
    return true;
  }

  if (!hasRoleMatch(accessControls.roles, actorRoles)) {
    return false;
  }

  if (accessLevel === 'restricted' || accessControls.approval_required) {
    return hasApproval;
  }

  return true;
}
