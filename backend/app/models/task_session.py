"""
Medical Writing Task Session Model

Tracks task execution history and state
"""

from datetime import datetime, timezone
from typing import Optional, Dict, Any
from uuid import uuid4

from sqlalchemy import Column, DateTime, Integer, String, Text, Index
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class MedicalWritingTaskSession(Base):
    """
    Tracks Medical Writing Pro background task execution.

    Stores:
    - Task configuration (type, name, input data)
    - Execution status and timing
    - Results and progress
    - Redis Stream ID for message replay
    - Error handling with retries
    """

    __tablename__ = "medical_writing_task_sessions"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # User reference
    user_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # Task identification
    task_type = Column(String(50), nullable=False, index=True)
    # Values: document_extraction, content_generation, document_embed,
    #         text_improvement, compliance_check, medical_editing, kb_rebuild, agent_execution
    task_name = Column(String(255), nullable=False)
    task_description = Column(Text, nullable=True)

    # Document/Project references
    document_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    project_id = Column(UUID(as_uuid=True), nullable=True, index=True)
    session_id = Column(UUID(as_uuid=True), nullable=True)

    # Task data
    input_data = Column(JSONB, nullable=False, default=dict)
    configuration = Column(JSONB, nullable=True, default=dict)
    output_data = Column(JSONB, nullable=True)

    # Status tracking
    status = Column(String(20), nullable=False, default="pending", index=True)
    # Values: pending, queued, processing, completed, failed, cancelled, paused
    progress_percentage = Column(Integer, nullable=False, default=0)
    current_step = Column(String(255), nullable=True)
    total_steps = Column(Integer, nullable=True, default=1)
    completed_steps = Column(Integer, nullable=True, default=0)

    # Workflow integration
    workflow_run_id = Column(String(100), nullable=True, index=True)

    # Redis Stream for SSE reconnection
    redis_stream_key = Column(String(200), nullable=True, index=True)
    last_event_id = Column(String(100), nullable=True)

    # Error handling
    error_message = Column(Text, nullable=True)
    error_details = Column(JSONB, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)

    # Priority
    priority = Column(String(20), nullable=False, default="normal")

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc), nullable=False)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    # Indexes for common queries
    __table_args__ = (
        Index("idx_task_sessions_user_id", "user_id"),
        Index("idx_task_sessions_status", "status"),
        Index("idx_task_sessions_document_id", "document_id"),
        Index("idx_task_sessions_project_id", "project_id"),
        Index("idx_task_sessions_created_at", "created_at"),
        Index("idx_task_sessions_workflow_run_id", "workflow_run_id"),
    )

    def __repr__(self) -> str:
        return f"<MedicalWritingTaskSession(id={self.id}, task_type={self.task_type}, status={self.status})>"


class KnowledgeBaseChunk(Base):
    """
    Stores document chunks for knowledge base retrieval
    """

    __tablename__ = "knowledge_base_chunks"

    # Primary key
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Document reference
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    project_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # Content
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)

    # Metadata
    page = Column(Integer, nullable=True)
    section = Column(String(255), nullable=True)
    metadata = Column(JSONB, nullable=True, default=dict)

    # Embedding (stored as vector in ChromaDB, ID here for reference)
    embedding_id = Column(String(255), nullable=True)
    embedding_model = Column(String(100), nullable=True)

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc), onupdate=datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_kb_chunks_document_id", "document_id"),
        Index("idx_kb_chunks_project_id", "project_id"),
    )


class ContentLineage(Base):
    """
    Tracks which KB documents influenced generated content
    """

    __tablename__ = "content_lineage"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)

    # Generation tracking
    execution_id = Column(UUID(as_uuid=True), nullable=False, index=True)
    section_id = Column(String(255), nullable=False)
    document_id = Column(UUID(as_uuid=True), nullable=False, index=True)

    # KB source tracking
    source_chunk_ids = Column(JSONB, nullable=False, default=list)  # List of KB chunk IDs used
    source_documents = Column(JSONB, nullable=False, default=list)  # List of document IDs

    # Generation metadata
    generated_content = Column(Text, nullable=False)
    model_name = Column(String(100), nullable=False)
    confidence_score = Column(Integer, nullable=False)  # 0-100

    # Timestamps
    created_at = Column(DateTime(timezone=True), default=datetime.now(timezone.utc))

    __table_args__ = (
        Index("idx_lineage_execution_id", "execution_id"),
        Index("idx_lineage_document_id", "document_id"),
    )
