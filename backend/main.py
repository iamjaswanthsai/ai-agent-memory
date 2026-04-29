"""
AI Agent with Memory — FastAPI Application.
"""

from __future__ import annotations

import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from backend.agent.core import Agent
from backend.memory.semantic import semantic_memory
from backend.memory.episodic import episodic_memory

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-8s │ %(name)-30s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)

app = FastAPI(title="AI Agent with Memory", version="1.0.0")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# Active agents per session
_agents: dict[str, Agent] = {}

FRONTEND_DIR = Path(__file__).parent.parent / "frontend"
if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
async def serve_frontend():
    p = FRONTEND_DIR / "index.html"
    return FileResponse(str(p)) if p.exists() else {"message": "AI Agent API running. Visit /docs"}


# ── Chat ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: str = Field(default="")


@app.post("/api/chat")
async def chat(request: ChatRequest):
    session_id = request.session_id or None

    if session_id and session_id in _agents:
        agent = _agents[session_id]
    else:
        agent = Agent(session_id=session_id)
        _agents[agent.session_id] = agent

    result = agent.chat(request.message)
    return result


# ── Sessions ──────────────────────────────────────────────────────────

@app.get("/api/sessions")
async def get_sessions():
    sessions = episodic_memory.get_sessions()
    return {"sessions": sessions}


@app.get("/api/sessions/{session_id}/messages")
async def get_session_messages(session_id: str):
    messages = episodic_memory.get_messages(session_id)
    return {"messages": messages}


@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    episodic_memory.delete_session(session_id)
    _agents.pop(session_id, None)
    return {"message": "Session deleted"}


# ── Memory ────────────────────────────────────────────────────────────

@app.get("/api/memory")
async def get_memories():
    facts = semantic_memory.get_all()
    return {"facts": facts, "total": semantic_memory.count}


@app.get("/api/memory/search")
async def search_memory(q: str):
    results = semantic_memory.search(q, top_k=10)
    return {"results": results}


@app.delete("/api/memory/{fact_id}")
async def delete_memory(fact_id: str):
    semantic_memory.delete(fact_id)
    return {"message": "Memory deleted"}


@app.delete("/api/memory")
async def clear_memory():
    semantic_memory.clear()
    return {"message": "All memories cleared"}


@app.get("/api/health")
async def health():
    return {
        "status": "healthy",
        "memories": semantic_memory.count,
        "sessions": len(episodic_memory.get_sessions()),
    }


@app.on_event("startup")
async def startup():
    logger.info("=" * 60)
    logger.info("  AI Agent with Memory — Starting Up")
    logger.info(f"  Memories stored: {semantic_memory.count}")
    logger.info("  API docs: http://localhost:8002/docs")
    logger.info("=" * 60)


if __name__ == "__main__":
    import uvicorn
    from backend.config import settings
    uvicorn.run("backend.main:app", host=settings.HOST, port=settings.PORT, reload=True)
