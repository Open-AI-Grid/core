"""
Core P2P Node for Open AI Grid
Main node implementation that manages tasks, peers, and computation
"""

import logging
import json
import yaml
import uuid
import asyncio
import time
from typing import Dict, Optional, Any
from datetime import datetime
import aiohttp
from aiohttp import web
import psutil

try:
    import torch
except Exception:  # pragma: no cover - optional runtime dependency guard
    torch = None

from .peer import PeerInfo, PeerManager
from .discovery import PeerDiscovery
from .handlers import NodeHandlers
from ..tasks import (
    Task, TaskStatus, TaskType, TaskResult, 
    LLMInferenceTask, DataProcessingTask,
    LLMInferenceExecutor, DataProcessingExecutor
)
from ..models import LLMManager

logger = logging.getLogger(__name__)


class AIGridNode:
    """A peer node in the Open AI Grid distributed computing network"""
    
    def __init__(self, config_path: str = None):
        """Initialize the node"""
        self.config = self._load_config(config_path)
        
        # Node identity
        self.node_id = self.config.get("node", {}).get("id") or str(uuid.uuid4())
        self.name = self.config.get("node", {}).get("name", f"AIGrid-{self.node_id[:8]}")
        self.host = self.config.get("node", {}).get("host", "0.0.0.0")
        self.port = self.config.get("node", {}).get("port", 9000)
        self.bind_address = self.config.get("node", {}).get("bind_address", "localhost")
        
        # Task management
        self.task_queue: Dict[str, Task] = {}
        self.task_results: Dict[str, TaskResult] = {}
        self.running_tasks: Dict[str, asyncio.Task] = {}
        
        # Resource management
        self.max_concurrent_tasks = self.config.get("compute", {}).get("max_concurrent_tasks", 4)
        self.active_tasks_count = 0
        self.gpu_enabled = self.config.get("compute", {}).get("gpu_enabled", True)
        self.gpu_device = int(self.config.get("compute", {}).get("gpu_device", 0))
        self.gpu_available = bool(
            torch is not None and self.gpu_enabled and torch.cuda.is_available()
        )
        self.advertised_models = set()
        
        # Peer management
        self.peer_manager = PeerManager(self.node_id, self.config.get("network", {}))
        self.discovery = PeerDiscovery(self.peer_manager, self._get_node_info(), self.config.get("network", {}))
        
        # Task executors
        llm_config = {
            **self.config.get("models", {}),
            "gpu_enabled": self.gpu_enabled,
            "gpu_device": self.gpu_device,
        }
        self.llm_manager = LLMManager(llm_config)
        runtime = self.llm_manager.get_runtime_info()
        default_model = runtime.get("default_model")
        if default_model:
            self.advertised_models.add(default_model)
        self.llm_executor = LLMInferenceExecutor(self.llm_manager)
        self.data_executor = DataProcessingExecutor()
        
        # HTTP Server
        self.app = web.Application()
        self.handlers = NodeHandlers(self)
        self.handlers.setup_routes(self.app)
        self.runner = None
        self.site = None
        
        # Monitoring
        self.start_time = time.time()
        self.tasks_completed = 0
        self.tasks_failed = 0
        
        logger.info(f"Node initialized: {self.node_id} ({self.name}) on {self.host}:{self.port}")
    
    def _load_config(self, config_path: str) -> dict:
        """Load configuration from YAML file"""
        if not config_path:
            config_path = "config/default_config.yaml"
        
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"Configuration loaded from {config_path}")
            return config
        except Exception as e:
            logger.warning(f"Failed to load config from {config_path}: {str(e)}")
            return {}
    
    def _get_node_info(self) -> dict:
        """Get node information for announcing to peers"""
        return {
            "node_id": self.node_id,
            "name": self.name,
            "host": self.host,
            "port": self.port,
            "capabilities": self.get_capabilities(),
        }

    def get_capabilities(self) -> list:
        """Return node capabilities, including GPU when available."""
        capabilities = ["llm_inference", "data_processing"]
        if self.gpu_available:
            capabilities.append("gpu_inference")
        capabilities.extend([f"model:{model}" for model in sorted(self.advertised_models)])
        return capabilities
    
    async def start(self) -> None:
        """Start the node"""
        try:
            logger.info(f"Starting node {self.node_id}")
            
            # Start peer discovery
            await self.discovery.start_discovery()
            
            # Start peer health checker
            asyncio.create_task(self.peer_manager.check_peer_health())
            
            # Start task processor
            asyncio.create_task(self._process_tasks())

            # Refresh advertised model capabilities in background
            asyncio.create_task(self._refresh_model_advertisements())
            
            # Start HTTP server
            self.runner = web.AppRunner(self.app)
            await self.runner.setup()
            self.site = web.TCPSite(self.runner, self.bind_address, self.port)
            await self.site.start()
            
            logger.info(f"Node listening on {self.bind_address}:{self.port}")
        
        except Exception as e:
            logger.error(f"Failed to start node: {str(e)}")
            raise
    
    async def stop(self) -> None:
        """Stop the node"""
        try:
            logger.info(f"Stopping node {self.node_id}")
            
            await self.discovery.stop_discovery()
            
            if self.site:
                await self.site.stop()
            if self.runner:
                await self.runner.cleanup()
            
            logger.info("Node stopped")
        
        except Exception as e:
            logger.error(f"Error stopping node: {str(e)}")
    
    async def submit_task(self, task_data: Dict[str, Any]) -> Task:
        """Submit a task for execution"""
        try:
            # Parse task data
            task_type = TaskType(task_data.get("task_type"))
            
            if task_type == TaskType.LLM_INFERENCE:
                require_gpu = bool(task_data.get("require_gpu", False))
                if require_gpu and not self.gpu_available:
                    raise ValueError("Task requires GPU, but GPU is not available on this node")

                task = LLMInferenceTask(
                    prompt=task_data.get("prompt"),
                    model=task_data.get("model", "mistral:latest"),
                    max_tokens=task_data.get("max_tokens", 256),
                    temperature=task_data.get("temperature", 0.7),
                    payload={"require_gpu": require_gpu},
                    priority=task_data.get("priority", 0),
                    timeout_seconds=task_data.get("timeout_seconds", 3600),
                )
            
            elif task_type == TaskType.DATA_PROCESSING:
                task = DataProcessingTask(
                    operation=task_data.get("operation"),
                    input_data=task_data.get("input_data"),
                    parameters=task_data.get("parameters", {}),
                    priority=task_data.get("priority", 0),
                    timeout_seconds=task_data.get("timeout_seconds", 3600),
                )
            
            else:
                raise ValueError(f"Unknown task type: {task_type}")
            
            # Add to queue
            self.task_queue[task.id] = task
            logger.info(f"Task submitted: {task.id} ({task.task_type.value})")
            
            return task
        
        except Exception as e:
            logger.error(f"Error submitting task: {str(e)}")
            raise
    
    async def _process_tasks(self) -> None:
        """Process tasks from the queue"""
        while True:
            try:
                # Check if we can take on more tasks
                if self.active_tasks_count < self.max_concurrent_tasks:
                    # Get next task (priority-based)
                    if self.task_queue:
                        task = max(self.task_queue.values(), key=lambda t: t.priority)

                        # Schedule task locally or forward to an eligible peer.
                        await self._schedule_task(task)
                
                await asyncio.sleep(0.5)
            
            except Exception as e:
                logger.error(f"Error in task processor: {str(e)}")
                await asyncio.sleep(1)

    async def _schedule_task(self, task: Task) -> None:
        """Schedule a task locally or forward it to a model-compatible peer."""
        task_id = task.id

        # For model-specific LLM tasks, route only to nodes that advertise that model.
        if task.task_type == TaskType.LLM_INFERENCE:
            requested_model = str(task.payload.get("model") or "").strip()
            if requested_model and requested_model not in self.advertised_models:
                peer = self._find_peer_for_model(requested_model)
                if peer:
                    forwarded = await self._forward_task_to_peer(task, peer)
                    if forwarded:
                        if task_id in self.task_queue:
                            del self.task_queue[task_id]
                        task.status = TaskStatus.ASSIGNED
                        task.assigned_node_id = peer.node_id
                        self.task_results[task_id] = TaskResult(
                            task_id=task_id,
                            status=TaskStatus.ASSIGNED,
                            output={
                                "forwarded": True,
                                "peer": peer.address,
                                "peer_node_id": peer.node_id,
                                "requested_model": requested_model,
                            },
                            node_id=self.node_id,
                        )
                        logger.info(
                            f"Task {task_id} forwarded to peer {peer.node_id} for model {requested_model}"
                        )
                    return

                logger.info(
                    f"Task {task_id} waiting for peer advertising model {requested_model}"
                )
                return

        # Local execution path.
        if task_id in self.task_queue:
            del self.task_queue[task_id]
        task.status = TaskStatus.ASSIGNED
        task.assigned_node_id = self.node_id

        self.active_tasks_count += 1
        exec_task = asyncio.create_task(self._execute_task(task))
        self.running_tasks[task_id] = exec_task

    def _find_peer_for_model(self, model_name: str):
        """Find an online peer that advertises support for the given model."""
        model_capability = f"model:{model_name}"
        model_peers = self.peer_manager.get_peers_by_capability(model_capability)
        llm_peers = [p for p in model_peers if "llm_inference" in p.capabilities]
        if not llm_peers:
            return None
        return llm_peers[0]

    async def _forward_task_to_peer(self, task: Task, peer: PeerInfo) -> bool:
        """Forward a task payload to a selected peer node."""
        task_payload = {
            "task_type": task.task_type.value,
            **task.payload,
            "priority": task.priority,
            "timeout_seconds": task.timeout_seconds,
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"http://{peer.address}/tasks",
                    json=task_payload,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    return response.status == 202
        except Exception as e:
            logger.warning(
                f"Failed to forward task {task.id} to peer {peer.address}: {str(e)}"
            )
            return False

    async def _refresh_model_advertisements(self) -> None:
        """Periodically refresh local model capabilities announced to peers."""
        while True:
            try:
                models = await self.llm_manager.list_models()
                runtime = self.llm_manager.get_runtime_info()
                default_model = runtime.get("default_model")

                new_models = set(models)
                if default_model:
                    new_models.add(default_model)

                self.advertised_models = new_models
            except Exception as e:
                logger.debug(f"Failed to refresh model advertisements: {str(e)}")

            await asyncio.sleep(30)
    
    async def _execute_task(self, task: Task) -> None:
        """Execute a single task"""
        start_time = time.time()
        task_id = task.id
        
        try:
            task.status = TaskStatus.RUNNING
            task.assigned_node_id = self.node_id
            
            logger.info(f"Executing task: {task_id} ({task.task_type.value})")
            
            # Execute based on task type
            if task.task_type == TaskType.LLM_INFERENCE:
                result = await self.llm_executor.execute(task, self.node_id)
            elif task.task_type == TaskType.DATA_PROCESSING:
                result = await self.data_executor.execute(task, self.node_id)
            else:
                result = TaskResult(
                    task_id=task_id,
                    status=TaskStatus.FAILED,
                    output=None,
                    error=f"Unknown task type: {task.task_type}",
                    node_id=self.node_id
                )
            
            # Calculate execution time
            execution_time_ms = (time.time() - start_time) * 1000
            result.execution_time_ms = execution_time_ms
            
            # Store result
            self.task_results[task_id] = result
            self.tasks_completed += 1
            
            logger.info(f"Task completed: {task_id} in {execution_time_ms:.2f}ms")
        
        except Exception as e:
            logger.error(f"Error executing task {task_id}: {str(e)}")
            execution_time_ms = (time.time() - start_time) * 1000
            
            self.task_results[task_id] = TaskResult(
                task_id=task_id,
                status=TaskStatus.FAILED,
                output=None,
                error=str(e),
                execution_time_ms=execution_time_ms,
                node_id=self.node_id
            )
            self.tasks_failed += 1
        
        finally:
            # Clean up
            if task_id in self.task_queue:
                del self.task_queue[task_id]
            if task_id in self.running_tasks:
                del self.running_tasks[task_id]
            
            self.active_tasks_count -= 1
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get node statistics"""
        uptime = time.time() - self.start_time
        
        # Get system stats
        cpu_percent = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory()
        
        return {
            "node_id": self.node_id,
            "uptime_seconds": uptime,
            "tasks_completed": self.tasks_completed,
            "tasks_failed": self.tasks_failed,
            "active_tasks": self.active_tasks_count,
            "queued_tasks": len(self.task_queue),
            "peers": self.peer_manager.get_peer_count(),
            "cpu_percent": cpu_percent,
            "memory_percent": memory.percent,
            "memory_mb": memory.used / (1024 * 1024),
            "gpu": self._get_gpu_stats(),
            "llm_runtime": self.llm_manager.get_runtime_info(),
        }

    async def get_model_catalog(self) -> Dict[str, Any]:
        """Get model information the node can currently provide."""
        runtime = self.llm_manager.get_runtime_info()
        available_models = await self.llm_manager.list_models()

        default_model = runtime.get("default_model")
        if default_model and default_model not in available_models:
            available_models = [default_model, *available_models]

        return {
            "backend": runtime.get("backend"),
            "default_model": default_model,
            "last_used_model": runtime.get("last_used_model"),
            "available_models": available_models,
        }

    def _get_gpu_stats(self) -> Dict[str, Any]:
        """Collect GPU telemetry from torch when CUDA is available."""
        gpu_stats = {
            "enabled": self.gpu_enabled,
            "available": self.gpu_available,
            "device": None,
            "name": None,
            "memory_allocated_mb": 0.0,
            "memory_reserved_mb": 0.0,
            "memory_total_mb": 0.0,
            "memory_percent": 0.0,
            "load_percent": 0.0,
            "device_count": 0,
            "cuda_version": None,
        }

        if not self.gpu_available or torch is None:
            return gpu_stats

        try:
            device_count = torch.cuda.device_count()
            active_device = min(self.gpu_device, max(0, device_count - 1))

            props = torch.cuda.get_device_properties(active_device)
            total_mb = props.total_memory / (1024 * 1024)
            allocated_mb = torch.cuda.memory_allocated(active_device) / (1024 * 1024)
            reserved_mb = torch.cuda.memory_reserved(active_device) / (1024 * 1024)
            memory_percent = round((reserved_mb / total_mb * 100) if total_mb > 0 else 0.0, 1)

            # GPU core utilisation via torch (wraps NVML)
            try:
                load_percent = float(torch.cuda.utilization(active_device))
            except Exception:
                load_percent = 0.0

            gpu_stats.update(
                {
                    "device": active_device,
                    "name": torch.cuda.get_device_name(active_device),
                    "memory_allocated_mb": round(allocated_mb, 1),
                    "memory_reserved_mb": round(reserved_mb, 1),
                    "memory_total_mb": round(total_mb, 1),
                    "memory_percent": memory_percent,
                    "load_percent": load_percent,
                    "device_count": device_count,
                    "cuda_version": torch.version.cuda,
                }
            )
        except Exception as e:
            logger.warning(f"Failed to collect GPU stats: {str(e)}")

        return gpu_stats
    
    def get_uptime(self) -> float:
        """Get node uptime in seconds"""
        return time.time() - self.start_time
