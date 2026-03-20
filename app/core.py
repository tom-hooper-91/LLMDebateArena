"""Shared logic for the LLM Debate Arena."""

import json
import os
import sys
import time

import requests
import yaml

OLLAMA_HOST = "127.0.0.1"
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "..", "agents.yaml")
WARMUP_PROMPT = "Introduce yourself in one sentence."

ANSI_COLORS = {
    "red": "\033[91m",
    "green": "\033[92m",
    "yellow": "\033[93m",
    "blue": "\033[94m",
    "magenta": "\033[95m",
    "cyan": "\033[96m",
    "white": "\033[97m",
}
ANSI_RESET = "\033[0m"
ANSI_DIM = "\033[2m"


def get_color(agent: dict) -> str:
    """Get the ANSI color code for an agent."""
    return ANSI_COLORS.get(agent.get("color", ""), "")


def load_agents() -> list[dict]:
    """Load all agent definitions from agents.yaml."""
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    agents = config.get("agents", [])
    if not agents:
        sys.exit("[Error] No agents defined in agents.yaml")
    return agents


def get_base_url(agent: dict) -> str:
    """Build the Ollama base URL for an agent."""
    port = agent.get("port", 11434)
    return f"http://{OLLAMA_HOST}:{port}"


def stream_chat(prompt: str, agent: dict) -> str:
    """Send a prompt to Ollama and stream the response token-by-token.

    Uses /api/chat (not /api/generate) because the generate endpoint
    has a known bug where it ignores think=false for Qwen 3.5 models.

    Returns the full response text (for use in debate chaining).
    """
    model = agent["model"]
    system = agent.get("system", "")
    think = agent.get("think", True)
    base_url = get_base_url(agent)
    color = get_color(agent)

    print(f"{ANSI_DIM}[waiting for model..]{ANSI_RESET} ", end="", flush=True)
    start = time.time()

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    payload = {
        "model": model,
        "messages": messages,
        "stream": True,
        "think": think,
        "options": {"num_predict": 8192 if think else 2048},
    }

    try:
        response = requests.post(
            f"{base_url}/api/chat",
            json=payload,
            stream=True,
            timeout=(30, 300),
        )
        response.raise_for_status()
    except requests.ConnectionError:
        print("\n[Error] Cannot connect to Ollama. Is the container running?")
        print("  Try: docker compose up -d")
        return ""
    except requests.HTTPError as exc:
        print(f"\n[Error] Ollama returned {exc.response.status_code}")
        return ""
    except requests.Timeout:
        print("\n[Error] Request timed out. The model may still be loading.")
        print("  First run can take 30-60s to load the model into GPU memory.")
        return ""

    first_token = True
    is_thinking = False
    thinking_buffer = []
    response_buffer = []

    for line in response.iter_lines():
        if not line:
            continue
        chunk = json.loads(line)
        message = chunk.get("message", {})

        # Silently collect thinking tokens, just show progress indicator
        thinking = message.get("thinking", "")
        if thinking:
            if not is_thinking:
                is_thinking = True
                print(f"{ANSI_DIM}thinking..{ANSI_RESET} ", end="", flush=True)
            thinking_buffer.append(thinking)
            continue

        token = message.get("content", "")
        # Strip leaked thinking tags from response text
        token = token.replace("<think>", "").replace("</think>", "")
        if token:
            if first_token:
                elapsed = time.time() - start
                print(f"{ANSI_DIM}({elapsed:.1f}s){ANSI_RESET}\n", flush=True)
                first_token = False
            print(f"{color}{token}{ANSI_RESET}", end="", flush=True)
            response_buffer.append(token)

        if chunk.get("done"):
            if first_token:
                elapsed = time.time() - start
                print(f"({elapsed:.1f}s)\n", flush=True)
                if thinking_buffer:
                    print("[model used all tokens thinking — no visible response]", end="")
                else:
                    print("[no response]", end="")
            break

    print()
    return "".join(response_buffer)


def warmup(agent: dict) -> None:
    """Send a canned prompt to pre-load the model and confirm it works."""
    name = agent["name"]
    model = agent["model"]
    color = get_color(agent)
    # Disable thinking for warmup — it's just a connectivity check and
    # small models can get stuck in thinking loops on simple prompts
    warmup_agent = {**agent, "think": False}
    print(f"  Warming up {color}{name}{ANSI_RESET} ({model} on port {agent.get('port', 11434)})...")
    print(f"  {color}{name}>{ANSI_RESET} ", end="")
    stream_chat(WARMUP_PROMPT, warmup_agent)
    print()
