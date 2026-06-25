# Open AI Grid Node - Distributed AI Computing Platform

A fully **peer-to-peer** distributed computing platform for AI workloads, similar to SETI@Home or Folding@Home but optimized for LLM inference and data processing.

## Features

✨ **Core Features:**
- ✅ **Fully P2P Network** - No central coordinator needed. Nodes discover and communicate directly.
- ✅ **LLM Inference** - Run local LLM models (Ollama, HuggingFace) or call remote models
- ✅ **GPU Support** - CUDA-aware execution for transformers and live GPU telemetry
- ✅ **Data Processing** - Distributed data processing tasks (filter, aggregate, transform, hash, split, merge)
- ✅ **Task Scheduling** - Priority-based task queue with timeout management
- ✅ **Peer Discovery** - Automatic peer discovery with bootstrap capability
- ✅ **Resource Management** - Monitor CPU, GPU, memory per node
- ✅ **REST API** - Submit tasks and monitor progress via HTTP
- ✅ **Docker Ready** - Deploy nodes in containers

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   AIGrid Node   │     │   AIGrid Node   │     │   AIGrid Node   │
│   (Peer 1)      │────▶│   (Peer 2)      │────▶│   (Peer 3)      │
│                 │◀────│                 │◀────│                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
        ▲                       ▲                       ▲
        │                       │                       │
        └───────────────────────┴───────────────────────┘
                   P2P Network (Discovery)

Task Flow:
1. Submit task to any peer via REST API
2. Task enters local queue
3. Peer executes task locally or delegates to capable peer
4. Results cached and available via API
```

## Quick Start

### Prerequisites
- Python 3.10+
- Ollama (for LLM inference) - optional but recommended
- Docker (for containerized deployment)

### Installation

```bash
# Clone and setup
cd open-ai-grid-node
pip install -r requirements.txt
pip install -e .

# Or with Docker
docker build -t aig-node .
```

### Running a Node

**Via Python:**
```bash
python -m cli.main start --port 9000
```

**Via Docker:**
```bash
docker run -p 9000:9000 aig-node
```

**Via CLI (after install):**
```bash
aig-node start --port 9000
```

## Usage Examples

### 1. Get Node Info
```bash
aig-node info --host localhost --port 9000
```

### 2. List Known Peers
```bash
aig-node peers --host localhost --port 9000
```

### 3. Submit LLM Inference Task
```bash
curl -X POST http://localhost:9000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "llm_inference",
    "prompt": "What is artificial intelligence?",
    "model": "mistral:latest",
    "max_tokens": 256
  }'
```

Response:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "pending",
  "message": "Task submitted successfully"
}
```

### 4. Check Task Status
```bash
curl http://localhost:9000/tasks/550e8400-e29b-41d4-a716-446655440000
```

Response:
```json
{
  "task_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  "output": {
    "response": "Artificial intelligence (AI) is the simulation of human intelligence..."
  },
  "execution_time_ms": 2341.5
}
```

### 5. Submit Data Processing Task
```bash
curl -X POST http://localhost:9000/tasks \
  -H "Content-Type: application/json" \
  -d '{
    "task_type": "data_processing",
    "operation": "aggregate",
    "input_data": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
    "parameters": {}
  }'
```

### 6. Get Node Statistics
```bash
curl http://localhost:9000/stats
```

## Configuration

Edit `config/default_config.yaml`:

```yaml
node:
  name: "MyAIGridNode"
  port: 9000
  
network:
  max_peers: 50
  peer_discovery_interval: 30
  bootstrap_peers:
    - "192.168.1.100:9000"
    - "192.168.1.101:9000"

compute:
  max_concurrent_tasks: 4
  gpu_enabled: true
  gpu_device: 0

models:
  default_model: "mistral:latest"
  use_ollama: true
```

### Environment Profiles

The repository includes environment-specific configs for future service split:

- `config/environments/dev/`
- `config/environments/staging/`
- `config/environments/prod/`

Each environment has baseline files for:

- `backend.yaml`
- `global-auth.yaml`
- `global-monitoring.yaml`

This allows incremental adoption of dedicated backend, global authentication, and global monitoring services while keeping one shared core repo.

## Versioning

Versioning follows Semantic Versioning and uses a single source of truth:

- `VERSION` file (used by package, API, and CLI)
- `CHANGELOG.md` for release notes
- `scripts/bump_version.py` for controlled version bumps

Examples:

```bash
python scripts/bump_version.py patch
git add VERSION CHANGELOG.md
git commit -m "chore(release): bump version"
git tag v$(cat VERSION)
git push && git push --tags
```

Automation:

- `.github/workflows/ci.yml` validates version format on push/PR.
- `.github/workflows/release.yml` validates that release tags match `VERSION` and `CHANGELOG.md`.

## API Reference

### Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/info` | Get node information |
| `GET` | `/health` | Health check |
| `GET` | `/peers` | List known peers |
| `POST` | `/register` | Register a peer |
| `POST` | `/tasks` | Submit a task |
| `GET` | `/tasks` | List all tasks |
| `GET` | `/tasks/{task_id}` | Get task status |
| `GET` | `/stats` | Node statistics |

### Task Types

#### LLM Inference
```json
{
  "task_type": "llm_inference",
  "prompt": "Your question here",
  "model": "mistral:latest",
  "max_tokens": 256,
  "temperature": 0.7,
  "require_gpu": false,
  "priority": 0,
  "timeout_seconds": 3600
}
```

If require_gpu is true and no GPU is available on the node, task submission is rejected.

#### Data Processing
```json
{
  "task_type": "data_processing",
  "operation": "filter|aggregate|transform|hash|split|merge",
  "input_data": {},
  "parameters": {},
  "priority": 0,
  "timeout_seconds": 3600
}
```

## Data Processing Operations

- **filter**: Filter data based on key-value conditions
- **aggregate**: Get count, sum, average of numeric data
- **transform**: Transform values (e.g., uppercase strings)
- **hash**: Generate SHA256 and MD5 hashes
- **split**: Split data into chunks
- **merge**: Merge multiple datasets

## Project Structure

```
open-ai-grid-node/
├── src/
│   ├── node/              # Core P2P node implementation
│   │   ├── core.py        # Main AIGridNode class
│   │   ├── peer.py        # Peer management
│   │   ├── discovery.py   # P2P peer discovery
│   │   └── handlers.py    # HTTP request handlers
│   ├── tasks/             # Task definitions & executors
│   │   ├── base.py        # Base task classes
│   │   ├── llm_inference.py
│   │   └── data_processing.py
│   └── models/            # LLM model management
│       └── llm_manager.py # Ollama/HuggingFace integration
├── cli/                   # Command-line interface
│   └── main.py
├── config/                # Configuration
│   └── default_config.yaml
├── requirements.txt       # Python dependencies
├── setup.py              # Package setup
├── Dockerfile            # Docker configuration
└── README.md             # This file
```

## Deployment

### Single Node
```bash
python -m cli.main start --port 9000
```

### Docker Compose (Multiple Nodes)
```yaml
version: '3.8'
services:
  node1:
    build: .
    ports:
      - "9000:9000"
    environment:
      - NODE_PORT=9000

  node2:
    build: .
    ports:
      - "9001:9000"
    environment:
      - NODE_PORT=9000
```

### Network Setup
1. Start first node on `host1:9000`
2. Add bootstrap peer in config
3. Start subsequent nodes - they'll auto-discover each other

## Future Roadmap

- [ ] GPU acceleration support (CUDA/ROCm)
- [ ] Task result caching and deduplication
- [ ] Reputation system (reward honest nodes)
- [ ] Payment/incentive mechanism (tokens)
- [ ] Advanced task scheduling (DAG support)
- [ ] Secure task execution (sandboxing)
- [ ] Web dashboard for monitoring
- [ ] Multi-language support (beyond Python)
- [ ] Kubernetes integration
- [ ] Horizontal scaling patterns

## Contributing

Contributions welcome! Areas to help:
- Performance optimization
- GPU support
- Web UI dashboard
- Documentation
- Testing & reliability
- Community contributions

## License

MIT License - See LICENSE file

## Support

- 📖 Documentation: [GitHub Wiki]
- 💬 Discussions: [GitHub Discussions]
- 🐛 Issues: [GitHub Issues]
- 📧 Email: [admin@open-ai-grid.org]

---

**Open AI Grid** - Democratizing AI through distributed computing 🌍
