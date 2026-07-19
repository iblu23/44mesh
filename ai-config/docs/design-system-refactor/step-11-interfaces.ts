export interface ArtifactMetadata {
    version: string;
    authors?: string[];
    owner: string;
    date?: string;
    updatedAt?: string;
}

export interface StyleGuideToken {
    tokenId: string;
    category: 'color' | 'spacing' | 'typography' | 'motion' | 'radius' | 'shadow';
    value: string | number;
    source: string;
}

export interface StyleGuideComponentRef {
    componentId: string;
    tokenRefs: string[];
    status: 'ready' | 'draft' | 'deprecated';
}

export interface StyleGuideRule {
    ruleId: string;
    description: string;
    severity: 'info' | 'warning' | 'error';
}

export interface StyleGuide {
    metadata: ArtifactMetadata;
    tokens: StyleGuideToken[];
    components: StyleGuideComponentRef[];
    usageRules: StyleGuideRule[];
}

export interface HandoffChecklist {
    checklistId: string;
    phase: 'design-ready' | 'dev-ready' | 'qa-ready' | 'release-ready';
    items: string[];
}

export interface HandoffRunbook {
    runbookId: string;
    trigger: string;
    owner: string;
    steps: string[];
    fallback: string;
}

export interface HandoffDocs {
    metadata: ArtifactMetadata;
    checklists: HandoffChecklist[];
    runbooks: HandoffRunbook[];
}

export interface FigmaTokenMapping {
    tokenId: string;
    figmaVariable: string;
    codePath: string;
}

export interface FigmaSyncJob {
    jobId: string;
    direction: 'code-to-figma' | 'figma-to-code' | 'bi-directional';
    schedule: string;
    validator: string;
}

export interface FigmaSyncPlan {
    metadata: ArtifactMetadata & { tooling: string[] };
    mapping: FigmaTokenMapping[];
    syncJobs: FigmaSyncJob[];
    conflictPolicy: {
        sourceOfTruth: 'code' | 'figma' | 'hybrid';
        resolutionWindowHours: number;
        escalationOwner: string;
    };
}

export interface CollaborationCadence {
    metadata: ArtifactMetadata;
    rhythms: Array<{
        meetingId: string;
        frequency: string;
        participants: string[];
        outcomes: string[];
    }>;
    artifactTimeline: Array<{
        artifact: string;
        owner: string;
        due: string;
        handoffTo: string;
    }>;
    handoffRules: Array<{
        ruleId: string;
        condition: string;
        action: string;
    }>;
}
