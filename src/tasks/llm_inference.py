"""
LLM Inference task execution
"""

import json
import logging
from typing import Any, Dict
from .base import Task, TaskResult, TaskStatus

logger = logging.getLogger(__name__)


class LLMInferenceExecutor:
    """Executes LLM inference tasks"""
    
    def __init__(self, llm_manager=None):
        self.llm_manager = llm_manager
    
    async def execute(self, task: Task, node_id: str) -> TaskResult:
        """Execute LLM inference task"""
        try:
            payload = task.payload
            prompt = payload.get("prompt")
            model = payload.get("model", "mistral:latest")
            max_tokens = payload.get("max_tokens", 256)
            temperature = payload.get("temperature", 0.7)
            
            if not prompt:
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.FAILED,
                    output=None,
                    error="No prompt provided",
                    node_id=node_id
                )
            
            logger.info(f"Executing LLM inference: {task.id} on model {model}")
            
            # Use the LLM manager to run inference
            if self.llm_manager:
                result = await self.llm_manager.infer(
                    prompt=prompt,
                    model=model,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
                
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.COMPLETED,
                    output={"response": result},
                    node_id=node_id
                )
            else:
                # Fallback: return a placeholder for testing
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.COMPLETED,
                    output={"response": f"[Mock response for: {prompt}]"},
                    node_id=node_id
                )
        
        except Exception as e:
            logger.error(f"Error executing LLM task {task.id}: {str(e)}")
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                output=None,
                error=str(e),
                node_id=node_id
            )
