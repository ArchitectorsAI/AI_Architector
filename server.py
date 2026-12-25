#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Local AI Model Server for AI Architector
Provides OpenAI-compatible API endpoint for local models (Ollama, llama.cpp, etc.)

Run: python server.py [--port PORT] [--model-path PATH] [--model-name NAME]

Requirements: pip install fastapi uvicorn httpx
"""

import os
import sys
import asyncio
import json
import logging
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import httpx
import time

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("local-ai-server")

# Configuration
# Desktop app's ollama_manager runs on port 11500 (isolated instance with project models)
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11500")
# Fallback to system Ollama on 11434 if desktop instance not available
OLLAMA_FALLBACK_URL = os.environ.get("OLLAMA_FALLBACK_URL", "http://127.0.0.1:11434")
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "phi3:latest")
SERVER_PORT = int(os.environ.get("PORT", "8080"))

# Pydantic models for OpenAI-compatible API
class ChatMessage(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: str
    messages: List[Dict[str, str]]
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    stream: bool = False

class ChatCompletionResponse(BaseModel):
    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Dict[str, Any]]
    usage: Optional[Dict[str, int]] = None

class ModelInfo(BaseModel):
    id: str
    object: str = "model"
    created: int
    owned_by: str = "local"

class ModelList(BaseModel):
    object: str = "list"
    data: List[Dict[str, Any]]

async def check_ollama(url: str, label: str) -> tuple[bool, list]:
    """Check Ollama availability and return (is_available, models_list)."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{url}/api/tags", timeout=5.0)
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
                logger.info(f"{label} Ollama connected. Available models: {models}")
                return True, models
            else:
                logger.warning(f"{label} Ollama not responding on {url}")
    except Exception as e:
        logger.warning(f"{label} Ollama not available: {e}")
    return False, []


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    logger.info("Local AI Server starting...")
    
    # Check primary Ollama (desktop app on 11500)
    primary_ok, primary_models = await check_ollama(OLLAMA_BASE_URL, "Primary (desktop)")
    
    # Check fallback Ollama (system on 11434)
    fallback_ok, fallback_models = await check_ollama(OLLAMA_FALLBACK_URL, "Fallback (system)")
    
    # Store available models in app state
    app.state.ollama_primary_url = OLLAMA_BASE_URL if primary_ok else None
    app.state.ollama_fallback_url = OLLAMA_FALLBACK_URL if fallback_ok else None
    app.state.ollama_models = primary_models + [m for m in fallback_models if m not in primary_models]
    
    if not primary_ok and not fallback_ok:
        logger.error("NO OLLAMA INSTANCE AVAILABLE! Neither desktop (11500) nor system (11434) responded.")
    
    yield
    
    # Shutdown
    logger.info("Server shutting down...")

app = FastAPI(title="Local AI Server for AI Architector", lifespan=lifespan)

# CORS middleware - allow all origins for local development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "local-ai-server", "version": "1.0.0"}


# Detailed status endpoint for UI
@app.get("/api/status")
async def status_check(request: Request):
    primary_url = request.app.state.ollama_primary_url
    fallback_url = request.app.state.ollama_fallback_url
    models = request.app.state.ollama_models
    
    return {
        "server": "ok",
        "ollama_primary": {
            "url": primary_url or OLLAMA_BASE_URL,
            "available": primary_url is not None,
            "models": [m for m in models if m in (await _get_models_from_url(primary_url))] if primary_url else []
        },
        "ollama_fallback": {
            "url": fallback_url or OLLAMA_FALLBACK_URL,
            "available": fallback_url is not None,
            "models": [m for m in models if m in (await _get_models_from_url(fallback_url))] if fallback_url else []
        },
        "all_models": models,
        "timestamp": int(time.time())
    }


async def _get_models_from_url(url: str) -> list:
    """Get models from a specific Ollama URL."""
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"{url}/api/tags", timeout=3.0)
            if resp.status_code == 200:
                return [m.get("name", "") for m in resp.json().get("models", []) if m.get("name")]
    except Exception:
        pass
    return []

# List available models
@app.get("/v1/models")
async def list_models(request: Request):
    models = []
    for model_name in request.app.state.ollama_models:
        models.append({
            "id": model_name,
            "object": "model",
            "created": int(time.time()),
            "owned_by": "local"
        })
    
    if not models:
        # Fallback: return default model
        models = [
            {"id": "phi3:latest", "object": "model", "created": int(time.time()), "owned_by": "local"},
        ]
    
    return {"object": "list", "data": models}

async def forward_to_ollama(ollama_url: str, payload: dict, stream: bool, timeout: float = 300.0):
    """Forward request to Ollama instance."""
    async with httpx.AsyncClient(timeout=timeout) as client:
        if stream:
            async def stream_response():
                async with client.stream("POST", f"{ollama_url}/api/chat", json=payload, timeout=timeout) as response:
                    async for line in response.aiter_lines():
                        if line:
                            yield f"data: {line}\n\n"
                    yield "data: [DONE]\n\n"
            return StreamingResponse(
                stream_response(),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "Connection": "keep-alive",
                    "Access-Control-Allow-Origin": "*",
                }
            )
        else:
            response = await client.post(f"{ollama_url}/api/chat", json=payload, timeout=timeout)
            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail=f"Ollama error: {response.text}")
            return response.json()


# Chat completions endpoint (OpenAI compatible)
@app.post("/v1/chat/completions")
async def chat_completions(request: ChatCompletionRequest, app_request: Request):
    model = request.model or "phi3:latest"
    
    # Map model names to Ollama model names
    model_map = {
        "gpt-3.5-turbo": "phi3:latest",
        "gpt-4": "phi3:latest",
        "phi3": "phi3:latest",
        "phi3:latest": "phi3:latest",
        "codellama": "codellama:latest",
        "codellama:latest": "codellama:latest",
        "python": "python:latest",
    }
    
    ollama_model = model
    for key, value in model_map.items():
        if key in request.model.lower():
            ollama_model = value
            break
    
    payload = {
        "model": ollama_model,
        "messages": request.messages,
        "stream": request.stream,
        "options": {
            "temperature": request.temperature or 0.2,
            "num_ctx": 8192,
        }
    }
    
    # Try primary Ollama (desktop app on 11500) first
    primary_url = app_request.app.state.ollama_primary_url
    fallback_url = app_request.app.state.ollama_fallback_url
    
    last_error = None
    
    for url, label in [(primary_url, "Primary (desktop)"), (fallback_url, "Fallback (system)")]:
        if not url:
            continue
        try:
            logger.info(f"Forwarding request to {label} Ollama at {url}")
            result = await forward_to_ollama(url, payload, request.stream)
            
            if request.stream:
                return result
            
            data = result
            return {
                "id": f"chatcmpl-{time.time()}",
                "object": "chat.completion",
                "created": int(time.time()),
                "model": request.model,
                "choices": [{
                    "index": 0,
                    "message": {"role": "assistant", "content": data.get("message", {}).get("content", "")},
                    "finish_reason": "stop"
                }],
                "usage": {
                    "prompt_tokens": 0,
                    "completion_tokens": 0,
                    "total_tokens": 0
                }
            }
        except HTTPException as e:
            last_error = e
            logger.warning(f"{label} Ollama returned error: {e.detail}")
            continue
        except httpx.RequestError as e:
            last_error = HTTPException(status_code=503, detail=f"{label} Ollama connection failed: {str(e)}")
            logger.warning(f"{label} Ollama connection failed: {e}")
            continue
        except Exception as e:
            last_error = HTTPException(status_code=500, detail=str(e))
            logger.warning(f"{label} Ollama unexpected error: {e}")
            continue
    
    # Both failed
    if last_error:
        raise last_error
    raise HTTPException(status_code=503, detail="No Ollama instance available (tried desktop on 11500 and system on 11434)")


# NVIDIA NIM proxy endpoint - proxies to integrate.api.nvidia.com to avoid CORS
@app.post("/nvidia/v1/chat/completions")
async def nvidia_chat_completions(request: Request):
    """Proxy NVIDIA NIM chat/completions requests to avoid browser CORS blocking."""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid JSON body")

    # Extract API key from Authorization header
    auth_header = request.headers.get("authorization", "")
    api_key = ""
    if auth_header.startswith("Bearer "):
        api_key = auth_header[7:]

    model = body.get("model", "nvidia/nemotron-3.5-super-vl-120b-a12b")

    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"

    payload = {
        "model": model,
        "messages": body.get("messages", []),
        "temperature": body.get("temperature", 0.2),
        "max_tokens": body.get("max_tokens", 8192),
        "stream": body.get("stream", False),
    }

    nvidia_url = "https://integrate.api.nvidia.com/v1/chat/completions"

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(nvidia_url, json=payload, headers=headers)
            return {
                "status_code": response.status_code,
                "headers": dict(response.headers),
                "json": response.json() if response.headers.get("content-type", "").startswith("application/json") else response.text,
            }
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"NVIDIA NIM connection failed: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    import argparse
    
    parser = argparse.ArgumentParser(description="Local AI Server for AI Architector")
    parser.add_argument("--port", type=int, default=8080, help="Port to run server on")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind to")
    args = parser.parse_args()
    
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")