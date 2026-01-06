# claude/agent.py
#!/usr/bin/env python3
from __future__ import annotations

import argparse
import asyncio
from claude.antigravity import AntigravityManager


def parse_args():
    p = argparse.ArgumentParser(description="Run antigravity-managed Claude agent swarm.")
    p.add_argument("-n", "--num-agents", type=int, default=3, help="number of agents to run concurrently")
    p.add_argument("--model", default="claude-2.1", help="Claude model to use")
    p.add_argument("--prompt", default="You are a helpful, concise assistant.", help="base prompt for all agents")
    p.add_argument("--temperature", type=float, default=0.7, help="sampling temperature")
    p.add_argument("--backend", default="auto", help="backend: auto|mock|ollama|anthropic")
    p.add_argument("--no-mock", dest="mock", action="store_false", help="error if no ANTHROPIC_API_KEY is present")
    return p.parse_args()


async def main_async(args):
    mgr = AntigravityManager(num_agents=args.num_agents, model=args.model, backend=args.backend, mock_if_no_key=args.mock)
    try:
        results = await mgr.run_swarm(base_prompt=args.prompt, temperature=args.temperature)
        for r in results:
            print("=" * 60)
            print(f"Agent: {r.get('agent')}")
            print(f"Boost: {r.get('boost'):.3f}")
            if r.get("ok"):
                print("Response:\n")
                print(r.get("response"))
            else:
                print("ERROR:", r.get("error"))
            print()
    finally:
        await mgr.close()


def main():
    args = parse_args()
    asyncio.run(main_async(args))


if __name__ == "__main__":
    main()
