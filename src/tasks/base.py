"""
Base task definitions for Open AI Grid distributed computing.
Tasks can be LLM inference, data processing, or other compute jobs.
"""

import json
import uuid
from enum import Enum
from typing import Any, Dict, Optional
from dataclasses import dataclass, asdict
from datetime import datetime


class TaskStatus(str, Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TaskType(str, Enum):
    LLM_INFERENCE = "llm_inference"
    DATA_PROCESSING = "data_processing"


@dataclass
class TaskResult:
    """Result of task execution"""
    task_id: str
    status: TaskStatus
    output: Any
    error: Optional[str] = None
    execution_time_ms: Optional[float] = None
    node_id: Optional[str] = None
    timestamp: Optional[str] = None


@dataclass
class Task:
    """Base task definition for distributed execution"""
    id: str
    task_type: TaskType
    priority: int = 0  # Higher = more important
    timeout_seconds: int = 3600
    payload: Dict[str, Any] = None
    created_at: str = None
    status: TaskStatus = TaskStatus.PENDING
    assigned_node_id: Optional[str] = None
    
    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()
        if self.payload is None:
            self.payload = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert task to dictionary for serialization"""
        return {
            "id": self.id,
            "task_type": self.task_type.value,
            "priority": self.priority,
            "timeout_seconds": self.timeout_seconds,
            "payload": self.payload,
            "created_at": self.created_at,
            "status": self.status.value,
            "assigned_node_id": self.assigned_node_id,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Task':
        """Create task from dictionary"""
        data_copy = data.copy()
        data_copy['task_type'] = TaskType(data_copy['task_type'])
        data_copy['status'] = TaskStatus(data_copy['status'])
        return cls(**data_copy)


class LLMInferenceTask(Task):
    """Task for LLM inference"""
    
    def __init__(self, 
                 prompt: str,
                 model: str = "mistral:latest",
                 max_tokens: int = 256,
                 temperature: float = 0.7,
                 **kwargs):
        payload = {
            "prompt": prompt,
            "model": model,
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        payload.update(kwargs.get("payload", {}))
        
        super().__init__(
            id=kwargs.get("id", str(uuid.uuid4())),
            task_type=TaskType.LLM_INFERENCE,
            payload=payload,
            **{k: v for k, v in kwargs.items() if k != "payload"}
        )


class DataProcessingTask(Task):
    """Task for data processing"""
    
    def __init__(self,
                 operation: str,
                 input_data: Any = None,
                 parameters: Dict[str, Any] = None,
                 **kwargs):
        payload = {
            "operation": operation,
            "input_data": input_data,
            "parameters": parameters or {},
        }
        payload.update(kwargs.get("payload", {}))
        
        super().__init__(
            id=kwargs.get("id", str(uuid.uuid4())),
            task_type=TaskType.DATA_PROCESSING,
            payload=payload,
            **{k: v for k, v in kwargs.items() if k != "payload"}
        )
