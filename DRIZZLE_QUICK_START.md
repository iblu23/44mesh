# Drizzle ORM - Quick Start Guide

## Status: ✅ All Files Ready

All Drizzle ORM migration files have been prepared and are ready for installation and testing.

**Zero existing code modified** - completely safe to proceed.

---

## Step-by-Step Installation

### 1. Install Dependencies (2 minutes)

```bash
npm install drizzle-orm
npm install --save-dev drizzle-kit
```

### 2. Validate Schema Against Database (1 minute)

```bash
npx drizzle-kit pull
```

This introspects your existing PostgreSQL database and validates the schema matches what we've defined.

### 3. Run Validation Script (1 minute)

```bash
npx tsx scripts/validate-drizzle-migration.ts
```

Expected output:

```
✅ Drizzle Connection: Drizzle ORM connected successfully
✅ Raw SQL Connection: Raw SQL query() via Drizzle pool works
✅ Table Count: staff: Counts match
✅ Table Count: news: Counts match
...
✨ All validations passed! Drizzle ORM is ready to use.
```

### 4. Type Check (30 seconds)

```bash
npm run typecheck
```

Should pass with zero errors after installation.

---

## Migration Execution Plan

### Phase 1: Low-Risk Routes (Start Here) ⭐

Migrate these routes first - they're simple read-only GET endpoints:

**Priority 1 (Easiest):**

- [ ] `src/app/api/specialties/route.ts` - Simple SELECT with WHERE
- [ ] `src/app/api/testimonials/route.ts` - SELECT with ORDER BY
- [ ] `src/app/api/gallery-sections/route.ts` - SELECT with subquery

**Priority 2 (Medium):**

- [ ] `src/app/api/services/route.ts` - SELECT with translations
- [ ] `src/app/api/procedures/route.ts` - SELECT with translations
- [ ] `src/app/api/news/route.ts` - Paginated SELECT with translations

### Phase 2: Routes with Joins

- [ ] `src/app/api/news/[slug]/route.ts` - JOIN with staff
- [ ] `src/app/api/procedures/[slugOrId]/route.ts` - Multiple JOINs
- [ ] `src/app/api/services/[slug]/route.ts` - Simple queries

### Phase 3: Complex Routes

- [ ] `src/app/api/dashboard/stats/route.ts` - Aggregations
- [ ] `src/app/api/bookings/route.ts` - Complex filtering
- [ ] `src/app/api/bookings/available-slots/route.ts` - Date calculations

### Phase 4: Write Operations

- [ ] `src/app/api/staff/route.ts` - INSERT operations
- [ ] `src/app/api/procedures/[slugOrId]/route.ts` - UPDATE operations
- [ ] All DELETE endpoints

---

## Example: First Migration

Let's migrate `src/app/api/specialties/route.ts` as the first example.

### Current Code:

```typescript
// src/app/api/specialties/route.ts
import { NextRequest } from 'next/server';
import { query } from '@/db/drizzle';

export async function GET(request: NextRequest) {
    try {
        const activeOnly = request.nextUrl.searchParams.get('active_only') ?? 'true';
        const whereClause = activeOnly === 'true' ? 'WHERE is_active = 1' : '';

        const { rows } = await query(
            `SELECT * FROM specialties ${whereClause} ORDER BY order_index ASC`
        );
        return Response.json({ success: true, data: rows });
    } catch (error) {
        return Response.json(
            { success: false, error: 'Failed to fetch specialties' },
            { status: 500 }
        );
    }
}
```

### Migrated Code:

```typescript
// src/app/api/specialties/route.ts
import { NextRequest } from 'next/server';
import { db, success, error } from '@/db/drizzle';
import { specialties } from '@/db/schema';
import { eq, asc } from 'drizzle-orm';

export async function GET(request: NextRequest) {
    try {
        const activeOnly = request.nextUrl.searchParams.get('active_only') ?? 'true';

        let query = db.select().from(specialties).orderBy(asc(specialties.orderIndex));

        const rows =
            activeOnly === 'true' ? await query.where(eq(specialties.isActive, 1)) : await query;

        return success(rows);
    } catch (err) {
        console.error('Error fetching specialties:', err);
        return error('Failed to fetch specialties', 500);
    }
}
```

**Changes Made:**

1. Import `db` from `@/db/drizzle` and use Drizzle schema/operators
2. Import `specialties` table schema
3. Import `eq`, `asc` operators from `drizzle-orm`
4. Replace raw SQL with type-safe query builder
5. Use `success()` and `error()` helpers from `@/db/drizzle`

**Test:**

```bash
curl http://localhost:3000/api/specialties?active_only=true
```

---

## Testing Each Migration

After migrating each route:

```bash
# 1. Type check
npm run typecheck

# 2. Start dev server
npm run dev

# 3. Test the route
curl http://localhost:3000/api/[your-route]

# 4. Compare with original response structure
# Response should be identical

# 5. Check logs for SQL queries (in dev mode)
# Drizzle logs all queries in development
```

---

## Rollback Safety

**If anything breaks:**

1. Each file is independent - just revert the specific file
2. Old `query()` function still works - instant rollback
3. No database changes made - schema unchanged
4. Git revert available for any commit

**Rollback command:**

```bash
git checkout HEAD -- src/app/api/[route-file].ts
```

---

## Files Created

### Core Infrastructure

- ✅ `src/db/schema.ts` - Complete database schema (25+ tables)
- ✅ `src/db/drizzle.ts` - Database client configuration
- ✅ `src/db/helpers.ts` - Reusable query utilities
- ✅ `drizzle.config.ts` - Drizzle Kit configuration

### Documentation

- ✅ `DRIZZLE_MIGRATION_GUIDE.md` - Comprehensive migration guide
- ✅ `DRIZZLE_PACKAGE_UPDATES.md` - Package.json changes needed
- ✅ `DRIZZLE_QUICK_START.md` - This file
- ✅ `scripts/validate-drizzle-migration.ts` - Validation script

### Example Migrations (Reference)

- See `DRIZZLE_MIGRATION_GUIDE.md` for 8+ detailed examples

---

## NPM Scripts to Add

Add these to your `package.json` scripts section:

```json
{
    "db:pull": "drizzle-kit pull",
    "db:push": "drizzle-kit push",
    "db:studio": "drizzle-kit studio",
    "db:validate": "tsx scripts/validate-drizzle-migration.ts"
}
```

---

## When You're Ready

### Option A: Start Now ⚡

```bash
# Install
npm install drizzle-orm
npm install --save-dev drizzle-kit

# Validate
npx drizzle-kit pull
npx tsx scripts/validate-drizzle-migration.ts

# Migrate first route
# Edit: src/app/api/specialties/route.ts

# Test
npm run dev
curl http://localhost:3000/api/specialties
```

### Option B: Review First 📖

1. Read `DRIZZLE_MIGRATION_GUIDE.md`
2. Review `src/db/schema.ts` to verify all tables
3. Check `src/db/helpers.ts` for available utilities
4. Examine example migrations in the guide

### Option C: Staged Rollout 🎯

1. Install dependencies on a feature branch
2. Migrate 1-2 routes
3. Deploy to preview environment
4. Test thoroughly
5. Merge to main once validated

---

## Support

**Documentation:**

- Local: `DRIZZLE_MIGRATION_GUIDE.md` (comprehensive guide)
- Drizzle Docs: https://orm.drizzle.team/docs/overview

**Need Help?**

- Check example migrations in `DRIZZLE_MIGRATION_GUIDE.md`
- Run validation: `npm run db:validate`
- Open Drizzle Studio: `npm run db:studio` (visual DB browser)

---

## Success Criteria

✅ All tests pass
✅ Type checking passes
✅ Response structures unchanged
✅ Performance equal or better
✅ No runtime errors
✅ Backward compatibility maintained

---

## Timeline Estimate

- **Installation & Validation:** 5 minutes
- **First route migration:** 15 minutes
- **Each subsequent route:** 10-15 minutes
- **Full migration (60+ routes):** 2-3 weeks (incremental)

---

**Ready to proceed?** Start with Option A above! 🚀
