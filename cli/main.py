"""
Command-line interface for Open AI Grid Node
"""

import logging
import asyncio
import click
import sys
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.live import Live
from rich.layout import Layout
from rich.panel import Panel
from datetime import datetime

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.node import AIGridNode
from src.tasks import LLMInferenceTask, DataProcessingTask
from src import __version__

console = Console()
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)


@click.group()
def cli():
    """Open AI Grid Node - Distributed AI Computing"""
    pass


@cli.command()
@click.option('--config', '-c', default='config/default_config.yaml', help='Path to config file')
@click.option('--port', '-p', default=9000, type=int, help='Port to listen on')
def start(config, port):
    """Start the AIGrid node"""
    console.print("[bold green]Starting Open AI Grid Node[/bold green]")
    
    try:
        # Create and start node
        node = AIGridNode(config)
        node.port = port
        
        # Run the node
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        loop.run_until_complete(node.start())
        
        # Display node info
        console.print(f"\n[bold blue]Node Info:[/bold blue]")
        console.print(f"  ID: {node.node_id}")
        console.print(f"  Name: {node.name}")
        console.print(f"  Address: {node.bind_address}:{node.port}")
        console.print(f"\n[bold green]Node is running![/bold green]")
        console.print("[dim]Press Ctrl+C to stop[/dim]\n")
        
        # Keep running
        loop.run_forever()
    
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Shutting down...[/bold yellow]")
        loop.run_until_complete(node.stop())
        console.print("[bold green]Node stopped[/bold green]")
    
    except Exception as e:
        console.print(f"[bold red]Error: {str(e)}[/bold red]")
        sys.exit(1)


@cli.command()
@click.option('--host', '-h', default='localhost', help='Node host')
@click.option('--port', '-p', default=9000, type=int, help='Node port')
def info(host, port):
    """Get information about a node"""
    import aiohttp
    
    async def _get_info():
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://{host}:{port}/info") as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        console.print("[bold blue]Node Information:[/bold blue]")
                        console.print(f"  ID: {data.get('node_id')}")
                        console.print(f"  Name: {data.get('name')}")
                        console.print(f"  Host: {data.get('host')}:{data.get('port')}")
                        console.print(f"  Status: {data.get('status')}")
                        console.print(f"  Uptime: {data.get('uptime_seconds', 0):.2f}s")
                        
                        if 'stats' in data:
                            console.print("\n[bold blue]Statistics:[/bold blue]")
                            stats = data['stats']
                            console.print(f"  CPU: {stats.get('cpu_percent', 0):.1f}%")
                            console.print(f"  Memory: {stats.get('memory_percent', 0):.1f}%")
                            console.print(f"  Active Tasks: {stats.get('active_tasks', 0)}")
                            console.print(f"  Completed: {stats.get('tasks_completed', 0)}")
                    else:
                        console.print("[bold red]Failed to get node info[/bold red]")
        
        except Exception as e:
            console.print(f"[bold red]Error: {str(e)}[/bold red]")
    
    asyncio.run(_get_info())


@cli.command()
@click.option('--host', '-h', default='localhost', help='Node host')
@click.option('--port', '-p', default=9000, type=int, help='Node port')
def peers(host, port):
    """List known peers"""
    import aiohttp
    
    async def _get_peers():
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://{host}:{port}/peers") as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        peers_list = data.get('peers', {})
                        stats = data.get('stats', {})
                        
                        console.print(f"\n[bold blue]Peers: {stats.get('total', 0)} total, {stats.get('online', 0)} online[/bold blue]\n")
                        
                        if peers_list:
                            table = Table(title="Known Peers")
                            table.add_column("Node ID", style="cyan")
                            table.add_column("Address", style="magenta")
                            table.add_column("Name", style="green")
                            table.add_column("Status", style="yellow")
                            
                            for node_id, peer in peers_list.items():
                                status = "🟢 Online" if peer.get('is_online') else "🔴 Offline"
                                table.add_row(
                                    node_id[:8],
                                    peer.get('host', '') + ':' + str(peer.get('port', '')),
                                    peer.get('name', 'Unknown'),
                                    status
                                )
                            
                            console.print(table)
                        else:
                            console.print("[dim]No peers known[/dim]")
        
        except Exception as e:
            console.print(f"[bold red]Error: {str(e)}[/bold red]")
    
    asyncio.run(_get_peers())


@cli.command()
@click.option('--host', '-h', default='localhost', help='Node host')
@click.option('--port', '-p', default=9000, type=int, help='Node port')
@click.option('--prompt', required=True, help='LLM prompt')
@click.option('--model', default='mistral:latest', help='Model name')
@click.option('--tokens', '-t', default=256, type=int, help='Max tokens')
def infer(host, port, prompt, model, tokens):
    """Submit an LLM inference task"""
    import aiohttp
    
    async def _submit_task():
        try:
            task_data = {
                "task_type": "llm_inference",
                "prompt": prompt,
                "model": model,
                "max_tokens": tokens,
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(f"http://{host}:{port}/tasks", json=task_data) as response:
                    if response.status in [200, 202]:
                        result = await response.json()
                        task_id = result.get('task_id')
                        
                        console.print(f"\n[bold green]Task submitted![/bold green]")
                        console.print(f"Task ID: {task_id}")
                        console.print(f"\nTo check status:")
                        console.print(f"  aig-node status {task_id}")
                    else:
                        console.print("[bold red]Failed to submit task[/bold red]")
        
        except Exception as e:
            console.print(f"[bold red]Error: {str(e)}[/bold red]")
    
    asyncio.run(_submit_task())


@cli.command()
@click.option('--host', '-h', default='localhost', help='Node host')
@click.option('--port', '-p', default=9000, type=int, help='Node port')
@click.argument('task_id')
def status(host, port, task_id):
    """Get task status"""
    import aiohttp
    
    async def _get_status():
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"http://{host}:{port}/tasks/{task_id}") as response:
                    if response.status == 200:
                        data = await response.json()
                        
                        console.print(f"\n[bold blue]Task Status:[/bold blue]")
                        console.print(f"  Task ID: {data.get('task_id')}")
                        console.print(f"  Status: {data.get('status').upper()}")
                        
                        if data.get('output'):
                            console.print(f"\n[bold blue]Output:[/bold blue]")
                            console.print(data.get('output'))
                        
                        if data.get('error'):
                            console.print(f"\n[bold red]Error:[/bold red]")
                            console.print(data.get('error'))
                        
                        if data.get('execution_time_ms'):
                            console.print(f"\n[bold yellow]Execution Time: {data.get('execution_time_ms'):.2f}ms[/bold yellow]")
                    else:
                        console.print("[bold red]Task not found[/bold red]")
        
        except Exception as e:
            console.print(f"[bold red]Error: {str(e)}[/bold red]")
    
    asyncio.run(_get_status())


@cli.command()
def version():
    """Show version information"""
    console.print("[bold cyan]Open AI Grid Node[/bold cyan]")
    console.print(f"Version: {__version__}")
    console.print("A fully peer-to-peer distributed AI computing platform")


if __name__ == '__main__':
    cli()
