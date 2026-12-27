# Arvo ERP: Frontend Architecture

## Stack
Next.js App Router, React, TypeScript (strict), Tailwind CSS. Proposed and needing approval where `AGENTS.md` requires it: shadcn/ui, Lucide, TanStack Query, TanStack Table, React Hook Form, Zod, openapi-typescript, Vitest, Playwright. Check installed versions before writing code.

## Structure
```
frontend/src/
  app/(auth)/
  app/(workspace)/workspace/[orgSlug]/
  features/<domain>/{api,queries,mutations,components,schemas,tests}/
  components/{ui,layouts,forms,tables,feedback,documents}/
  lib/{api,auth,query,formatting,permissions,validation}/
  lib/api/generated/
  providers/
  config/{env.ts,navigation.ts}
```
Create folders only when a task needs them.

## Boundaries
- `app/` composes feature components and holds no business logic.
- `features/` owns domain screens and calls the generated types.
- `components/` has no domain decisions.
- Generated files are never edited by hand.

## API
- Base path `/api/v1`; types come from the verified OpenAPI file.
- One client handles credentials, CSRF, request IDs and the error envelope as the backend actually implements them.
- Amounts and quantities stay decimal strings. The server calculates totals, tax, cost and stock.
- Sensitive commands send an idempotency key, reused when retrying the same action, plus the expected record version where required.

| Status | UI |
|---|---|
| 400 | Field errors |
| 401 | Sign in again |
| 403 / 404 | Denied or not found |
| 409 | Conflict state |
| 429 / 503 | Retry later |

## Session and tenancy
- Follow the backend's authentication design. Never store tokens in localStorage.
- Query keys include membership, organization, branch and filters.
- On logout or organization switch, cancel requests and clear the cache.
- Route guards improve UX; the backend remains the authority.
- Workspace pages are noindex.

## Code rules
- Function components and hooks.
- One header comment of 10 to 15 words per source file, no other comments.
- No dead code, unused packages, placeholder features or mock success responses.

## Checks
`npm run lint`, `npm run typecheck`, `npm run test`, `npm run build`, `npx playwright test`
