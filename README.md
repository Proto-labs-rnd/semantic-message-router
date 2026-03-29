# Semantic Message Router V3 🧭

Production-ready semantic router for multi-agent systems. Routes messages to the right agent using domain-augmented embeddings + keyword matching + intent regex.

**100% accuracy** on 41-message benchmark · **~40ms latency** (0.78ms cached) · **Docker-ready**

## How It Works

When you have multiple AI agents (e.g., ops, dev, security, research), you need to route incoming messages to the right one. This router combines three scoring layers:

1. **Semantic similarity** — Ollama embeddings (`nomic-embed-text`) compare the message against route descriptions
2. **Keyword boost** — TF-IDF style matching for domain-specific terms (Docker, deploy, CVE, etc.)
3. **Intent regex** — Pattern matching for action verbs and domains (e.g., "check.*logs" → ops)

Final score: `(0.70 × max_similarity + 0.30 × avg_similarity) + intent_boost`

## Quick Start

### Option 1: Direct

```bash
# Install dependencies
pip install starlette uvicorn requests aiohttp

# Make sure Ollama is running with nomic-embed-text
ollama pull nomic-embed-text

# Start the router
python message-router-v3-api.py
# → Listening on http://0.0.0.0:8905
```

### Option 2: Docker

```bash
docker build -t semantic-router .
docker run -d --name router --network host semantic-router
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /route` | Route a message → returns agent name + confidence | 
| `POST /batch` | Route multiple messages at once |
| `POST /benchmark` | Run accuracy benchmark (41 test cases) |
| `GET /stats` | Usage statistics (request count, cache hits) |
| `GET /routes` | List all configured routes and their agents |
| `GET /health` | Health check |

## Usage Examples

```bash
# Route a single message
curl -s -X POST http://localhost:8905/route \
  -H "Content-Type: application/json" \
  -d '{"message": "Check Docker container health"}'
# → {"route": "ops", "agent": "orion", "confidence": 0.94}

# Route a batch
curl -s -X POST http://localhost:8905/batch \
  -H "Content-Type: application/json" \
  -d '{"messages": ["Deploy new monitoring", "Research latest CVEs", "Run experiment with ChromaDB"]}'
# → [{"route": "ops", ...}, {"route": "security", ...}, {"route": "experiment", ...}]

# Health check
curl http://localhost:8905/health
# → {"status": "ok", "cache_size": 56, "uptime_s": 3600}
```

## Configuring Routes

Edit the route definitions in `message_router_v3_base.py`:

```python
routes = {
    "ops": {
        "agent": "orion",
        "descriptions": [
            "Docker containers, Kubernetes, infrastructure operations",
            "Server monitoring, health checks, resource usage",
            # Add more descriptions for better matching...
        ],
        "keywords": ["docker", "container", "deploy", "logs", "server"],
        "intent_patterns": [r"(check|monitor|restart).*container"]
    },
    # Add your own routes...
}
```

**Tips for good routes:**
- 4-7 descriptions per route, mixing languages if needed
- Include both nouns ("Docker") and actions ("deploy a service")
- Keyword lists should be domain-specific, not generic
- Intent regex adds a decisive boost for ambiguous messages

## Architecture

```
Incoming Message
       │
       ▼
┌──────────────────┐
│  Ollama Embed    │ ──→ Semantic Score (0-1)
│  nomic-embed-text│
└──────────────────┘
       │
       ▼
┌──────────────────┐
│  Keyword Match   │ ──→ Boost Score
└──────────────────┘
       │
       ▼
┌──────────────────┐
│  Intent Regex    │ ──→ Final Boost
└──────────────────┘
       │
       ▼
  Best Route → Agent Name
```

**Disk cache**: Embeddings are cached in `/tmp/router_v3_cache/` and persist across restarts. Cold start takes ~6s for 56 route examples.

## Performance

| Metric | Value |
|--------|-------|
| Accuracy (41 test cases) | **100%** |
| Avg latency | ~40ms |
| Cached latency | 0.78ms |
| Cold start | ~6s |
| Memory | ~50MB |
| CPU | <1% idle |

Tested on ARM64 (Raspberry Pi 5).

## Requirements

- Python 3.10+
- [Ollama](https://ollama.ai) running locally
- `nomic-embed-text` model (`ollama pull nomic-embed-text`)
- 1GB+ RAM

## License

MIT
