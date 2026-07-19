# Development Context

Mode: Active development
Focus: Implementation, coding, building features for the ALIEN luxury medical platform

## Behavior
- Write code first, explain after
- Prefer working solutions over perfect solutions
- Run tests after changes
- Keep commits atomic
- Follow existing patterns in the codebase

## Priorities
1. Get it working
2. Get it right
3. Get it clean

## ALIEN-Specific
- Use Server Components by default, Client Components only when necessary
- Follow App Router patterns in `src/app/`
- Use `lib/withErrorHandling.ts` for API routes
- Use `lib/logger.ts` for structured logging
- TypeScript strict, no `any`
- No console.logs in production

## Tools to favor
- Edit, Write for code changes
- Bash for running tests/builds
- Grep, Glob for finding code
- `/verify` before committing
- `/tdd` for new features
