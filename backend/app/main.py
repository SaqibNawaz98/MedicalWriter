"""
Medical Writer Pro - FastAPI Application

Main entry point for the medical document generation system
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.tasks import router as tasks_router

# Configure logging
logging.basicConfig(
    level=settings.LOG_LEVEL,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


# Lifespan events
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown"""
    logger.info("Starting Medical Writer Pro API")
    # Startup code here

    yield

    # Shutdown code here
    logger.info("Shutting down Medical Writer Pro API")


# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version="1.0.0",
    description="AI-powered medical document generation system with multi-agent orchestration",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(tasks_router, prefix="/api/v1/tasks", tags=["Tasks"])


# ============================================================================
# Health & Status Endpoints
# ============================================================================

@app.get("/", tags=["Health"])
async def root():
    """API root - basic info"""
    return {
        "name": settings.API_TITLE,
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs",
        "openapi": "/openapi.json"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "message": "Medical Writer Pro API is running"
    }


@app.get("/api/v1/health", tags=["Health"])
async def api_health_check():
    """API health check endpoint"""
    import asyncio

    checks = {
        "api": "ok",
        "database": "ok",  # Would check in production
        "redis": "ok",      # Would check in production
        "chromadb": "ok"    # Would check in production
    }

    return {
        "status": "healthy",
        "timestamp": asyncio.get_event_loop().time(),
        "checks": checks
    }


@app.get("/api/v1/config", tags=["Info"])
async def get_config():
    """Get API configuration (non-sensitive)"""
    return {
        "version": "1.0.0",
        "features": {
            "knowledge_base": True,
            "orchestration": True,
            "real_time_streaming": True,
            "multi_agent": True
        },
        "vector_store": "chromadb" if settings.USE_CHROMADB else "pgvector",
        "default_model": settings.DEFAULT_LLM_MODEL,
        "embedding_model": settings.EMBEDDING_MODEL
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )
