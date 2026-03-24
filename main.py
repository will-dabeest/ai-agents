import asyncio
import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Literal, Protocol, TypeAlias, TypedDict
from urllib.parse import urljoin
from urllib.request import urlopen

from dotenv import load_dotenv
from langchain.agents import create_agent
from langchain_mcp_adapters.tools import load_mcp_tools
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

DEFAULT_LLM_PROVIDER = "ollama"
DEFAULT_OLLAMA_BASE_URL = "http://localhost:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:1.5b"
DEFAULT_OPENAI_MODEL = "gpt-4.1"
MAX_USER_MESSAGE_CHARS = 175_000
QUIT_COMMANDS = {"exit", "quit"}
SYSTEM_PROMPT = (
    "You are a helpful assistant that can scrape websites, crawl pages, and extract data using Firecrawl tools. "
    "Think step by step and use the appropriate tools to help the user."
)

ModelType: TypeAlias = ChatOpenAI | ChatOllama
ChatRole: TypeAlias = Literal["system", "user", "assistant"]


class ChatMessage(TypedDict):
    role: ChatRole
    content: str


class SupportsAgentInvoke(Protocol):
    async def ainvoke(self, input: dict[str, object]) -> Mapping[str, object]:
        ...


def load_environment() -> None:
    load_dotenv()
    env_path = Path(__file__).with_name(".env")
    if not env_path.exists():
        print("Warning: .env not found. Copy .env.example to .env and set required values.")


def get_llm_provider() -> str:
    provider = os.getenv("LLM_PROVIDER", DEFAULT_LLM_PROVIDER).strip().lower()
    if provider not in {"openai", "ollama"}:
        print(f"Warning: Unknown LLM_PROVIDER '{provider}', falling back to '{DEFAULT_LLM_PROVIDER}'.")
        return DEFAULT_LLM_PROVIDER
    return provider


def ensure_ollama_running(base_url: str) -> None:
    health_url = urljoin(f"{base_url.rstrip('/')}/", "api/tags")
    try:
        with urlopen(health_url, timeout=2):
            return
    except Exception as exc:
        raise RuntimeError(
            f"Ollama server is not reachable at {base_url}. Start Ollama and run 'ollama serve' if needed, "
            f"or set LLM_PROVIDER=openai. Health check URL: {health_url}"
        ) from exc


def build_model(llm_provider: str) -> ModelType:
    if llm_provider == "openai":
        openai_api_key = os.getenv("OPENAI_API_KEY")
        if not openai_api_key:
            raise RuntimeError("OPENAI_API_KEY is required when LLM_PROVIDER=openai.")
        return ChatOpenAI(
            model=os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL),
            temperature=0,
            openai_api_key=openai_api_key,
        )

    ollama_base_url = os.getenv("OLLAMA_BASE_URL", DEFAULT_OLLAMA_BASE_URL)
    ensure_ollama_running(ollama_base_url)
    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", DEFAULT_OLLAMA_MODEL),
        temperature=0,
        base_url=ollama_base_url,
    )


def build_server_params() -> StdioServerParameters:
    firecrawl_api_key = os.getenv("FIRECRAWL_API_KEY")
    if not firecrawl_api_key:
        raise RuntimeError("FIRECRAWL_API_KEY is required to run firecrawl-mcp.")

    return StdioServerParameters(
        command="npx",
        env={"FIRECRAWL_API_KEY": firecrawl_api_key},
        args=["firecrawl-mcp"],
    )


def sanitize_user_input(user_input: str) -> str:
    return user_input.strip()[:MAX_USER_MESSAGE_CHARS]


def extract_latest_ai_message(agent_response: Mapping[str, object]) -> str:
    raw_messages = agent_response.get("messages")
    if not isinstance(raw_messages, Sequence) or not raw_messages:
        raise ValueError("Agent response does not contain any messages.")

    latest_message = raw_messages[-1]
    content = getattr(latest_message, "content", None)
    if content is None:
        raise ValueError("Latest agent message does not contain content.")

    return str(content)


async def run_repl(agent: SupportsAgentInvoke, messages: list[ChatMessage]) -> None:
    while True:
        try:
            user_input = input("\nYou: ")
        except (EOFError, KeyboardInterrupt):
            print("\nExiting...")
            break

        cleaned_input = sanitize_user_input(user_input)
        if not cleaned_input:
            continue
        if cleaned_input.lower() in QUIT_COMMANDS:
            print("Exiting...")
            break

        messages.append(ChatMessage(role="user", content=cleaned_input))
        ai_message = None

        try:
            agent_response = await agent.ainvoke({"messages": messages})
            ai_message = extract_latest_ai_message(agent_response)
            print(f"\nAgent: {ai_message}")
        except Exception as exc:
            print(f"Error invoking agent: {exc}")
        finally:
            if ai_message is not None:
                messages.append(ChatMessage(role="assistant", content=ai_message))


async def main() -> None:
    load_environment()
    llm_provider = get_llm_provider()
    model = build_model(llm_provider)
    server_params = build_server_params()

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await load_mcp_tools(session)
            agent = create_agent(model=model, tools=tools)

            messages: list[ChatMessage] = [ChatMessage(role="system", content=SYSTEM_PROMPT)]

            print("Available Tools -", *[tool.name for tool in tools])
            print("-" * 50)

            await run_repl(agent, messages)


if __name__ == "__main__":
    asyncio.run(main())