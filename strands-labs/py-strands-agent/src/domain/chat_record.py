from datetime import datetime

from pydantic import BaseModel, Field

from src.shared.models import WorkflowStatus
from src.utils.hashing import utcnow


class RunState:
    IDLE = "idle"
    RUNNING = "running"
    FAILED = "failed"

class ChatRecord(BaseModel):
    chat_id: str
    owner_id: str
    title: str
    customer_name: str = ""
    thread_id: str
    workflow_status: WorkflowStatus = WorkflowStatus.RUNNING
    run_state: str = RunState.IDLE
    last_error: str | None = None
    created_at: datetime = Field(default_factory=utcnow)
    updated_at: datetime = Field(default_factory=utcnow)

