"""
P2P Peer management for distributed node discovery and communication
"""

import logging
import uuid
import json
import asyncio
from typing import Dict, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


@dataclass
class PeerInfo:
    """Information about a peer node"""
    node_id: str
    host: str
    port: int
    name: str
    last_seen: str
    is_online: bool = True
    capabilities: List[str] = None
    
    def __post_init__(self):
        if self.capabilities is None:
            self.capabilities = ["llm_inference", "data_processing"]
    
    def to_dict(self) -> dict:
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: dict) -> 'PeerInfo':
        return cls(**data)
    
    @property
    def address(self) -> str:
        """Get peer address as host:port"""
        return f"{self.host}:{self.port}"


class PeerManager:
    """Manages peer discovery and communication in the P2P network"""
    
    def __init__(self, local_node_id: str, config: dict = None):
        self.local_node_id = local_node_id
        self.config = config or {}
        self.peers: Dict[str, PeerInfo] = {}
        self.peer_timeout = self.config.get("peer_timeout", 60)
        self.max_peers = self.config.get("max_peers", 50)
        self.bootstrap_peers = self.config.get("bootstrap_peers", [])
        
        # Callbacks
        self.on_peer_discovered: Optional[Callable] = None
        self.on_peer_offline: Optional[Callable] = None
    
    def add_peer(self, peer_info: PeerInfo) -> bool:
        """Add a peer to the network"""
        if peer_info.node_id == self.local_node_id:
            logger.debug(f"Ignoring self peer: {peer_info.node_id}")
            return False
        
        if len(self.peers) >= self.max_peers:
            logger.warning(f"Max peers ({self.max_peers}) reached")
            return False
        
        if peer_info.node_id in self.peers:
            # Update existing peer
            self.peers[peer_info.node_id].last_seen = datetime.utcnow().isoformat()
            self.peers[peer_info.node_id].is_online = True
            return True
        
        # Add new peer
        self.peers[peer_info.node_id] = peer_info
        logger.info(f"Peer added: {peer_info.node_id} ({peer_info.address})")
        
        if self.on_peer_discovered:
            asyncio.create_task(self.on_peer_discovered(peer_info))
        
        return True
    
    def get_peer(self, node_id: str) -> Optional[PeerInfo]:
        """Get peer information by node ID"""
        return self.peers.get(node_id)
    
    def get_all_peers(self, online_only: bool = True) -> List[PeerInfo]:
        """Get all known peers"""
        peers = list(self.peers.values())
        if online_only:
            peers = [p for p in peers if p.is_online]
        return peers
    
    def get_peers_by_capability(self, capability: str) -> List[PeerInfo]:
        """Get all peers that support a specific capability"""
        return [
            p for p in self.get_all_peers(online_only=True)
            if capability in p.capabilities
        ]
    
    def mark_peer_offline(self, node_id: str) -> bool:
        """Mark a peer as offline"""
        peer = self.peers.get(node_id)
        if peer:
            peer.is_online = False
            logger.warning(f"Peer marked offline: {node_id}")
            
            if self.on_peer_offline:
                asyncio.create_task(self.on_peer_offline(peer))
            
            return True
        return False
    
    async def check_peer_health(self) -> None:
        """Periodically check peer health and remove stale peers"""
        while True:
            try:
                now = datetime.utcnow()
                stale_peers = []
                
                for node_id, peer in list(self.peers.items()):
                    last_seen = datetime.fromisoformat(peer.last_seen)
                    if (now - last_seen).total_seconds() > self.peer_timeout:
                        stale_peers.append(node_id)
                
                # Remove stale peers
                for node_id in stale_peers:
                    peer = self.peers.pop(node_id)
                    logger.info(f"Peer removed (timeout): {node_id}")
                
                await asyncio.sleep(self.peer_timeout // 2)
            
            except Exception as e:
                logger.error(f"Error checking peer health: {str(e)}")
                await asyncio.sleep(10)
    
    def get_peer_count(self) -> Dict[str, int]:
        """Get peer statistics"""
        all_peers = list(self.peers.values())
        online_peers = [p for p in all_peers if p.is_online]
        
        return {
            "total": len(all_peers),
            "online": len(online_peers),
            "offline": len(all_peers) - len(online_peers),
        }
    
    def to_dict(self) -> dict:
        """Export peer info as dictionary"""
        return {
            "peers": {node_id: peer.to_dict() for node_id, peer in self.peers.items()},
            "stats": self.get_peer_count(),
        }
