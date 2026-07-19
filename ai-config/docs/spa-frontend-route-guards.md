# SPA Frontend Route Guards with React Router

## Purpose

This guide provides a production-ready approach for protecting frontend routes in a modern React single-page application using React Router and role-based access control.

It is intentionally framed as a complement to backend authorization, not a replacement for it.

## Why Client-Side Route Guards Still Matter

Frontend route guards are not a security boundary on their own. A user can still inspect or manipulate browser state. The backend must remain the source of truth for authorization.

Client-side guards are still necessary because they:

1. Prevent unauthorized users from seeing protected screens while the app is running.
2. Improve UX by redirecting users immediately instead of waiting for every protected page to fail with a `403`.
3. Keep route transitions consistent with current session state.
4. Reduce accidental rendering of sensitive UI controls for users who do not have access.
5. Provide a fast recovery path when tokens expire or sessions are revoked.

The rule is simple:

- Backend authorization protects the data.
- Frontend route guards protect the experience.

## Recommended Architecture

For a production SPA, use four layers together:

1. **Backend session validation**
   Your API verifies the session token and enforces RBAC on every protected request.
2. **Frontend auth state**
   A React auth provider stores `user`, `status`, and `roles` derived from a session endpoint.
3. **Route guard layer**
   React Router wrappers such as `<ProtectedRoute />` or a HOC decide whether a route may render.
4. **Session synchronization**
   The frontend revalidates session state on app boot, tab changes, refresh events, and `401` responses.

## Threat Model Reminder

Frontend route guards do **not** protect against:

- forged browser state
- hand-crafted API requests
- token replay
- privilege escalation through modified JavaScript

Those concerns belong to the backend.

## Production Directory Layout

```text
src/
  auth/
    auth-types.ts
    auth-storage.ts
    auth-api.ts
    AuthProvider.tsx
    useAuth.ts
    withAuthorization.tsx
    ProtectedRoute.tsx
  pages/
    LoginPage.tsx
    NoAccessPage.tsx
    DashboardPage.tsx
    AdminPage.tsx
    SuperAdminPage.tsx
  router/
    router.tsx
```

## Role Model

This guide assumes these roles:

```ts
export type AppRole = 'user' | 'admin' | 'superadmin';
```

If your backend also supports granular permissions, keep those on the server and expose only the minimum needed frontend claims.

---

## 1. Auth Types

Create a typed auth contract that mirrors the backend session payload.

```ts
// src/auth/auth-types.ts
export type AppRole = 'user' | 'admin' | 'superadmin';

export type AuthUser = {
    id: string;
    email: string;
    role: AppRole;
    permissions: string[];
};

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated';

export type AuthSessionResponse = {
    success: true;
    data: {
        user: AuthUser;
        expiresAt: string;
    };
};

export type AuthErrorResponse = {
    success: false;
    error: string;
};
```

---

## 2. Session Persistence and Cross-Tab Sync

Do not store sensitive tokens in local storage when an HTTP-only cookie is possible. Prefer:

1. HTTP-only refresh or session cookie managed by the backend.
2. In-memory access state in the SPA.
3. Optional cached user snapshot in `sessionStorage` for fast boot.

This pattern matches the same fast-path principle already used in this repository's client auth flow.

```ts
// src/auth/auth-storage.ts
import type { AuthUser } from './auth-types';

const AUTH_CACHE_KEY = 'spa.auth.user';
const AUTH_CHANNEL = 'spa-auth-channel';

type CachedAuthState = {
    user: AuthUser;
    cachedAt: number;
};

export function readCachedUser(maxAgeMs: number): AuthUser | null {
    try {
        const raw = window.sessionStorage.getItem(AUTH_CACHE_KEY);
        if (!raw) return null;

        const parsed = JSON.parse(raw) as CachedAuthState;
        if (Date.now() - parsed.cachedAt > maxAgeMs) {
            window.sessionStorage.removeItem(AUTH_CACHE_KEY);
            return null;
        }

        return parsed.user;
    } catch {
        return null;
    }
}

export function writeCachedUser(user: AuthUser): void {
    try {
        window.sessionStorage.setItem(
            AUTH_CACHE_KEY,
            JSON.stringify({ user, cachedAt: Date.now() })
        );
    } catch {
        // Ignore cache write failures. Session validation still comes from the API.
    }
}

export function clearCachedUser(): void {
    try {
        window.sessionStorage.removeItem(AUTH_CACHE_KEY);
    } catch {
        // Ignore.
    }
}

export function publishAuthEvent(event: 'login' | 'logout' | 'refresh'): void {
    if (typeof window === 'undefined') return;
    const channel = new BroadcastChannel(AUTH_CHANNEL);
    channel.postMessage({ event, ts: Date.now() });
    channel.close();
}

export function subscribeToAuthEvents(listener: () => void): () => void {
    if (typeof window === 'undefined') return () => undefined;

    const channel = new BroadcastChannel(AUTH_CHANNEL);
    channel.onmessage = () => listener();

    return () => {
        channel.close();
    };
}
```

---

## 3. Backend Session Synchronization API

The frontend should not trust stale route state forever. It should ask the backend who the current user is.

This session API uses cookies for auth and returns normalized session state.

```ts
// src/auth/auth-api.ts
import type { AuthErrorResponse, AuthSessionResponse } from './auth-types';

async function parseJson<T>(response: Response): Promise<T> {
    return (await response.json()) as T;
}

export async function fetchSession(): Promise<AuthSessionResponse | null> {
    const response = await fetch('/api/auth/session', {
        credentials: 'include',
        headers: {
            Accept: 'application/json',
        },
    });

    if (response.status === 401) {
        return null;
    }

    if (!response.ok) {
        const error = await parseJson<AuthErrorResponse>(response);
        throw new Error(error.error || 'Session validation failed');
    }

    return parseJson<AuthSessionResponse>(response);
}

export async function logout(): Promise<void> {
    await fetch('/api/auth/logout', {
        method: 'POST',
        credentials: 'include',
        headers: {
            'Content-Type': 'application/json',
        },
    });
}
```

### Recommended backend contract

Your backend session token should remain the authority source. The SPA should bootstrap from a response like:

```json
{
    "success": true,
    "data": {
        "user": {
            "id": "42",
            "email": "admin@example.com",
            "role": "admin",
            "permissions": ["dashboard:read", "users:read"]
        },
        "expiresAt": "2026-04-22T12:00:00.000Z"
    }
}
```

---

## 4. Auth Provider

This provider supports:

- startup session bootstrap
- cached fast-path rendering
- backend revalidation
- logout state reset
- cross-tab synchronization

```tsx
// src/auth/AuthProvider.tsx
import {
    createContext,
    useCallback,
    useEffect,
    useMemo,
    useState,
    type PropsWithChildren,
} from 'react';
import { fetchSession, logout as logoutRequest } from './auth-api';
import {
    clearCachedUser,
    publishAuthEvent,
    readCachedUser,
    subscribeToAuthEvents,
    writeCachedUser,
} from './auth-storage';
import type { AuthStatus, AuthUser } from './auth-types';

type AuthContextValue = {
    user: AuthUser | null;
    status: AuthStatus;
    isAuthenticated: boolean;
    refreshSession: () => Promise<void>;
    logout: () => Promise<void>;
};

export const AuthContext = createContext<AuthContextValue | null>(null);

const CACHE_TTL_MS = 1000 * 60 * 10;

export function AuthProvider({ children }: PropsWithChildren) {
    const [user, setUser] = useState<AuthUser | null>(() => {
        if (typeof window === 'undefined') return null;
        return readCachedUser(CACHE_TTL_MS);
    });
    const [status, setStatus] = useState<AuthStatus>(() => (user ? 'authenticated' : 'loading'));

    const refreshSession = useCallback(async () => {
        try {
            const session = await fetchSession();

            if (!session) {
                clearCachedUser();
                setUser(null);
                setStatus('unauthenticated');
                return;
            }

            writeCachedUser(session.data.user);
            setUser(session.data.user);
            setStatus('authenticated');
        } catch {
            clearCachedUser();
            setUser(null);
            setStatus('unauthenticated');
        }
    }, []);

    const logout = useCallback(async () => {
        try {
            await logoutRequest();
        } finally {
            clearCachedUser();
            setUser(null);
            setStatus('unauthenticated');
            publishAuthEvent('logout');
        }
    }, []);

    useEffect(() => {
        void refreshSession();
    }, [refreshSession]);

    useEffect(() => {
        return subscribeToAuthEvents(() => {
            void refreshSession();
        });
    }, [refreshSession]);

    const value = useMemo(
        () => ({
            user,
            status,
            isAuthenticated: status === 'authenticated' && user !== null,
            refreshSession,
            logout,
        }),
        [logout, refreshSession, status, user]
    );

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
```

```tsx
// src/auth/useAuth.ts
import { useContext } from 'react';
import { AuthContext } from './AuthProvider';

export function useAuth() {
    const context = useContext(AuthContext);

    if (!context) {
        throw new Error('useAuth must be used inside <AuthProvider>');
    }

    return context;
}
```

---

## 5. Conditional Rendering Approach

This is the simplest form of client-side protection. It works well when you want page-level control inside a layout or dashboard shell.

```tsx
// src/pages/AdminPanelGate.tsx
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../auth/useAuth';

export function AdminPanelGate() {
    const { user, status } = useAuth();
    const location = useLocation();

    if (status === 'loading') {
        return <div>Checking session...</div>;
    }

    if (!user) {
        return <Navigate to="/login" replace state={{ from: location }} />;
    }

    if (user.role !== 'admin' && user.role !== 'superadmin') {
        return <Navigate to="/no-access" replace />;
    }

    return <section>Admin content goes here.</section>;
}
```

### When to use this approach

Use conditional rendering when:

- a single page has one protected region
- a dashboard layout already owns loading states
- you need custom rendering branches for different roles

---

## 6. Scalable `<ProtectedRoute />` Wrapper

For multi-route SPAs, the wrapper component is the preferred default.

```tsx
// src/auth/ProtectedRoute.tsx
import { Navigate, Outlet, useLocation } from 'react-router-dom';
import { useAuth } from './useAuth';
import type { AppRole } from './auth-types';

type ProtectedRouteProps = {
    allowedRoles: readonly AppRole[];
    redirectTo?: string;
    unauthorizedTo?: string;
};

export function ProtectedRoute({
    allowedRoles,
    redirectTo = '/login',
    unauthorizedTo = '/no-access',
}: ProtectedRouteProps) {
    const { user, status } = useAuth();
    const location = useLocation();

    if (status === 'loading') {
        return <div>Checking session...</div>;
    }

    if (!user) {
        return <Navigate to={redirectTo} replace state={{ from: location }} />;
    }

    if (!allowedRoles.includes(user.role)) {
        return <Navigate to={unauthorizedTo} replace state={{ from: location }} />;
    }

    return <Outlet />;
}
```

### Router usage

```tsx
// src/router/router.tsx
import { createBrowserRouter } from 'react-router-dom';
import { ProtectedRoute } from '../auth/ProtectedRoute';
import { DashboardPage } from '../pages/DashboardPage';
import { AdminPage } from '../pages/AdminPage';
import { SuperAdminPage } from '../pages/SuperAdminPage';
import { LoginPage } from '../pages/LoginPage';
import { NoAccessPage } from '../pages/NoAccessPage';

export const router = createBrowserRouter([
    {
        path: '/login',
        element: <LoginPage />,
    },
    {
        path: '/no-access',
        element: <NoAccessPage />,
    },
    {
        element: <ProtectedRoute allowedRoles={['user', 'admin', 'superadmin']} />,
        children: [
            {
                path: '/dashboard',
                element: <DashboardPage />,
            },
        ],
    },
    {
        element: <ProtectedRoute allowedRoles={['admin', 'superadmin']} />,
        children: [
            {
                path: '/admin',
                element: <AdminPage />,
            },
        ],
    },
    {
        element: <ProtectedRoute allowedRoles={['superadmin']} />,
        children: [
            {
                path: '/root',
                element: <SuperAdminPage />,
            },
        ],
    },
]);
```

### Why this scales well

This wrapper centralizes:

- login redirect behavior
- no-access redirect behavior
- loading state behavior
- role matching logic

That means policy changes happen in one place instead of being duplicated across route files.

---

## 7. HOC Alternative

If the team prefers component composition over nested route wrappers, use a HOC.

```tsx
// src/auth/withAuthorization.tsx
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from './useAuth';
import type { AppRole } from './auth-types';

type AuthorizationOptions = {
    allowedRoles: readonly AppRole[];
    redirectTo?: string;
    unauthorizedTo?: string;
};

export function withAuthorization<TProps>(
    Component: React.ComponentType<TProps>,
    { allowedRoles, redirectTo = '/login', unauthorizedTo = '/no-access' }: AuthorizationOptions
) {
    return function AuthorizedComponent(props: TProps) {
        const { user, status } = useAuth();
        const location = useLocation();

        if (status === 'loading') {
            return <div>Checking session...</div>;
        }

        if (!user) {
            return <Navigate to={redirectTo} replace state={{ from: location }} />;
        }

        if (!allowedRoles.includes(user.role)) {
            return <Navigate to={unauthorizedTo} replace state={{ from: location }} />;
        }

        return <Component {...props} />;
    };
}
```

### HOC usage

```tsx
import { withAuthorization } from '../auth/withAuthorization';
import { BillingSettingsPage } from './BillingSettingsPage';

export const ProtectedBillingSettingsPage = withAuthorization(BillingSettingsPage, {
    allowedRoles: ['admin', 'superadmin'],
});
```

Use the HOC when route elements are already declared elsewhere and the team wants page-level encapsulation.

---

## 8. Array-Based Route Automation

To avoid repetitive route configuration, store route metadata in one place and build the router from it.

```tsx
// src/router/router.tsx
import { createBrowserRouter } from 'react-router-dom';
import { ProtectedRoute } from '../auth/ProtectedRoute';
import type { AppRole } from '../auth/auth-types';

type ProtectedRouteConfig = {
    path: string;
    element: React.ReactNode;
    roles: readonly AppRole[];
};

const protectedRoutes: ProtectedRouteConfig[] = [
    {
        path: '/dashboard',
        element: <div>Dashboard</div>,
        roles: ['user', 'admin', 'superadmin'],
    },
    {
        path: '/admin/users',
        element: <div>User management</div>,
        roles: ['admin', 'superadmin'],
    },
    {
        path: '/system/config',
        element: <div>System configuration</div>,
        roles: ['superadmin'],
    },
];

export const router = createBrowserRouter([
    {
        path: '/login',
        element: <div>Login</div>,
    },
    {
        path: '/no-access',
        element: <div>No access</div>,
    },
    ...protectedRoutes.map((route) => ({
        element: <ProtectedRoute allowedRoles={route.roles} />,
        children: [
            {
                path: route.path,
                element: route.element,
            },
        ],
    })),
]);
```

This pattern is useful when you have many protected pages and want one declarative route policy table.

---

## 9. Unauthorized Access Handling

There are two failure paths and they should be treated differently.

### Unauthenticated user

The user has no valid session.

Recommended behavior:

- redirect to `/login`
- preserve the attempted URL in router state
- after login, redirect back to the original route if still authorized

```tsx
// src/pages/LoginPage.tsx
import { useLocation, useNavigate } from 'react-router-dom';

export function LoginPage() {
    const navigate = useNavigate();
    const location = useLocation();
    const destination = (location.state as { from?: Location })?.from?.pathname ?? '/dashboard';

    async function handleLoginSuccess() {
        navigate(destination, { replace: true });
    }

    return <button onClick={handleLoginSuccess}>Sign in</button>;
}
```

### Authenticated but forbidden user

The user is logged in, but their role is insufficient.

Recommended behavior:

- redirect to `/no-access`
- do not loop them back to login
- show a calm explanation and a safe navigation path

```tsx
// src/pages/NoAccessPage.tsx
import { Link } from 'react-router-dom';

export function NoAccessPage() {
    return (
        <main>
            <h1>Access restricted</h1>
            <p>Your current account does not have permission to open this area.</p>
            <Link to="/dashboard">Return to dashboard</Link>
        </main>
    );
}
```

---

## 10. Syncing Frontend Route State with Backend Session Tokens

This is the most important production concern.

Frontend route state becomes stale whenever:

- the token expires
- the session is revoked from another device
- the user signs out in another tab
- the backend changes the user's role

### Recommended synchronization rules

1. **Bootstrap from `/api/auth/session` on application startup**
   Never assume a cached user is still valid.
2. **Use HTTP-only cookies for the real session token**
   Let the backend own refresh and expiration.
3. **Keep only non-sensitive user claims in React state**
   Such as `id`, `email`, `role`, and a small permission list.
4. **On every `401`, clear auth state and redirect to login**
   This prevents broken half-authenticated states.
5. **On every `403`, keep the session but redirect to no-access**
   The user is authenticated, just not authorized.
6. **Revalidate on tab focus or visibility change**
   This catches background revocations.
7. **Use `BroadcastChannel` to synchronize login/logout across tabs**
   This avoids stale local route state.

### Example fetch wrapper

```ts
// src/auth/fetch-with-session.ts
import { clearCachedUser, publishAuthEvent } from './auth-storage';

export async function fetchWithSession(input: RequestInfo | URL, init?: RequestInit) {
    const response = await fetch(input, {
        ...init,
        credentials: 'include',
    });

    if (response.status === 401) {
        clearCachedUser();
        publishAuthEvent('logout');
        window.location.assign('/login');
        return response;
    }

    if (response.status === 403) {
        window.location.assign('/no-access');
        return response;
    }

    return response;
}
```

### Focus revalidation

```tsx
useEffect(() => {
    function onFocus() {
        void refreshSession();
    }

    window.addEventListener('focus', onFocus);
    document.addEventListener('visibilitychange', onFocus);

    return () => {
        window.removeEventListener('focus', onFocus);
        document.removeEventListener('visibilitychange', onFocus);
    };
}, [refreshSession]);
```

For `visibilitychange`, check `document.visibilityState === 'visible'` if you want to avoid unnecessary refreshes.

---

## 11. Best Practices

1. **Treat client-side guards as UX controls, not as security controls.**
2. **Keep the backend as the authorization source of truth.**
3. **Prefer route wrappers for consistency across many routes.**
4. **Use conditional rendering for local page sections when route-level wrappers are too coarse.**
5. **Keep the session token in an HTTP-only cookie whenever possible.**
6. **Cache only the minimum non-sensitive user shape in browser storage.**
7. **Separate unauthenticated redirects from forbidden redirects.**
8. **Preserve the attempted destination when redirecting to login.**
9. **Revalidate on boot, focus, and cross-tab auth events.**
10. **Never rely on the frontend role alone for API access.**

---

## 12. Recommended Default Pattern

For most production SPAs, the safest default is:

1. `AuthProvider` bootstraps from `/api/auth/session`
2. `sessionStorage` caches a short-lived user snapshot for fast route transitions
3. `<ProtectedRoute allowedRoles={...} />` protects route groups
4. `fetchWithSession()` normalizes `401` and `403` behavior
5. the backend re-checks every protected API request

That gives you a fast UI, predictable redirects, and consistent behavior when tokens or roles change.

---

## 13. Mapping to Existing ALIEN Patterns

This repository is not a React Router SPA, but the production principles above align with patterns already present here:

- [src/components/ProtectedRoute.tsx](/home/iblu/ALIEN/src/components/ProtectedRoute.tsx) uses a fast cached client-side auth check with background revalidation.
- [src/hooks/useSessionCache.ts](/home/iblu/ALIEN/src/hooks/useSessionCache.ts) already demonstrates short-lived session-backed client caching.
- [src/features/auth/services/client.ts](/home/iblu/ALIEN/src/features/auth/services/client.ts) centralizes current-user retrieval and logout reset behavior.
- [src/server/security/rbac.ts](/home/iblu/ALIEN/src/server/security/rbac.ts) remains the backend RBAC authority pattern.

If this application later adds a React Router-driven SPA surface, the code in this guide can be adapted directly while keeping the backend authorization model unchanged.

---

## 14. Next App Router Adaptation for ALIEN

ALIEN uses Next.js App Router, locale-prefixed admin routes, and httpOnly cookie-backed auth. The equivalent RBAC UX pattern in this app is implemented with a client-side access provider plus a route gate.

### ALIEN flow

1. `AdminSessionManager` verifies `/api/auth/me` with cache bypass.
2. `AdminAccessProvider` exposes `user`, `status`, `hasRole()`, and `hasPermission()`.
3. `ProtectedRoute` enforces role and permission checks using `next/navigation` redirects.
4. authenticated-but-forbidden users go to `/{locale}/admin/no-access`.
5. unauthenticated users go to `/{locale}/admin/login?redirectTo=...`.

### ALIEN implementation references

- [src/components/admin/AdminSessionManager.tsx](/home/iblu/ALIEN/src/components/admin/AdminSessionManager.tsx)
- [src/features/auth/components/AdminAccessContext.tsx](/home/iblu/ALIEN/src/features/auth/components/AdminAccessContext.tsx)
- [src/components/ProtectedRoute.tsx](/home/iblu/ALIEN/src/components/ProtectedRoute.tsx)
- [src/features/auth/components/PermissionGate.tsx](/home/iblu/ALIEN/src/features/auth/components/PermissionGate.tsx)
- [src/app/[locale]/(admin)/admin/no-access/page.tsx](</home/iblu/ALIEN/src/app/[locale]/(admin)/admin/no-access/page.tsx>)

### Route-level usage in Next

```tsx
<ProtectedRoute allowedRoles={['admin', 'superadmin']} requiredPermissions={['users:read']}>
    <UsersManager />
</ProtectedRoute>
```

### Permission-level UI gating in Next

```tsx
import { PermissionGate } from '@/features/auth/components';

<PermissionGate permissions={['news:publish']}>
    <PublishButton />
</PermissionGate>

<PermissionGate
    permissions={['users:write', 'users:role_assign']}
    requireAll={true}
    fallback={<ReadOnlyBanner />}
>
    <RoleEditor />
</PermissionGate>
```

This pattern cleanly separates:

- route-level access decisions
- component-level permission gating
- backend API authorization

---

## 15. Token Refresh and Silent Renewal in ALIEN

ALIEN already uses short-lived access tokens plus refresh tokens.

### Current token lifecycle

- access token TTL: 15 minutes
- refresh token TTL: 7 days
- transport: httpOnly cookies with `credentials: 'include'`
- refresh endpoint: `/api/auth/refresh`

### Silent renewal behavior

The admin API client transparently attempts a refresh when a protected request returns `401`.

The flow is:

1. protected request gets `401`
2. client calls `/api/auth/refresh`
3. new access token is stored in the admin API client
4. original request is retried once
5. if refresh fails, local auth state is cleared and the app redirects to login

### Proactive renewal behavior

`AdminSessionManager` also triggers a proactive session extension from the inactivity warning modal. After renewal, it re-fetches `/api/auth/me` with cache bypass so role and permission changes are not masked by stale client cache.

### Operational guidance

1. Keep refresh logic centralized in the API client.
2. Revalidate `/api/auth/me` after renewal with cache bypass.
3. Redirect to login only after refresh failure or confirmed unauthenticated state.
4. Redirect to no-access for a valid session with insufficient role or permission.
5. Keep frontend permission claims derived from backend RBAC, not hand-authored in the UI.
