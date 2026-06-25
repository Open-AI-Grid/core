"""
HTTP request handlers for the P2P node
"""

import logging
import json
from pathlib import Path
from aiohttp import web
from typing import Callable, Dict, Any
from src import __version__

logger = logging.getLogger(__name__)


class NodeHandlers:
    """HTTP request handlers for the node API"""
    
    def __init__(self, node):
        self.node = node
        self.web_dir = Path(__file__).resolve().parents[2] / "web"

    async def ui_handler(self, request: web.Request) -> web.Response:
        """GET /ui - Serve dashboard frontend"""
        index_path = self.web_dir / "index.html"
        if not index_path.exists():
            return web.Response(text="UI not found", status=404)
        return web.FileResponse(index_path)

    async def ui_static_handler(self, request: web.Request) -> web.Response:
        """GET /ui/static/* - Serve static frontend assets"""
        filename = request.match_info.get("filename", "")
        if not filename:
            return web.Response(text="Asset not found", status=404)

        asset_path = (self.web_dir / filename).resolve()
        if self.web_dir not in asset_path.parents or not asset_path.exists():
            return web.Response(text="Asset not found", status=404)

        return web.FileResponse(asset_path)
    
    async def info_handler(self, request: web.Request) -> web.Response:
        """GET /info - Return node information"""
        try:
            node_info = {
                "node_id": self.node.node_id,
                "name": self.node.name,
                "version": __version__,
                "status": "online",
                "host": self.node.host,
                "port": self.node.port,
                "capabilities": self.node.get_capabilities(),
                "uptime_seconds": self.node.get_uptime(),
                "stats": await self.node.get_stats(),
            }
            return web.json_response(node_info)
        except Exception as e:
            logger.error(f"Error in info_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def peers_handler(self, request: web.Request) -> web.Response:
        """GET /peers - Return list of known peers"""
        try:
            peers_info = self.node.peer_manager.to_dict()
            return web.json_response(peers_info)
        except Exception as e:
            logger.error(f"Error in peers_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)

    async def models_handler(self, request: web.Request) -> web.Response:
        """GET /models - Return model catalog for this node"""
        try:
            catalog = await self.node.get_model_catalog()
            return web.json_response(catalog)
        except Exception as e:
            logger.error(f"Error in models_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def register_handler(self, request: web.Request) -> web.Response:
        """POST /register - Register a peer node"""
        try:
            data = await request.json()
            
            from .peer import PeerInfo
            from datetime import datetime
            
            # Validate required fields
            required_fields = ["node_id", "host", "port", "name"]
            if not all(field in data for field in required_fields):
                return web.json_response(
                    {"error": "Missing required fields: " + ", ".join(required_fields)},
                    status=400
                )
            
            # Create peer info
            peer_info = PeerInfo(
                node_id=data["node_id"],
                host=data["host"],
                port=data["port"],
                name=data["name"],
                last_seen=datetime.utcnow().isoformat(),
                capabilities=data.get("capabilities", ["llm_inference", "data_processing"])
            )
            
            # Add to peer manager
            added = self.node.peer_manager.add_peer(peer_info)
            
            return web.json_response({
                "registered": added,
                "message": "Peer registered successfully" if added else "Peer already known or max peers reached"
            })
        
        except Exception as e:
            logger.error(f"Error in register_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def submit_task_handler(self, request: web.Request) -> web.Response:
        """POST /tasks - Submit a task for execution"""
        try:
            data = await request.json()
            
            # Validate task
            if "task_type" not in data:
                return web.json_response(
                    {"error": "Missing task_type"},
                    status=400
                )
            
            # Submit task
            task = await self.node.submit_task(data)
            
            return web.json_response({
                "task_id": task.id,
                "status": task.status.value,
                "message": "Task submitted successfully"
            }, status=202)
        
        except Exception as e:
            logger.error(f"Error in submit_task_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def task_status_handler(self, request: web.Request) -> web.Response:
        """GET /tasks/{task_id} - Get task status"""
        try:
            task_id = request.match_info.get("task_id")
            
            result = self.node.task_results.get(task_id)
            if result:
                return web.json_response({
                    "task_id": task_id,
                    "status": result.status.value,
                    "output": result.output,
                    "error": result.error,
                    "execution_time_ms": result.execution_time_ms,
                    "node_id": result.node_id,
                })
            else:
                # Check if task is in queue
                task = self.node.task_queue.get(task_id)
                if task:
                    return web.json_response({
                        "task_id": task_id,
                        "status": task.status.value,
                        "message": "Task is queued or running"
                    })
                
                return web.json_response(
                    {"error": "Task not found"},
                    status=404
                )
        
        except Exception as e:
            logger.error(f"Error in task_status_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def tasks_handler(self, request: web.Request) -> web.Response:
        """GET /tasks - Get all tasks"""
        try:
            tasks = {
                "queued": list(self.node.task_queue.keys()),
                "results": list(self.node.task_results.keys()),
            }
            return web.json_response(tasks)
        except Exception as e:
            logger.error(f"Error in tasks_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def stats_handler(self, request: web.Request) -> web.Response:
        """GET /stats - Get node statistics"""
        try:
            stats = await self.node.get_stats()
            return web.json_response(stats)
        except Exception as e:
            logger.error(f"Error in stats_handler: {str(e)}")
            return web.json_response({"error": str(e)}, status=500)
    
    async def health_handler(self, request: web.Request) -> web.Response:
        """GET /health - Health check endpoint"""
        return web.json_response({"status": "healthy"})
    
    def setup_routes(self, app: web.Application) -> None:
        """Setup all routes in the aiohttp app"""
        app.router.add_get("/", self.info_handler)
        app.router.add_get("/ui", self.ui_handler)
        app.router.add_get("/ui/static/{filename}", self.ui_static_handler)
        app.router.add_get("/info", self.info_handler)
        app.router.add_get("/health", self.health_handler)
        app.router.add_get("/peers", self.peers_handler)
        app.router.add_get("/models", self.models_handler)
        app.router.add_post("/register", self.register_handler)
        app.router.add_get("/stats", self.stats_handler)
        app.router.add_post("/tasks", self.submit_task_handler)
        app.router.add_get("/tasks", self.tasks_handler)
        app.router.add_get("/tasks/{task_id}", self.task_status_handler)
