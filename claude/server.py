# claude/server.py
from fastapi import FastAPI, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os

from claude.antigravity import AntigravityManager

app = FastAPI(title="Antigravity Agent Swarm")

# Simple token-based auth: set ANTIGRAVITY_TOKEN in the environment
ANTIGRAVITY_TOKEN = os.getenv("ANTIGRAVITY_TOKEN", "")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class RunRequest(BaseModel):
    num_agents: Optional[int] = 3
    model: Optional[str] = None
    prompt: Optional[str] = "You are a helpful assistant."
    temperature: Optional[float] = 0.7
    backend: Optional[str] = "auto"


@app.post("/run_swarm")
async def run_swarm(req: RunRequest, x_antigravity_token: Optional[str] = Header(None)):
    # Token check
    if ANTIGRAVITY_TOKEN:
        if not x_antigravity_token or x_antigravity_token != ANTIGRAVITY_TOKEN:
            raise HTTPException(status_code=401, detail="Invalid or missing X-ANTIGRAVITY-TOKEN header")

    mgr = AntigravityManager(
        num_agents=req.num_agents,
        model=(req.model or "auto"),
        backend=req.backend,
        mock_if_no_key=True,
    )
    try:
        results = await mgr.run_swarm(base_prompt=req.prompt, temperature=req.temperature)
        await mgr.close()
        return {"ok": True, "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
