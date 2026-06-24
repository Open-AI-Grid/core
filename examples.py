"""
Example: Using Open AI Grid Node programmatically
Demonstrates how to integrate AIGridNode into your Python applications
"""

import asyncio
import json
from src.node import AIGridNode
from src.tasks import LLMInferenceTask, DataProcessingTask


async def example_single_node():
    """Example 1: Start a single node and submit tasks"""
    print("=" * 60)
    print("Example 1: Single Node with Local Task Execution")
    print("=" * 60)
    
    # Create and start node
    node = AIGridNode("config/default_config.yaml")
    await node.start()
    
    try:
        # Submit an LLM inference task
        task_data = {
            "task_type": "llm_inference",
            "prompt": "What is the meaning of life?",
            "model": "mistral:latest",
            "max_tokens": 256,
        }
        
        task = await node.submit_task(task_data)
        print(f"\nSubmitted LLM task: {task.id}")
        
        # Wait for task to complete
        await asyncio.sleep(5)
        
        # Check result
        result = node.task_results.get(task.id)
        if result:
            print(f"Task Status: {result.status.value}")
            print(f"Output: {result.output}")
            print(f"Execution Time: {result.execution_time_ms:.2f}ms")
        
        # Submit a data processing task
        task_data = {
            "task_type": "data_processing",
            "operation": "aggregate",
            "input_data": [10, 20, 30, 40, 50],
            "parameters": {}
        }
        
        task = await node.submit_task(task_data)
        print(f"\n\nSubmitted data processing task: {task.id}")
        
        # Wait for execution
        await asyncio.sleep(2)
        
        result = node.task_results.get(task.id)
        if result:
            print(f"Task Status: {result.status.value}")
            print(f"Output: {json.dumps(result.output, indent=2)}")
        
        # Get statistics
        stats = await node.get_stats()
        print(f"\n\nNode Statistics:")
        print(json.dumps(stats, indent=2))
    
    finally:
        await node.stop()


async def example_programmatic_creation():
    """Example 2: Create tasks programmatically"""
    print("\n" + "=" * 60)
    print("Example 2: Programmatic Task Creation")
    print("=" * 60)
    
    node = AIGridNode("config/default_config.yaml")
    await node.start()
    
    try:
        # Create LLM inference task programmatically
        from src.tasks import LLMInferenceTask
        
        task = LLMInferenceTask(
            prompt="Explain quantum computing in simple terms",
            model="mistral:latest",
            max_tokens=512,
            temperature=0.7,
            priority=1  # High priority
        )
        
        # Add to node's queue
        node.task_queue[task.id] = task
        print(f"\nCreated LLM task: {task.id}")
        print(f"Priority: {task.priority}")
        print(f"Prompt: {task.payload['prompt']}")
        
        # Wait for execution
        await asyncio.sleep(3)
        
        result = node.task_results.get(task.id)
        if result:
            print(f"\nTask completed: {result.status.value}")
        
        # Create data processing task
        from src.tasks import DataProcessingTask
        
        task = DataProcessingTask(
            operation="hash",
            input_data={"user": "alice", "age": 30, "email": "alice@example.com"},
            parameters={}
        )
        
        node.task_queue[task.id] = task
        print(f"\n\nCreated data processing task: {task.id}")
        
        await asyncio.sleep(2)
        
        result = node.task_results.get(task.id)
        if result:
            print(f"Task result:")
            print(json.dumps(result.output, indent=2))
    
    finally:
        await node.stop()


async def example_peer_network():
    """Example 3: Multi-node peer network (simulated)"""
    print("\n" + "=" * 60)
    print("Example 3: Peer Network Simulation")
    print("=" * 60)
    
    # In real scenario, these would be on different machines/containers
    # For demo, we'll create multiple nodes
    
    nodes = []
    
    try:
        # Create 3 nodes
        for i in range(3):
            node = AIGridNode("config/default_config.yaml")
            node.port = 9000 + i
            await node.start()
            nodes.append(node)
            print(f"Started node {i+1}: {node.node_id[:8]} on port {node.port}")
        
        await asyncio.sleep(2)
        
        # Manually add peers for this demo
        from src.node import PeerInfo
        from datetime import datetime
        
        # Node 1 knows about Node 2 & 3
        for i, node in enumerate(nodes[1:], 1):
            peer = PeerInfo(
                node_id=node.node_id,
                host="127.0.0.1",
                port=node.port,
                name=node.name,
                last_seen=datetime.utcnow().isoformat(),
                capabilities=["llm_inference", "data_processing"]
            )
            nodes[0].peer_manager.add_peer(peer)
        
        # Check peer count
        for node in nodes:
            stats = node.peer_manager.get_peer_count()
            print(f"\nNode {node.node_id[:8]}:")
            print(f"  Peers: {stats['total']} total, {stats['online']} online")
        
        # Submit task to node 1
        task_data = {
            "task_type": "data_processing",
            "operation": "split",
            "input_data": "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
            "parameters": {"chunk_size": 5}
        }
        
        task = await nodes[0].submit_task(task_data)
        print(f"\nSubmitted task to Node 1: {task.id}")
        
        await asyncio.sleep(2)
        
        result = nodes[0].task_results.get(task.id)
        if result:
            print(f"Result: {json.dumps(result.output, indent=2)}")
    
    finally:
        for node in nodes:
            await node.stop()


async def main():
    """Run all examples"""
    # Example 1
    await example_single_node()
    
    await asyncio.sleep(2)
    
    # Example 2
    await example_programmatic_creation()
    
    await asyncio.sleep(2)
    
    # Example 3
    await example_peer_network()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
