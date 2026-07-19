# AI Chatbot Frontend Audit

Updated: 2026-03-29

## Goal

Document the current frontend chatbot setup, including:

- System prompt source and composition
- Data sources used for responses
- Wiring from frontend widgets to backend provider
- Concrete fixes for identified gaps
- Next-step implementation plan

## Executive Summary

The chatbot is wired correctly end-to-end from frontend widgets to backend AI orchestration and Hugging Face provider calls.

Primary findings:

- Frontend widgets are properly integrated in marketing and medical-travel surfaces.
- Runtime prompt is composed from two configurable prompt blocks plus dynamic clinic context.
- Context retrieval is grounded in DB data (staff, procedures, services, selected site settings), with a hardcoded contact fallback.
- Admin chatbot settings include clinic contact fields that are stored in `chatbot_config`, but runtime context does not read those fields directly.

Impact:

- Prompt personalization works.
- Core grounding works.
- A config-to-context mismatch can cause admin-edited clinic fields to be ignored unless duplicated under separate `site_settings` keys.

## Frontend Wiring

### Public Marketing Chat Widget

- Widget is lazy loaded and deferred to idle time:
    - `src/app/[locale]/(marketing)/_shell.tsx`
- Widget component:
    - `src/components/ChatWidget.tsx`
- Status check endpoint:
    - `GET /api/chatbot/status`
- Message endpoint:
    - `POST /api/chatbot/message`
- Request payload includes:
    - `message`
    - `sessionId`
    - `source: frontend_chatbot`
    - `conversationHistory`

### Medical Travel Concierge Chat

- Concierge widget mounted in:
    - `src/components/medical-travel/MedicalTravelWidget.tsx`
- Chat component:
    - `src/components/medical-travel/ConciergeChat.tsx`
- Uses the same backend endpoints:
    - `GET /api/chatbot/status`
    - `POST /api/chatbot/message`
- Sends:
    - `mode: chat`
    - `source: frontend_chatbot`
    - mapped `conversationHistory`

### Admin Configuration UI

- Admin tab mounts:
    - `src/components/admin/AdminDashboard.tsx`
- Manager component:
    - `src/components/admin/ChatbotManager.tsx`
- API client methods:
    - `src/services/adminApi/index.ts`

## System Prompt: What It Is and Where It Comes From

Final prompt is built in:

- `src/server/services/chatbot/promptBuilder.ts`

Prompt composition:

- Section 1: `[AI ASSISTANT INSTRUCTIONS]`
- Section 2: `[CHATBOT PERSONA & RULES]`
- Optional admin language rule for admin requests
- Appended `CLINIC CONTEXT`

Prompt sources:

- Primary source is configurable values from `chatbot_config`:
    - `systemPrompt`
    - `assistantSystemPrompt`
- Fallback source is hardcoded defaults in `promptBuilder.ts`.

Mode behavior:

- `chat`: standard conversational behavior
- `news_draft`: appends strict JSON content-generation suffix
- `article_enhance`: appends SEO HTML-enhancement suffix

## Data Sources Used to Answer User Messages

Runtime context provider:

- `src/server/services/chatbot/contextProvider.ts`

Dynamic DB context (keyword-driven):

- Team context from `staff`
- Procedure context from `procedures`
- Service context from `services`
- Clinic info from `site_settings` keys:
    - `clinic_hours`
    - `clinic_address`
    - `clinic_phone`
    - `clinic_email`

Always-appended fallback block:

- Hardcoded `CLINIC_CONTACT_DATA` in `contextProvider.ts`

Conversation state:

- Frontend sends `conversationHistory` with each message.

Persistence:

- Frontend chatbot conversations are saved into:
    - `chatbot_conversations`
- Schema:
    - `src/db/schema.ts`

## Backend Wiring Flow

1. Frontend calls `POST /api/chatbot/message`.
2. Route validates payload with Zod.
3. Route applies rate limiting and prompt-injection guardrails.
4. Route loads chatbot config from `site_settings` (`chatbot_config`).
5. Service resolves mode, locale, and model settings.
6. Service fetches clinic context in parallel with provider keys.
7. Service builds final system prompt.
8. Service calls Hugging Face router API.
9. Service sanitizes output and returns `reply`.
10. For frontend source, service persists conversation log.

Core files:

- `src/app/api/chatbot/message/route.ts`
- `src/server/services/chatbot/chatbotService.ts`
- `src/server/services/chatbot/providerClient.ts`

## Security and Reliability Controls in Place

- Request validation schema for message/history/mode/source/locale.
- Prompt-injection detection before orchestration.
- Route-level rate limit in message endpoint.
- Additional middleware-level route config for `/api/chatbot/message`.
- Sanitization of user input and model output.
- Admin-only access control for config and conversations endpoints.
- Provider key rotation on Hugging Face 429 quota responses.

## Confirmed Gap

### Gap A: Clinic Fields Config Mismatch

Observed behavior:

- Admin `ChatbotManager` saves `clinicHours`, `clinicAddress`, `clinicPhone`, `clinicEmail` inside `chatbot_config`.
- Runtime context provider reads clinic data from different `site_settings` keys (`clinic_hours`, etc.), not from `chatbot_config` fields.

Result:

- Admin edits to those chatbot clinic fields may not affect runtime context unless those values are also maintained in separate `site_settings` entries.

Risk:

- Inconsistent contact/hours answers from chatbot.
- Operational confusion for admins.

## Fix Steps

### Fix 1 (Recommended): Single Source of Truth for Clinic Contact

Goal:

- Ensure chatbot context uses one authoritative source for clinic contact and hours.

Implementation steps:

1. Decide canonical source:
    - Option A: dedicated `site_settings` keys (`clinic_hours`, etc.)
    - Option B: fields inside `chatbot_config`
2. Update runtime context provider to read canonical source only.
3. Update admin save flow to write canonical source only.
4. Remove duplicate field path to avoid drift.

Recommendation:

- Use dedicated `site_settings` keys for clinic operational data and keep `chatbot_config` focused on AI settings.

### Fix 2: Align Admin UI with Runtime Reality

Implementation steps:

1. If `site_settings` remains canonical, make admin chatbot form write/read those keys directly.
2. Add inline hint text that these are live clinic-contact answers used by chatbot grounding.
3. Validate required fields (phone/email/address) before save.

### Fix 3: Add Regression Tests for Context Assembly

Implementation steps:

1. Add tests for `getClinicContext` covering:
    - contact query path
    - no-intent path
    - fallback contact inclusion
2. Add test proving admin-edited clinic values are included in prompt context from canonical source.
3. Add endpoint-level test for message flow with deterministic mocked context.

### Fix 4: Operational Visibility

Implementation steps:

1. Add structured logs (safe, no PII leaks) for context sections chosen per request.
2. Add debug flag for admin-only diagnostics endpoint to inspect assembled prompt sections (without exposing secrets).

## Next Steps (Prioritized)

### P0 - Data Consistency (High Priority)

1. Finalize canonical source for clinic contact data.
2. Implement read/write alignment between admin config and runtime context.
3. Add migration/backfill logic if existing values are split across both structures.

### P1 - Test Coverage

1. Add chatbot context assembly unit tests.
2. Add integration test for `POST /api/chatbot/message` with mocked provider.
3. Add admin config persistence test for clinic fields.

### P2 - UX and Observability

1. Improve admin copy for chatbot contact fields.
2. Add non-sensitive debug observability for chosen context sections.
3. Add runbook entry for chatbot content-source troubleshooting.

### P3 - Optional Enhancements

1. Locale-aware clinic context formatting for PL/EN/DE contact templates.
2. Intent coverage expansion for medical travel logistics.
3. Guardrails tuning for multilingual prompt-injection variants.

## Suggested Delivery Plan

Sprint-sized plan:

1. Day 1: Canonical source decision + schema/settings mapping.
2. Day 2: Implement API/service/UI wiring alignment.
3. Day 3: Add tests and run `typecheck`, `lint`, `build`.
4. Day 4: QA in admin and frontend widgets, verify logs.
5. Day 5: Deploy with rollback notes.

## Quick Reference Files

- Frontend widgets:
    - `src/components/ChatWidget.tsx`
    - `src/components/medical-travel/ConciergeChat.tsx`
    - `src/components/medical-travel/MedicalTravelWidget.tsx`
- Marketing shell injection:
    - `src/app/[locale]/(marketing)/_shell.tsx`
- Admin settings:
    - `src/components/admin/ChatbotManager.tsx`
    - `src/components/admin/AdminDashboard.tsx`
    - `src/services/adminApi/index.ts`
- API routes:
    - `src/app/api/chatbot/status/route.ts`
    - `src/app/api/chatbot/message/route.ts`
    - `src/app/api/chatbot/config/route.ts`
    - `src/app/api/chatbot/conversations/route.ts`
- Service layer:
    - `src/server/services/chatbot/chatbotService.ts`
    - `src/server/services/chatbot/promptBuilder.ts`
    - `src/server/services/chatbot/contextProvider.ts`
    - `src/server/services/chatbot/providerClient.ts`
- Schema:
    - `src/db/schema.ts`
