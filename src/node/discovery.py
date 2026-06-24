"""
Peer discovery mechanism for P2P network
"""

import logging
import json
import asyncio
import aiohttp
from typing import Optional, List
from datetime import datetime
from .peer import PeerInfo, PeerManager

logger = logging.getLogger(__name__)


class PeerDiscovery:
    """Handles peer discovery in the P2P network"""
    
    def __init__(self, peer_manager: PeerManager, local_node_info: dict, config: dict = None):
        self.peer_manager = peer_manager
        self.local_node_info = local_node_info
        self.config = config or {}
        self.discovery_interval = self.config.get("peer_discovery_interval", 30)
        self.bootstrap_peers = self.config.get("bootstrap_peers", [])
        self.discovery_running = False
    
    async def start_discovery(self) -> None:
        """Start the peer discovery process"""
        self.discovery_running = True
        logger.info("Starting peer discovery")
        
        # Bootstrap from known peers
        await self._bootstrap()
        
        # Periodic discovery
        discovery_task = asyncio.create_task(self._periodic_discovery())
        return discovery_task
    
    async def stop_discovery(self) -> None:
        """Stop peer discovery"""
        self.discovery_running = False
        logger.info("Stopping peer discovery")
    
    async def _bootstrap(self) -> None:
        """Bootstrap from known peers"""
        logger.info("Bootstrapping from known peers")
        
        for peer_addr in self.bootstrap_peers:
            try:
                peer_info = await self._query_peer(peer_addr)
                if peer_info:
                    self.peer_manager.add_peer(peer_info)
                    
                    # Ask the peer for its known peers
                    known_peers = await self._get_peer_list(peer_addr)
                    for known_peer in known_peers:
                        await self._add_discovered_peer(known_peer)
            
            except Exception as e:
                logger.warning(f"Failed to bootstrap from {peer_addr}: {str(e)}")
    
    async def _periodic_discovery(self) -> None:
        """Periodically discover new peers from existing peers"""
        while self.discovery_running:
            try:
                # Get random peers and ask for their peer list
                peers = self.peer_manager.get_all_peers()
                
                if peers:
                    import random
                    peer = random.choice(peers)
                    
                    try:
                        known_peers = await self._get_peer_list(peer.address)
                        for known_peer in known_peers:
                            await self._add_discovered_peer(known_peer)
                    except Exception as e:
                        logger.debug(f"Error querying peer {peer.address}: {str(e)}")
                
                await asyncio.sleep(self.discovery_interval)
            
            except Exception as e:
                logger.error(f"Error in periodic discovery: {str(e)}")
                await asyncio.sleep(self.discovery_interval)
    
    async def _get_peer_list(self, peer_address: str) -> List[dict]:
        """Get list of known peers from a peer"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"http://{peer_address}/peers",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        peers = data.get("peers", [])
                        if isinstance(peers, dict):
                            return list(peers.values())
                        if isinstance(peers, list):
                            return peers
        except Exception as e:
            logger.debug(f"Failed to get peer list from {peer_address}: {str(e)}")
        
        return []
    
    async def _query_peer(self, peer_address: str) -> Optional[PeerInfo]:
        """Query a peer for its information"""
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"http://{peer_address}/info",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    if response.status == 200:
                        data = await response.json()
                        return PeerInfo(
                            node_id=data.get("node_id"),
                            host=data.get("host"),
                            port=data.get("port"),
                            name=data.get("name", "Unknown"),
                            last_seen=data.get("last_seen") or datetime.utcnow().isoformat(),
                            capabilities=data.get("capabilities", ["llm_inference", "data_processing"]),
                        )
        except Exception as e:
            logger.debug(f"Failed to query peer {peer_address}: {str(e)}")
        
        return None
    
    async def _add_discovered_peer(self, peer_data: dict) -> None:
        """Add a discovered peer to the peer manager"""
        try:
            peer_info = PeerInfo.from_dict(peer_data)
            self.peer_manager.add_peer(peer_info)
        except Exception as e:
            logger.warning(f"Failed to add discovered peer: {str(e)}")
    
    async def announce_self(self, peer_address: str = None) -> None:
        """Announce this node to peers"""
        if peer_address:
            peers_to_announce = [peer_address]
        else:
            peers_to_announce = [p.address for p in self.peer_manager.get_all_peers()]
        
        for peer_addr in peers_to_announce:
            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        f"http://{peer_addr}/register",
                        json=self.local_node_info,
                        timeout=aiohttp.ClientTimeout(total=5)
                    ) as response:
                        if response.status == 200:
                            logger.debug(f"Announced to {peer_addr}")
            
            except Exception as e:
                logger.debug(f"Failed to announce to {peer_addr}: {str(e)}")
