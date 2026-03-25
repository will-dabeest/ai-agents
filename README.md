# Simple Agent

CLI chat agent that uses Firecrawl tools through MCP.

It connects to `firecrawl-mcp` over stdio (`npx firecrawl-mcp`), loads available tools into LangChain, and runs an interactive chat loop with either Ollama (default) or OpenAI.

## Requirements

- Python `>=3.11,<3.14`
- `uv` installed
- Node.js (for `npx firecrawl-mcp`)
- Firecrawl API key
- Ollama running locally (recommended) or OpenAI API key

## Quick Start

1. Install dependencies:

```powershell
uv sync
```

2. Create env file:

```powershell
Copy-Item .env.example .env
```

3. Set required values in `.env`:

- `FIRECRAWL_API_KEY` (required)
- `LLM_PROVIDER=ollama` (default) or `openai`
- If using Ollama: `OLLAMA_MODEL`, `OLLAMA_BASE_URL`
- If using OpenAI: `OPENAI_MODEL`, `OPENAI_API_KEY`

4. If using Ollama, start server and pull model:

```powershell
ollama serve
ollama pull qwen2.5:1.5b
```

5. Run:

```powershell
uv run .\main.py
```

Type your prompt at `You:`. Use `exit` or `quit` to stop.

## Model Provider Modes

- `ollama` (default): local/free inference
- `openai`: cloud/paid fallback

## How It Works

1. Start MCP stdio client and launch `firecrawl-mcp`
2. Initialize MCP session and load Firecrawl tools
3. Create LangChain agent with selected model
4. Run interactive chat loop with tool calling

## Project Files

- `main.py` — environment setup, model selection, MCP wiring, REPL loop
- `.env.example` — required and optional configuration
- `pyproject.toml` — dependency and Python version constraints

## Troubleshooting

- **`Ollama server is not reachable...`**
	- Start Ollama (`ollama serve`) and verify `OLLAMA_BASE_URL`.

- **`FIRECRAWL_API_KEY is required...`**
	- Add a valid key to `.env`.

- **`npx` / `firecrawl-mcp` launch issues**
	- Ensure Node.js is installed and `npx` is available in PATH.

- **Import warnings in VS Code**
	- Select this project interpreter: `simple-agent/.venv`.
