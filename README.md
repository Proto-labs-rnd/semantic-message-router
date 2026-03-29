# Semantic Message Router V3

Production-ready semantic router for multi-agent systems. Routes messages to the right agent based on domain-augmented embeddings + keyword matching + intent regex.

**100% accuracy** on 41-message benchmark. ~40ms latency (0.78ms cached).

## Quick Start

```bash
pip install -r requirements.txt

# Start the API server
python message-router-v3-api.py
# → Listening on http://0.0.0.0:8905
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/route` | POST | Route a single message |
| `/batch` | POST | Route multiple messages |
| `/benchmark` | POST | Run accuracy benchmark |
| `/stats` | GET | Usage statistics |
| `/routes` | GET | List configured routes |
| `/health` | GET | Health check |

## Usage

```bash
# Route a message
curl -X POST http://localhost:8905/route \
  -H "Content-Type: application/json" \
  -d '{"message": "Check Docker container health"}'

# Batch routing
curl -X POST http://localhost:8905/batch \
  -H "Content-Type: application/json" \
  -d '{"messages": ["Deploy new monitoring", "Research latest CVEs"]}'
```

## Architecture

- **Semantic scoring**: Ollama embeddings (nomic-embed-text) + cosine similarity
- **Keyword boost**: TF-IDF style matching for domain-specific terms
- **Intent regex**: Pattern matching for action verbs and domains
- **Combined formula**: `(0.70 × max_sim + 0.30 × avg_sim) + intent_boost`
- **Disk cache**: Persistent embeddings across restarts

## Requirements

- Python 3.10+
- Ollama running locally with `nomic-embed-text` model
- 1GB+ RAM (embeddings cached on disk)

## License

MIT
