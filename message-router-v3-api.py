#!/usr/bin/env python3
"""
Production Message Router V3 — HTTP API Wrapper

Wraps the proven Domain-Augmented Router V3 (100% accuracy) 
as a production HTTP service for the Message Bus.

Usage:
  python3 message-router-v3-api.py              # Start server
  curl -X POST localhost:8905/route -d '{"query":"déploie monitoring"}'  # Route query
"""

import os
import sys
import json
import time
import logging
from pathlib import Path
from dataclasses import asdict

# Import the proven V3 router
sys.path.insert(0, str(Path(__file__).parent))
from message_router_v3_base import DomainAugmentedRouter, ROUTE_CONCEPTS  # noqa: E402

import uvicorn
from starlette.applications import Starlette
from starlette.routing import Route
from starlette.responses import JSONResponse
from starlette.middleware.cors import CORSMiddleware

# ── Config ───────────────────────────────────────────────────
PORT = int(os.environ.get("ROUTER_PORT", "8905"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434")
OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "10"))
API_TOKEN = os.environ.get("ROUTER_API_TOKEN", "")

# Route → Agent mapping
ROUTE_AGENT_MAP = {
    "dev_request": "tachikoma",
    "ops_request": "orion",
    "infrastructure_health": "orion",
    "security_alert": "aegis",
    "experiment_request": "proto",
    "research_query": "specter",
    "monitoring": "orion",
    "agent_communication": "tachikoma",
    "unknown": "tachikoma",
}

# Structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S"
)
log = logging.getLogger("router-v3-api")

# ── Ollama health check ──────────────────────────────────────
def check_ollama():
    """Check if Ollama is reachable"""
    try:
        import requests
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=OLLAMA_TIMEOUT)
        return r.status_code == 200
    except Exception as e:
        log.warning(f"Ollama health check failed: {e}")
        return False

# ── API auth middleware ──────────────────────────────────────
def check_auth(request):
    """Simple token auth if ROUTER_API_TOKEN is set"""
    if not API_TOKEN:
        return True  # No auth required
    auth = request.headers.get("authorization", "")
    if auth.startswith("Bearer "):
        return auth[7:] == API_TOKEN
    return request.query_params.get("token", "") == API_TOKEN

# ── Ollama Health Check ──────────────────────────────────────
def check_ollama_health():
    """Check if Ollama is reachable and nomic-embed-text is available."""
    try:
        import requests
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=3)
        if r.status_code == 200:
            models = [m["name"] for m in r.json().get("models", [])]
            has_nomic = any("nomic" in m for m in models)
            return {"reachable": True, "nomic_embed_available": has_nomic}
        return {"reachable": False, "status_code": r.status_code}
    except Exception as e:
        return {"reachable": False, "error": str(e)[:100]}

# ── Router Instance ──────────────────────────────────────────
router = DomainAugmentedRouter()
_initialized = False

def ensure_initialized():
    global _initialized
    if not _initialized:
        log.info("Initializing router centroids...")
        router.initialize()
        _initialized = True
        log.info("Router initialized!")

# ── Track stats ──────────────────────────────────────────────
_total = 0
_route_counts = {}
_method_counts = {}

def track_result(result):
    global _total
    _total += 1
    _route_counts[result.route] = _route_counts.get(result.route, 0) + 1
    _method_counts[result.method] = _method_counts.get(result.method, 0) + 1

# ── Endpoints ────────────────────────────────────────────────

async def health(request):
    ollama_ok = check_ollama()
    return JSONResponse({
        "status": "ok" if ollama_ok else "degraded",
        "service": "message-router-v3",
        "version": "1.1.0",
        "initialized": _initialized,
        "total_queries": _total,
        "ollama": {"url": OLLAMA_URL, "healthy": ollama_ok},
        "bind": "127.0.0.1",
    })

async def route_message(request):
    if not check_auth(request):
        return JSONResponse({"error": "Unauthorized"}, status_code=401)
    ensure_initialized()
    body = await request.json()
    query = body.get("query", "")
    if not query:
        return JSONResponse({"error": "Missing 'query'"}, status_code=400)
    
    t0 = time.time()
    result = router.route(query)
    elapsed = round((time.time() - t0) * 1000, 2)
    track_result(result)
    
    agent = ROUTE_AGENT_MAP.get(result.route, "tachikoma")
    
    # Structured log
    log.info(f"route query={query!r} → {result.route} agent={agent} conf={result.confidence:.4f} method={result.method} latency={elapsed}ms")
    
    return JSONResponse({
        "route": result.route,
        "agent": agent,
        "confidence": round(result.confidence, 4),
        "method": result.method,
        "latency_ms": elapsed,
    })

async def batch_route(request):
    ensure_initialized()
    body = await request.json()
    queries = body.get("queries", [])
    results = []
    for q in queries:
        r = router.route(q)
        track_result(r)
        results.append({
            "query": q,
            "route": r.route,
            "agent": ROUTE_AGENT_MAP.get(r.route, "tachikoma"),
            "confidence": round(r.confidence, 4),
            "method": r.method,
            "latency_ms": round(r.latency_ms, 2),
        })
    return JSONResponse({"results": results, "count": len(results)})

async def get_stats(request):
    return JSONResponse({
        "total_queries": _total,
        "route_distribution": _route_counts,
        "method_distribution": _method_counts,
        "initialized": _initialized,
        "routes": list(ROUTE_CONCEPTS.keys()),
        "route_agent_map": ROUTE_AGENT_MAP,
    })

async def list_routes(request):
    return JSONResponse({
        "routes": {
            route: ROUTE_AGENT_MAP.get(route, "unknown")
            for route in ROUTE_CONCEPTS.keys()
        }
    })

async def benchmark(request):
    """Run the full 41-query benchmark and return results."""
    ensure_initialized()
    
    test_cases = [
        ("Check monitoring dashboard", "monitoring"),
        ("Surveille les services", "monitoring"),
        ("Grafana alerts not working", "monitoring"),
        ("Show me the metrics", "monitoring"),
        ("Alertes de monitoring", "monitoring"),
        ("Security alert: suspicious activity", "security_alert"),
        ("Vérifie le firewall", "security_alert"),
        ("SSL certificate expired", "security_alert"),
        ("Trivy scan found vulnerabilities", "security_alert"),
        ("Sécurise le serveur", "security_alert"),
        ("Debug the API endpoint", "dev_request"),
        ("Fix the bug in handler", "dev_request"),
        ("Write a new script", "dev_request"),
        ("Code review needed", "dev_request"),
        ("Développe une nouvelle feature", "dev_request"),
        ("Deploy the new stack", "ops_request"),
        ("Redémarre le container", "ops_request"),
        ("Backup the database", "ops_request"),
        ("Déploie monitoring sur cortex", "ops_request"),
        ("Installe le nouveau service", "ops_request"),
        ("Configure le reverse proxy", "ops_request"),
        ("Research best practices for Docker", "research_query"),
        ("How to setup WireGuard VPN", "research_query"),
        ("Explain the architecture", "research_query"),
        ("Compare Ollama vs vLLM", "research_query"),
        ("Veille technologique", "research_query"),
        ("Test the new embedding approach", "experiment_request"),
        ("Benchmark the model performance", "experiment_request"),
        ("Try the prototype", "experiment_request"),
        ("Expérimente avec nomic-embed", "experiment_request"),
        ("Validate the POC", "experiment_request"),
        ("Server CPU usage too high", "infrastructure_health"),
        ("Network latency issues", "infrastructure_health"),
        ("Disk space running low", "infrastructure_health"),
        ("Docker container status check", "infrastructure_health"),
        ("RPi temperature monitoring", "infrastructure_health"),
        ("Route this message to Tachikoma", "agent_communication"),
        ("Send message via bus", "agent_communication"),
        ("Agent mesh communication", "agent_communication"),
        ("Broadcast to all agents", "agent_communication"),
        ("Dispatch handler for route", "agent_communication"),
    ]
    
    correct = 0
    results = []
    total_latency = 0
    
    for query, expected in test_cases:
        r = router.route(query)
        ok = r.route == expected
        if ok:
            correct += 1
        total_latency += r.latency_ms
        results.append({
            "query": query,
            "expected": expected,
            "got": r.route,
            "correct": ok,
            "confidence": round(r.confidence, 4),
            "method": r.method,
            "latency_ms": round(r.latency_ms, 2),
        })
    
    accuracy = correct / len(test_cases) * 100
    
    return JSONResponse({
        "accuracy": round(accuracy, 1),
        "correct": correct,
        "total": len(test_cases),
        "avg_latency_ms": round(total_latency / len(test_cases), 2),
        "failures": [r for r in results if not r["correct"]],
        "results": results,
    })

# ── App ──────────────────────────────────────────────────────
app = Starlette(routes=[
    Route("/health", health),
    Route("/route", route_message, methods=["POST"]),
    Route("/batch", batch_route, methods=["POST"]),
    Route("/stats", get_stats),
    Route("/routes", list_routes),
    Route("/benchmark", benchmark, methods=["POST"]),
])
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

if __name__ == "__main__":
    ensure_initialized()
    log.info(f"🧭 Production Router V3 on http://127.0.0.1:{PORT}")
    uvicorn.run(app, host="127.0.0.1", port=PORT)
