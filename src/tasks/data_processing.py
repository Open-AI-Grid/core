"""
Data processing task execution
"""

import json
import logging
import hashlib
from typing import Any, Dict, List
from .base import Task, TaskResult, TaskStatus

logger = logging.getLogger(__name__)


class DataProcessingExecutor:
    """Executes data processing tasks"""
    
    def __init__(self):
        self.supported_operations = [
            "filter",
            "aggregate",
            "transform",
            "hash",
            "split",
            "merge"
        ]
    
    async def execute(self, task: Task, node_id: str) -> TaskResult:
        """Execute data processing task"""
        try:
            payload = task.payload
            operation = payload.get("operation")
            input_data = payload.get("input_data")
            parameters = payload.get("parameters", {})
            
            if not operation or operation not in self.supported_operations:
                return TaskResult(
                    task_id=task.id,
                    status=TaskStatus.FAILED,
                    output=None,
                    error=f"Unsupported operation: {operation}. Supported: {self.supported_operations}",
                    node_id=node_id
                )
            
            logger.info(f"Executing data processing task: {task.id}, operation: {operation}")
            
            # Execute the operation
            result = await self._execute_operation(operation, input_data, parameters)
            
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.COMPLETED,
                output=result,
                node_id=node_id
            )
        
        except Exception as e:
            logger.error(f"Error executing data processing task {task.id}: {str(e)}")
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                output=None,
                error=str(e),
                node_id=node_id
            )
    
    async def _execute_operation(self, operation: str, data: Any, params: Dict) -> Dict[str, Any]:
        """Execute specific data processing operation"""
        
        if operation == "filter":
            # Filter data based on condition
            if isinstance(data, list):
                key = params.get("key")
                value = params.get("value")
                return {
                    "filtered": [item for item in data if item.get(key) == value],
                    "count": len([item for item in data if item.get(key) == value])
                }
        
        elif operation == "aggregate":
            # Aggregate data
            if isinstance(data, list) and len(data) > 0:
                return {
                    "count": len(data),
                    "sum": sum(item if isinstance(item, (int, float)) else 0 for item in data),
                    "avg": sum(item if isinstance(item, (int, float)) else 0 for item in data) / len(data),
                }
        
        elif operation == "transform":
            # Transform data
            if isinstance(data, dict):
                return {
                    "original": data,
                    "transformed": {k: str(v).upper() if isinstance(v, str) else v for k, v in data.items()}
                }
        
        elif operation == "hash":
            # Hash data
            data_str = json.dumps(data, sort_keys=True)
            return {
                "data": data,
                "hash_sha256": hashlib.sha256(data_str.encode()).hexdigest(),
                "hash_md5": hashlib.md5(data_str.encode()).hexdigest(),
            }
        
        elif operation == "split":
            # Split data into chunks
            if isinstance(data, (list, str)):
                chunk_size = params.get("chunk_size", 10)
                if isinstance(data, list):
                    chunks = [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
                else:
                    chunks = [data[i:i + chunk_size] for i in range(0, len(data), chunk_size)]
                return {"chunks": chunks, "chunk_count": len(chunks)}
        
        elif operation == "merge":
            # Merge multiple data items
            if isinstance(data, list):
                if all(isinstance(item, dict) for item in data):
                    merged = {}
                    for item in data:
                        merged.update(item)
                    return {"merged": merged}
                elif all(isinstance(item, list) for item in data):
                    merged = []
                    for item in data:
                        merged.extend(item)
                    return {"merged": merged, "count": len(merged)}
        
        return {"status": "unknown_operation", "operation": operation}
