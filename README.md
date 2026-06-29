# Medical Writer Pro - AI-Powered Clinical Document Generation

A production-grade system for generating clinical documents using multi-agent orchestration, semantic search, and knowledge base retrieval. Built for AI/ML engineers to understand modern RAG + multi-agent architectures in healthcare.

![Architecture](docs/architecture.png)

## 🎯 What This Demo Shows

This is a **complete, self-contained demonstration** of a sophisticated document generation system featuring:

- **Knowledge Base RAG Pipeline** - Semantic search over clinical documents using ChromaDB + pgvector
- **Multi-Agent Orchestration** - Coordinated AI agents generating document sections with confidence scoring and lineage tracking
- **Dual Vector Store Architecture** - ChromaDB for production + pgvector for advanced filtering
- **Real-time Task Orchestration** - Background workers with SSE streaming for live progress
- **Clinical Document Generation** - Generate ICH E3 clinical trial documents with regulatory compliance

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Frontend (React)                         │
│        Task Enqueue, Real-time Progress Monitoring          │
└──────────────────────┬──────────────────────────────────────┘
                       │ REST API
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   FastAPI Backend                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │
│  │  Task API    │  │  SSE Stream  │  │   WebSocket  │      │
│  └──────────────┘  └──────────────┘  └──────────────┘      │
└──────┬──────────────────────┬──────────────────────┬────────┘
       │                      │                      │
       ▼                      ▼                      ▼
┌──────────────┐    ┌──────────────┐    ┌──────────────────┐
│  PostgreSQL  │    │   Redis      │    │    Hatchet       │
│  (Tasks)     │    │  (Streams)   │    │ (Task Queue)     │
└──────────────┘    └──────────────┘    └──────────────────┘
       │                                        │
       ▼                                        ▼
┌─────────────────────────────────────────────────────────────┐
│              Orchestration & Knowledge Services              │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────┐ │
│  │ Knowledge Base  │  │   Orchestrator  │  │  Embeddings │ │
│  │  (RAG Search)   │  │  (Multi-Agent)  │  │  (LLM API)  │ │
│  └─────────────────┘  └─────────────────┘  └─────────────┘ │
└────┬─────────────────────────────────────────────────────┬──┘
     │                                                      │
     ▼                                                      ▼
┌──────────────────────────┐                   ┌──────────────────┐
│  Vector Stores           │                   │  LLM Providers   │
│  ├─ ChromaDB             │                   │  ├─ Claude       │
│  └─ pgvector (Postgres)  │                   │  ├─ GPT-4        │
│                          │                   │  └─ Mixtral      │
└──────────────────────────┘                   └──────────────────┘
```

## 📦 What's Included

### Core Services
- **Knowledge Base Service** - Semantic search, embedding generation, dual vector store management
- **Orchestration Engine** - Multi-step agent coordination with section mapping and confidence scoring
- **Task Management** - RESTful API for task enqueueing, control, and real-time streaming
- **Worker Framework** - Background task execution (document extraction, content generation, etc.)

### Database & Storage
- **PostgreSQL** - Task tracking, document metadata, execution history
- **Redis** - Event streaming, task queue
- **ChromaDB** - Vector embeddings for semantic search
- **pgvector** - Advanced vector operations with SQL

### AI/ML Components
- **LiteLLM Integration** - Multi-provider LLM access (Claude, GPT-4, Mixtral, etc.)
- **Embedding Pipeline** - Batch generation with automatic chunking
- **Content Lineage** - Track which KB documents influenced generated content
- **Confidence Scoring** - Quantify generation confidence based on KB coverage

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Docker & Docker Compose
- PostgreSQL 14+
- Redis 7+

### 1. Clone & Setup
```bash
git clone https://github.com/SaqibNawaz98/medicalWriter.git
cd medicalWriter

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Start Services
```bash
# Start PostgreSQL, Redis, ChromaDB
docker-compose up -d

# Run migrations
python -m alembic upgrade head

# Seed sample data
python scripts/seed_sample_data.py
```

### 3. Run the Application
```bash
# Start FastAPI server
uvicorn app.main:app --reload

# In another terminal, start Hatchet worker
python -m app.workers.start
```

### 4. Try It Out
```bash
# Enqueue a document generation task
curl -X POST http://localhost:8000/api/v1/medical-writing/tasks/enqueue \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -d '{
    "task_type": "content_generation",
    "task_name": "Generate Study Summary",
    "input_data": {
      "document_id": "doc-123",
      "project_id": "proj-456",
      "prompt": "Generate a clinical study summary"
    }
  }'

# Stream progress
curl http://localhost:8000/api/v1/medical-writing/tasks/TASK_ID/sse?token=YOUR_TOKEN
```

## 📚 Documentation

- **[ARCHITECTURE.md](docs/ARCHITECTURE.md)** - Deep dive into system design and data flow
- **[COMPONENTS.md](docs/COMPONENTS.md)** - Detailed breakdown of each service
- **[RAG_PIPELINE.md](docs/RAG_PIPELINE.md)** - Knowledge base and semantic search
- **[ORCHESTRATION.md](docs/ORCHESTRATION.md)** - Multi-agent coordination
- **[API.md](docs/API.md)** - Complete API reference

## 🔬 Notebooks

Learn by example:
- **[01_knowledge_base_rag.ipynb](notebooks/01_knowledge_base_rag.ipynb)** - How RAG works, semantic search examples
- **[02_orchestration_flow.ipynb](notebooks/02_orchestration_flow.ipynb)** - Multi-agent orchestration step-by-step
- **[03_embeddings_pipeline.ipynb](notebooks/03_embeddings_pipeline.ipynb)** - Embedding generation and vector operations
- **[04_end_to_end_demo.ipynb](notebooks/04_end_to_end_demo.ipynb)** - Complete document generation workflow

## 🏥 Use Cases

This system demonstrates:
- **Clinical Trial Reports** - ICH E3 compliance, automated section generation
- **Safety Reports** - Regulatory compliance with predefined templates
- **Literature Reviews** - Semantic search over clinical knowledge bases
- **Patient Summaries** - Privacy-aware content generation
- **Regulatory Submissions** - Document validation and compliance checking

## 🔧 Key Technologies

| Component | Technology | Purpose |
|-----------|-----------|---------|
| API Framework | FastAPI | RESTful endpoints, async handling |
| Database | PostgreSQL + pgvector | Task tracking, vector operations |
| Vector Store | ChromaDB | Semantic search, embeddings |
| Queue | Redis + Hatchet | Distributed task processing |
| LLM Integration | LiteLLM | Multi-provider model access |
| Async Runtime | asyncio | Concurrent task processing |

## 🎓 Learning Path

1. **Start here**: Read [ARCHITECTURE.md](docs/ARCHITECTURE.md) for system overview
2. **Hands-on**: Run notebooks in order (01 → 04)
3. **Deep dive**: Study individual services in `backend/app/services/`
4. **Extend**: Modify workers to add new task types

## 🔐 Security Considerations

- JWT token-based authentication for API access
- User ownership verification for all resources
- SSE token validation with Last-Event-ID reconnection support
- Input validation and sanitization throughout

## 📊 Performance & Scalability

- **Concurrent tasks** - Handled by Hatchet distributed queue
- **Real-time updates** - SSE with heartbeat support and reconnection
- **Vector search** - Optimized with pgvector indexes and ChromaDB
- **Batch processing** - Efficient embedding generation in batches
- **Horizontal scaling** - Stateless workers scale with Hatchet

## 🤝 Contributing

This is a portfolio/educational project. Feel free to:
- Fork and experiment with modifications
- Add new task types or agent strategies
- Improve documentation and examples
- Optimize performance bottlenecks

## 📝 License

Created for portfolio demonstration. Based on production system.

## 🔗 References

- [Hatchet Documentation](https://docs.gethatchet.com/)
- [ChromaDB](https://docs.trychroma.com/)
- [pgvector](https://github.com/pgvector/pgvector)
- [FastAPI](https://fastapi.tiangolo.com/)
- [LiteLLM](https://docs.litellm.ai/)

---

**Questions?** See [ARCHITECTURE.md](docs/ARCHITECTURE.md) for detailed explanations or check the [notebooks](notebooks/) for interactive examples.
