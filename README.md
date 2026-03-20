# LLM Debate Arena

A sandboxed console application where containerised LLMs debate each other on topics you choose.

> **Security note:** This environment is for learning only. Do not paste sensitive data
> (API keys, passwords, proprietary code). All LLM outputs should be treated as untrusted.

## Agents

| Agent | Personality | Model | Container |
|---|---|---|---|
| **Volt** | Fast-talking tech optimist | qwen3.5:0.8b | llama-volt (:11434) |
| **Sage** | Measured philosopher (with thinking) | qwen3.5:2b | llama-sage (:11435) |
| **Spam** | Monty Python heckler | qwen3.5:0.8b | llama-volt (:11434) |

Agents are defined in `agents.yaml` — edit to add new personalities or swap models.

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) with WSL2 backend
- NVIDIA GPU + drivers (tested with RTX PRO 500, driver 581.95)
- Python 3.10+

## Quick Start

### 1. Start the containers

```bash
docker compose up -d
docker compose ps   # verify both are healthy
```

### 2. Pull the models

```bash
docker compose exec llama-volt ollama pull qwen3.5:0.8b
docker compose exec llama-sage ollama pull qwen3.5:2b
```

First pull downloads ~500MB–1.5GB per model.

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
python app/chat.py
```

Two modes are available:

- **Chat** — talk to a single agent interactively
- **Debate** — pick any two agents for a 1v1 debate on a topic you choose

In debate mode you can steer the conversation between rounds or type `stop` to end.

## Verify Security Controls

```bash
# Confirm ports are bound to localhost only (should show 127.0.0.1)
netstat -an | findstr "11434 11435"

# Confirm containers are on an isolated network
docker network inspect llama-playground

# Confirm no other containers share the network
docker network inspect llama-playground --format "{{range .Containers}}{{.Name}} {{end}}"
```

## Tear Down

```bash
docker compose down          # Stop containers
docker compose down -v       # Stop containers AND delete model cache
```

## Security Controls

| Control | Implementation |
|---|---|
| Network isolation | Dedicated `llama-playground` Docker network |
| Localhost only | Ports bound to `127.0.0.1:11434` and `127.0.0.1:11435` |
| No host mounts | Model data in named Docker volumes only |
| Trusted sources | Official `ollama/ollama` image from Docker Hub |
| No sensitive data | CLI warns on startup; no prompt history logging |
| Untrusted outputs | CLI labels all responses as AI-generated |
| GPU passthrough | NVIDIA Container Toolkit ≥ v1.17.8 recommended (CVE-2024-0132) |
