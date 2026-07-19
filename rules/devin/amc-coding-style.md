---
trigger: model_decision
description: Coding style standards for the ALIEN platform
---

# Coding Style

## Immutability (CRITICAL)

ALWAYS create new objects, NEVER mutate:

```typescript
// WRONG: Mutation
function updateUser(user: User, name: string): User {
  user.name = name
  return user
}

// CORRECT: Immutability
function updateUser(user: User, name: string): User {
  return { ...user, name }
}
```

## File Organization

MANY SMALL FILES > FEW LARGE FILES:
- High cohesion, low coupling
- 200-400 lines typical, 800 max
- Files > 300 lines: split into `/core`, `/intelligence`, `/infrastructure`
- Extract utilities from large components
- Organize by feature/domain, not by type

## Error Handling

ALWAYS handle errors comprehensively using `lib/withErrorHandling.ts`:

```typescript
import { withErrorHandling } from '@/lib/withErrorHandling'

export const POST = withErrorHandling(async (request: Request) => {
  const result = await riskyOperation()
  return { success: true, data: result }
})
```

## Input Validation

ALWAYS validate user input with Zod:

```typescript
import { z } from 'zod'

const schema = z.object({
  email: z.string().email(),
  age: z.number().int().min(0).max(150)
})

const validated = schema.parse(input)
```

## Code Quality Checklist

Before marking work complete:
- [ ] Code is readable and well-named (PascalCase components, use* hooks)
- [ ] Functions are small (<50 lines)
- [ ] Files are focused (<800 lines)
- [ ] No deep nesting (>4 levels)
- [ ] Proper error handling via withErrorHandling
- [ ] No console.log statements
- [ ] No hardcoded values
- [ ] No mutation (immutable patterns used)
- [ ] TypeScript strict, no `any`
- [ ] No dead code, no TODOs
