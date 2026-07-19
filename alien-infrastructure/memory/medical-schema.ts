import {
  pgTable,
  serial,
  text,
  integer,
  timestamp,
  jsonb,
  uuid,
  boolean,
  decimal,
  index,
  uniqueIndex,
} from 'drizzle-orm/pg-core';

// Patient Memories (unstructured)
export const patientMemories = pgTable(
  'patient_memories',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    content: text('content').notNull(),
    contentType: text('content_type').notNull(), // consultation, note, summary, instruction, question, answer
    source: text('source').notNull(),
    sourceId: text('source_id'),
    author: text('author'),
    authorRole: text('author_role'), // patient, doctor, nurse, system, ai
    piiFlag: boolean('pii_flag').default(false).notNull(),
    piiTypes: text('pii_types').array(),
    sensitivityLevel: text('sensitivity_level').default('internal').notNull(), // public, internal, restricted, confidential
    tags: text('tags').array(),
    metadata: jsonb('metadata').default('{}').notNull(),
    embedding: jsonb('embedding'), // JSON array of numbers
    embeddingModel: text('embedding_model'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
    expiresAt: timestamp('expires_at'),
  },
  (table) => ({
    patientIdx: index('patient_memories_patient_idx').on(table.patientId),
    tenantIdx: index('patient_memories_tenant_idx').on(table.tenantId),
    typeIdx: index('patient_memories_type_idx').on(table.contentType),
    createdAtIdx: index('patient_memories_created_at_idx').on(table.createdAt),
    expiresAtIdx: index('patient_memories_expires_at_idx').on(table.expiresAt),
    piiFlagIdx: index('patient_memories_pii_flag_idx').on(table.piiFlag),
    sensitivityIdx: index('patient_memories_sensitivity_idx').on(table.sensitivityLevel),
  })
);

// Patient Memory Embeddings (for vector search)
export const patientMemoryEmbeddings = pgTable(
  'patient_memory_embeddings',
  {
    id: serial('id').primaryKey(),
    memoryId: integer('memory_id').references(() => patientMemories.id, { onDelete: 'cascade' }).notNull(),
    embedding: jsonb('embedding').notNull(),
    model: text('model'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
  },
  (table) => ({
    memoryIdx: index('patient_memory_embeddings_memory_idx').on(table.memoryId),
  })
);

// Patient Facts (structured)
export const patientFacts = pgTable(
  'patient_facts',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    category: text('category').notNull(), // allergy, condition, medication, preference, demographic, etc.
    fact: text('fact').notNull(),
    source: text('source'),
    sourceId: text('source_id'),
    confidence: decimal('confidence', { precision: 3, scale: 2 }).default('1.0').notNull(),
    verified: boolean('verified').default(false).notNull(),
    verifiedBy: uuid('verified_by'),
    verifiedAt: timestamp('verified_at'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_facts_patient_idx').on(table.patientId),
    tenantIdx: index('patient_facts_tenant_idx').on(table.tenantId),
    categoryIdx: index('patient_facts_category_idx').on(table.category),
    verifiedIdx: index('patient_facts_verified_idx').on(table.verified),
  })
);

// Patient Preferences
export const patientPreferences = pgTable(
  'patient_preferences',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    category: text('category').notNull(), // communication, language, doctor, scheduling, etc.
    key: text('key').notNull(),
    value: text('value').notNull(),
    strength: decimal('strength', { precision: 3, scale: 2 }).default('1.0').notNull(),
    source: text('source'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_preferences_patient_idx').on(table.patientId),
    tenantIdx: index('patient_preferences_tenant_idx').on(table.tenantId),
    categoryIdx: index('patient_preferences_category_idx').on(table.category),
    uniquePatientCategoryKey: uniqueIndex('patient_preferences_unique_idx').on(table.patientId, table.category, table.key),
  })
);

// Patient Allergies
export const patientAllergies = pgTable(
  'patient_allergies',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    allergen: text('allergen').notNull(),
    reaction: text('reaction'),
    severity: text('severity').default('mild').notNull(), // mild, moderate, severe, life-threatening
    isActive: boolean('is_active').default(true).notNull(),
    diagnosedAt: timestamp('diagnosed_at'),
    notes: text('notes'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_allergies_patient_idx').on(table.patientId),
    tenantIdx: index('patient_allergies_tenant_idx').on(table.tenantId),
    activeIdx: index('patient_allergies_active_idx').on(table.isActive),
    severityIdx: index('patient_allergies_severity_idx').on(table.severity),
  })
);

// Patient Conditions
export const patientConditions = pgTable(
  'patient_conditions',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    conditionName: text('condition_name').notNull(),
    icd10Code: text('icd10_code'),
    status: text('status').default('active').notNull(), // active, resolved, chronic, remission
    isActive: boolean('is_active').default(true).notNull(),
    diagnosedAt: timestamp('diagnosed_at'),
    resolvedAt: timestamp('resolved_at'),
    treatingDoctor: uuid('treating_doctor'),
    notes: text('notes'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_conditions_patient_idx').on(table.patientId),
    tenantIdx: index('patient_conditions_tenant_idx').on(table.tenantId),
    activeIdx: index('patient_conditions_active_idx').on(table.isActive),
    icd10Idx: index('patient_conditions_icd10_idx').on(table.icd10Code),
  })
);

// Patient Medications
export const patientMedications = pgTable(
  'patient_medications',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    medicationName: text('medication_name').notNull(),
    dosage: text('dosage'),
    frequency: text('frequency'),
    route: text('route'),
    startedAt: timestamp('started_at'),
    endedAt: timestamp('ended_at'),
    isActive: boolean('is_active').default(true).notNull(),
    prescribingDoctor: uuid('prescribing_doctor'),
    notes: text('notes'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_medications_patient_idx').on(table.patientId),
    tenantIdx: index('patient_medications_tenant_idx').on(table.tenantId),
    activeIdx: index('patient_medications_active_idx').on(table.isActive),
    nameIdx: index('patient_medications_name_idx').on(table.medicationName),
  })
);

// Patient Consultations
export const patientConsultations = pgTable(
  'patient_consultations',
  {
    id: serial('id').primaryKey(),
    patientId: uuid('patient_id').notNull(),
    tenantId: uuid('tenant_id').notNull(),
    doctorId: uuid('doctor_id'),
    consultationDate: timestamp('consultation_date').notNull(),
    type: text('type'), // initial, follow-up, pre-op, post-op, emergency
    chiefComplaint: text('chief_complaint'),
    diagnosis: text('diagnosis'),
    treatmentPlan: text('treatment_plan'),
    followUpDate: timestamp('follow_up_date'),
    notes: text('notes'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    patientIdx: index('patient_consultations_patient_idx').on(table.patientId),
    tenantIdx: index('patient_consultations_tenant_idx').on(table.tenantId),
    doctorIdx: index('patient_consultations_doctor_idx').on(table.doctorId),
    dateIdx: index('patient_consultations_date_idx').on(table.consultationDate),
    typeIdx: index('patient_consultations_type_idx').on(table.type),
  })
);

// Types
export type PatientMemory = typeof patientMemories.$inferSelect;
export type NewPatientMemory = typeof patientMemories.$inferInsert;
export type PatientFact = typeof patientFacts.$inferSelect;
export type NewPatientFact = typeof patientFacts.$inferInsert;
export type PatientPreference = typeof patientPreferences.$inferSelect;
export type NewPatientPreference = typeof patientPreferences.$inferInsert;
export type PatientAllergy = typeof patientAllergies.$inferSelect;
export type NewPatientAllergy = typeof patientAllergies.$inferInsert;
export type PatientCondition = typeof patientConditions.$inferSelect;
export type NewPatientCondition = typeof patientConditions.$inferInsert;
export type PatientMedication = typeof patientMedications.$inferSelect;
export type NewPatientMedication = typeof patientMedications.$inferInsert;
export type PatientConsultation = typeof patientConsultations.$inferSelect;
export type NewPatientConsultation = typeof patientConsultations.$inferInsert;