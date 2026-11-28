# Running Suna on free, open-source services

The stack can run without any paid API. `backend/.env.example` is already
configured for it, and `docker compose up -d` starts the free services
alongside the backend.

## Quick start

1. `cp backend/.env.example backend/.env`
2. Fill in the three Supabase values. Use Supabase's free cloud tier, or run
   the open-source stack locally with `npx supabase start`.
3. Install [Ollama](https://ollama.com) and pull the model:
   `ollama pull qwen2.5:14b`. It needs about 10 GB of RAM or VRAM. For a
   smaller machine, set `OLLAMA_MODEL=ollama_chat/qwen2.5:7b`. If you'd
   rather not install it on the host, run
   `docker compose --profile ollama up -d` and set
   `OLLAMA_API_BASE=http://ollama:11434`.
4. `docker compose up -d`

## What replaces what

| Paid service | Free replacement | Setting |
| --- | --- | --- |
| Anthropic / OpenAI / OpenRouter / Bedrock (agent LLM and title generation) | Ollama, a local open-source model; every LLM call uses it | `OLLAMA_MODEL`, `OLLAMA_API_BASE`, `OLLAMA_NUM_CTX` |
| Tavily (web search) | SearXNG, self-hosted, included in compose | `SEARXNG_URL=http://searxng:8080` |
| Firecrawl (scraping) | Built-in scraper (httpx + BeautifulSoup), or self-hosted Firecrawl | Automatic when no `FIRECRAWL_API_KEY` is set; or `FIRECRAWL_URL` |
| Stripe (billing) | Not needed: billing checks are skipped | `ENV_MODE=local` |
| Daytona cloud (sandbox) | Self-hosted Daytona (open source), or run without a sandbox | `DAYTONA_SERVER_URL`, `DAYTONA_API_KEY`, `DAYTONA_TARGET` |
| RapidAPI (data providers) | None; the tool is off without the key | `RAPID_API_KEY` |

The built-in scraper runs on the backend itself. It refuses URLs that point
at private, loopback, link-local or reserved addresses, so an agent can't
use it to reach internal services.

## Without a sandbox

The agent still chats, searches and scrapes. Code execution, files, the
browser, deploy, expose and vision tools are switched off. Files attached to
a new conversation are listed as not uploaded. To enable these tools, point
`DAYTONA_SERVER_URL` at a self-hosted
[Daytona](https://github.com/daytonaio/daytona) and set its key and target.

## Removed

The unused `e2b-code-interpreter`, `upstash-redis` and `exa-py` SDKs were
removed from the backend dependencies. Nothing imported them.
