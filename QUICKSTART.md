# Quick Start Guide

## Installation & Running

### 1. **Using Python directly** (Recommended for development)

```bash
cd open-ai-grid-node

# Install dependencies
pip install -r requirements.txt

# Start a single node
python -m cli.main start --port 9000
```

### 2. **Using Docker** (Recommended for deployment)

```bash
# Single node
docker build -t aig-node .
docker run -p 9000:9000 aig-node

# Multiple nodes (docker-compose)
docker-compose up -d
# This starts 3 nodes on ports 9000, 9001, 9002
```

## Testing the Network

### Start the network
```bash
# Terminal 1: Start Node 1
python -m cli.main start --port 9000

# Terminal 2: Start Node 2 (will auto-discover Node 1)
python -m cli.main start --port 9001

# Terminal 3: Start Node 3 (will auto-discover Nodes 1 & 2)
python -m cli.main start --port 9002
```

### Check network status
```bash
# List all known peers
python -m cli.main peers --port 9000

# Get node info
python -m cli.main info --port 9000
```

### Submit tasks
```bash
# LLM Inference task
python -m cli.main infer \
  --host localhost \
  --port 9000 \
  --prompt "What is the capital of France?" \
  --model mistral:latest \
  --tokens 256

# Check status (use task_id from response)
python -m cli.main status --port 9000 <task_id>
```

## API Examples

### Submit LLM Inference Task
```bash
curl -X POST http://localhost:9000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "llm_inference",
    "prompt": "Hello world",
    "model": "mistral:latest",
    "max_tokens": 256,
    "temperature": 0.7
  }'
```

### Submit Data Processing Task
```bash
curl -X POST http://localhost:9000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "data_processing",
    "operation": "aggregate",
    "input_data": [1, 2, 3, 4, 5],
    "parameters": {}
  }'
```

### Get Task Status
```bash
curl http://localhost:9000/tasks/{task_id}
```

### Get Node Statistics
```bash
curl http://localhost:9000/stats
```

## Environment Variables

```bash
# Optional: Set node port via environment
export NODE_PORT=9000

# Optional: Set config file location
export CONFIG_FILE=config/custom_config.yaml
```

## Next Steps

1. **Configure** - Edit `config/default_config.yaml` for your setup
2. **Run Multiple Nodes** - Start nodes on different ports/machines
3. **Add Bootstrap Peers** - Add known peer addresses to config for faster discovery
4. **Monitor** - Check `/stats` endpoint for node health
5. **Scale** - Deploy nodes across multiple machines or containers

## Troubleshooting

### Nodes not discovering each other
- Check firewall rules on ports 9000-9002
- Verify network connectivity between nodes
- Add bootstrap peers explicitly in config

### LLM inference not working
- Install Ollama: https://ollama.ai
- Start Ollama server: `ollama serve`
- Pull model: `ollama pull mistral`
- Check Ollama is accessible at http://localhost:11434

### Port already in use
- Use different port: `python -m cli.main start --port 9001`
- Or kill existing process on that port

## Architecture

The system is **fully peer-to-peer**:
- No central coordinator or server
- Nodes discover each other via bootstrap and epidemic spreading
- Tasks can be submitted to any node
- Results are cached and queryable from any node
- All communication is HTTP-based for simplicity

## Performance Notes

- Each node can handle concurrent tasks based on `max_concurrent_tasks` config
- Task timeout is configurable per task
- Peer discovery runs every 30s by default
- Peer health checks run every 15s

Enjoy your distributed AI computing! 🚀
