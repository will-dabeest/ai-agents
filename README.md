# Simple Agent

This project supports two model providers:

- `ollama` (default, local/free)
- `openai` (cloud/paid)

## Free local mode (recommended)

1. Install Ollama from https://ollama.com/download
2. Pull a local model:

```powershell
ollama pull qwen2.5:1.5b
```

3. Create `.env` from the example file:

```powershell
Copy-Item .env.example .env
```

4. Verify environment variables in `.env`:

```env
LLM_PROVIDER=ollama
OLLAMA_MODEL=qwen2.5:1.5b
OLLAMA_BASE_URL=http://localhost:11434
FIRECRAWL_API_KEY=your_firecrawl_key
```

5. Run:

```powershell
uv sync
uv run main.py
```

## OpenAI mode (optional)

```env
LLM_PROVIDER=openai
OPENAI_MODEL=gpt-4.1
OPENAI_API_KEY=your_openai_key
FIRECRAWL_API_KEY=your_firecrawl_key
```

## Troubleshooting

If you see an error that Ollama is not reachable:

1. Start the Ollama app (or run the server manually):

```powershell
ollama serve
```

2. Verify the configured base URL is reachable:

```powershell
curl http://localhost:11434/api/tags
```

3. Ensure your `.env` matches your local endpoint:

```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
```

If you prefer cloud fallback, set `LLM_PROVIDER=openai`.
