"""
ALIEN AgentOS API - FastAPI-based control plane for agent platform
Provides 50+ REST endpoints for agent/team/workflow management
"""
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Query, Path, Body
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, validator
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum
import uuid
import asyncio
from contextlib import asynccontextmanager

# Import ALIEN components
from alien_agents.base.agent import AMCAgent, createAMCAgent, AMCAgentConfig
from alien_agents.teams.team import AgentTeam, createTeam, TeamConfig, TeamMode
from alien_agents.workflows.workflow import Workflow, createWorkflow, WorkflowConfig
from alien_infrastructure.db.postgres_storage import PostgresAgentStorage, createPostgresStorage
from alien_infrastructure.db.knowledge_base import PgVectorKnowledgeBase, createKnowledgeBase
from alien_infrastructure.observability.tracing import initTracing, getTracing, AMCTracing
from alien_agents.learning.learning_manager import LearningManager, createLearningManager
from alien_agents.evaluation.evaluation import EvalSuite, createEvalSuite, EvalConfig

# ============================================================================
# Models & Schemas
# ============================================================================

class AgentCreate(BaseModel):
    name: str
    description: str
    model: str
    instructions: List[str] = []
    tools: List[str] = []
    show_tool_calls: bool = True
    markdown: bool = True
    add_context: bool = True
    reasoning: bool = False
    stream: bool = False
    debug_mode: bool = False
    monitoring_enabled: bool = True
    max_retries: int = 3
    timeout_ms: int = 30000

class AgentUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    instructions: Optional[List[str]] = None
    tools: Optional[List[str]] = None

class AgentResponse(BaseModel):
    id: str
    name: str
    description: str
    model: str
    status: Literal["active", "inactive", "error"]
    created_at: datetime
    updated_at: datetime
    config: Dict[str, Any]

class AgentRunRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    stream: bool = False
    add_context: bool = True

class AgentRunResponse(BaseModel):
    ok: bool
    session_id: str
    response: Optional[str] = None
    messages: Optional[List[Dict[str, Any]]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    metrics: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class TeamCreate(BaseModel):
    name: str
    description: str
    mode: TeamMode = "coordinate"
    member_agent_ids: List[str] = []
    leader_agent_id: Optional[str] = None
    shared_memory: bool = True
    instructions: List[str] = []
    max_turns: int = 10
    delegation_tools: bool = True

class TeamRunRequest(BaseModel):
    task: str
    payload: Dict[str, Any] = {}
    session_id: Optional[str] = None

class WorkflowCreate(BaseModel):
    id: str
    name: str
    description: str
    steps: List[Dict[str, Any]] = []
    entry_point: str

class WorkflowRunRequest(BaseModel):
    initial_context: Dict[str, Any] = {}

class KnowledgeBaseCreate(BaseModel):
    name: str
    description: str
    chunking_strategy: str = "recursive"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    embedding_model: str = "text-embedding-3-small"

class KnowledgeIngestRequest(BaseModel):
    content: str
    content_type: str
    source: str
    source_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    tags: List[str] = []
    access_level: str = "internal"

class KnowledgeSearchRequest(BaseModel):
    query: str
    limit: int = 10
    min_similarity: float = 0.7
    content_type: Optional[str] = None
    tags: Optional[List[str]] = None

class EvalSuiteCreate(BaseModel):
    name: str
    description: str
    test_cases: List[Dict[str, Any]] = []
    evaluators: List[Dict[str, Any]] = []
    pass_threshold: float = 0.7

class EvalRunRequest(BaseModel):
    agent_id: Optional[str] = None
    test_case_ids: Optional[List[str]] = None

# ============================================================================
# Application State
# ============================================================================

class AppState:
    def __init__(self):
        self.storage: Optional[PostgresAgentStorage] = None
        self.knowledge_base: Optional[PgVectorKnowledgeBase] = None
        self.learning_manager: Optional[LearningManager] = None
        self.tracing: Optional[AMCTracing] = None
        self.agents: Dict[str, AMCAgent] = {}
        self.teams: Dict[str, AgentTeam] = {}
        self.workflows: Dict[str, Workflow] = {}
        self.eval_suites: Dict[str, EvalSuite] = {}

app_state = AppState()

# ============================================================================
# Lifespan
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("Starting ALIEN AgentOS API...")
    
    # Initialize tracing
    app_state.tracing = initTracing({
        "service_name": "alien-agentos-api",
        "service_version": "1.0.0",
        "environment": "production",
        "otlp_endpoint": "http://localhost:4318/v1/traces",
    })
    await app_state.tracing.initialize()
    
    # Initialize storage
    app_state.storage = createPostgresStorage()
    await app_state.storage.health_check()
    
    # Initialize knowledge base
    app_state.knowledge_base = createKnowledgeBase()
    await app_state.knowledge_base.health_check()
    
    # Initialize learning manager
    app_state.learning_manager = createLearningManager()
    await app_state.learning_manager.health_check()
    
    # Load existing agents/teams/workflows from storage
    # await load_from_storage()
    
    print("ALIEN AgentOS API started successfully")
    yield
    
    # Shutdown
    print("Shutting down ALIEN AgentOS API...")
    await app_state.tracing.shutdown()
    if app_state.storage:
        await app_state.storage.close()
    print("Shutdown complete")

# ============================================================================
# FastAPI App
# ============================================================================

app = FastAPI(
    title="ALIEN AgentOS API",
    description="Control plane API for ALIEN Agent Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

security = HTTPBearer()

# ============================================================================
# Auth Dependency (simplified - integrate with ALIEN auth)
# ============================================================================

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    # In production: validate JWT, check RBAC, return user context
    return {"user_id": "system", "tenant_id": "default", "roles": ["admin"]}

# ============================================================================
# Health & Info Endpoints
# ============================================================================

@app.get("/health")
async def health_check():
    checks = {
        "api": "healthy",
        "storage": await app_state.storage.health_check() if app_state.storage else {"healthy": False},
        "knowledge_base": await app_state.knowledge_base.health_check() if app_state.knowledge_base else {"healthy": False},
        "learning": await app_state.learning_manager.health_check() if app_state.learning_manager else {"healthy": False},
        "tracing": {"healthy": app_state.tracing.isHealthy() if app_state.tracing else False},
    }
    all_healthy = all(c.get("healthy", False) if isinstance(c, dict) else c == "healthy" for c in checks.values())
    return {"status": "healthy" if all_healthy else "degraded", "checks": checks}

@app.get("/info")
async def info():
    return {
        "name": "ALIEN AgentOS API",
        "version": "1.0.0",
        "description": "Control plane for ALIEN Agent Platform",
        "endpoints": {
            "agents": "/api/v1/agents",
            "teams": "/api/v1/teams",
            "workflows": "/api/v1/workflows",
            "knowledge": "/api/v1/knowledge",
            "learning": "/api/v1/learning",
            "evaluation": "/api/v1/eval",
            "sessions": "/api/v1/sessions",
            "metrics": "/api/v1/metrics",
        },
    }

# ============================================================================
# Agent Endpoints
# ============================================================================

@app.post("/api/v1/agents", response_model=AgentResponse)
async def create_agent(agent_data: AgentCreate, user=Depends(get_current_user)):
    """Create a new agent"""
    config = AMCAgentConfig(
        name=agent_data.name,
        description=agent_data.description,
        model=agent_data.model,  # Would resolve to actual model instance
        instructions=agent_data.instructions,
        tools=[],  # Would resolve tool names to instances
        show_tool_calls=agent_data.show_tool_calls,
        markdown=agent_data.markdown,
        add_context=agent_data.add_context,
        reasoning=agent_data.reasoning,
        stream=agent_data.stream,
        debug_mode=agent_data.debug_mode,
        monitoring_enabled=agent_data.monitoring_enabled,
        max_retries=agent_data.max_retries,
        timeout_ms=agent_data.timeout_ms,
    )
    
    agent = createAMCAgent(config)
    agent_id = agent.getManifest().id
    
    app_state.agents[agent_id] = agent
    
    # Persist to storage
    if app_state.storage:
        await app_state.storage.create_session({
            "id": agent_id,
            "user_id": user["user_id"],
            "agent_id": agent_id,
            "name": agent_data.name,
            "metadata": config.__dict__,
        })
    
    return AgentResponse(
        id=agent_id,
        name=agent_data.name,
        description=agent_data.description,
        model=agent_data.model,
        status="active",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        config=config.__dict__,
    )

@app.get("/api/v1/agents", response_model=List[AgentResponse])
async def list_agents(
    user_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    user=Depends(get_current_user),
):
    """List all agents"""
    # In production: query storage with filters
    agents = list(app_state.agents.values())
    return [
        AgentResponse(
            id=a.getManifest().id,
            name=a.getConfig().name,
            description=a.getConfig().description,
            model=a.getConfig().model,
            status="active",
            created_at=datetime.now(),
            updated_at=datetime.now(),
            config=a.getConfig().__dict__,
        )
        for a in agents
    ][offset:offset+limit]

@app.get("/api/v1/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(agent_id: str = Path(...), user=Depends(get_current_user)):
    """Get agent by ID"""
    agent = app_state.agents.get(agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    config = agent.getConfig()
    return AgentResponse(
        id=agent_id,
        name=config.name,
        description=config.description,
        model=config.model,
        status="active",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        config=config.__dict__,
    )

@app.patch("/api/v1/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    updates: AgentUpdate,
    user=Depends(get_current_user),
):
    """Update agent configuration"""
    agent = app_state.agents.get(agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Update config (in production, would recreate agent)
    config = agent.getConfig()
    if updates.name: config.name = updates.name
    if updates.description: config.description = updates.description
    if updates.instructions: config.instructions = updates.instructions
    if updates.tools: config.tools = updates.tools
    
    return AgentResponse(
        id=agent_id,
        name=config.name,
        description=config.description,
        model=config.model,
        status="active",
        created_at=datetime.now(),
        updated_at=datetime.now(),
        config=config.__dict__,
    )

@app.delete("/api/v1/agents/{agent_id}")
async def delete_agent(agent_id: str = Path(...), user=Depends(get_current_user)):
    """Delete an agent"""
    if agent_id not in app_state.agents:
        raise HTTPException(404, "Agent not found")
    
    del app_state.agents[agent_id]
    # Also delete from storage
    return {"ok": True, "message": "Agent deleted"}

@app.post("/api/v1/agents/{agent_id}/run", response_model=AgentRunResponse)
async def run_agent(
    agent_id: str,
    request: AgentRunRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    """Run agent with message"""
    agent = app_state.agents.get(agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Create or get session
    session_id = request.session_id or str(uuid.uuid4())
    
    # Build context
    context = {
        "taskId": f"run-{session_id}",
        "stepId": "step-1",
        "intent": "user_message",
        "userId": request.user_id or user["user_id"],
        "correlationId": str(uuid.uuid4()),
        "timestampIso": datetime.now().isoformat(),
        "payload": {"message": request.message, "sessionId": session_id},
    }
    
    systems = {
        "allowedSystems": [],
        "capabilityTags": [],
    }
    
    # Execute
    result = await agent.execute(context, systems)
    
    # Log to learning if enabled
    if app_state.learning_manager and result.ok:
        background_tasks.add_task(
            app_state.learning_manager.logDecision,
            {
                "agentId": agent_id,
                "sessionId": session_id,
                "taskId": context["taskId"],
                "tenantId": user["tenant_id"],
                "userId": user["user_id"],
                "input": context["payload"],
                "availableActions": [],
                "selectedAction": "respond",
                "reasoning": result.output.get("response", ""),
                "confidence": 0.8,
            }
        )
    
    return AgentRunResponse(
        ok=result.ok,
        session_id=session_id,
        response=result.output.get("response"),
        messages=result.output.get("messages"),
        tool_calls=result.output.get("toolCalls"),
        metrics=result.output.get("metrics"),
        error=result.errors[0] if result.errors else None,
    )

@app.post("/api/v1/agents/{agent_id}/stream")
async def stream_agent(
    agent_id: str,
    request: AgentRunRequest,
    user=Depends(get_current_user),
):
    """Stream agent response (SSE)"""
    agent = app_state.agents.get(agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    # Would implement streaming with async generator
    # For now, return regular response
    return await run_agent(agent_id, request, BackgroundTasks(), user)

# ============================================================================
# Team Endpoints
# ============================================================================

@app.post("/api/v1/teams", response_model=Dict[str, Any])
async def create_team(team_data: TeamCreate, user=Depends(get_current_user)):
    """Create a new agent team"""
    # Resolve member agents
    members = []
    for agent_id in team_data.member_agent_ids:
        agent = app_state.agents.get(agent_id)
        if agent:
            from alien_agents.teams.team import TeamMember
            members.append(TeamMember(
                id=agent_id,
                name=agent.getConfig().name,
                agent=agent,
                capabilities=[],
            ))
    
    leader = None
    if team_data.leader_agent_id:
        leader_agent = app_state.agents.get(team_data.leader_agent_id)
        if leader_agent:
            from alien_agents.teams.team import TeamMember
            leader = TeamMember(
                id=team_data.leader_agent_id,
                name=leader_agent.getConfig().name,
                agent=leader_agent,
                capabilities=[],
            )
    
    config = TeamConfig(
        name=team_data.name,
        description=team_data.description,
        mode=team_data.mode,
        leader=leader,
        members=members,
        shared_memory=team_data.shared_memory,
        shared_storage=app_state.storage,
        instructions=team_data.instructions,
        max_turns=team_data.max_turns,
        delegation_tools=team_data.delegation_tools,
    )
    
    team = createTeam(config)
    team_id = team.id
    app_state.teams[team_id] = team
    
    return {"id": team_id, "name": team_data.name, "status": "created"}

@app.get("/api/v1/teams")
async def list_teams(user=Depends(get_current_user)):
    return [
        {"id": t.id, "name": t.name, "mode": t.mode, "members": len(t.members)}
        for t in app_state.teams.values()
    ]

@app.get("/api/v1/teams/{team_id}")
async def get_team(team_id: str = Path(...), user=Depends(get_current_user)):
    team = app_state.teams.get(team_id)
    if not team:
        raise HTTPException(404, "Team not found")
    return {
        "id": team.id,
        "name": team.name,
        "description": team.description,
        "mode": team.mode,
        "members": [m.id for m in team.getAllMembers()],
        "leader": team.leader.id if team.leader else None,
    }

@app.post("/api/v1/teams/{team_id}/run")
async def run_team(
    team_id: str,
    request: TeamRunRequest,
    user=Depends(get_current_user),
):
    team = app_state.teams.get(team_id)
    if not team:
        raise HTTPException(404, "Team not found")
    
    context = {
        "taskId": f"team-{team_id}-{uuid.uuid4()}",
        "stepId": "step-1",
        "intent": request.task,
        "userId": user["user_id"],
        "correlationId": str(uuid.uuid4()),
        "timestampIso": datetime.now().isoformat(),
        "payload": request.payload,
    }
    
    systems = {"allowedSystems": [], "capabilityTags": []}
    result = await team.run(context, systems)
    
    return result

# ============================================================================
# Workflow Endpoints
# ============================================================================

@app.post("/api/v1/workflows")
async def create_workflow(workflow_data: WorkflowCreate, user=Depends(get_current_user)):
    config = WorkflowConfig(
        id=workflow_data.id,
        name=workflow_data.name,
        description=workflow_data.description,
        steps=[],  # Would parse workflow_data.steps
        entry_point=workflow_data.entry_point,
        storage=app_state.storage,
    )
    
    workflow = createWorkflow(config)
    app_state.workflows[workflow_data.id] = workflow
    
    return {"id": workflow_data.id, "name": workflow_data.name, "status": "created"}

@app.get("/api/v1/workflows")
async def list_workflows(user=Depends(get_current_user)):
    return [
        {"id": w.id, "name": w.name, "description": w.description}
        for w in app_state.workflows.values()
    ]

@app.post("/api/v1/workflows/{workflow_id}/run")
async def run_workflow(
    workflow_id: str,
    request: WorkflowRunRequest,
    user=Depends(get_current_user),
):
    workflow = app_state.workflows.get(workflow_id)
    if not workflow:
        raise HTTPException(404, "Workflow not found")
    
    context = {
        "taskId": f"workflow-{workflow_id}-{uuid.uuid4()}",
        "stepId": workflow.entry_point,
        "intent": "workflow_execution",
        "userId": user["user_id"],
        "correlationId": str(uuid.uuid4()),
        "timestampIso": datetime.now().isoformat(),
        "payload": request.initial_context,
    }
    
    systems = {"allowedSystems": [], "capabilityTags": []}
    result = await workflow.execute(context, systems)
    
    return result

# ============================================================================
# Knowledge Base Endpoints
# ============================================================================

@app.post("/api/v1/knowledge-bases")
async def create_knowledge_base(kb_data: KnowledgeBaseCreate, user=Depends(get_current_user)):
    kb = await app_state.knowledge_base.createKnowledgeBase({
        "tenantId": user["tenant_id"],
        "name": kb_data.name,
        "description": kb_data.description,
        "chunkingStrategy": kb_data.chunking_strategy,
        "chunkSize": kb_data.chunk_size,
        "chunkOverlap": kb_data.chunk_overlap,
        "embeddingModel": kb_data.embedding_model,
    })
    return {"id": kb.id, "name": kb.name}

@app.get("/api/v1/knowledge-bases")
async def list_knowledge_bases(user=Depends(get_current_user)):
    return await app_state.knowledge_base.listKnowledgeBases(user["tenant_id"])

@app.post("/api/v1/knowledge-bases/{kb_id}/ingest")
async def ingest_document(
    kb_id: str,
    request: KnowledgeIngestRequest,
    user=Depends(get_current_user),
):
    result = await app_state.knowledge_base.ingestDocument(kb_id, {
        "content": request.content,
        "contentType": request.content_type,
        "source": request.source,
        "sourceId": request.source_id,
        "metadata": request.metadata,
        "tags": request.tags,
        "accessLevel": request.access_level,
    })
    return {"ingested": len(result), "entries": result}

@app.post("/api/v1/knowledge-bases/{kb_id}/search")
async def search_knowledge(
    kb_id: str,
    request: KnowledgeSearchRequest,
    user=Depends(get_current_user),
):
    result = await app_state.knowledge_base.search(request.query, user["tenant_id"], {
        "knowledgeBaseId": kb_id,
        "contentType": request.content_type,
        "tags": request.tags,
        "limit": request.limit,
        "minSimilarity": request.min_similarity,
    })
    return {"results": result.results, "queryEmbedding": result.queryEmbedding}

@app.post("/api/v1/knowledge-bases/{kb_id}/hybrid-search")
async def hybrid_search_knowledge(
    kb_id: str,
    request: KnowledgeSearchRequest,
    user=Depends(get_current_user),
):
    result = await app_state.knowledge_base.hybridSearch(request.query, user["tenant_id"], {
        "knowledgeBaseId": kb_id,
        "limit": request.limit,
    })
    return {"results": result.results, "queryEmbedding": result.queryEmbedding}

@app.post("/api/v1/knowledge-bases/{kb_id}/rebuild")
async def rebuild_embeddings(kb_id: str, user=Depends(get_current_user)):
    count = await app_state.knowledge_base.rebuildEmbeddings(kb_id)
    return {"rebuilt": count}

@app.get("/api/v1/knowledge-bases/{kb_id}/stats")
async def get_kb_stats(kb_id: str, user=Depends(get_current_user)):
    return await app_state.knowledge_base.getStats(kb_id)

# ============================================================================
# Session Endpoints
# ============================================================================

@app.post("/api/v1/sessions")
async def create_session(
    agent_id: str = Body(...),
    user_id: str = Body(...),
    name: Optional[str] = Body(None),
    user=Depends(get_current_user),
):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    
    session_id = str(uuid.uuid4())
    await app_state.storage.create_session({
        "id": session_id,
        "user_id": user_id,
        "agent_id": agent_id,
        "name": name,
    })
    return {"session_id": session_id}

@app.get("/api/v1/sessions/{session_id}")
async def get_session(session_id: str = Path(...), user=Depends(get_current_user)):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    session = await app_state.storage.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    return session

@app.get("/api/v1/sessions")
async def list_sessions(
    user_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    limit: int = 50,
    user=Depends(get_current_user),
):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    return await app_state.storage.list_sessions(user_id or user["user_id"], limit)

@app.get("/api/v1/sessions/{session_id}/messages")
async def get_session_messages(session_id: str, limit: int = 100, user=Depends(get_current_user)):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    return await app_state.storage.get_messages(session_id, limit)

# ============================================================================
# Learning Endpoints
# ============================================================================

@app.post("/api/v1/learning/decisions")
async def log_decision(
    agent_id: str = Body(...),
    session_id: str = Body(...),
    task_id: str = Body(...),
    input: Dict = Body(...),
    available_actions: List[str] = Body(...),
    selected_action: str = Body(...),
    reasoning: str = Body(""),
    confidence: float = Body(0.5),
    metadata: Optional[Dict] = Body(None),
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    decision = await app_state.learning_manager.logDecision({
        "agentId": agent_id,
        "sessionId": session_id,
        "taskId": task_id,
        "tenantId": user["tenant_id"],
        "userId": user["user_id"],
        "input": input,
        "availableActions": available_actions,
        "selectedAction": selected_action,
        "reasoning": reasoning,
        "confidence": confidence,
        "metadata": metadata,
    })
    return {"decision_id": decision.id}

@app.post("/api/v1/learning/decisions/{decision_id}/outcome")
async def update_decision_outcome(
    decision_id: int,
    outcome: Literal["success", "failure", "partial", "unknown"] = Body(...),
    outcome_score: float = Body(0.5),
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    await app_state.learning_manager.updateDecisionOutcome(decision_id, outcome, outcome_score)
    return {"ok": True}

@app.post("/api/v1/learning/preferences")
async def update_preference(
    user_id: str = Body(...),
    category: str = Body(...),
    key: str = Body(...),
    value: Any = Body(...),
    strength: float = Body(0.5),
    source: str = Body("implicit"),
    context: Optional[Dict] = Body(None),
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    pref = await app_state.learning_manager.updatePreference({
        "userId": user_id,
        "tenantId": user["tenant_id"],
        "category": category,
        "key": key,
        "value": value,
        "strength": strength,
        "source": source,
        "context": context,
    })
    return {"preference_id": pref.id}

@app.get("/api/v1/learning/preferences/{user_id}")
async def get_preferences(user_id: str, category: Optional[str] = None, user=Depends(get_current_user)):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    return await app_state.learning_manager.getPreferences(user_id, user["tenant_id"], category)

@app.post("/api/v1/learning/feedback")
async def submit_feedback(
    decision_id: int = Body(...),
    rating: int = Body(..., ge=1, le=5),
    helpful: bool = Body(...),
    comments: Optional[str] = Body(None),
    corrections: Optional[Dict] = Body(None),
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    feedback = await app_state.learning_manager.submitFeedback({
        "decisionId": decision_id,
        "userId": user["user_id"],
        "tenantId": user["tenant_id"],
        "rating": rating,
        "helpful": helpful,
        "comments": comments,
        "corrections": corrections,
    })
    return {"feedback_id": feedback.id}

@app.post("/api/v1/learning/curations")
async def submit_curation(
    decision_id: int = Body(...),
    action: Literal["approve", "reject", "modify"] = Body(...),
    modified_action: Optional[str] = Body(None),
    modified_reasoning: Optional[str] = Body(None),
    notes: Optional[str] = Body(None),
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    curation = await app_state.learning_manager.curateDecision({
        "decisionId": decision_id,
        "curatorId": user["user_id"],
        "tenantId": user["tenant_id"],
        "action": action,
        "modifiedAction": modified_action,
        "modifiedReasoning": modified_reasoning,
        "notes": notes,
    })
    return {"curation_id": curation.id}

@app.get("/api/v1/learning/stats")
async def get_learning_stats(
    agent_id: Optional[str] = None,
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    return await app_state.learning_manager.getLearningStats(user["tenant_id"], agent_id)

@app.get("/api/v1/learning/report")
async def generate_learning_report(
    agent_id: Optional[str] = None,
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    return await app_state.learning_manager.generateLearningReport(user["tenant_id"], agent_id)

# ============================================================================
# Evaluation Endpoints
# ============================================================================

@app.post("/api/v1/eval/suites")
async def create_eval_suite(suite_data: EvalSuiteCreate, user=Depends(get_current_user)):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    
    config = EvalConfig(
        name=suite_data.name,
        description=suite_data.description,
        version="1.0.0",
        evaluators=suite_data.evaluators,
        pass_threshold=suite_data.pass_threshold,
    )
    
    suite = createEvalSuite(config, app_state.learning_manager)
    for tc in suite_data.test_cases:
        # Would add test cases
        pass
    
    suite_id = f"suite-{uuid.uuid4()}"
    app_state.eval_suites[suite_id] = suite
    
    return {"suite_id": suite_id, "name": suite_data.name}

@app.post("/api/v1/eval/suites/{suite_id}/run")
async def run_eval_suite(
    suite_id: str,
    request: EvalRunRequest,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user),
):
    suite = app_state.eval_suites.get(suite_id)
    if not suite:
        raise HTTPException(404, "Evaluation suite not found")
    
    # Get agent
    agent_id = request.agent_id or next(iter(app_state.agents.keys()))
    agent = app_state.agents.get(agent_id)
    if not agent:
        raise HTTPException(404, "Agent not found")
    
    systems = {"allowedSystems": [], "capabilityTags": []}
    
    result = await suite.run(agent, systems, {"logToLearning": True})
    
    return {
        "suite_id": suite_id,
        "total_tests": result.totalTests,
        "passed": result.passedTests,
        "failed": result.failedTests,
        "avg_score": result.avgScore,
        "passed_all": result.ok,
    }

@app.get("/api/v1/eval/runs")
async def list_eval_runs(
    suite_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    passed: Optional[bool] = None,
    limit: int = 50,
    user=Depends(get_current_user),
):
    if not app_state.learning_manager:
        raise HTTPException(503, "Learning manager not available")
    return await app_state.learning_manager.getEvalRuns({
        "suiteId": suite_id,
        "agentId": agent_id,
        "passed": passed,
        "limit": limit,
    })

# ============================================================================
# Metrics Endpoints
# ============================================================================

@app.get("/api/v1/metrics/agents/{agent_id}")
async def get_agent_metrics(
    agent_id: str,
    metric_name: str,
    start: datetime = Query(...),
    end: datetime = Query(...),
    user=Depends(get_current_user),
):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    return await app_state.storage.get_metrics(
        user["tenant_id"], agent_id, metric_name, start, end
    )

@app.get("/api/v1/metrics/agents/{agent_id}/aggregated")
async def get_agent_aggregated_metrics(
    agent_id: str,
    metric_name: str,
    start: datetime = Query(...),
    end: datetime = Query(...),
    user=Depends(get_current_user),
):
    if not app_state.storage:
        raise HTTPException(503, "Storage not available")
    return await app_state.storage.get_aggregated_metrics(
        user["tenant_id"], agent_id, metric_name, start, end
    )

@app.get("/api/v1/metrics/system")
async def get_system_metrics(user=Depends(get_current_user)):
    """Get system-wide metrics"""
    return {
        "agents_count": len(app_state.agents),
        "teams_count": len(app_state.teams),
        "workflows_count": len(app_state.workflows),
        "eval_suites_count": len(app_state.eval_suites),
        "storage_health": await app_state.storage.health_check() if app_state.storage else {"healthy": False},
        "knowledge_health": await app_state.knowledge_base.health_check() if app_state.knowledge_base else {"healthy": False},
    }

# ============================================================================
# Run Server
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)