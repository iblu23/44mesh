# Drizzle ORM Migration Guide

## Overview

This guide provides step-by-step instructions for migrating from raw `pg` queries to Drizzle ORM without damaging current behavior.

**Status:** All files prepared, ready to execute migration
**Risk Level:** Low (backward-compatible approach)
**Estimated Time:** Incremental, route-by-route migration

---

## Prerequisites

### 1. Install Dependencies

```bash
npm install drizzle-orm drizzle-kit
npm install --save-dev @types/ws
```

### 2. Verify Database Connection

Ensure `DATABASE_URL` is set in `.env.local`:

```bash
DATABASE_URL=postgresql://user:password@host/database?sslmode=verify-full
```

---

## Migration Strategy

### Approach: **Gradual Parallel Migration**

1. **Use `query`/`db` from `/src/db/drizzle.ts` as the single DB entry point**
2. **Create new Drizzle-based routes** alongside existing ones
3. **Migrate route-by-route** with full testing between each migration
4. **Remove obsolete wrappers only after validation**

### Safety Net

- Existing `query()` from `@/db/drizzle` remains available for raw SQL parity
- All current API routes continue working
- No breaking changes to current behavior
- Easy rollback if issues arise

---

## File Structure

```
/src/db/
  ├── schema.ts          # Complete Drizzle schema (all 25+ tables)
  ├── drizzle.ts         # Database client configuration
  └── helpers.ts         # Reusable query helpers

/drizzle.config.ts       # Drizzle Kit configuration
/drizzle/                # Auto-generated migration files (after pull)
```

---

## Migration Steps

### Phase 1: Setup & Validation (No Code Changes)

1. **Install dependencies**

    ```bash
    npm install drizzle-orm drizzle-kit
    ```

2. **Pull existing schema from database**

    ```bash
    npx drizzle-kit pull
    ```

    This validates that Drizzle schema matches your actual PostgreSQL database.

3. **Verify schema alignment**

    ```bash
    npx drizzle-kit check
    ```

4. **Run type checking**
    ```bash
    npm run typecheck
    ```

### Phase 2: Migrate Simple Routes (Low Risk)

Start with read-only GET endpoints that don't have complex joins.

**Example: Testimonials Route**

Before (raw pg):

```typescript
import { query } from '@/db/drizzle';

const { rows } = await query(
    `SELECT * FROM testimonials WHERE is_visible = 1 ORDER BY created_at DESC LIMIT $1`,
    [limit]
);
```

After (Drizzle):

```typescript
import { db } from '@/db/drizzle';
import { testimonials } from '@/db/schema';
import { eq, desc } from 'drizzle-orm';

const rows = await db
    .select()
    .from(testimonials)
    .where(eq(testimonials.isVisible, 1))
    .orderBy(desc(testimonials.createdAt))
    .limit(limit);
```

### Phase 3: Migrate Routes with Joins

Routes with `JOIN` clauses benefit from Drizzle's type-safe joins.

**Example: News with Author**

Before:

```typescript
const { rows } = await query(
    `SELECT n.*, s.name as author_name
     FROM news n
     LEFT JOIN staff s ON n.author_id = s.id
     WHERE n.slug = $1`,
    [slug]
);
```

After:

```typescript
import { news, staff } from '@/db/schema';

const result = await db
    .select({
        ...news,
        author_name: staff.name,
    })
    .from(news)
    .leftJoin(staff, eq(news.authorId, staff.id))
    .where(eq(news.slug, slug))
    .limit(1);
```

### Phase 4: Migrate Complex Queries

Routes with aggregations, subqueries, and CTEs.

**Example: Dashboard Stats**

Use Drizzle's `sql` template for complex aggregations:

```typescript
import { sql } from 'drizzle-orm';
import { bookings } from '@/db/schema';

const stats = await db
    .select({
        total: sql<number>`count(*)`.as('total'),
        pending: sql<number>`sum(case when ${bookings.status} = 'pending' then 1 else 0 end)`.as(
            'pending'
        ),
        confirmed:
            sql<number>`sum(case when ${bookings.status} = 'confirmed' then 1 else 0 end)`.as(
                'confirmed'
            ),
    })
    .from(bookings);
```

### Phase 5: Migrate Write Operations

INSERT, UPDATE, DELETE operations.

**Example: Create News**

Before:

```typescript
const { rows } = await query(
    `INSERT INTO news (title, slug, content, author_id, is_published)
     VALUES ($1, $2, $3, $4, $5)
     RETURNING *`,
    [title, slug, content, authorId, isPublished ? 1 : 0]
);
```

After:

```typescript
const [created] = await db
    .insert(news)
    .values({
        title,
        slug,
        content,
        authorId,
        isPublished: isPublished ? 1 : 0,
    })
    .returning();
```

### Phase 6: Migrate Translations Helper

Use the `applyTranslations` helper from `src/db/helpers.ts`:

Before:

```typescript
if (lang && lang !== 'pl') {
    const { rows: translations } = await query(
        `SELECT entity_id, field_name, value FROM content_translations
         WHERE entity_type = 'news' AND lang = $1 AND entity_id = ANY($2)`,
        [lang, ids]
    );
    // Manual mapping logic...
}
```

After:

```typescript
import { applyTranslations } from '@/db/helpers';

const translatedRows = await applyTranslations(rows, 'news', lang);
```

---

## Migration Checklist (Per Route)

For each route you migrate:

- [ ] Import Drizzle client and schema
- [ ] Convert SELECT queries to `.select().from()`
- [ ] Convert WHERE clauses to `.where(eq(...))`
- [ ] Convert JOINs to `.leftJoin()` or `.innerJoin()`
- [ ] Convert ORDER BY to `.orderBy()`
- [ ] Convert LIMIT/OFFSET to `.limit()` and `.offset()`
- [ ] Convert INSERT to `.insert().values()`
- [ ] Convert UPDATE to `.update().set().where()`
- [ ] Convert DELETE to `.delete().where()`
- [ ] Update translations logic to use `applyTranslations()` helper
- [ ] Test route with Postman/curl
- [ ] Verify response structure unchanged
- [ ] Check error handling
- [ ] Run type checking: `npm run typecheck`
- [ ] Run tests: `npm test`
- [ ] Deploy to preview environment
- [ ] Validate in production-like environment

---

## Testing Strategy

### 1. Unit Test Each Migrated Route

Create test file for each migrated route:

```typescript
// Example: src/app/api/testimonials/__tests__/route.test.ts
import { GET } from '../route';
import { db } from '@/db/drizzle';
import { testimonials } from '@/db/schema';

describe('GET /api/testimonials', () => {
    it('should return visible testimonials', async () => {
        const request = new Request('http://localhost:3000/api/testimonials?limit=5');
        const response = await GET(request);
        const data = await response.json();

        expect(data.success).toBe(true);
        expect(Array.isArray(data.data)).toBe(true);
    });
});
```

### 2. Integration Tests

Compare old vs new implementation:

```typescript
// Temporarily keep both implementations and compare results
const oldResult = await queryOld(...);
const newResult = await queryNew(...);

expect(newResult).toEqual(oldResult);
```

### 3. Manual Testing Checklist

- [ ] Test with no query parameters
- [ ] Test with all query parameters
- [ ] Test with invalid IDs
- [ ] Test with missing data
- [ ] Test with non-existent slugs
- [ ] Test authentication/authorization
- [ ] Test error responses (400, 404, 500)
- [ ] Test with different languages (pl, en, de)
- [ ] Test pagination edge cases
- [ ] Monitor database query logs

---

## Common Patterns & Conversions

### Pattern 1: Simple SELECT with WHERE

```typescript
// OLD
const { rows } = await query('SELECT * FROM staff WHERE is_active = 1 AND id = $1', [staffId]);

// NEW
const result = await db
    .select()
    .from(staff)
    .where(and(eq(staff.isActive, 1), eq(staff.id, staffId)));
```

### Pattern 2: COUNT queries

```typescript
// OLD
const { rows } = await query('SELECT COUNT(*) as count FROM bookings WHERE status = $1', [status]);
const total = parseInt(rows[0].count);

// NEW
import { count } from 'drizzle-orm';
const [{ total }] = await db
    .select({ total: count() })
    .from(bookings)
    .where(eq(bookings.status, status));
```

### Pattern 3: INSERT with RETURNING

```typescript
// OLD
const { rows } = await query('INSERT INTO services (name, price) VALUES ($1, $2) RETURNING *', [
    name,
    price,
]);
const created = rows[0];

// NEW
const [created] = await db.insert(services).values({ name, price }).returning();
```

### Pattern 4: UPDATE

```typescript
// OLD
await query('UPDATE staff SET is_active = $1, updated_at = CURRENT_TIMESTAMP WHERE id = $2', [
    0,
    staffId,
]);

// NEW
await db.update(staff).set({ isActive: 0, updatedAt: new Date() }).where(eq(staff.id, staffId));
```

### Pattern 5: DELETE

```typescript
// OLD
await query('DELETE FROM specialties WHERE id = $1', [id]);

// NEW
await db.delete(specialties).where(eq(specialties.id, id));
```

### Pattern 6: Complex JOIN with multiple tables

```typescript
// OLD
const { rows } = await query(
    `
    SELECT b.*, s.name as service_name, st.name as staff_name
    FROM bookings b
    LEFT JOIN services s ON b.service_id = s.id
    LEFT JOIN staff st ON b.staff_id = st.id
    WHERE b.id = $1
`,
    [bookingId]
);

// NEW
const result = await db
    .select({
        ...bookings,
        serviceName: services.name,
        staffName: staff.name,
    })
    .from(bookings)
    .leftJoin(services, eq(bookings.serviceId, services.id))
    .leftJoin(staff, eq(bookings.staffId, staff.id))
    .where(eq(bookings.id, bookingId));
```

### Pattern 7: Subqueries

```typescript
// OLD
const { rows } = await query(`
    SELECT gs.*, (SELECT COUNT(*) FROM gallery_section_photos gsp WHERE gsp.section_key = gs.section_key) as photo_count
    FROM gallery_sections gs
`);

// NEW
import { sql } from 'drizzle-orm';
const result = await db
    .select({
        ...gallerySections,
        photoCount: sql<number>`(select count(*) from ${gallerySectionPhotos} where ${gallerySectionPhotos.sectionKey} = ${gallerySections.sectionKey})`,
    })
    .from(gallerySections);
```

### Pattern 8: Transactions

```typescript
// OLD
const client = await pool.connect();
try {
    await client.query('BEGIN');
    await client.query('INSERT INTO ...');
    await client.query('UPDATE ...');
    await client.query('COMMIT');
} catch (e) {
    await client.query('ROLLBACK');
    throw e;
} finally {
    client.release();
}

// NEW
import { transaction } from '@/db/helpers';
await transaction(async (tx) => {
    await tx.insert(...).values(...);
    await tx.update(...).set(...).where(...);
});
// Auto-rollback on error
```

---

## Example: Complete Route Migration

**File:** `src/app/api/specialties/route.ts`

### Before (raw pg):

```typescript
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

### After (Drizzle):

```typescript
import { NextRequest } from 'next/server';
import { db, success, error } from '@/db/drizzle';
import { specialties } from '@/db/schema';
import { eq, asc } from 'drizzle-orm';

export async function GET(request: NextRequest) {
    try {
        const activeOnly = request.nextUrl.searchParams.get('active_only') ?? 'true';

        const query = db.select().from(specialties).orderBy(asc(specialties.orderIndex));

        const rows =
            activeOnly === 'true' ? await query.where(eq(specialties.isActive, 1)) : await query;

        return success(rows);
    } catch (err) {
        console.error('Error fetching specialties:', err);
        return error('Failed to fetch specialties', 500);
    }
}
```

**Changes:**

- Import `db` from `@/db/drizzle` and use typed schema operations
- Import table schema: `specialties` from `@/db/schema`
- Import operators: `eq`, `asc` from `drizzle-orm`
- Use `.select().from()` pattern instead of raw SQL
- Use `.where(eq(...))` instead of WHERE clause
- Use `.orderBy(asc(...))` instead of ORDER BY
- Response helpers remain the same (backward compatible)

---

## Rollback Plan

If issues arise during migration:

### Quick Rollback (per route)

1. Revert the specific route file to previous version
2. Remove Drizzle imports
3. Restore original `query()` function calls
4. Deploy immediately

### Full Rollback

```bash
git revert <migration-commit-hash>
git push
```

The Drizzle files can remain in the codebase without affecting existing routes.

---

## Performance Optimization

### Connection Pooling

Drizzle uses the same Neon serverless pool as current implementation:

- **Cloudflare:** 3 connections max
- **Local:** 10 connections max
- Auto-reconnect on connection errors

### Query Optimization

Drizzle generates optimized SQL with:

- Prepared statements (prevents SQL injection)
- Efficient joins (only selected columns)
- Index hints support
- Query result caching

### Monitoring

```typescript
// Enable query logging in development
export const db = drizzle(pool, {
    schema,
    logger: process.env.NODE_ENV === 'development',
});
```

---

## Validation Script

Create `scripts/validate-drizzle-migration.ts`:

```typescript
import { db } from '@/db/drizzle';
import { query } from '@/db/drizzle';
import { staff } from '@/db/schema';

async function validate() {
    console.log('🔍 Validating Drizzle migration...\n');

    // Test 1: Connection
    try {
        await db.select().from(staff).limit(1);
        console.log('✅ Drizzle connection successful');
    } catch (e) {
        console.error('❌ Drizzle connection failed:', e);
        return false;
    }

    // Test 2: Raw SQL via Drizzle pool still works
    try {
        await query('SELECT 1');
        console.log('✅ Raw SQL connection via Drizzle works');
    } catch (e) {
        console.error('❌ Raw SQL connection failed:', e);
        return false;
    }

    // Test 3: Data integrity
    const drizzleCount = await db.select({ count: sql`count(*)` }).from(staff);
    const { rows: rawCount } = await query('SELECT COUNT(*) as count FROM staff');

    if (drizzleCount[0].count === parseInt(rawCount[0].count)) {
        console.log('✅ Data integrity validated');
    } else {
        console.error('❌ Data count mismatch');
        return false;
    }

    console.log('\n✨ All validations passed!');
    return true;
}

validate();
```

---

## Timeline & Phases

### Week 1: Foundation

- Install dependencies
- Run `drizzle-kit pull` to validate schema
- Migrate 3-5 simple GET routes
- Deploy to preview environment
- Monitor for issues

### Week 2: Core Routes

- Migrate bookings API
- Migrate staff API
- Migrate procedures API
- Full regression testing

### Week 3: Complex Routes

- Migrate dashboard/stats (complex aggregations)
- Migrate translation routes
- Migrate chatbot API

### Week 4: Cleanup & Optimization

- Remove unused `query()` calls
- Add query performance monitoring
- Update documentation
- Final production deployment

---

## Benefits After Migration

✅ **Type Safety:** Compile-time errors for schema mismatches
✅ **Auto-completion:** IDE suggests available columns and tables
✅ **Refactoring Safety:** Rename columns without breaking queries
✅ **SQL Injection Prevention:** Parameterized queries by default
✅ **Easier Testing:** Mock database easily with Drizzle's query builder
✅ **Better Performance:** Optimized SQL generation
✅ **Maintainability:** Clear, readable queries without string concatenation
✅ **Schema Migrations:** Built-in migration system with `drizzle-kit`

---

## Support & Resources

- **Drizzle Docs:** https://orm.drizzle.team/docs/overview
- **PostgreSQL Dialect:** https://orm.drizzle.team/docs/get-started-postgresql
- **Neon Integration:** https://orm.drizzle.team/docs/get-started-postgresql#neon
- **Query Examples:** https://orm.drizzle.team/docs/select

---

## Decision: Ready to Start?

All files are prepared. No existing code has been modified. You can:

1. **Start now** - Begin with Phase 1 (install dependencies)
2. **Review first** - Examine generated schema and helpers
3. **Defer** - Keep files in place, migrate later

Choose your approach and we'll proceed accordingly.
