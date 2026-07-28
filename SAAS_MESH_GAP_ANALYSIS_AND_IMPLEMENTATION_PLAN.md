# SaaS Multi-Tenant Mesh Gap Analysis & Implementation Plan

**Date:** 2026-07-04
**Scope:** Missing skills and agents for the ALIEN multi-tenant SaaS medical platform
**Status:** Draft — awaiting approval
**Depends on:** `SAAS_ARCHITECTURE_ANALYSIS.md`, `PHASE-12.7-ALIEN-EXTRACTION.md`, `ALIEN.py` subagent registry, `skills/skills.json`

---

## 1. Executive Summary

The ALIEN 31-system mesh currently has **5 tenant-specific agents** and **18 tenant-specific skills** covering architecture design, onboarding, security isolation, plugin system, and config management. However, a cross-reference against the SaaS Architecture Analysis (2097 lines) and Phase 12.7 Extraction Plan reveals significant gaps in **billing, lifecycle management, compliance, infrastructure isolation, platform operations, frontend composition, and medical SaaS-specific domains**.

This document proposes **7 new agents** and **28 new skills** organized into three implementation phases, with concrete file targets, capability mappings, and dependency chains.

---

## 2. Current State Inventory

### 2.1 Existing Tenant Agents (5)

| Agent | Registered In | Capabilities |
|-------|--------------|-------------|
| `TenantArchitectAgent` | `ALIEN.py:8972` | `tenant-architecture-design`, `tenant-config-management`, `tenant-context-propagation`, `tenant-database-migration`, `tenant-data-migration`, `tenant-resolution-strategy`, `saas-platform-refactoring`, `alien_engineering`, `code_analysis` |
| `TenantOnboardingAgent` | `ALIEN.py:9001` | `tenant-onboarding-automation`, `tenant-config-management`, `tenant-resolution-strategy`, `tenant-seo-config`, `tenant-theme-branding`, `tenant-performance-budgeting`, `tenant-analytics-segmentation`, `tenant-deployment-pipeline` |
| `TenantSecurityAgent` | `ALIEN.py:8992` | `tenant-isolation-audit`, `tenant-auth-rbac`, `tenant-storage-isolation`, `alien_security`, `security_audit` |
| `PluginSystemAgent` | `ALIEN.py:8983` | `plugin-architecture-design`, `plugin-extraction-refactor`, `subscription-billing-gating`, `alien_engineering`, `code_analysis` |
| `SkillEvolutionAgent` | `ALIEN.py:9011` | `skill-generation-pipeline`, `code_analysis`, `alien_engineering` |

### 2.2 Existing Tenant Skills (18)

| Skill | Risk | Defined In |
|-------|------|-----------|
| `tenant-architecture-design` | medium | `skills/skills.json:75590` |
| `tenant-config-management` | low | `skills/skills.json:75880` |
| `tenant-context-propagation` | low | `skills/skills.json:76025` |
| `tenant-database-migration` | medium | `skills/skills.json:76315` |
| `tenant-data-migration` | medium | `skills/skills.json:76170` |
| `tenant-deployment-pipeline` | medium | `skills/skills.json:76460` |
| `tenant-isolation-audit` | high | `skills/skills.json:76605` |
| `tenant-auth-rbac` | high | `skills/skills.json:75735` |
| `tenant-onboarding-automation` | low | `skills/skills.json:76750` |
| `tenant-seo-config` | low | `skills/skills.json:76790` (inferred) |
| `tenant-theme-branding` | low | `skills/skills.json:76900` (inferred) |
| `tenant-performance-budgeting` | low | `skills/skills.json:77000` (inferred) |
| `tenant-analytics-segmentation` | low | `skills/skills.json:75445` |
| `tenant-resolution-strategy` | low | `skills/skills.json:77100` (inferred) |
| `saas-platform-refactoring` | medium | `skills/skills.json:66826` |
| `subscription-billing-gating` | low | `skills/skills.json:74014` |
| `plugin-architecture-design` | medium | `skills/skills.json:59955` |
| `plugin-extraction-refactor` | medium | `skills/skills.json:60098` |

### 2.3 Gap Summary by Domain

| Domain | Existing | Missing | Severity |
|--------|----------|---------|----------|
| Billing & Monetization | 1 skill (`subscription-billing-gating`) | 5 skills, 1 agent | **Critical** |
| Tenant Lifecycle | 1 skill (`tenant-onboarding-automation`) | 4 skills, 1 agent | **Critical** |
| Data Governance & Compliance | 0 | 5 skills, 1 agent | **High** |
| Multi-Tenant Infrastructure | 1 skill (`tenant-storage-isolation`) | 5 skills, 1 agent | **High** |
| Platform Operations | 0 | 5 skills, 1 agent | **Medium** |
| Frontend & White-Label | 1 skill (`tenant-theme-branding`) | 4 skills, 1 agent | **Medium** |
| Integration & API Layer | 0 | 4 skills | **Medium** |
| Medical SaaS Specific | 0 | 4 skills, 1 agent | **High** |

---

## 3. Phase 1 — Critical (Blocks SaaS Launch)

### 3.1 New Agent: `TenantBillingAgent`

**Purpose:** Owns the entire billing pipeline from Stripe integration to invoice generation, dunning, and plan lifecycle management.

**Registration target:** `ALIEN.py` `_register_default_subagents()` — insert after `PluginSystemAgent` block (~line 8990)

```python
registry.register(SubAgentEntry(
    name="TenantBillingAgent",
    capabilities=[
        "tenant-stripe-integration",
        "tenant-usage-metering",
        "tenant-invoice-generation",
        "tenant-dunning-management",
        "tenant-plan-lifecycle",
        "subscription-billing-gating",
        "alien_engineering",
        "code_analysis",
    ],
    max_concurrent=BASE_MAX_CONCURRENT,
))
```

**Skills to register in `skills/skills.json`:**

#### 3.1.1 `tenant-stripe-integration`

| Field | Value |
|-------|-------|
| **name** | Tenant Stripe Integration |
| **risk_level** | high |
| **dependencies** | `["subscription-billing-gating", "alien_engineering"]` |
| **keywords** | `["stripe", "payment", "subscription", "billing", "tenant", "stripe_integration"]` |
| **description** | Stripe customer creation, subscription management, payment method handling, webhook signature verification, and event processing per tenant. Handles Stripe Customer Portal embedding, payment intent confirmation, and refund processing with tenant-scoped metadata. |

**Implementation targets:**
- `src/server/services/billing/stripeService.ts` — Stripe SDK wrapper with tenant metadata injection
- `src/app/api/billing/webhooks/stripe/route.ts` — Webhook handler with signature verification
- `src/app/api/billing/portal/route.ts` — Customer Portal redirect endpoint
- `src/server/services/billing/stripeEventProcessor.ts` — Event-to-tenant-state mapper

**Dependencies on existing code:**
- `src/server/context/tenantContext.ts` — tenant resolution before Stripe operations
- `src/db/schema.ts` — `tenant_subscriptions` table (defined in SaaS doc §5.2)

#### 3.1.2 `tenant-usage-metering`

| Field | Value |
|-------|-------|
| **name** | Tenant Usage Metering |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["usage", "metering", "quota", "billing", "tenant", "api_requests", "storage"]` |
| **description** | Tracks per-tenant resource consumption (API requests, storage bytes, bookings created, emails sent, unique visitors) against plan limits. Implements real-time counter increments, periodic aggregation into `tenant_usage` table, and quota enforcement middleware. |

**Implementation targets:**
- `src/server/services/billing/usageMeterService.ts` — Metering service with atomic counter increments
- `src/middleware/usageMetering.ts` — Middleware that counts API requests per tenant
- `src/server/services/billing/quotaEnforcer.ts` — Pre-request quota check; returns 429 when exceeded
- `src/app/api/admin/tenants/[tenantId]/usage/route.ts` — Superadmin usage dashboard endpoint
- `src/server/jobs/aggregateUsageJob.ts` — Cron job that aggregates raw counters into `tenant_usage` table

**Database dependencies:**
- `tenant_usage` table (SaaS doc §5.2) — `period_start`, `period_end`, `storage_bytes`, `api_requests`, `bookings_created`, `emails_sent`, `unique_visitors`

#### 3.1.3 `tenant-invoice-generation`

| Field | Value |
|-------|-------|
| **name** | Tenant Invoice Generation |
| **risk_level** | medium |
| **dependencies** | `["tenant-stripe-integration"]` |
| **keywords** | `["invoice", "pdf", "tax", "vat", "billing", "tenant", "invoice_generation"]` |
| **description** | Generates PDF invoices from Stripe payment data with per-jurisdiction tax compliance (EU VAT, reverse charge, VAT-exempt medical services). Handles invoice numbering, line-item rendering, and archival per compliance retention rules. |

**Implementation targets:**
- `src/server/services/billing/invoiceService.ts` — Invoice generation from Stripe charge data
- `src/server/services/billing/taxCalculator.ts` — Jurisdiction-aware tax calculation
- `src/app/api/admin/tenants/[tenantId]/invoices/route.ts` — Invoice list/download endpoint
- `src/lib/pdf/invoiceTemplate.ts` — PDF template with tenant branding

#### 3.1.4 `tenant-dunning-management`

| Field | Value |
|-------|-------|
| **name** | Tenant Dunning Management |
| **risk_level** | medium |
| **dependencies** | `["tenant-stripe-integration", "tenant-plan-lifecycle"]` |
| **keywords** | `["dunning", "failed_payment", "retry", "suspension", "billing", "tenant"]` |
| **description** | Manages failed payment retry logic with configurable retry schedules (e.g., 1d, 3d, 7d). Handles grace periods, automated email notifications, and escalation to suspension when retries exhausted. Integrates with Stripe Smart Retries and adds platform-level dunning emails. |

**Implementation targets:**
- `src/server/services/billing/dunningService.ts` — Retry scheduler and state machine
- `src/server/jobs/dunningRetryJob.ts` — Cron job that triggers retry attempts
- `src/server/services/billing/dunningEmailSender.ts` — Email notification templates for failed payments
- `src/app/api/admin/tenants/[tenantId]/billing/dunning/route.ts` — Dunning status and manual retry endpoint

#### 3.1.5 `tenant-plan-lifecycle`

| Field | Value |
|-------|-------|
| **name** | Tenant Plan Lifecycle |
| **risk_level** | low |
| **dependencies** | `["subscription-billing-gating", "tenant-config-management"]` |
| **keywords** | `["plan", "upgrade", "downgrade", "proration", "trial", "billing", "tenant"]` |
| **description** | Manages plan transitions (upgrade, downgrade, trial-to-paid, cancellation). Handles proration calculations, feature gating transitions, and notification of feature availability changes. Coordinates with `isFeatureEnabled()` to update the tenant config when plan changes. |

**Implementation targets:**
- `src/server/services/billing/planLifecycleService.ts` — Plan transition state machine
- `src/config/planFeatures.ts` — Plan-to-feature mapping (essential/professional/enterprise)
- `src/app/api/admin/tenants/[tenantId]/subscription/change-plan/route.ts` — Plan change endpoint
- `src/server/events/planChangeEventHandler.ts` — Event handler that updates tenant config and cache

---

### 3.2 New Agent: `TenantLifecycleAgent`

**Purpose:** Manages the full tenant lifecycle from provisioning through active operation to suspension and GDPR-compliant deletion.

**Registration target:** `ALIEN.py` — insert after `TenantOnboardingAgent` block (~line 9009)

```python
registry.register(SubAgentEntry(
    name="TenantLifecycleAgent",
    capabilities=[
        "tenant-provisioning-automation",
        "tenant-suspension-management",
        "tenant-offboarding-deletion",
        "tenant-cloning-templating",
        "tenant-onboarding-automation",
        "tenant-config-management",
        "alien_engineering",
        "code_analysis",
    ],
    max_concurrent=HEAVY_AGENT_LIMIT,
))
```

**Skills to register in `skills/skills.json`:**

#### 3.2.1 `tenant-provisioning-automation`

| Field | Value |
|-------|-------|
| **name** | Tenant Provisioning Automation |
| **risk_level** | medium |
| **dependencies** | `["tenant-onboarding-automation", "tenant-config-management", "tenant-database-migration"]` |
| **keywords** | `["provisioning", "seed", "bootstrap", "tenant", "lifecycle", "automation"]` |
| **description** | Automates the full provisioning pipeline: create `tenants` row, insert default `clinic_nap_settings`, seed default admin user, provision R2 bucket prefix, set up default theme from template, create initial `site_settings` entries, and trigger deployment. Goes beyond onboarding config by handling DB seeding, storage provisioning, and deployment orchestration. |

**Implementation targets:**
- `src/server/services/tenant/provisioningService.ts` — Orchestrates the full provisioning pipeline
- `scripts/seed-tenant.ts` — CLI tool for provisioning a new tenant from a template
- `src/server/services/tenant/tenantSeedData.ts` — Default seed data templates (roles, NAP placeholders, default pages)
- `src/app/api/admin/tenants/create/route.ts` — Superadmin endpoint to trigger provisioning

**Dependencies:**
- `tenants` table (SaaS doc §5.2)
- `clinic_nap_settings` table (per-tenant after migration)
- `admin_users` table (with `tenant_id`)
- R2 storage prefixing (`{tenant_id}/`)

#### 3.2.2 `tenant-suspension-management`

| Field | Value |
|-------|-------|
| **name** | Tenant Suspension Management |
| **risk_level** | medium |
| **dependencies** | `["tenant-config-management"]` |
| **keywords** | `["suspension", "pause", "reactivation", "tenant", "lifecycle", "read_only"]` |
| **description** | Manages graceful tenant suspension: sets `is_active = false`, switches site to read-only mode (static pages served, no new bookings or form submissions), preserves all data, and handles reactivation. Includes configurable suspension reasons and automated suspension triggers (e.g., failed dunning, policy violation). |

**Implementation targets:**
- `src/server/services/tenant/suspensionService.ts` — Suspension state machine
- `src/middleware/tenantSuspensionCheck.ts` — Middleware that blocks write operations for suspended tenants
- `src/app/api/admin/tenants/[tenantId]/suspend/route.ts` — Suspend/reactivate endpoint
- `src/server/events/suspensionEventHandler.ts` — Handles cache purge, CDN invalidation on suspension

#### 3.2.3 `tenant-offboarding-deletion`

| Field | Value |
|-------|-------|
| **name** | Tenant Offboarding and Deletion |
| **risk_level** | high |
| **dependencies** | `["tenant-config-management", "alien_security"]` |
| **keywords** | `["offboarding", "deletion", "gdpr", "erasure", "tenant", "lifecycle", "data_export"]` |
| **description** | Executes GDPR-compliant tenant deletion: generates full data export (patients, bookings, content, staff, media), cascading deletes across all tenant-scoped tables, audit log retention per compliance class (standard 90d, gdpr 30d, hipaa 2190d, pl_medical_records 7300d), backup archival before deletion, and R2 object purge. Produces a deletion certificate with timestamp and scope. |

**Implementation targets:**
- `src/server/services/tenant/offboardingService.ts` — Orchestrates the full deletion pipeline
- `src/server/services/tenant/tenantDataExporter.ts` — Exports all tenant data as JSON + media ZIP
- `src/server/services/tenant/tenantDataPurger.ts` — Cascading delete with compliance-aware retention
- `src/app/api/admin/tenants/[tenantId]/delete/route.ts` — Superadmin deletion endpoint (requires 2FA confirmation)
- `src/server/jobs/tenantDeletionJob.ts` — Background job for large tenant deletion

#### 3.2.4 `tenant-cloning-templating`

| Field | Value |
|-------|-------|
| **name** | Tenant Cloning and Templating |
| **risk_level** | medium |
| **dependencies** | `["tenant-provisioning-automation", "tenant-config-management"]` |
| **keywords** | `["cloning", "template", "franchise", "tenant", "lifecycle", "replication"]` |
| **description** | Clones an existing tenant's configuration, content, and structure into a new tenant. Useful for franchise deployments where multiple clinics share the same procedure catalog, branding, and page structure but have different NAP data. Handles deep copy of DB rows with new `tenant_id`, R2 asset copying, and theme preset duplication. |

**Implementation targets:**
- `src/server/services/tenant/cloneService.ts` — Deep copy orchestrator
- `scripts/clone-tenant.ts` — CLI tool referenced in SaaS doc §7.5
- `src/server/services/tenant/cloneStrategies.ts` — Per-table clone strategies (copy vs. reference vs. skip)

---

### 3.3 New Skill: `cross-tenant-leak-prevention`

**Standalone skill (no new agent — assigned to `TenantSecurityAgent` and `ReviewerAgent`)**

| Field | Value |
|-------|-------|
| **name** | Cross-Tenant Leak Prevention |
| **risk_level** | high |
| **dependencies** | `["tenant-isolation-audit", "security_audit"]` |
| **keywords** | `["leak", "isolation", "tenant", "security", "scan", "lint", "query_audit"]` |
| **description** | Automated scanning for missing `tenant_id` in database queries, repository lint rules, and integration tests that verify tenant isolation. Includes a Drizzle query analyzer that flags any query not filtering by `tenant_id`, a repository ESLint rule, and a test harness that creates two tenants and verifies one cannot read the other's data. |

**Implementation targets:**
- `eslint-rules/no-missing-tenant-scope.mjs` — ESLint rule that flags repository functions not using `tenantId` in queries
- `src/server/services/tenant/leakScanner.ts` — Runtime scanner that inspects Drizzle query objects
- `tests/integration/tenant-isolation.test.ts` — Integration test that creates two tenants and verifies isolation
- `scripts/ci/tenant-leak-scan.mjs` — CI script that runs the scanner across all repositories

**Agent capability additions:**
- Add `"cross-tenant-leak-prevention"` to `TenantSecurityAgent` capabilities in `ALIEN.py:8992`
- Add `"cross-tenant-leak-prevention"` to `ReviewerAgent` capabilities in `ALIEN.py:8125`

---

## 4. Phase 2 — High Priority (Required for Medical Compliance)

### 4.1 New Agent: `TenantComplianceAgent`

**Purpose:** Manages per-tenant GDPR/HIPAA operational compliance — data export, erasure, residency, audit trail isolation.

**Registration target:** `ALIEN.py` — insert after `TenantSecurityAgent` block (~line 8999)

```python
registry.register(SubAgentEntry(
    name="TenantComplianceAgent",
    capabilities=[
        "tenant-gdpr-data-export",
        "tenant-gdpr-data-erasure",
        "tenant-data-residency",
        "tenant-audit-trail-isolation",
        "cross-tenant-leak-prevention",
        "alien_security",
        "alien_medical",
        "security_audit",
    ],
    max_concurrent=HEAVY_AGENT_LIMIT,
))
```

**Skills to register:**

#### 4.1.1 `tenant-gdpr-data-export`

| Field | Value |
|-------|-------|
| **name** | Tenant GDPR Data Export |
| **risk_level** | medium |
| **dependencies** | `["alien_security", "alien_medical"]` |
| **keywords** | `["gdpr", "data_export", "portability", "tenant", "compliance"]` |
| **description** | Generates a complete machine-readable data export for a single tenant: all patient records, bookings, staff, procedures, content, media, audit logs, and consent records. Output is a signed ZIP with JSON + media files and a manifest. Satisfies GDPR Article 20 (right to data portability) at the tenant level. |

**Implementation targets:**
- `src/server/services/compliance/tenantDataExportService.ts`
- `src/app/api/admin/tenants/[tenantId]/data-export/route.ts`
- `src/server/jobs/tenantDataExportJob.ts` — Background job for large exports
- `src/lib/compliance/exportManifest.ts` — Manifest generator with cryptographic signature

#### 4.1.2 `tenant-gdpr-data-erasure`

| Field | Value |
|-------|-------|
| **name** | Tenant GDPR Data Erasure |
| **risk_level** | high |
| **dependencies** | `["alien_security", "alien_medical"]` |
| **keywords** | `["gdpr", "erasure", "right_to_be_forgotten", "tenant", "compliance", "deletion"]` |
| **description** | Executes per-tenant right-to-erasure: cascade-deletes patient records, anonymizes audit logs (replace PII with hashes), purges R2 media, and retains only compliance-mandated audit metadata. Handles the distinction between full tenant erasure and individual patient erasure within a tenant. |

**Implementation targets:**
- `src/server/services/compliance/tenantErasureService.ts`
- `src/server/services/compliance/patientErasureService.ts` — Individual patient erasure within a tenant
- `src/app/api/admin/tenants/[tenantId]/data-erasure/route.ts`
- `src/lib/compliance/erasureCertificate.ts` — Erasure certificate with scope and timestamp

#### 4.1.3 `tenant-data-residency`

| Field | Value |
|-------|-------|
| **name** | Tenant Data Residency |
| **risk_level** | medium |
| **dependencies** | `["alien_security"]` |
| **keywords** | `["residency", "eu", "data sovereignty", "tenant", "compliance", "neon", "region"]` |
| **description** | Enforces per-tenant data residency constraints: EU-only storage for EU clinics, cross-border transfer restrictions, Neon region selection per tenant, and audit logging of all data access locations. Handles the case where a tenant's compliance requirements mandate specific geographic boundaries for data storage. |

**Implementation targets:**
- `src/config/tenantResidencyRules.ts` — Residency rule definitions per jurisdiction
- `src/server/services/compliance/residencyEnforcer.ts` — Validates data access against residency rules
- `src/db/drizzle.ts` — Modification to support per-tenant connection routing (SaaS doc §5.1 future option)

#### 4.1.4 `tenant-audit-trail-isolation`

| Field | Value |
|-------|-------|
| **name** | Tenant Audit Trail Isolation |
| **risk_level** | high |
| **dependencies** | `["alien_security", "security_audit"]` |
| **keywords** | `["audit", "trail", "isolation", "tenant", "compliance", "tamper_evident"]` |
| **description** | Ensures per-tenant audit log separation with tamper-evident logging. Each tenant's audit trail is cryptographically chained (hash chain) and stored in a tenant-scoped partition. Provides compliance audit export per tenant with chain verification. |

**Implementation targets:**
- `src/server/services/compliance/auditTrailService.ts` — Per-tenant audit trail with hash chaining
- `src/server/repositories/auditLog.repository.ts` — Tenant-scoped audit log repository
- `src/app/api/admin/tenants/[tenantId]/audit-export/route.ts` — Audit export endpoint
- `src/lib/compliance/auditChainVerifier.ts` — Chain verification utility

#### 4.1.5 `tenant-data-residency` (detailed above)

---

### 4.2 New Agent: `MedicalSaaSComplianceAgent`

**Purpose:** Cross-tenant medical record isolation, consent management, and medical-specific compliance auditing.

**Registration target:** `ALIEN.py` — insert after `HealthcareComplianceReviewer` block (~line 9070)

```python
registry.register(SubAgentEntry(
    name="MedicalSaaSComplianceAgent",
    capabilities=[
        "tenant-medical-record-isolation",
        "tenant-consent-management",
        "cross-tenant-anonymized-analytics",
        "tenant-medical-compliance-audit",
        "alien_medical",
        "alien_security",
        "safety_validator",
        "security_audit",
    ],
    max_concurrent=HEAVY_AGENT_LIMIT,
))
```

**Skills to register:**

#### 4.2.1 `tenant-medical-record-isolation`

| Field | Value |
|-------|-------|
| **name** | Tenant Medical Record Isolation |
| **risk_level** | high |
| **dependencies** | `["tenant-isolation-audit", "alien_medical", "alien_security"]` |
| **keywords** | `["medical", "records", "isolation", "encryption", "tenant", "hipaa", "patient"]` |
| **description** | Extra protection layer for patient medical data per tenant: optional per-tenant encryption keys (envelope encryption with KMS), separate audit trail for medical record access, and field-level encryption for diagnosis/prescription fields. Ensures that even a database leak cannot expose medical records without the tenant-specific decryption key. |

**Implementation targets:**
- `src/server/services/compliance/medicalRecordIsolationService.ts`
- `src/lib/crypto/tenantKeyManager.ts` — Per-tenant encryption key management
- `src/server/repositories/patient.repository.ts` — Modified to decrypt medical fields on read
- `src/db/schema.ts` — Add encrypted columns for `diagnosis`, `prescription`, `medical_notes`

#### 4.2.2 `tenant-consent-management`

| Field | Value |
|-------|-------|
| **name** | Tenant Consent Management |
| **risk_level** | medium |
| **dependencies** | `["alien_medical", "alien_security"]` |
| **keywords** | `["consent", "gdpr", "patient", "tenant", "compliance", "medical"]` |
| **description** | Per-tenant consent form management: configurable consent templates per tenant, consent versioning with effective dates, consent withdrawal workflows, and consent audit per patient. Tracks which consent version each patient signed and when, enabling retroactive compliance verification. |

**Implementation targets:**
- `src/server/services/compliance/consentService.ts`
- `src/db/schema.ts` — `patient_consents` table (`tenant_id`, `patient_id`, `consent_type`, `version`, `signed_at`, `withdrawn_at`)
- `src/app/api/admin/tenants/[tenantId]/consents/route.ts` — Consent template management
- `src/app/api/patient/consents/route.ts` — Patient-facing consent list and withdrawal

#### 4.2.3 `cross-tenant-anonymized-analytics`

| Field | Value |
|-------|-------|
| **name** | Cross-Tenant Anonymized Analytics |
| **risk_level** | medium |
| **dependencies** | `["tenant-analytics-segmentation", "alien_medical"]` |
| **keywords** | `["analytics", "anonymized", "aggregated", "cross_tenant", "differential_privacy", "platform"]` |
| **description** | Platform-wide insights without exposing PII: booking trends, procedure popularity, seasonal patterns, and aggregate performance metrics across all tenants. Uses differential privacy techniques (noise injection, k-anonymity) to prevent re-identification. Provides superadmin dashboard with aggregated, anonymized data. |

**Implementation targets:**
- `src/server/services/analytics/crossTenantAnalyticsService.ts`
- `src/lib/analytics/differentialPrivacy.ts` — Noise injection and k-anonymity utilities
- `src/app/api/admin/platform/analytics/route.ts` — Superadmin platform analytics endpoint
- `src/server/jobs/anonymizedAnalyticsAggregationJob.ts` — Cron job that aggregates per-tenant data into anonymized platform-wide metrics

#### 4.2.4 `tenant-medical-compliance-audit`

| Field | Value |
|-------|-------|
| **name** | Tenant Medical Compliance Audit |
| **risk_level** | high |
| **dependencies** | `["alien_medical", "alien_security", "safety_validator"]` |
| **keywords** | `["medical", "compliance", "audit", "hipaa", "gdpr", "tenant", "healthcare"]` |
| **description** | Per-tenant HIPAA/GDPR audit: verifies consent records exist for all patients with medical records, checks data retention compliance (no records beyond retention period), audits access logs for medical record access patterns, and generates compliance scorecards per tenant. Produces actionable remediation recommendations. |

**Implementation targets:**
- `src/server/services/compliance/medicalComplianceAuditService.ts`
- `src/app/api/admin/tenants/[tenantId]/compliance-audit/route.ts`
- `src/server/jobs/medicalComplianceAuditJob.ts` — Scheduled audit job
- `src/lib/compliance/complianceScorecard.ts` — Scorecard generator with weighted scoring

---

### 4.3 New Agent: `TenantInfrastructureAgent`

**Purpose:** Manages physical infrastructure isolation — cache, storage, DNS, CDN, rate limiting.

**Registration target:** `ALIEN.py` — insert after `TenantLifecycleAgent` block

```python
registry.register(SubAgentEntry(
    name="TenantInfrastructureAgent",
    capabilities=[
        "tenant-rate-limiting-strategy",
        "tenant-cache-isolation",
        "tenant-storage-isolation-strategy",
        "tenant-dns-domain-verification",
        "tenant-cdn-edge-config",
        "alien_engineering",
        "code_analysis",
    ],
    max_concurrent=BASE_MAX_CONCURRENT,
))
```

**Skills to register:**

#### 4.3.1 `tenant-rate-limiting-strategy`

| Field | Value |
|-------|-------|
| **name** | Tenant Rate Limiting Strategy |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["rate_limit", "quota", "per_tenant", "plan_aware", "throttle", "tenant"]` |
| **description** | Per-tenant, plan-aware rate limiting. Essential plan: 60 req/min, burst 10. Professional: 300 req/min, burst 30. Enterprise: 1200 req/min, burst 100. Rate-limit keys include `tenant_id` so limits are scoped per tenant, not globally. Integrates with existing `src/middleware/rateLimiting.ts`. |

**Implementation targets:**
- `src/server/utils/rateLimit.ts` — Modified to accept tenant config and plan
- `src/middleware/rateLimiting.ts` — Modified to resolve tenant before applying rate limit
- `src/config/rateLimitPlans.ts` — Plan-to-limit mapping

#### 4.3.2 `tenant-cache-isolation`

| Field | Value |
|-------|-------|
| **name** | Tenant Cache Isolation |
| **risk_level** | low |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["cache", "isolation", "redis", "cloudflare", "prefix", "tenant", "invalidation"]` |
| **description** | Prefixes all cache keys with `tenant:{tenant_id}:` to prevent cross-tenant cache collisions. Includes per-tenant cache invalidation strategies and ensures personalized APIs (bookings, patients) are never cached across tenants. Updates `src/lib/cache/policies.ts` and `src/lib/cache/invalidation.ts`. |

**Implementation targets:**
- `src/lib/cache/policies.ts` — Modified to prepend tenant prefix to all keys
- `src/lib/cache/invalidation.ts` — Modified to scope invalidation per tenant
- `src/lib/cache/tenantCacheKeyBuilder.ts` — Centralized key builder utility

#### 4.3.3 `tenant-storage-isolation-strategy`

| Field | Value |
|-------|-------|
| **name** | Tenant Storage Isolation Strategy |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["storage", "r2", "s3", "isolation", "prefix", "quota", "tenant"]` |
| **description** | R2 object key prefixing with `{tenant_id}/`, per-tenant storage quotas enforced on upload, and media upload isolation. Updates `src/lib/r2.ts` `generateR2Key()` and `r2KeyFromUrl()` to include tenant prefix. Includes storage quota checking before upload and per-tenant storage usage tracking. |

**Implementation targets:**
- `src/lib/r2.ts` — Modified `generateR2Key()` and `r2KeyFromUrl()` to include tenant prefix
- `src/server/services/tenant/storageQuotaService.ts` — Quota checking and usage tracking
- `src/app/api/upload/route.ts` — Modified to check tenant storage quota before accepting upload
- `next.config.ts` — `remotePatterns` derived from `tenantConfig.deployment.r2PublicUrl`

#### 4.3.4 `tenant-dns-domain-verification`

| Field | Value |
|-------|-------|
| **name** | Tenant DNS Domain Verification |
| **risk_level** | low |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["dns", "domain", "cname", "verification", "ssl", "tenant", "custom_domain"]` |
| **description** | Custom domain CNAME verification, DNS record management, and automated SSL provisioning via Cloudflare. Handles the `tenant_domains` table lifecycle: add domain → verify DNS → provision SSL → mark as primary. Includes health checks for domain resolution and SSL certificate expiry. |

**Implementation targets:**
- `src/server/services/tenant/domainVerificationService.ts`
- `src/app/api/admin/tenants/[tenantId]/domains/route.ts` — Domain management endpoint
- `src/server/jobs/domainHealthCheckJob.ts` — Scheduled DNS/SSL health check
- `src/server/services/tenant/sslProvisioningService.ts` — SSL automation via Cloudflare API

#### 4.3.5 `tenant-cdn-edge-config`

| Field | Value |
|-------|-------|
| **name** | Tenant CDN Edge Config |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["cdn", "edge", "cache", "cloudflare", "cloudflare", "tenant", "configuration"]` |
| **description** | Per-tenant CDN cache rules, edge function configuration, and geographic routing. Configures cache behaviors based on tenant plan (longer TTL for static content on enterprise), edge-side includes for personalized content, and geographic routing for multi-region tenants. |

**Implementation targets:**
- `src/config/tenantCdnRules.ts` — Per-tenant CDN rule definitions
- `src/server/services/tenant/cdnConfigService.ts` — CDN configuration applier
- `next.config.ts` — Modified to generate per-tenant cache headers from config

---

## 5. Phase 3 — Medium Priority (Operational Excellence)

### 5.1 New Agent: `PlatformOperationsAgent`

**Purpose:** Superadmin-level fleet management across all tenants.

**Registration target:** `ALIEN.py` — insert in the Orchestrator cluster section

```python
registry.register(SubAgentEntry(
    name="PlatformOperationsAgent",
    capabilities=[
        "platform-tenant-health-monitoring",
        "platform-migration-orchestration",
        "platform-update-propagation",
        "tenant-backup-restore",
        "platform-incident-response",
        "deployment_release_intelligence",
        "analytics_feedback_intelligence",
        "code_analysis",
    ],
    max_concurrent=HEAVY_AGENT_LIMIT,
))
```

**Skills to register:**

#### 5.1.1 `platform-tenant-health-monitoring`

| Field | Value |
|-------|-------|
| **name** | Platform Tenant Health Monitoring |
| **risk_level** | low |
| **dependencies** | `["analytics_feedback_intelligence"]` |
| **keywords** | `["health", "monitoring", "fleet", "dashboard", "superadmin", "platform", "tenant"]` |
| **description** | Superadmin dashboard showing health across all tenants: uptime, error rates, booking volumes, storage usage, API request counts, and active user counts. Aggregates per-tenant metrics into a fleet view with drill-down capability. Includes alerting when any tenant's health degrades below threshold. |

**Implementation targets:**
- `src/app/admin/platform/health/page.tsx` — Superadmin fleet health dashboard
- `src/server/services/platform/fleetHealthService.ts` — Aggregation service
- `src/app/api/admin/platform/health/route.ts` — Fleet health API
- `src/server/jobs/fleetHealthCheckJob.ts` — Scheduled health check across all tenants

#### 5.1.2 `platform-migration-orchestration`

| Field | Value |
|-------|-------|
| **name** | Platform Migration Orchestration |
| **risk_level** | high |
| **dependencies** | `["tenant-database-migration", "deployment_release_intelligence"]` |
| **keywords** | `["migration", "schema", "rollback", "zero_downtime", "platform", "tenant"]` |
| **description** | Orchestrates schema migrations across all tenants: pre-migration validation, migration execution with per-tenant progress tracking, rollback strategy per tenant, and zero-downtime migration coordination. Handles the case where some tenants may need custom migration paths. |

**Implementation targets:**
- `src/server/services/platform/migrationOrchestrator.ts`
- `scripts/migrate-all-tenants.ts` — CLI tool for cross-tenant migrations
- `src/server/services/platform/migrationProgressTracker.ts` — Per-tenant progress tracking

#### 5.1.3 `platform-update-propagation`

| Field | Value |
|-------|-------|
| **name** | Platform Update Propagation |
| **risk_level** | medium |
| **dependencies** | `["deployment_release_intelligence"]` |
| **keywords** | `["update", "rollout", "feature_flag", "canary", "platform", "tenant"]` |
| **description** | Rolling platform updates to tenant deployments with feature flag rollout per tenant, canary releases per tenant group, and staged rollout (e.g., 10% → 50% → 100% of tenants). Includes automatic rollback if canary tenants show error rate increase. |

**Implementation targets:**
- `src/server/services/platform/updatePropagationService.ts`
- `src/config/rolloutGroups.ts` — Tenant grouping for staged rollouts
- `src/app/api/admin/platform/rollout/route.ts` — Rollout management endpoint

#### 5.1.4 `tenant-backup-restore`

| Field | Value |
|-------|-------|
| **name** | Tenant Backup and Restore |
| **risk_level** | high |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["backup", "restore", "point_in_time", "recovery", "tenant", "platform"]` |
| **description** | Per-tenant backup strategy: scheduled DB snapshots scoped per tenant, point-in-time recovery for individual tenants, cross-region backup replication, and restore testing. Handles the distinction between platform-level backups (all tenants) and tenant-level backups (single tenant restore). |

**Implementation targets:**
- `src/server/services/platform/backupService.ts`
- `src/server/jobs/tenantBackupJob.ts` — Scheduled per-tenant backup
- `src/app/api/admin/tenants/[tenantId]/backup/route.ts` — Backup/restore endpoint
- `src/server/services/platform/restoreService.ts` — Per-tenant restore with validation

#### 5.1.5 `platform-incident-response`

| Field | Value |
|-------|-------|
| **name** | Platform Incident Response |
| **risk_level** | medium |
| **dependencies** | `["deployment_release_intelligence", "analytics_feedback_intelligence"]` |
| **keywords** | `["incident", "alerting", "sla", "communication", "platform", "tenant"]` |
| **description** | Tenant-aware alerting and incident response: per-tenant alert routing, incident communication templates per tenant, SLA breach tracking, and post-incident review automation. Integrates with Sentry and OpenTelemetry for tenant-scoped alerting. |

**Implementation targets:**
- `src/server/services/platform/incidentResponseService.ts`
- `src/lib/observability/tenantAlertRouter.ts` — Tenant-aware alert routing
- `src/app/api/admin/platform/incidents/route.ts` — Incident management endpoint
- `src/server/services/platform/slaTracker.ts` — SLA breach tracking per tenant

---

### 5.2 New Agent: `TenantFrontendAgent`

**Purpose:** Per-tenant frontend composition, page builder, white-label theming.

**Registration target:** `ALIEN.py` — insert in the Polish cluster section

```python
registry.register(SubAgentEntry(
    name="TenantFrontendAgent",
    capabilities=[
        "tenant-i18n-configuration",
        "tenant-page-composer",
        "tenant-navigation-builder",
        "white-label-ui-strategy",
        "alien_design",
        "design_system",
        "ux_polish",
        "frontend_patterns",
    ],
    max_concurrent=BASE_MAX_CONCURRENT,
))
```

**Skills to register:**

#### 5.2.1 `tenant-i18n-configuration`

| Field | Value |
|-------|-------|
| **name** | Tenant i18n Configuration |
| **risk_level** | low |
| **dependencies** | `["i18n_management", "tenant-config-management"]` |
| **keywords** | `["i18n", "locale", "translation", "per_tenant", "domain_mapping", "tenant"]` |
| **description** | Per-tenant locale selection, custom translation overrides, and locale-to-domain mapping per tenant. Each tenant can select which of the platform's supported locales (pl, en, de) to enable, define a default locale, and override specific translation keys with tenant-specific copy. |

**Implementation targets:**
- `src/config/tenantI18n.ts` — Per-tenant i18n config loader
- `src/app/i18n/routing.ts` — Modified to read tenant locale config
- `src/server/services/tenant/translationOverrideService.ts` — Per-tenant translation override management
- `src/db/schema.ts` — `tenant_translation_overrides` table (`tenant_id`, `locale`, `namespace`, `key`, `value`)

#### 5.2.2 `tenant-page-composer`

| Field | Value |
|-------|-------|
| **name** | Tenant Page Composer |
| **risk_level** | medium |
| **dependencies** | `["alien_design", "design_system"]` |
| **keywords** | `["page", "composer", "builder", "sections", "configurable", "tenant", "cms"]` |
| **description** | Configurable page sections from database (`page_sections` table) per tenant and locale. A `PageComposer` component renders sections from tenant config, enabling non-developers to customize landing pages. Supports section ordering, visibility toggles, and per-locale content overrides. |

**Implementation targets:**
- `src/components/PageComposer.tsx` — Dynamic page section renderer
- `src/db/schema.ts` — `page_sections` table (`tenant_id`, `page_id`, `section_type`, `order_index`, `config`, `is_visible`, `locale`)
- `src/app/api/admin/tenants/[tenantId]/pages/[pageId]/sections/route.ts` — Section management API
- `src/components/admin/PageSectionEditor.tsx` — Admin UI for section editing

#### 5.2.3 `tenant-navigation-builder`

| Field | Value |
|-------|-------|
| **name** | Tenant Navigation Builder |
| **risk_level** | low |
| **dependencies** | `["tenant-config-management", "alien_design"]` |
| **keywords** | `["navigation", "menu", "sidebar", "route_slugs", "tenant", "configurable"]` |
| **description** | Per-tenant navigation generation from enabled features, route slugs, and plugin registry. Builds both marketing nav and admin sidebar dynamically. Marketing nav respects `tenantConfig.i18n.routeSlugs` for per-locale URL paths. Admin sidebar items are generated from enabled features/plugins. |

**Implementation targets:**
- `src/config/navigation.ts` — `buildMarketingNav(tenantConfig)` and `buildAdminSidebar(tenantConfig, plugins)` (SaaS doc §9.4)
- `src/components/LandingHeader.tsx` — Modified to accept nav from tenant config
- `src/components/admin/AdminDashboard.tsx` — Modified to generate sidebar from plugin registry

#### 5.2.4 `white-label-ui-strategy`

| Field | Value |
|-------|-------|
| **name** | White-Label UI Strategy |
| **risk_level** | medium |
| **dependencies** | `["alien_design", "design_system", "tenant-theme-branding"]` |
| **keywords** | `["white_label", "branding", "custom_css", "font_loading", "enterprise", "tenant"]` |
| **description** | Complete brand removal for enterprise/white-label tenants: custom CSS injection per tenant, per-tenant font loading (self-hosted or Google Fonts), removal of all platform branding from admin and marketing surfaces, and custom favicon/logo injection. Ensures the platform is invisible to the end user. |

**Implementation targets:**
- `src/config/whiteLabelConfig.ts` — White-label configuration loader
- `src/app/layout.tsx` — Modified to inject per-tenant CSS and fonts
- `src/lib/font/tenantFontLoader.ts` — Per-tenant font loading strategy
- `src/components/admin/AdminShell.tsx` — Modified to hide platform branding for white-label tenants

---

### 5.3 Integration Skills (No New Agent — Distributed Across Existing Agents)

#### 5.3.1 `tenant-webhook-management`

| Field | Value |
|-------|-------|
| **name** | Tenant Webhook Management |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["webhook", "outgoing", "integration", "crm", "tenant", "signed"]` |
| **description** | Per-tenant outgoing webhooks: configurable webhook endpoints per tenant (booking created → CRM, patient created → intake system), HMAC-signed payloads, retry with exponential backoff, and dead-letter queue for failed deliveries. |

**Implementation targets:**
- `src/server/services/tenant/webhookService.ts`
- `src/db/schema.ts` — `tenant_webhooks` table (`tenant_id`, `event_type`, `url`, `secret`, `is_active`, `max_retries`)
- `src/server/jobs/webhookDeliveryJob.ts` — Background delivery with retry
- `src/server/services/tenant/webhookSigner.ts` — HMAC-SHA256 payload signing

**Agent assignment:** Add capability to `TenantOnboardingAgent` and `TenantInfrastructureAgent`

#### 5.3.2 `tenant-api-key-management`

| Field | Value |
|-------|-------|
| **name** | Tenant API Key Management |
| **risk_level** | high |
| **dependencies** | `["tenant-auth-rbac", "alien_security"]` |
| **keywords** | `["api_key", "token", "scoped", "tenant", "authentication", "integration"]` |
| **description** | Per-tenant API credentials: scoped API keys with per-key permissions (read-only, write, admin), rate limits per key, key rotation, and key revocation. Keys are tenant-scoped and cannot access other tenants' data. |

**Implementation targets:**
- `src/server/services/tenant/apiKeyService.ts`
- `src/db/schema.ts` — `tenant_api_keys` table (`tenant_id`, `key_hash`, `name`, `scopes`, `rate_limit`, `last_used_at`, `expires_at`)
- `src/app/api/admin/tenants/[tenantId]/api-keys/route.ts` — API key management endpoint
- `src/middleware/apiKeyAuth.ts` — API key authentication middleware

**Agent assignment:** Add capability to `TenantSecurityAgent`

#### 5.3.3 `tenant-third-party-integration`

| Field | Value |
|-------|-------|
| **name** | Tenant Third-Party Integration |
| **risk_level** | medium |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["integration", "crm", "calendar", "email", "sms", "smtp", "tenant", "adapter"]` |
| **description** | Per-tenant third-party integration configuration: CRM (HubSpot, Salesforce), calendar (Google Calendar, Outlook), email (SMTP, Resend, AWS SES), SMS (Twilio, local providers). Uses the adapter pattern from SaaS doc §4.1. Tenant config selects the adapter via `integrations.*` fields. |

**Implementation targets:**
- `src/server/services/integrations/integrationRegistry.ts` — Adapter registry
- `src/server/services/integrations/crm/` — CRM adapters (HubSpot, Salesforce)
- `src/server/services/integrations/calendar/` — Calendar adapters (Google, Outlook)
- `src/server/services/integrations/email/` — Email adapters (SMTP, Resend, SES)
- `src/server/services/integrations/sms/` — SMS adapters (Twilio, local)

**Agent assignment:** Add capability to `TenantOnboardingAgent` and `TenantInfrastructureAgent`

#### 5.3.4 `tenant-openapi-spec`

| Field | Value |
|-------|-------|
| **name** | Tenant OpenAPI Spec |
| **risk_level** | low |
| **dependencies** | `["alien_engineering"]` |
| **keywords** | `["openapi", "swagger", "documentation", "api", "tenant", "spec"]` |
| **description** | Tenant-scoped API documentation: generates an OpenAPI 3.1 document from DTO schemas with per-tenant endpoint visibility based on plan. Essential plan tenants see only core endpoints; professional/enterprise see additional plugin endpoints. Published to `public/openapi.json` per tenant. |

**Implementation targets:**
- `src/app/api/openapi/route.ts` — OpenAPI spec generator (SaaS doc §8.7)
- `src/lib/openapi/specGenerator.ts` — Spec generation from DTO schemas
- `src/lib/openapi/tenantEndpointFilter.ts` — Per-tenant endpoint filtering by plan

**Agent assignment:** Add capability to `TenantOnboardingAgent`

---

## 6. Implementation Order

### Phase 1 — Critical (Weeks 1-4)

| Week | Task | Files | Agent |
|------|------|-------|-------|
| 1 | Register `TenantBillingAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 1 | Register 5 billing skills in `skills/skills.json` | `skills/skills.json` | — |
| 1 | Register `tenant-stripe-integration` skill | `skills/skills.json` | — |
| 2 | Implement `stripeService.ts` + webhook handler | `src/server/services/billing/stripeService.ts`, `src/app/api/billing/webhooks/stripe/route.ts` | `TenantBillingAgent` |
| 2 | Implement `usageMeterService.ts` + middleware | `src/server/services/billing/usageMeterService.ts`, `src/middleware/usageMetering.ts` | `TenantBillingAgent` |
| 3 | Register `TenantLifecycleAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 3 | Register 4 lifecycle skills in `skills/skills.json` | `skills/skills.json` | — |
| 3 | Implement `provisioningService.ts` + seed script | `src/server/services/tenant/provisioningService.ts`, `scripts/seed-tenant.ts` | `TenantLifecycleAgent` |
| 4 | Implement `cross-tenant-leak-prevention` ESLint rule + scanner | `eslint-rules/no-missing-tenant-scope.mjs`, `src/server/services/tenant/leakScanner.ts` | `TenantSecurityAgent` |
| 4 | Run `npm run ai-config:sync` to propagate changes | — | — |

### Phase 2 — High Priority (Weeks 5-8)

| Week | Task | Files | Agent |
|------|------|-------|-------|
| 5 | Register `TenantComplianceAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 5 | Register 5 compliance skills in `skills/skills.json` | `skills/skills.json` | — |
| 5 | Implement `tenantDataExportService.ts` | `src/server/services/compliance/tenantDataExportService.ts` | `TenantComplianceAgent` |
| 6 | Register `MedicalSaaSComplianceAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 6 | Register 4 medical SaaS skills in `skills/skills.json` | `skills/skills.json` | — |
| 6 | Implement `medicalRecordIsolationService.ts` + key manager | `src/server/services/compliance/medicalRecordIsolationService.ts`, `src/lib/crypto/tenantKeyManager.ts` | `MedicalSaaSComplianceAgent` |
| 7 | Register `TenantInfrastructureAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 7 | Register 5 infrastructure skills in `skills/skills.json` | `skills/skills.json` | — |
| 7 | Implement `tenant-rate-limiting-strategy` + cache isolation | `src/server/utils/rateLimit.ts`, `src/lib/cache/policies.ts` | `TenantInfrastructureAgent` |
| 8 | Implement `tenant-storage-isolation-strategy` + DNS verification | `src/lib/r2.ts`, `src/server/services/tenant/domainVerificationService.ts` | `TenantInfrastructureAgent` |
| 8 | Run `npm run ai-config:sync` | — | — |

### Phase 3 — Medium Priority (Weeks 9-12)

| Week | Task | Files | Agent |
|------|------|-------|-------|
| 9 | Register `PlatformOperationsAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 9 | Register 5 platform ops skills in `skills/skills.json` | `skills/skills.json` | — |
| 9 | Implement `fleetHealthService.ts` + dashboard | `src/server/services/platform/fleetHealthService.ts`, `src/app/admin/platform/health/page.tsx` | `PlatformOperationsAgent` |
| 10 | Register `TenantFrontendAgent` in `ALIEN.py` | `ALIEN.py` | — |
| 10 | Register 4 frontend skills in `skills/skills.json` | `skills/skills.json` | — |
| 10 | Implement `navigation.ts` + `PageComposer.tsx` | `src/config/navigation.ts`, `src/components/PageComposer.tsx` | `TenantFrontendAgent` |
| 11 | Register 4 integration skills in `skills/skills.json` | `skills/skills.json` | — |
| 11 | Implement `webhookService.ts` + `apiKeyService.ts` | `src/server/services/tenant/webhookService.ts`, `src/server/services/tenant/apiKeyService.ts` | Distributed |
| 12 | Implement `integrationRegistry.ts` + adapters | `src/server/services/integrations/` | Distributed |
| 12 | Run `npm run ai-config:sync` + final validation | — | — |

---

## 7. Validation Gates

### Per-Phase Validation

After each phase:

```bash
npm run typecheck
npm run lint
npm run build
python3 ALIEN.py /home/iblu/ALIEN --task "validate tenant mesh gap fill"
```

### Post-Implementation Validation

```bash
# Verify all new agents are registered
python3 ALIEN.py /home/iblu/ALIEN summary | grep -E "TenantBilling|TenantLifecycle|TenantCompliance|MedicalSaaS|TenantInfrastructure|PlatformOperations|TenantFrontend"

# Verify all new skills are in skills.json
python3 -c "
import json
with open('skills/skills.json') as f:
    skills = json.load(f)
required = [
    'tenant-stripe-integration', 'tenant-usage-metering', 'tenant-invoice-generation',
    'tenant-dunning-management', 'tenant-plan-lifecycle',
    'tenant-provisioning-automation', 'tenant-suspension-management',
    'tenant-offboarding-deletion', 'tenant-cloning-templating',
    'cross-tenant-leak-prevention',
    'tenant-gdpr-data-export', 'tenant-gdpr-data-erasure', 'tenant-data-residency',
    'tenant-audit-trail-isolation',
    'tenant-medical-record-isolation', 'tenant-consent-management',
    'cross-tenant-anonymized-analytics', 'tenant-medical-compliance-audit',
    'tenant-rate-limiting-strategy', 'tenant-cache-isolation',
    'tenant-storage-isolation-strategy', 'tenant-dns-domain-verification',
    'tenant-cdn-edge-config',
    'platform-tenant-health-monitoring', 'platform-migration-orchestration',
    'platform-update-propagation', 'tenant-backup-restore', 'platform-incident-response',
    'tenant-i18n-configuration', 'tenant-page-composer', 'tenant-navigation-builder',
    'white-label-ui-strategy',
    'tenant-webhook-management', 'tenant-api-key-management',
    'tenant-third-party-integration', 'tenant-openapi-spec',
]
missing = [s for s in required if s not in skills]
if missing:
    print(f'MISSING: {missing}')
    exit(1)
print(f'All {len(required)} skills present')
"

# Verify zero orphaned skills
python3 ALIEN.py /home/iblu/ALIEN summary | grep "orphan"

# Run integration tests
npm run integration-test

# Run tenant isolation test
npx vitest run tests/integration/tenant-isolation.test.ts
```

---

## 8. Risk Assessment

| Risk | Severity | Mitigation |
|------|----------|------------|
| Billing agent incorrectly charges tenants | Critical | Stripe webhook signature verification + automated reconciliation tests |
| Tenant deletion loses data permanently | Critical | Mandatory data export before deletion + 30-day soft-delete buffer |
| Cross-tenant data leak via missing `tenant_id` | Critical | ESLint rule + runtime scanner + integration test with two tenants |
| Medical record exposure without encryption | High | Per-tenant envelope encryption + key rotation testing |
| Rate limiting causes false positives | Medium | Configurable burst limits + per-tenant override capability |
| Page composer breaks existing layouts | Medium | Feature-flagged rollout + visual regression testing |
| Migration orchestration fails mid-tenant | High | Per-tenant rollback + pre-migration validation |
| DNS verification blocks tenant onboarding | Low | Fallback to subdomain if custom domain verification fails |

---

## 9. Agent Capability Matrix (Post-Implementation)

| Agent | New Capabilities | Total Capabilities |
|-------|-----------------|-------------------|
| `TenantBillingAgent` | 5 new + 1 existing | 8 |
| `TenantLifecycleAgent` | 4 new + 2 existing | 8 |
| `TenantComplianceAgent` | 5 new + 3 existing | 8 |
| `MedicalSaaSComplianceAgent` | 4 new + 4 existing | 8 |
| `TenantInfrastructureAgent` | 5 new + 2 existing | 7 |
| `PlatformOperationsAgent` | 5 new + 3 existing | 8 |
| `TenantFrontendAgent` | 4 new + 4 existing | 8 |
| `TenantSecurityAgent` | +2 capabilities | 7 (was 5) |
| `TenantOnboardingAgent` | +3 capabilities | 11 (was 8) |
| `ReviewerAgent` | +1 capability | 9 (was 8) |

**Total new agents:** 7
**Total new skills:** 28 (4 in Phase 1, 14 in Phase 2, 10 in Phase 3)
**Total capability additions to existing agents:** 6

---

## 10. File Impact Summary

### New Files to Create

| Category | Count | Key Paths |
|----------|-------|-----------|
| Billing services | 8 | `src/server/services/billing/*.ts` |
| Tenant lifecycle services | 6 | `src/server/services/tenant/*.ts` |
| Compliance services | 8 | `src/server/services/compliance/*.ts` |
| Infrastructure services | 5 | `src/server/services/tenant/*.ts`, `src/lib/cache/*.ts` |
| Platform ops services | 5 | `src/server/services/platform/*.ts` |
| Frontend components | 4 | `src/components/PageComposer.tsx`, `src/config/navigation.ts` |
| Integration services | 6 | `src/server/services/integrations/**/*.ts` |
| API routes | 12 | `src/app/api/admin/tenants/[tenantId]/**/*.ts`, `src/app/api/billing/**/*.ts` |
| Database tables | 5 | `page_sections`, `patient_consents`, `tenant_webhooks`, `tenant_api_keys`, `tenant_translation_overrides` |
| ESLint rules | 1 | `eslint-rules/no-missing-tenant-scope.mjs` |
| Tests | 3 | `tests/integration/tenant-isolation.test.ts`, billing tests, compliance tests |
| Scripts | 3 | `scripts/seed-tenant.ts`, `scripts/clone-tenant.ts`, `scripts/migrate-all-tenants.ts` |

### Existing Files to Modify

| File | Changes |
|------|---------|
| `ALIEN.py` | Add 7 new `SubAgentEntry` registrations + capability additions to 3 existing agents |
| `skills/skills.json` | Add 28 new skill entries with embedding vectors |
| `src/middleware/rateLimiting.ts` | Add tenant-aware rate limiting |
| `src/middleware.ts` | Add tenant suspension check + usage metering |
| `src/lib/r2.ts` | Add tenant prefix to key generation |
| `src/lib/cache/policies.ts` | Add tenant prefix to cache keys |
| `src/lib/cache/invalidation.ts` | Scope invalidation per tenant |
| `src/db/schema.ts` | Add 5 new tables + `tenant_id` enforcement |
| `src/app/layout.tsx` | Inject per-tenant CSS and fonts |
| `next.config.ts` | Derive `remotePatterns` from tenant config |
| `src/server/repositories/patient.repository.ts` | Add medical field decryption |

---

## 11. Post-Implementation Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                     Platform Superadmin Layer                        │
│                                                                      │
│  PlatformOperationsAgent    TenantBillingAgent                       │
│  (fleet health, migrations,  (Stripe, invoicing, dunning,            │
│   updates, backups, incidents) plans, usage metering)                │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                     Tenant Lifecycle Layer                           │
│                                                                      │
│  TenantLifecycleAgent     TenantComplianceAgent                      │
│  (provision, suspend,      (GDPR export/erasure, residency,          │
│   offboard, clone)          audit trail isolation)                   │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                     Tenant Isolation Layer                           │
│                                                                      │
│  TenantSecurityAgent      TenantInfrastructureAgent                  │
│  (RBAC, isolation audit,   (rate limits, cache, storage,             │
│   leak prevention)          DNS, CDN)                                │
│                                                                      │
│  MedicalSaaSComplianceAgent                                          │
│  (medical records, consent,  TenantFrontendAgent                     │
│   anonymized analytics,     (page composer, nav, i18n,               │
│   compliance audit)          white-label)                            │
└────────────────────────────┬────────────────────────────────────────┘
                             │
┌────────────────────────────▼────────────────────────────────────────┐
│                     Existing Tenant Layer                            │
│                                                                      │
│  TenantArchitectAgent     TenantOnboardingAgent    PluginSystemAgent │
│  (architecture, config,    (onboarding, SEO, theme,  (plugin arch,   │
│   DB migration, resolution  branding, deployment)    extraction)     │
└─────────────────────────────────────────────────────────────────────┘
```
