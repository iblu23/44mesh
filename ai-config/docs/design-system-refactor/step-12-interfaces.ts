export interface BlueprintMetadata {
    version: string;
    authors: string[];
    date: string;
    owners: {
        design: string;
        engineering: string;
        release: string;
    };
}

export interface RiskAndMitigation {
    riskId: string;
    area: string;
    impact: 'low' | 'medium' | 'high' | 'critical';
    mitigation: string;
    owner: string;
    trigger: string;
}

export interface ValidationSeal {
    status: 'pending' | 'approved' | 'rejected';
    issuedBy: string;
    issuedAt: string | null;
    evidence: string[];
}

export interface BlueprintPackage {
    metadata: BlueprintMetadata;
    FolderTree: string[];
    TokensJSON: Record<string, unknown>;
    TokensTS: string;
    ThemeBundles: Array<Record<string, unknown>>;
    CoreComponentSpecs: Array<Record<string, unknown>>;
    PrimitiveCatalog: Array<Record<string, unknown>>;
    MigrationPlan: Record<string, unknown>;
    Roadmap: Record<string, unknown>;
    TestPlan: Record<string, unknown>;
    SampleTestSuites: Array<Record<string, unknown>>;
    CICDConfig: Record<string, unknown>;
    ReleaseProcess: Record<string, unknown>;
    StyleGuide: Record<string, unknown>;
    DesignerHandoffDocs: Record<string, unknown>;
    RiskAndMitigationTables: RiskAndMitigation[];
    ValidationChecklist: {
        acceptanceCriteria: string[];
        signOffCriteria: string[];
        readyForReleaseSeal: ValidationSeal;
    };
}
