---
trigger: model_decision
description: Common patterns for the ALIEN platform
---

# Common Patterns

## API Response Format

All API routes must return:

```typescript
interface ApiResponse<T> {
  success: boolean
  data?: T
  error?: string
  meta?: {
    total: number
    page: number
    limit: number
  }
}
```

Use `lib/withErrorHandling.ts` to enforce this pattern.

## Pagination Standard

```typescript
{
  success: true,
  data: T[],
  pagination: {
    page: number;
    pageSize: number;
    totalCount: number;
    totalPages: number;
    hasMore: boolean;
  }
}
```

## Custom Hooks Pattern

```typescript
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState<T>(value)

  useEffect(() => {
    const handler = setTimeout(() => setDebouncedValue(value), delay)
    return () => clearTimeout(handler)
  }, [value, delay])

  return debouncedValue
}
```

## Repository Pattern

```typescript
interface Repository<T> {
  findAll(filters?: Filters): Promise<T[]>
  findById(id: string): Promise<T | null>
  create(data: CreateDto): Promise<T>
  update(id: string, data: UpdateDto): Promise<T>
  delete(id: string): Promise<void>
}
```

## Theme Token Usage

Safari-safe pattern for all glassmorphism components:

```css
background: rgba(var(--token-rgb), 0.65);
backdrop-filter: blur(20px);
```

Bump `THEME_STORAGE_VERSION` in `src/data/themePresets.ts` when schema changes.

## i18n Pattern

Never hardcode user-facing strings. Use next-intl:

```typescript
import { useTranslations } from 'next-intl'
const t = useTranslations('ComponentName')
return <p>{t('messageKey')}</p>
```

Locales: `pl`, `en`, `de` only.

## Notes

- Follow `src/app/i18n/request.ts` and `src/app/i18n/routing.ts` for i18n setup
- Use `src/data/themePresets.ts` as theme source of truth
- API routes in `src/app/api/**/route.ts` only
