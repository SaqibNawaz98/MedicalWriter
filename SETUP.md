# Setup & Installation Guide

## Prerequisites

- Python 3.9+
- Docker & Docker Compose
- Git
- ~2GB free disk space (for services)

## Quick Start (5 minutes)

### 1. Clone Repository
```bash
git clone https://github.com/SaqibNawaz98/medicalWriter.git
cd medicalWriter
```

### 2. Start Services with Docker
```bash
docker-compose up -d

# Wait for services to be healthy
docker-compose ps
```

### 3. Verify Services
```bash
# Check API health
curl http://localhost:8001/health

# Check ChromaDB
curl http://localhost:8000/api/v1/heartbeat

# Check PostgreSQL
psql -h localhost -U postgres -d medical_writer -c "SELECT 1"
```

### 4. Access API
- **API Docs**: http://localhost:8001/docs
- **Health**: http://localhost:8001/health
- **ChromaDB**: http://localhost:8000/docs

## Detailed Setup (Development)

### 1. Create Virtual Environment
```bash
# macOS/Linux
python3.11 -m venv venv
source venv/bin/activate

# Windows
python -m venv venv
venv\Scripts\activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Environment
```bash
# Copy example env
cp .env.example .env

# Edit .env with your settings
nano .env
```

**Required Environment Variables**:
```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/medical_writer
REDIS_URL=redis://localhost:6379
CHROMADB_URL=http://localhost:8000
LOG_LEVEL=INFO

# Optional - for LLM integrations
LITELLM_API_KEY=your-key-here
DEFAULT_LLM_MODEL=claude-opus
```

### 4. Start Services
```bash
# Start only services (not API)
docker-compose up -d postgres redis chromadb

# Wait for health checks
docker-compose ps
```

### 5. Run Migrations (if using SQLAlchemy)
```bash
# Create tables
alembic upgrade head
```

### 6. Start API Server
```bash
# In project root
cd backend
uvicorn app.main:app --reload --port 8000

# Or from backend directory
python -m app.main
```

### 7. Verify Installation
```bash
# In another terminal
curl http://localhost:8000/health
```

## Using with Docker Compose

### Start Everything
```bash
docker-compose up -d
```

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f postgres
```

### Stop Services
```bash
docker-compose down

# Also remove volumes (WARNING: deletes data)
docker-compose down -v
```

### Access Services

| Service | URL | Username | Password |
|---------|-----|----------|----------|
| FastAPI | http://localhost:8001 | - | - |
| PostgreSQL | localhost:5432 | postgres | postgres |
| Redis | localhost:6379 | - | - |
| ChromaDB | http://localhost:8000 | - | - |

## Testing

### API Endpoints
```bash
# Health check
curl http://localhost:8000/health

# Enqueue a task
curl -X POST http://localhost:8000/api/v1/tasks/enqueue \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "document_extraction",
    "task_name": "Test Extraction",
    "input_data": {
      "document_id": "doc-123",
      "file_url": "https://example.com/doc.pdf"
    }
  }'

# Get task status
curl http://localhost:8000/api/v1/tasks/{task_id}

# Stream progress (SSE)
curl http://localhost:8000/api/v1/tasks/{task_id}/sse
```

### Running Tests
```bash
# Unit tests
pytest backend/tests/unit -v

# Integration tests
pytest backend/tests/integration -v

# With coverage
pytest --cov=backend/app backend/tests
```

## Notebooks

### Interactive Learning
```bash
# Start Jupyter
jupyter notebook

# Open notebooks/
# 1. 01_knowledge_base_rag.ipynb - KB and semantic search
# 2. 02_orchestration_flow.ipynb - Multi-agent orchestration  
# 3. 03_end_to_end_demo.ipynb - Complete workflow
```

## Troubleshooting

### PostgreSQL Connection Issues
```bash
# Check if postgres is running
docker-compose ps postgres

# Check logs
docker-compose logs postgres

# Verify connection
psql -h localhost -U postgres -d medical_writer
```

### ChromaDB Issues
```bash
# Check service health
curl http://localhost:8000/api/v1/heartbeat

# View logs
docker-compose logs chromadb

# Restart service
docker-compose restart chromadb
```

### Redis Connection Issues
```bash
# Test connection
redis-cli -h localhost ping

# View logs
docker-compose logs redis
```

### Port Already in Use
```bash
# Find process using port 8000
lsof -i :8000

# Find process using port 5432
lsof -i :5432

# Or modify docker-compose.yml port mappings
```

## Production Deployment

### Environment Setup
```bash
# Use strong JWT secret
export JWT_SECRET=$(openssl rand -base64 32)

# Use managed database (AWS RDS, etc.)
export DATABASE_URL=postgresql://...

# Use managed Redis (AWS ElastiCache, etc.)
export REDIS_URL=redis://...

# Use managed ChromaDB or self-hosted
export CHROMADB_URL=https://...
```

### Docker Image
```bash
# Build image
docker build -t medical-writer-api:latest ./backend

# Push to registry
docker tag medical-writer-api:latest your-registry/medical-writer:latest
docker push your-registry/medical-writer:latest
```

### Kubernetes Deployment
See [DEPLOYMENT.md](docs/DEPLOYMENT.md) for K8s configuration examples.

## Next Steps

1. **Understand the System**: Read [ARCHITECTURE.md](docs/ARCHITECTURE.md)
2. **Explore Components**: See [COMPONENTS.md](docs/COMPONENTS.md)
3. **Run Examples**: Check [notebooks/](notebooks/)
4. **API Reference**: Visit http://localhost:8000/docs

## Support

- **Issues**: Check [GitHub Issues](https://github.com/SaqibNawaz98/medicalWriter/issues)
- **Documentation**: See [docs/](docs/) directory
- **Examples**: Check [example_data/](example_data/) and [notebooks/](notebooks/)

## Security Notes

⚠️ **Development Only**: This setup is for development/demo purposes.

For production, implement:
- ✅ Proper authentication/authorization
- ✅ HTTPS/TLS
- ✅ Input validation and sanitization
- ✅ Rate limiting
- ✅ CORS configuration
- ✅ Secret management (HashiCorp Vault, AWS Secrets Manager)
- ✅ Audit logging
- ✅ Security scanning

See [SECURITY.md](docs/SECURITY.md) for detailed recommendations.
