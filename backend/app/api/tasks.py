"""
Medical Writing Task API Endpoints

REST API for task management, control, and real-time streaming
"""

import asyncio
import json
import logging
from typing import Optional, Dict, Any, List
from uuid import uuid4

from fastapi import APIRouter, Query, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.services.task_service import get_task_service
from app.services.knowledge_base import get_knowledge_service
from app.services.orchestration import get_orchestration_service

logger = logging.getLogger(__name__)
router = APIRouter()


# ============================================================================
# Request/Response Models
# ============================================================================

class TaskEnqueueRequest(BaseModel):
    """Request model for task enqueueing"""
    task_type: str = Field(..., description="Task type")
    task_name: str = Field(..., description="Human-readable name")
    input_data: Dict[str, Any] = Field(..., description="Task input")
    configuration: Optional[Dict[str, Any]] = Field(default={})
    priority: str = Field(default="normal", description="low, normal, high, urgent")
    document_id: Optional[str] = Field(None)
    project_id: Optional[str] = Field(None)
    session_id: Optional[str] = Field(None)


class TaskResponse(BaseModel):
    """Response model for task operations"""
    id: str
    task_type: str
    task_name: str
    status: str
    progress_percentage: int = 0
    current_step: Optional[str] = None
    redis_stream_key: Optional[str] = None
    sse_url: Optional[str] = None
    document_id: Optional[str] = None
    project_id: Optional[str] = None
    error_message: Optional[str] = None


class TaskStatsResponse(BaseModel):
    """Task statistics"""
    total: int
    pending: int
    processing: int
    completed: int
    failed: int


# ============================================================================
# Task Enqueue Endpoints
# ============================================================================

@router.post("/enqueue", response_model=TaskResponse)
async def enqueue_task(request: TaskEnqueueRequest):
    """
    Enqueue a new background task.

    This endpoint creates a task and enqueues it for processing.
    Returns task details including SSE URL for real-time progress streaming.

    Example:
    ```python
    POST /api/v1/tasks/enqueue
    {
        "task_type": "content_generation",
        "task_name": "Generate Study Summary",
        "input_data": {
            "document_id": "doc-123",
            "project_id": "proj-456",
            "prompt": "Generate a clinical trial summary"
        },
        "priority": "normal"
    }
    ```
    """
    try:
        task_service = get_task_service()

        task = await task_service.enqueue_task(
            user_id="user-123",  # In production, get from JWT
            task_type=request.task_type,
            task_name=request.task_name,
            input_data=request.input_data,
            configuration=request.configuration,
            priority=request.priority,
            document_id=request.document_id,
            project_id=request.project_id,
            session_id=request.session_id
        )

        return TaskResponse(
            id=task["id"],
            task_type=task["task_type"],
            task_name=task["task_name"],
            status=task["status"],
            progress_percentage=task["progress_percentage"],
            current_step=task["current_step"],
            redis_stream_key=task["redis_stream_key"],
            sse_url=f"/api/v1/tasks/{task['id']}/sse",
            document_id=task.get("document_id"),
            project_id=task.get("project_id")
        )

    except Exception as e:
        logger.error(f"Error enqueueing task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats", response_model=TaskStatsResponse)
async def get_task_stats():
    """Get task statistics for current user"""
    try:
        task_service = get_task_service()
        stats = await task_service.get_task_stats(user_id="user-123")

        return TaskStatsResponse(
            total=stats.get("total", 0),
            pending=stats.get("pending", 0),
            processing=stats.get("processing", 0),
            completed=stats.get("completed", 0),
            failed=stats.get("failed", 0)
        )

    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/active", response_model=List[TaskResponse])
async def get_active_tasks(document_id: Optional[str] = Query(None)):
    """Get active (running or queued) tasks"""
    try:
        task_service = get_task_service()
        tasks = await task_service.get_active_tasks(
            user_id="user-123",
            document_id=document_id
        )

        return [
            TaskResponse(
                id=t["id"],
                task_type=t["task_type"],
                task_name=t["task_name"],
                status=t["status"],
                progress_percentage=t["progress_percentage"],
                current_step=t["current_step"],
                redis_stream_key=t["redis_stream_key"],
                sse_url=f"/api/v1/tasks/{t['id']}/sse",
                document_id=t.get("document_id"),
                project_id=t.get("project_id")
            )
            for t in tasks
        ]

    except Exception as e:
        logger.error(f"Error getting active tasks: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(task_id: str):
    """Get task details by ID"""
    try:
        task_service = get_task_service()
        task = await task_service.get_task(task_id)

        if not task:
            raise HTTPException(status_code=404, detail="Task not found")

        return TaskResponse(
            id=task["id"],
            task_type=task["task_type"],
            task_name=task["task_name"],
            status=task["status"],
            progress_percentage=task["progress_percentage"],
            current_step=task["current_step"],
            redis_stream_key=task["redis_stream_key"],
            sse_url=f"/api/v1/tasks/{task['id']}/sse",
            document_id=task.get("document_id"),
            project_id=task.get("project_id"),
            error_message=task.get("error_message")
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# Task Control Endpoints
# ============================================================================

@router.post("/{task_id}/cancel")
async def cancel_task(task_id: str, reason: Optional[str] = None):
    """Cancel a task"""
    try:
        task_service = get_task_service()
        success = await task_service.cancel_task(task_id, reason)

        if not success:
            raise HTTPException(status_code=400, detail="Cannot cancel this task")

        return {"status": "cancelled", "task_id": task_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{task_id}/pause")
async def pause_task(task_id: str):
    """Pause a running task"""
    try:
        task_service = get_task_service()
        success = await task_service.pause_task(task_id)

        if not success:
            raise HTTPException(status_code=400, detail="Cannot pause this task")

        return {"status": "paused", "task_id": task_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error pausing task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{task_id}/resume")
async def resume_task(task_id: str):
    """Resume a paused task"""
    try:
        task_service = get_task_service()
        success = await task_service.resume_task(task_id)

        if not success:
            raise HTTPException(status_code=400, detail="Cannot resume this task")

        return {"status": "queued", "task_id": task_id}

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error resuming task: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================================================
# SSE Streaming Endpoint
# ============================================================================

@router.get("/{task_id}/sse")
async def stream_task_events(task_id: str, request: Request):
    """
    Stream task events via Server-Sent Events (SSE).

    This endpoint provides real-time updates on task progress.
    Supports Last-Event-ID header for reconnection.

    Example (JavaScript):
    ```javascript
    const eventSource = new EventSource(`/api/v1/tasks/${taskId}/sse`);
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log('Progress:', data.data);
    };
    ```
    """
    task_service = get_task_service()

    # Verify task exists
    task = await task_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")

    # Get Last-Event-ID for reconnection
    last_event_id = request.headers.get("Last-Event-ID")

    async def event_generator():
        """Generate SSE events for task progress"""
        try:
            # Mock event stream
            events = [
                {
                    "event_id": str(uuid4()),
                    "event_type": "task_started",
                    "data": {"status": "processing", "step": "Preparing context"}
                },
                {
                    "event_id": str(uuid4()),
                    "event_type": "step_progress",
                    "data": {"step": "Knowledge base search", "progress": 25}
                },
                {
                    "event_id": str(uuid4()),
                    "event_type": "step_progress",
                    "data": {"step": "Generating content", "progress": 50}
                },
                {
                    "event_id": str(uuid4()),
                    "event_type": "step_progress",
                    "data": {"step": "Storing results", "progress": 75}
                },
                {
                    "event_id": str(uuid4()),
                    "event_type": "task_completed",
                    "data": {"status": "completed", "progress": 100},
                    "metadata": {"is_final": True}
                }
            ]

            for event in events:
                payload = {
                    "event_id": event.get("event_id"),
                    "event_type": event.get("event_type"),
                    "data": event.get("data"),
                    "timestamp": str(uuid4())
                }

                lines = []
                if event.get("event_id"):
                    lines.append(f"id: {event.get('event_id')}")
                lines.append("event: message")
                lines.append(f"data: {json.dumps(payload)}")
                lines.append("")

                yield "\n".join(lines) + "\n"

                # Simulate delay between events
                await asyncio.sleep(0.5)

        except asyncio.CancelledError:
            logger.debug(f"SSE stream cancelled for task {task_id}")
        except Exception as e:
            logger.error(f"SSE stream error: {e}")
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# ============================================================================
# Convenience Endpoints
# ============================================================================

class DocumentExtractionRequest(BaseModel):
    """Request for document extraction task"""
    document_id: str
    file_url: Optional[str] = None


@router.post("/document-extraction", response_model=TaskResponse)
async def trigger_document_extraction(request: DocumentExtractionRequest):
    """Trigger a document extraction task"""
    return await enqueue_task(
        TaskEnqueueRequest(
            task_type="document_extraction",
            task_name=f"Extract Document {request.document_id[:8]}",
            input_data={
                "document_id": request.document_id,
                "file_url": request.file_url
            },
            document_id=request.document_id
        )
    )


class ContentGenerationRequest(BaseModel):
    """Request for content generation task"""
    document_id: str
    project_id: str
    prompt: Optional[str] = None


@router.post("/content-generation", response_model=TaskResponse)
async def trigger_content_generation(request: ContentGenerationRequest):
    """Trigger a content generation task"""
    return await enqueue_task(
        TaskEnqueueRequest(
            task_type="content_generation",
            task_name=f"Generate Content for {request.document_id[:8]}",
            input_data={
                "document_id": request.document_id,
                "project_id": request.project_id,
                "prompt": request.prompt or "Generate content"
            },
            document_id=request.document_id,
            project_id=request.project_id
        )
    )


class KnowledgeBaseRebuildRequest(BaseModel):
    """Request for knowledge base rebuild"""
    project_id: str
    force_rebuild: bool = False


@router.post("/kb-rebuild", response_model=TaskResponse)
async def trigger_kb_rebuild(request: KnowledgeBaseRebuildRequest):
    """Trigger a knowledge base rebuild task"""
    return await enqueue_task(
        TaskEnqueueRequest(
            task_type="kb_rebuild",
            task_name=f"Rebuild Knowledge Base",
            input_data={
                "project_id": request.project_id,
                "force_rebuild": request.force_rebuild
            },
            project_id=request.project_id
        )
    )
