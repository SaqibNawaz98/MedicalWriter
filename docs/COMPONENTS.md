# Component Details

## Knowledge Base Service

**Location**: `backend/app/services/medical_writing_knowledge_service.py`

### Purpose
Provides semantic search and embedding capabilities for the medical writing system using dual vector stores (ChromaDB + pgvector).

### Key Classes

#### SearchResult
```python
class SearchResult:
    id: str                    # Chunk ID
    document_id: str          # Source document
    document_name: str        # Document title
    excerpt: str              # Text snippet
    full_content: str         # Complete chunk
    page: int                 # Page number (if available)
    section: str              # Document section
    relevance_score: float    # 0.0-1.0 similarity score
    metadata: Dict            # Clinical metadata
```

#### Core Methods

```python
async def embed_document(
    document_id: str,
    content: str,
    chunk_size: int = 1000,
    chunk_overlap: int = 200,
    project_id: str = None
) -> EmbedResult:
    """
    Process a document into embeddings.
    
    Process:
    1. Split content into chunks with overlap
    2. Generate embeddings for each chunk (batch processing)
    3. Store in ChromaDB with metadata
    4. Also store in pgvector for advanced queries
    5. Track in database
    
    Args:
        document_id: Document UUID
        content: Full document text
        chunk_size: Characters per chunk (default 1000)
        chunk_overlap: Character overlap between chunks (default 200)
        project_id: Project context (optional)
        
    Returns:
        EmbedResult with success status and metrics
    """

async def search(
    query: str,
    project_id: str,
    top_k: int = 5,
    metadata_filter: Dict = None,
    use_chromadb: bool = True
) -> List[SearchResult]:
    """
    Semantic search over project knowledge base.
    
    Process:
    1. Generate embedding for query
    2. Search vector store (ChromaDB preferred)
    3. Apply metadata filters
    4. Return top-K results with scores
    
    Args:
        query: Search text (e.g., "What are adverse events?")
        project_id: Project to search within
        top_k: Number of results (default 5)
        metadata_filter: Filter by doc type, regulation, etc.
        use_chromadb: Use ChromaDB (False = pgvector)
        
    Returns:
        List of SearchResult objects ranked by relevance
    """

async def rebuild_knowledge_base(
    project_id: str,
    force_rebuild: bool = False
) -> RebuildResult:
    """
    Reprocess all project documents into embeddings.
    
    Use cases:
    - After bulk document upload
    - When embedding model changes
    - To refresh similarity scores
    
    Args:
        project_id: Project to rebuild
        force_rebuild: Skip cache, reprocess everything
        
    Returns:
        RebuildResult with documents processed, time taken
    """
```

### Dual Vector Store Architecture

```
Query
  │
  ├─→ ChromaDB (production-ready)
  │   ├─ Similarity search: O(log n)
  │   ├─ Metadata filtering built-in
  │   ├─ Batch operations
  │   └─ [RECOMMENDED] for most use cases
  │
  └─→ pgvector (advanced SQL queries)
      ├─ Vector operations in PostgreSQL
      ├─ Complex filtering with SQL
      ├─ Integration with task tables
      └─ For complex metadata queries
```

**Configuration**:
```python
# Feature flag to choose vector store
MEDICAL_WRITING_USE_CHROMADB = True  # Set to False for pgvector

# Dual-write during migration
MEDICAL_WRITING_DUAL_WRITE_EMBEDDINGS = True  # Write to both stores
```

## Orchestration Service

**Location**: `backend/app/services/orchestration/`

### Purpose
Orchestrates multi-agent document generation with tracking, confidence scoring, and lineage.

### Core Workflow

```python
async def orchestrate_content_generation(
    execution_id: str,
    plan: Dict,  # {sections: [{name, prompt, agent_id}, ...]}
    document_id: str = None,
    context: Dict = None
) -> ExecutionResult:
    """
    Execute multi-step agent orchestration for content generation.
    
    Process for each section:
    1. Emit: orchestration_started
    2. Prepare context (KB search + task history)
    3. Emit: step_started
    4. Call agent LLM with prompt
    5. Stream tokens (live progress)
    6. Emit: step_progress
    7. Parse LLM output (structure, confidence)
    8. Extract citations and sources
    9. Map to document section
    10. Calculate confidence score
    11. Track content lineage
    12. Store artifact
    13. Emit: step_completed, artifact_stored
    14. Emit: orchestration_completed
    
    Returns: ExecutionResult with all sections, confidence, lineage
    """
```

### Key Components

#### Section Mapping
```python
# Three strategies for mapping agent output to sections:

async def map_agent_output_legacy(
    output: str,
    sections: List[str]
) -> Dict[str, str]:
    """Rule-based mapping using section names"""

async def map_agent_output_intelligent(
    output: str,
    sections: List[str],
    context: Dict
) -> Dict[str, str]:
    """LLM-assisted mapping with context"""

async def map_agent_output_intent_aware(
    output: str,
    sections: List[str],
    intent: str
) -> Dict[str, str]:
    """Maps based on user intent (e.g., "summary", "analysis")"""
```

#### Confidence Scoring
```python
async def calculate_confidence_score(
    generated_text: str,
    kb_coverage: List[str],  # Which KB docs were used
    model_certainty: float   # Model's own confidence
) -> float:
    """
    Calculate 0-1 confidence score.
    
    Factors:
    - KB coverage: Percentage of content supported by KB
    - Model certainty: Model's reported confidence
    - Citation density: Proportion of cited content
    - Content length: Longer well-supported content = higher confidence
    
    Returns: 0.0 (no confidence) to 1.0 (maximum confidence)
    """
```

#### Content Lineage
```python
async def insert_content_lineage(
    section_id: str,
    generated_content: str,
    kb_sources: List[str],  # Which KB docs influenced this
    model_name: str,
    confidence: float
) -> bool:
    """
    Track which KB documents influenced generated content.
    
    Stored for:
    - Transparency: Show user what KB sources influenced output
    - Compliance: Prove regulatory compliance with source attribution
    - Quality: Identify low-confidence sections needing review
    - Analysis: Understand KB coverage gaps
    """

async def extract_kb_sources_from_content(
    generated_text: str,
    kb_search_results: List[SearchResult]
) -> List[str]:
    """
    Analyze generated text to identify which KB documents influenced it.
    
    Techniques:
    - Citation extraction (explicit references)
    - Semantic similarity (implicit influences)
    - Knowledge tracking (what KB was provided to LLM)
    """
```

### Event Emission System

```python
# All events flow through Redis Streams for SSE

async def emit_orchestration_started(
    execution_id: str,
    plan: Dict,
    timestamp: datetime = None
) -> None:
    """Execution initiated"""

async def emit_step_started(
    execution_id: str,
    step_name: str,
    step_number: int
) -> None:
    """Agent step beginning"""

async def emit_step_progress(
    execution_id: str,
    step_name: str,
    progress_data: Dict  # {tokens_generated, elapsed_ms, ...}
) -> None:
    """Live progress during token generation"""

async def emit_step_completed(
    execution_id: str,
    step_name: str,
    output: str,
    confidence: float
) -> None:
    """Agent step finished"""

async def emit_artifact_stored(
    execution_id: str,
    artifact_id: str,
    artifact_type: str,  # section, summary, etc.
    metadata: Dict
) -> None:
    """Generated content stored"""

async def emit_orchestration_completed(
    execution_id: str,
    total_time_ms: int,
    sections_generated: int
) -> None:
    """All steps finished"""

async def emit_orchestration_failed(
    execution_id: str,
    error: str,
    step_name: str = None
) -> None:
    """Execution failed"""
```

## Task Management Service

**Location**: `backend/app/services/medical_writing_task_service.py`

### Lifecycle Management

```
         ┌────────┐
         │ pending│ (created)
         └────────┘
            │
            ▼
         ┌────────┐
         │ queued │ (enqueued to Hatchet)
         └────────┘
            │
            ▼
      ┌──────────────┐
      │  processing  │ (worker running)
      └──────────────┘
            │
    ┌───────┴────────┐
    ▼                ▼
┌─────────┐      ┌────────┐
│completed│      │ failed │
└─────────┘      └────────┘
    │
    └─→ Results stored in output_data
```

### Core Methods

```python
async def enqueue_task(
    user_id: str,
    task_type: str,
    task_name: str,
    input_data: Dict,
    configuration: Dict = None,
    priority: str = "normal",
    document_id: str = None,
    project_id: str = None,
    session_id: str = None,
    db: AsyncSession = None
) -> MedicalWritingTaskSession:
    """Enqueue a new task"""

async def get_task(
    task_id: str,
    db: AsyncSession = None
) -> Optional[MedicalWritingTaskSession]:
    """Get task details"""

async def cancel_task(
    task_id: str,
    reason: str = None,
    db: AsyncSession = None
) -> bool:
    """Cancel a queued/processing task"""

async def pause_task(
    task_id: str,
    db: AsyncSession = None
) -> bool:
    """Pause a running task (for resumable tasks)"""

async def resume_task(
    task_id: str,
    db: AsyncSession = None
) -> bool:
    """Resume a paused task"""

async def get_task_stats(
    user_id: str,
    db: AsyncSession = None
) -> Dict:
    """Get task statistics
    Returns: {
        "total": 42,
        "pending": 2,
        "processing": 1,
        "completed": 35,
        "failed": 4
    }"""

async def get_active_tasks(
    user_id: str,
    document_id: str = None,
    db: AsyncSession = None
) -> List[Dict]:
    """Get running/queued tasks with optional filtering"""
```

## Embedding Service

**Location**: `backend/app/services/medical_writing_ai_chat_service.py` (for token streaming)

### Features

```python
async def generate_embeddings_batch(
    texts: List[str],
    batch_size: int = 10,
    model: str = "text-embedding-3-large"
) -> List[List[float]]:
    """
    Batch generate embeddings efficiently.
    
    Benefits:
    - Batch API calls reduce latency
    - Automatic retries with exponential backoff
    - Token tracking for billing
    - Handles rate limiting
    """

async def stream_completion(
    prompt: str,
    model: str = "claude-3-opus",
    temperature: float = 0.7,
    max_tokens: int = 2000
) -> AsyncGenerator[str, None]:
    """
    Stream LLM completion for real-time display.
    
    Usage:
        async for chunk in stream_completion(prompt):
            yield f"data: {json.dumps({'chunk': chunk})}\n\n"
    """
```

## Redis Stream Service

**Location**: `backend/app/services/redis_stream_service.py`

### Purpose
Manages Redis Streams for real-time event streaming to SSE clients.

```python
async def push_event(
    stream_key: str,
    message: Dict,
    event_type: str,
    metadata: Dict = None
) -> str:
    """
    Push event to Redis Stream.
    
    Returns: event_id for Last-Event-ID tracking
    """

async def get_all_messages(
    stream_key: str
) -> List[Dict]:
    """Get all messages in stream (for first SSE connection)"""

async def get_messages_since(
    stream_key: str,
    last_event_id: str
) -> List[Dict]:
    """
    Get messages since last_event_id (for reconnection).
    
    Enables:
    - Connection dropout recovery
    - No message loss on client disconnect
    - Efficient replay on reconnection
    """

async def stream_messages_with_heartbeat(
    stream_key: str,
    start_id: str = "0",
    heartbeat_interval: int = 15
) -> AsyncGenerator[Optional[Dict], None]:
    """
    Stream new messages as they arrive.
    
    Yields:
    - Message dict when available
    - None for heartbeat (every 15 seconds)
    
    Benefits:
    - Detects broken connections
    - Prevents proxy/load balancer timeouts
    - Client can detect server alive status
    """
```

## API Endpoints Reference

### Task Management
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/enqueue` | Create and queue task |
| GET | `/{task_id}` | Get task details |
| GET | `/` | List user's tasks (filterable) |
| GET | `/active` | Get running/queued tasks |
| GET | `/stats` | Get task statistics |

### Task Control
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/{task_id}/cancel` | Cancel task |
| POST | `/{task_id}/pause` | Pause task |
| POST | `/{task_id}/resume` | Resume paused task |

### Streaming
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/{task_id}/sse` | Stream task events (SSE) |
| GET | `/orchestration/{execution_id}/sse` | Stream orchestration events |

### Convenience Endpoints
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/document-extraction` | Extract & embed document |
| POST | `/content-generation` | Generate document sections |
| POST | `/text-improvement` | Improve selected text |
| POST | `/compliance-check` | Check regulatory compliance |
| POST | `/kb-rebuild` | Rebuild knowledge base |
| POST | `/medical-editing` | Get editing suggestions |

---

For detailed API specifications, see [API.md](API.md)
