# claude/antigravity.py
from __future__ import annotations

import os
import math
import hashlib
import asyncio
from typing import Dict, List, Optional, Any
import httpx

ANTHROPIC_ENDPOINT = os.getenv("ANTHROPIC_ENDPOINT", "https://api.anthropic.com/v1/complete")
OLLAMA_ENDPOINT = os.getenv("OLLAMA_ENDPOINT", "http://localhost:11434/api/generate")
DEFAULT_MODEL = os.getenv("CLAUDE_DEFAULT_MODEL", "claude-2.1")


def antigravity_boost(agent_name: str) -> float:
    h = hashlib.sha256(agent_name.encode("utf-8")).digest()
    val = int.from_bytes(h[:8], "big", signed=False)
    norm = (val % (10 ** 8)) / float(10 ** 8)
    scaled = (norm * 2.0) - 1.0
    return math.tanh(scaled * 1.5)


class MockClaudeClient:
    async def complete(self, prompt: str, model: str = DEFAULT_MODEL, temperature: float = 0.7) -> str:
        h = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
        snippet = h[:12]
        return f"[MOCK RESPONSE | model={model} | temp={temperature:.2f}] summary-hash={snippet} — concise simulated reply."

    async def aclose(self) -> None:
        return None


class HttpClaudeClient:
    def __init__(self, api_key: str, http_client: Optional[httpx.AsyncClient] = None):
        self.api_key = api_key
        self._client = http_client or httpx.AsyncClient(timeout=60.0)

    async def complete(self, prompt: str, model: str = DEFAULT_MODEL, temperature: float = 0.7) -> str:
        headers = {"x-api-key": self.api_key, "Content-Type": "application/json"}
        payload = {"model": model, "prompt": prompt, "max_tokens_to_sample": 512, "temperature": temperature}
        resp = await self._client.post(ANTHROPIC_ENDPOINT, headers=headers, json=payload, timeout=60.0)
        resp.raise_for_status()
        data = resp.json()
        if isinstance(data, dict):
            if "completion" in data:
                return data["completion"].strip()
            if "output" in data and isinstance(data["output"], dict) and "completion" in data["output"]:
                return data["output"]["completion"].strip()
            if "text" in data:
                return str(data["text"]).strip()
        return str(data).strip()

    async def aclose(self) -> None:
        await self._client.aclose()


class OllamaClient:
    """
    Minimal Ollama HTTP client. Configure OLLAMA_ENDPOINT env var if your Ollama server differs.
    Default: http://localhost:11434/api/generate
    """

    def __init__(self, endpoint: str = OLLAMA_ENDPOINT, http_client: Optional[httpx.AsyncClient] = None):
        self.endpoint = endpoint
        self._client = http_client or httpx.AsyncClient(timeout=60.0)

    async def complete(self, prompt: str, model: str = "llama2", temperature: float = 0.7) -> str:
        payload = {"model": model, "prompt": prompt, "max_tokens": 512, "temperature": temperature}
        resp = await self._client.post(self.endpoint, json=payload, timeout=60.0)
        resp.raise_for_status()
        data = None
        try:
            data = resp.json()
        except Exception:
            return resp.text.strip()

        if isinstance(data, dict):
            for key in ("text", "response", "content", "completion"):
                if key in data and isinstance(data[key], (str,)):
                    return data[key].strip()
            if "generated" in data and isinstance(data["generated"], str):
                return data["generated"].strip()
            if "choices" in data and isinstance(data["choices"], list) and len(data["choices"]) > 0:
                first = data["choices"][0]
                if isinstance(first, dict):
                    for key in ("text", "message", "content"):
                        if key in first:
                            return str(first[key]).strip()
        return str(data).strip()

    async def aclose(self) -> None:
        await self._client.aclose()


class AntigravityManager:
    def __init__(self, num_agents: int = 3, model: str = DEFAULT_MODEL, backend: str = "auto", mock_if_no_key: bool = True):
        self.num_agents = max(1, int(num_agents))
        self.model = model
        self.backend = backend.lower()
        self.mock_if_no_key = mock_if_no_key
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        self._client = None

    def _select_client(self):
        if self.backend == "mock":
            self._client = MockClaudeClient()
            return
        if self.backend == "ollama":
            self._client = OllamaClient()
            return
        if self.backend in ("anthropic", "auto"):
            if self.api_key:
                self._client = HttpClaudeClient(self.api_key)
                return
            if self.backend == "anthropic" and not self.api_key:
                if self.mock_if_no_key:
                    self._client = MockClaudeClient()
                    return
                raise RuntimeError("ANTHROPIC_API_KEY required for anthropic backend")
        self._client = MockClaudeClient()

    async def _agent_task(self, agent_name: str, base_prompt: str, temperature: float) -> Dict[str, Any]:
        boost = antigravity_boost(agent_name)
        prompt = (
            f"{base_prompt}\n\n"
            f"Agent: {agent_name}\n"
            f"Antigravity boost: {boost:.3f}\n\n"
            "Please respond concisely and label your reply with the agent name."
        )
        try:
            text = await self._client.complete(prompt, model=self.model, temperature=temperature)
            return {"agent": agent_name, "ok": True, "boost": boost, "response": text}
        except Exception as e:
            return {"agent": agent_name, "ok": False, "boost": boost, "error": str(e)}

    async def run_swarm(self, base_prompt: str = "You are a helpful assistant.", temperature: float = 0.7) -> List[Dict[str, Any]]:
        self._select_client()
        agents = [f"agent-{i+1}" for i in range(self.num_agents)]
        tasks = [self._agent_task(name, base_prompt, temperature) for name in agents]
        results = await asyncio.gather(*tasks, return_exceptions=False)
        return results

    async def close(self) -> None:
        if self._client and hasattr(self._client, "aclose"):
            await self._client.aclose()
