# System Architecture

## Overview

Medical Writer Pro is a multi-agent document generation system designed for clinical and regulatory writing. It combines:
1. **Knowledge Base Retrieval** - Semantic search over clinical documents
2. **Multi-Agent Orchestration** - Coordinated LLM agents generating content
3. **Real-time Streaming** - Server-Sent Events for live progress monitoring
4. **Distributed Execution** - Hatchet-based background task processing

## High-Level Data Flow

```
User Request
     │
     ├─→ Task Enqueue API
     │   │
     │   └─→ Create Task Session in PostgreSQL
     │       Set Status: "queued"
     │
     ├─→ Return Task ID + SSE URL to Frontend
     │   │
     │   └─→ Frontend connects to /sse endpoint (WebEventSource)
     │
     ├─→ Hatchet picks up queued task
     │   │
     │   ├─→ Worker #1: Load KB & prepare context
     │   │   ├─ Extract query intent from task input
     │   │   ├─ Semantic search ChromaDB for relevant documents
     │   │   └─ Build context prompt with top-K results
     │   │
     │   ├─→ Worker #2: Generate content (multi-agent)
     │   │   ├─ For each section:
     │   │   │  ├─ Call LLM with KB-enriched prompt
     │   │   │  ├─ Calculate confidence score
     │   │   │  └─ Extract content lineage (which KB docs influenced output)
     │   │   │
     │   │   └─ Emit progress events to Redis Stream
     │   │
     │   ├─→ Worker #3: Post-processing & storage
     │   │   ├─ Map agent output to document sections
     │   │   ├─ Apply formatting & compliance checks
     │   │   └─ Store artifacts and lineage
     │   │
     │   └─→ Set Status: "completed"
     │
     └─→ Frontend receives SSE events and updates UI in real-time
```

## Component Architecture

### 1. API Layer (FastAPI)

**File**: `backend/app/api/medical_writing_tasks.py`

Provides RESTful endpoints for:
- Task enqueueing with priority support
- Task status queries and filtering
- Task control (pause, resume, cancel)
- SSE real-time streaming
- Task-specific convenience endpoints

```python
# Example endpoints:
POST   /api/v1/medical-writing/tasks/enqueue
GET    /api/v1/medical-writing/tasks/{task_id}
POST   /api/v1/medical-writing/tasks/{task_id}/cancel
GET    /api/v1/medical-writing/tasks/{task_id}/sse  # SSE endpoint
POST   /api/v1/medical-writing/tasks/content-generation
POST   /api/v1/medical-writing/tasks/document-extraction
```

### 2. Data Models

**File**: `backend/app/models/medical_writing_task_session.py`

```python
class MedicalWritingTaskSession:
    id: UUID                    # Primary key
    user_id: UUID              # Supabase auth user
    task_type: str             # document_extraction, content_generation, etc.
    task_name: str             # Human-readable name
    input_data: Dict           # Task parameters (JSONB)
    configuration: Dict        # Task config (JSONB)
    output_data: Dict          # Generated content (JSONB)
    status: str                # pending, queued, processing, completed, failed
    progress_percentage: int   # 0-100
    current_step: str          # Current step name
    redis_stream_key: str      # For SSE event retrieval
    workflow_run_id: str       # Hatchet workflow ID
    error_message: str         # If failed
    created_at: datetime
    updated_at: datetime
```

### 3. Service Layer

#### Knowledge Base Service
**File**: `backend/app/services/medical_writing_knowledge_service.py`

Handles semantic search and embedding:

```python
class MedicalWritingKnowledgeService:
    async def embed_document(
        document_id: str,
        content: str,
        chunk_size: int = 1000,
        overlap: int = 200
    ) -> EmbedResult
        # Chunks content intelligently
        # Generates embeddings via LiteLLM
        # Stores in both ChromaDB and pgvector
        # Returns: chunks_created, embeddings_generated

    async def search(
        query: str,
        project_id: str,
        top_k: int = 5,
        metadata_filter: Dict = None
    ) -> List[SearchResult]
        # Semantic search over project's knowledge base
        # Returns: document excerpts with relevance scores
        # Supports metadata filtering (regulation, document_type, etc.)

    async def rebuild_knowledge_base(project_id: str) -> RebuildResult
        # Reprocess all project documents
        # Useful after bulk uploads or model updates
```

#### Orchestration Service
**File**: `backend/app/services/orchestration/__init__.py`

Orchestrates multi-agent document generation:

```python
# Multi-step agent execution:
async def orchestrate_content_generation(
    execution_id: str,
    plan: Dict,  # {sections: [{name, prompt, agent_id}, ...]}
    context: Dict
) -> ExecutionResult
    # For each section in plan:
    #   1. Prepare KB context (semantic search)
    #   2. Call agent LLM
    #   3. Calculate confidence score
    #   4. Extract content lineage (which KB docs influenced output)
    #   5. Map output to document section
    #   6. Store artifacts
    # Emit progress events after each step
    # Return final document structure
```

**Key Features**:
- **Intent-aware section mapping** - Automatically map agent output to correct sections
- **Confidence scoring** - Based on KB coverage and model certainty
- **Content lineage** - Track which KB documents influenced each section
- **Citation extraction** - Automatically extract and link citations
- **Artifact storage** - Save intermediate results and reasoning

#### Task Service
**File**: `backend/app/services/medical_writing_task_service.py`

Task lifecycle management:

```python
class MedicalWritingTaskService:
    async def enqueue_task(
        user_id: str,
        task_type: str,
        input_data: Dict
    ) -> MedicalWritingTaskSession
        # Create task in database
        # Generate Redis stream key for SSE
        # Enqueue to Hatchet
        # Return task with SSE URL

    async def get_task(task_id: str) -> Optional[MedicalWritingTaskSession]
    async def get_task_stats(user_id: str) -> Dict  # pending, processing, completed, failed
    async def cancel_task(task_id: str) -> bool
    async def pause_task(task_id: str) -> bool
    async def resume_task(task_id: str) -> bool
```

### 4. Worker Layer (Hatchet)

**File**: `backend/app/workers/medical_writing_workers.py`

Hatchet workflows execute tasks:

```python
# Document Extraction Workflow
async def document_extraction_workflow(task_id: str):
    # Step 1: Load document
    # Step 2: Parse text (handle PDFs, DOCX, etc.)
    # Step 3: Chunk text intelligently
    # Step 4: Generate embeddings
    # Step 5: Store in knowledge base
    # Step 6: Update task status

# Content Generation Workflow
async def content_generation_workflow(task_id: str):
    # Step 1: Load KB context (semantic search)
    # Step 2: Orchestrate agents (multi-step)
    # Step 3: Process agent outputs
    # Step 4: Store artifacts & lineage
    # Step 5: Return results
```

### 5. Real-time Streaming (SSE)

**Endpoint**: `GET /api/v1/medical-writing/tasks/{task_id}/sse?token=JWT`

```
Flow:
1. Client connects with JWT token
2. Server validates token + task ownership
3. Server retrieves Redis Stream key from task
4. On reconnection:
   - Client sends Last-Event-ID header
   - Server replays events from that point
5. Server streams events as SSE:
   - step_started: Agent step beginning
   - step_progress: Token generation (live)
   - step_completed: Agent step finished
   - artifact_stored: Results saved
   - task_completed: All steps done
6. Server sends heartbeat every 15s
```

### 6. Database Schema

**PostgreSQL Tables** (in public schema for task sessions):

```sql
CREATE TABLE medical_writing_task_sessions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    task_name VARCHAR(255),
    input_data JSONB,
    configuration JSONB,
    output_data JSONB,
    status VARCHAR(20) NOT NULL,
    progress_percentage INT,
    current_step VARCHAR(255),
    redis_stream_key VARCHAR(200),
    workflow_run_id VARCHAR(100),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX idx_task_sessions_user_id ON medical_writing_task_sessions(user_id);
CREATE INDEX idx_task_sessions_status ON medical_writing_task_sessions(status);
CREATE INDEX idx_task_sessions_created_at ON medical_writing_task_sessions(created_at DESC);
```

**Vector Storage**:
- **ChromaDB** (production): Vector embeddings with metadata
- **pgvector** (advanced): Vector operations directly in SQL

### 7. Data Flow: Complete Example

**Scenario**: Generate a Clinical Trial Summary

```
1. USER INITIATES
   POST /api/v1/medical-writing/tasks/content-generation
   {
     "document_id": "doc-123",
     "project_id": "proj-456",
     "prompt": "Generate executive summary for Phase 3 trial"
   }

2. API LAYER
   ✓ Validate JWT token
   ✓ Create task in database
   ✓ Generate redis_stream_key: "task:{task_id}:events"
   ✓ Enqueue to Hatchet
   ✓ Return: {id, status: "queued", sse_url: "/sse?token=..."}

3. FRONTEND
   EventSource es = new EventSource("/sse?token=JWT")
   es.onmessage = (event) => {
     // Update UI with progress
   }

4. HATCHET WORKER PICKS UP TASK
   Status: queued → processing
   
   STEP 1: Prepare KB Context
   ├─ Query intent: "summary of trial results"
   ├─ Semantic search: top 5 relevant documents
   ├─ Build context prompt with excerpts
   └─ Emit: step_started

   STEP 2: Generate Content (Multi-Agent)
   ├─ Call Claude with KB-enriched prompt
   ├─ Stream tokens (capture for UI)
   ├─ Extract: content, reasoning, sources
   ├─ Calculate confidence: 0.92 (high KB coverage)
   ├─ Track lineage: [doc-A, doc-B, doc-C influenced this]
   └─ Emit: step_progress, step_completed

   STEP 3: Post-Process
   ├─ Map output to "Executive Summary" section
   ├─ Apply compliance checks
   ├─ Store artifact in database
   └─ Emit: artifact_stored, task_completed

5. FRONTEND RECEIVES EVENTS
   Event #1: step_started
   Event #2: step_progress (streams as it generates)
   Event #3: step_completed
   Event #4: task_completed
   → UI updates in real-time

6. GET RESULTS
   GET /api/v1/medical-writing/tasks/{task_id}
   Returns: {status: "completed", output_data: {...}}
```

## Task Types

| Type | Purpose | Key Features |
|------|---------|--------------|
| `document_extraction` | Parse documents, chunk text | Vision support, section awareness |
| `content_generation` | Generate sections with agents | Multi-agent coordination, KB enrichment |
| `document_embed` | Generate embeddings only | Pre-parsed content, batch processing |
| `text_improvement` | Enhance selected text | Multiple improvement types |
| `compliance_check` | Validate against regulations | ICH E3, FDA, EMA |
| `medical_editing` | AI-powered editing | Suggestions with reasoning |
| `kb_rebuild` | Reprocess knowledge base | Bulk operations, model updates |
| `agent_execution` | Custom orchestration | Flexible multi-step execution |

## Scaling Considerations

### Horizontal Scaling
- **Stateless workers** - Any Hatchet worker can handle any task
- **Distributed queue** - Redis-backed task distribution
- **Database connection pooling** - Async SQLAlchemy sessions

### Performance Optimization
- **Batch embedding** - Process multiple documents simultaneously
- **Vector index tuning** - pgvector indices on high-query columns
- **Stream buffering** - Batch SSE events for efficiency
- **LLM caching** - Cache frequently-used prompts

### Monitoring & Observability
- **Task metrics** - Success rate, average duration, error rate
- **Worker health** - Hatchet built-in monitoring
- **Vector search performance** - Track query latency
- **SSE connection tracking** - Monitor concurrent streams

## Error Handling & Retries

```python
# Automatic retry logic
if task fails:
    if retry_count < max_retries (default 3):
        status = "queued"  # Retry
        retry_count += 1
    else:
        status = "failed"
        error_message = "Max retries exceeded"
        
# User can also manually retry:
POST /api/v1/medical-writing/tasks/{task_id}/retry
```

## Security Architecture

- **Authentication** - JWT tokens from Supabase auth
- **Authorization** - User ownership verification for all resources
- **Token validation** - SSE endpoints validate JWT with Last-Event-ID support
- **Input validation** - All inputs sanitized and type-checked
- **Sensitive data** - Error messages don't leak internal details

---

**Next**: See [COMPONENTS.md](COMPONENTS.md) for detailed service documentation
