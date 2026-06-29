"""
Medical Writing Task Service

Manages task lifecycle: creation, enqueueing, status tracking, cancellation
"""

import logging
from typing import Optional, Dict, List, Any
from uuid import uuid4, UUID

logger = logging.getLogger(__name__)


class MedicalWritingTaskService:
    """
    Task lifecycle management for medical writing operations.

    Responsibilities:
    - Create and enqueue tasks
    - Track task status and progress
    - Handle task control (pause, resume, cancel)
    - Generate Redis stream keys for SSE
    - Manage retries and error states
    """

    def __init__(self):
        # In production, this would have database session
        self.tasks = {}  # In-memory storage for demo

    async def enqueue_task(
        self,
        user_id: str,
        task_type: str,
        task_name: str,
        input_data: Dict[str, Any],
        configuration: Optional[Dict] = None,
        priority: str = "normal",
        document_id: Optional[str] = None,
        project_id: Optional[str] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Enqueue a new background task.

        Process:
        1. Validate input
        2. Create task record in database
        3. Generate Redis stream key for SSE
        4. Enqueue to Hatchet
        5. Return task details

        Args:
            user_id: User UUID
            task_type: Task type (document_extraction, content_generation, etc.)
            task_name: Human-readable name
            input_data: Task-specific input
            configuration: Optional task configuration
            priority: low, normal, high, urgent
            document_id: Associated document
            project_id: Associated project
            session_id: AI chat session (if applicable)

        Returns:
            Task details dict with id, status, sse_url
        """
        try:
            task_id = str(uuid4())
            redis_stream_key = f"task:{task_id}:events"

            task = {
                "id": task_id,
                "user_id": user_id,
                "task_type": task_type,
                "task_name": task_name,
                "input_data": input_data,
                "configuration": configuration or {},
                "priority": priority,
                "document_id": document_id,
                "project_id": project_id,
                "session_id": session_id,
                "status": "queued",
                "progress_percentage": 0,
                "current_step": None,
                "redis_stream_key": redis_stream_key,
                "workflow_run_id": None,
                "error_message": None,
                "retry_count": 0,
                "max_retries": 3,
                "supabase_task_id": task_id
            }

            # Store task (in production, save to database)
            self.tasks[task_id] = task

            logger.info(f"Enqueued task {task_id} ({task_type}) for user {user_id}")

            return task

        except Exception as e:
            logger.error(f"Error enqueueing task: {e}")
            raise

    async def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get task details by ID"""
        return self.tasks.get(task_id)

    async def get_task_stats(self, user_id: str) -> Dict[str, int]:
        """Get task statistics for user"""
        stats = {
            "total": 0,
            "pending": 0,
            "queued": 0,
            "processing": 0,
            "completed": 0,
            "failed": 0,
            "cancelled": 0
        }

        for task in self.tasks.values():
            if task.get("user_id") == user_id:
                stats["total"] += 1
                status = task.get("status", "pending")
                if status in stats:
                    stats[status] += 1

        return stats

    async def get_active_tasks(
        self,
        user_id: str,
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get running/queued tasks"""
        active_statuses = {"pending", "queued", "processing", "paused"}

        tasks = [
            task for task in self.tasks.values()
            if task.get("user_id") == user_id
            and task.get("status") in active_statuses
            and (not document_id or task.get("document_id") == document_id)
        ]

        return tasks

    async def get_user_tasks(
        self,
        user_id: str,
        status: Optional[str] = None,
        task_type: Optional[str] = None,
        document_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """Get user's tasks with filtering"""
        tasks = [
            task for task in self.tasks.values()
            if task.get("user_id") == user_id
        ]

        # Apply filters
        if status:
            tasks = [t for t in tasks if t.get("status") == status]
        if task_type:
            tasks = [t for t in tasks if t.get("task_type") == task_type]
        if document_id:
            tasks = [t for t in tasks if t.get("document_id") == document_id]

        # Sort by created_at descending, return limited results
        return tasks[:limit]

    async def cancel_task(
        self,
        task_id: str,
        reason: Optional[str] = None
    ) -> bool:
        """Cancel a task"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        # Can only cancel pending or queued tasks
        if task.get("status") not in {"pending", "queued"}:
            return False

        task["status"] = "cancelled"
        task["error_message"] = reason or "Cancelled by user"

        logger.info(f"Cancelled task {task_id}")
        return True

    async def pause_task(self, task_id: str) -> bool:
        """Pause a running task"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        if task.get("status") != "processing":
            return False

        task["status"] = "paused"
        logger.info(f"Paused task {task_id}")
        return True

    async def resume_task(self, task_id: str) -> bool:
        """Resume a paused task"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        if task.get("status") != "paused":
            return False

        task["status"] = "queued"
        logger.info(f"Resumed task {task_id}")
        return True

    async def update_task_progress(
        self,
        task_id: str,
        progress_percentage: int,
        current_step: Optional[str] = None
    ) -> bool:
        """Update task progress"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        task["progress_percentage"] = progress_percentage
        if current_step:
            task["current_step"] = current_step

        return True

    async def mark_task_complete(
        self,
        task_id: str,
        output_data: Optional[Dict] = None
    ) -> bool:
        """Mark task as completed"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        task["status"] = "completed"
        task["progress_percentage"] = 100
        if output_data:
            task["output_data"] = output_data

        logger.info(f"Task {task_id} completed")
        return True

    async def mark_task_failed(
        self,
        task_id: str,
        error_message: str,
        error_details: Optional[Dict] = None
    ) -> bool:
        """Mark task as failed"""
        task = self.tasks.get(task_id)
        if not task:
            return False

        task["status"] = "failed"
        task["error_message"] = error_message
        if error_details:
            task["error_details"] = error_details

        logger.error(f"Task {task_id} failed: {error_message}")
        return True


# Singleton instance
_task_service: Optional[MedicalWritingTaskService] = None


def get_task_service() -> MedicalWritingTaskService:
    """Get or create task service singleton"""
    global _task_service
    if _task_service is None:
        _task_service = MedicalWritingTaskService()
    return _task_service
