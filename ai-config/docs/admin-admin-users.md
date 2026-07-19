# Admin Users Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P3 - Secondary Features

## Quick Facts

- **Component**: `src/components/admin/AdminUsersManager.tsx` (~34KB)
- **API Endpoints**: `/api/admin`, `/api/admin/[id]`, `/api/auth/*`
- **Database Tables**: `adminUsers`, `authSessions`, `adminWebauthnCredentials`, `adminEmailVerificationTokens`
- **Permissions Required**: `admin-users:manage` (superadmin only)

## What This Page Manages

Admin Users Management handles administrative accounts:

- Create/edit admin users
- Role assignment
- 2FA enforcement
- Session management
- Password reset
- Email verification

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
