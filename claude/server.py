from fastapi import FastAPI, HTTPException, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import os

from claude.antigravity import AntigravityManager
from claude import auth

app = FastAPI(title="Antigravity Agent Swarm")

# Admin token used only to protect the token issuance endpoint. Set ANTIGRAVITY_ADMIN_TOKEN in env.
ANTIGRAVITY_ADMIN_TOKEN = os.getenv("ANTIGRAVITY_ADMIN_TOKEN", "")

# If ANTIGRAVITY_JWT_SECRET is set, the server enforces JWT auth for /run_swarm
ENFORCE_JWT = bool(os.getenv("ANTIGRAVITY_JWT_SECRET", ""))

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


class TokenRequest(BaseModel):
    subject: str
    roles: Optional[list] = None
    expires_minutes: Optional[int] = 60


@app.post("/auth/token")
async def issue_token(req: TokenRequest, x_antigravity_admin_token: Optional[str] = Header(None)):
    """Issue a JWT. Protected by ANTIGRAVITY_ADMIN_TOKEN. Only for admin-safe environments."""
    if not ANTIGRAVITY_ADMIN_TOKEN:
        raise HTTPException(status_code=403, detail="Token issuance disabled on this server")
    if not x_antigravity_admin_token or x_antigravity_admin_token != ANTIGRAVITY_ADMIN_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid or missing X-ANTIGRAVITY-ADMIN-TOKEN header")

    try:
        token = auth.create_token(subject=req.subject, roles=req.roles, expires_minutes=req.expires_minutes)
        return {"ok": True, "token": token}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/run_swarm")
async def run_swarm(req: RunRequest, authorization: Optional[str] = Header(None)):
    # If JWT enforcement is enabled, expect Authorization: Bearer <token>
    if ENFORCE_JWT:
        if not authorization:
            raise HTTPException(status_code=401, detail="Missing Authorization header")
        parts = authorization.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            raise HTTPException(status_code=401, detail="Invalid Authorization header format")
        token = parts[1]
        try:
            payload = auth.verify_token(token)
        except auth.JWTError as e:
            raise HTTPException(status_code=401, detail=str(e))
        # require a specific role to invoke the swarm
        if not auth.has_role(payload, "antigravity:invoke"):
            raise HTTPException(status_code=403, detail="token_missing_required_role")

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
