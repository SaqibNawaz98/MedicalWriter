# Getting Started

Welcome to Medical Writer Pro! This guide will help you understand and run the system in 15 minutes.

## 🎯 5-Minute Overview

**Medical Writer Pro** is an AI-powered system for generating clinical documents using:
- **Knowledge Base RAG**: Retrieve relevant clinical information
- **Multi-Agent Orchestration**: Coordinate multiple LLM agents to generate document sections
- **Real-time Streaming**: Watch generation progress with Server-Sent Events
- **Distributed Tasks**: Background processing with Hatchet + Redis

### What It Does
```
User uploads clinical documents → System chunks & embeds them
User requests document generation → Multi-agent orchestration retrieves KB context
LLM agents generate sections → Confidence scoring & lineage tracking
System streams progress in real-time → Final document delivered
```

## 🚀 Quick Start (Docker)

### 1. Clone & Start (2 minutes)
```bash
git clone https://github.com/SaqibNawaz98/medicalWriter.git
cd medicalWriter
docker-compose up -d
```

### 2. Test API (1 minute)
```bash
# API is ready at http://localhost:8001
curl http://localhost:8001/health

# View API docs
open http://localhost:8001/docs
```

### 3. Enqueue a Task (1 minute)
```bash
curl -X POST http://localhost:8001/api/v1/tasks/enqueue \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "content_generation",
    "task_name": "Generate Summary",
    "input_data": {
      "document_id": "doc-123",
      "project_id": "proj-456",
      "prompt": "Generate a clinical summary"
    }
  }'
```

### 4. Stream Progress (1 minute)
```bash
# From response above, use the returned task_id:
curl http://localhost:8001/api/v1/tasks/{task_id}/sse
```

## 📚 Understanding the System

### Core Components

```
┌─────────────────────────────────────────────────────────┐
│                  FastAPI Backend                         │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐  │
│  │  Task API   │  │ Orchestration│  │ Knowledge Base  │  │
│  │  (REST)     │  │  (Multi-Ag)  │  │  (RAG Search)   │  │
│  └─────────────┘  └─────────────┘  └─────────────────┘  │
└──────┬──────────────────┬────────────────────────┬───────┘
       │                  │                        │
       ▼                  ▼                        ▼
   PostgreSQL         Redis Streams         ChromaDB
   (Task tracking)    (Real-time events)   (Vector Search)
```

### Key Concepts

#### 1. **Tasks** - Background Operations
```python
{
    "task_type": "content_generation",
    "status": "processing",
    "progress": 45,
    "current_step": "Generating section 2/3"
}
```
- Enqueue, track, control tasks
- Support for pause/resume/cancel
- Real-time SSE streaming

#### 2. **Knowledge Base** - Semantic Search
```python
# User asks: "What were the adverse events?"
# System searches KB and returns:
[
    {
        "excerpt": "Adverse events: headache (8%), nausea (6%)",
        "relevance": 0.95,
        "document": "Phase 3 Trial Report"
    },
    ...
]
```

#### 3. **Orchestration** - Multi-Agent Generation
```python
plan = {
    "sections": [
        {"name": "Summary", "prompt": "..."},
        {"name": "Methods", "prompt": "..."},
        {"name": "Results", "prompt": "..."}
    ]
}
# System generates each section with:
# - KB-enriched prompts
# - Confidence scoring
# - Content lineage tracking
```

## 📖 Documentation Map

| Document | Purpose |
|----------|---------|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | System design & data flow |
| [COMPONENTS.md](docs/COMPONENTS.md) | Service details & APIs |
| [SETUP.md](SETUP.md) | Installation & configuration |
| [notebooks/](notebooks/) | Interactive examples |
| [example_data/](example_data/) | Sample documents & queries |

## 💡 Common Tasks

### Task 1: Extract & Embed a Document
```python
# Enqueue document extraction
POST /api/v1/tasks/document-extraction
{
    "document_id": "doc-icch-e3",
    "file_url": "s3://bucket/trial_report.pdf"
}

# System:
# 1. Parses PDF/DOCX
# 2. Chunks intelligently (preserves structure)
# 3. Generates embeddings
# 4. Stores in ChromaDB
# 5. Streams progress via SSE
```

### Task 2: Generate a Section with KB Enrichment
```python
# Enqueue content generation
POST /api/v1/tasks/content-generation
{
    "document_id": "doc-new-report",
    "project_id": "proj-trial-123",
    "prompt": "Generate adverse events section"
}

# System:
# 1. Semantic search KB for "adverse events"
# 2. Retrieves top-5 relevant chunks
# 3. Enriches LLM prompt with KB context
# 4. Calls agent LLM
# 5. Calculates confidence based on KB coverage
# 6. Tracks which KB docs influenced output (lineage)
```

### Task 3: Multi-Agent Orchestration
```python
# Enqueue orchestration execution
POST /api/v1/tasks/agent-execution
{
    "document_id": "doc-new-report",
    "project_id": "proj-trial-123",
    "plan": {
        "sections": [
            {
                "name": "Executive Summary",
                "prompt": "Generate executive summary...",
                "agent_id": "agent-summary"
            },
            {
                "name": "Methods",
                "prompt": "Describe study methods...",
                "agent_id": "agent-methods"
            },
            {
                "name": "Results",
                "prompt": "Present statistical results...",
                "agent_id": "agent-results"
            }
        ]
    }
}

# System generates all sections in parallel with:
# - KB-enriched context for each
# - Individual confidence scores
# - Content lineage per section
# - Real-time progress streaming
```

## 🔬 Try the Interactive Notebooks

```bash
# Start Jupyter
jupyter notebook

# Open notebooks/01_knowledge_base_rag.ipynb
# Learn how semantic search works step-by-step
# Try it on sample documents
```

**Topics covered**:
1. Document chunking strategies
2. Embedding generation & batch operations
3. Semantic search with relevance scoring
4. Multi-agent orchestration flow
5. Confidence scoring & lineage tracking
6. Real-time SSE streaming

## 🏗️ Architecture Highlights

### Dual Vector Store Architecture
```
Knowledge Base
├─ ChromaDB (Recommended)
│  ├─ Fast semantic search
│  ├─ Built-in metadata filtering
│  └─ Easy to get started
│
└─ pgvector (Advanced)
   ├─ Native PostgreSQL
   ├─ Complex SQL queries
   └─ ACID transactions
```

### Real-time Streaming
```
Task Execution
│
├─ Event 1: "task_started"
├─ Event 2: "step_started" (for each section)
├─ Event 3: "step_progress" (streaming tokens)
├─ Event 4: "step_completed"
├─ Event 5: "artifact_stored"
│
└─ Event N: "task_completed"

All streamed via Server-Sent Events to UI
```

### Confidence & Lineage
```
Generated Section
├─ Confidence: 0.92 (92% confident)
│  └─ Based on:
│     ├─ KB coverage (5 relevant docs found)
│     ├─ Citation density (3 citations made)
│     └─ Content length (well-developed section)
│
└─ Lineage: Which KB docs influenced this?
   ├─ doc-trial-report (0.95 relevance)
   ├─ doc-safety-data (0.87 relevance)
   └─ doc-methods (0.82 relevance)
```

## 🛠️ What's Inside

```
medical-writer-demo/
├── backend/              # FastAPI application
│   ├── app/
│   │   ├── api/         # REST endpoints
│   │   ├── models/      # Database models
│   │   ├── services/    # Business logic
│   │   └── workers/     # Background tasks
│   ├── requirements.txt
│   └── Dockerfile
├── notebooks/            # Interactive examples
├── example_data/         # Sample documents & queries
├── docs/                 # Comprehensive documentation
└── docker-compose.yml    # Service orchestration
```

## 🚀 Next Steps

1. **Explore the API**: http://localhost:8001/docs
2. **Read ARCHITECTURE.md**: Understand the system design
3. **Run notebooks**: Interactive learning
4. **Integrate with frontend**: Use the task API and SSE streaming

## ❓ FAQ

**Q: How does the knowledge base help?**
A: Before generating content, the system searches the KB for relevant information. This provides the LLM context it needs to generate more accurate, compliant content.

**Q: What's the difference between orchestration and single tasks?**
A: Single tasks (document extraction, text improvement) handle one thing. Orchestration coordinates multiple agents to generate an entire document with section mapping and confidence tracking.

**Q: How real-time is the streaming?**
A: Events are emitted as they happen during token generation. Clients receive updates within milliseconds via Server-Sent Events.

**Q: What's content lineage?**
A: It tracks which KB documents influenced each generated section. Useful for transparency and compliance proof.

**Q: Can I use this with my LLM provider?**
A: Yes! LiteLLM supports 100+ models from multiple providers (OpenAI, Anthropic, Mistral, Cohere, etc.). Just set the environment variables.

## 📝 License

Educational/Portfolio project. See [LICENSE](LICENSE) for details.

## 🤝 Contributing

This is a learning/portfolio project. Feel free to fork and experiment!

---

**Ready to dive deeper?** Start with [ARCHITECTURE.md](docs/ARCHITECTURE.md) →
