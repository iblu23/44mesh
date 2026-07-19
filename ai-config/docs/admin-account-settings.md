# Account Settings - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P4 - Settings & Account

## Quick Facts

- **Component**: `src/components/admin/AccountSettings.tsx` (~33KB)
- **API Endpoints**: `/api/auth/password`, `/api/auth/2fa/*`, `/api/auth/me`
- **Database Tables**: `adminUsers`, `authSessions`, `adminWebauthnCredentials`, `passwordHistory`
- **Permissions Required**: Authenticated user

## What This Page Manages

Account Settings handles personal admin account:

- Profile information (name, email)
- Password change
- 2FA setup (TOTP, WebAuthn)
- Active sessions management
- Password history (NIST compliance)

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
