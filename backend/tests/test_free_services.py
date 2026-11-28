"""The app runs on free services: Ollama for every LLM call, SearXNG and the
built-in scraper for web search, with no paid API keys."""

import json

import pytest

from services import llm
from utils.config import config


@pytest.fixture
def captured(monkeypatch):
    calls = []

    async def fake_acompletion(**params):
        calls.append(params)
        return {"choices": [{"message": {"content": "ok"}}]}

    monkeypatch.setattr(llm.litellm, "acompletion", fake_acompletion)
    return calls


async def test_ollama_model_overrides_requested_model(monkeypatch, captured):
    monkeypatch.setattr(config, "OLLAMA_MODEL", "ollama_chat/qwen2.5:14b")
    monkeypatch.setattr(config, "OLLAMA_API_BASE", "http://ollama:11434")
    monkeypatch.setattr(config, "OLLAMA_NUM_CTX", 32768)

    await llm.make_llm_api_call(
        messages=[{"role": "user", "content": "hi"}],
        model_name="anthropic/claude-3-7-sonnet-latest",
        max_tokens=64000,          # sized for Sonnet; larger than the local context
        enable_thinking=True,
    )
    params = captured[0]
    assert params["model"] == "ollama_chat/qwen2.5:14b"
    assert params["api_base"] == "http://ollama:11434"
    assert params["num_ctx"] == 32768
    assert "max_tokens" not in params
    assert "extra_headers" not in params  # no Anthropic-specific headers


async def test_small_max_tokens_kept_for_ollama(monkeypatch, captured):
    monkeypatch.setattr(config, "OLLAMA_MODEL", "ollama_chat/qwen2.5:14b")
    await llm.make_llm_api_call(messages=[{"role": "user", "content": "x"}],
                                model_name="openai/gpt-4o-mini", max_tokens=20)
    assert captured[0]["max_tokens"] == 20
    assert captured[0]["model"] == "ollama_chat/qwen2.5:14b"


async def test_paid_models_unchanged_without_ollama(monkeypatch, captured):
    monkeypatch.setattr(config, "OLLAMA_MODEL", None)
    await llm.make_llm_api_call(messages=[{"role": "user", "content": "x"}],
                                model_name="openai/gpt-4o-mini", max_tokens=20)
    assert captured[0]["model"] == "openai/gpt-4o-mini"
    assert "num_ctx" not in captured[0]


def test_paid_keys_are_optional_in_config():
    # These were required (`str`) before, so startup failed without them
    from typing import get_type_hints, Union
    hints = get_type_hints(type(config))
    for name in ["TAVILY_API_KEY", "FIRECRAWL_API_KEY", "RAPID_API_KEY",
                 "DAYTONA_API_KEY", "DAYTONA_SERVER_URL", "DAYTONA_TARGET", "REDIS_PASSWORD"]:
        t = hints[name]
        assert getattr(t, "__origin__", None) is Union and type(None) in t.__args__, name


async def test_web_search_tool_without_paid_keys(monkeypatch):
    from agent.tools import web_search_tool as wst

    monkeypatch.setattr(config, "TAVILY_API_KEY", None)
    monkeypatch.setattr(config, "FIRECRAWL_API_KEY", None)
    monkeypatch.setattr(config, "FIRECRAWL_URL", "https://api.firecrawl.dev")
    monkeypatch.setattr(config, "SEARXNG_URL", "http://searxng:8080")

    async def fake_search(base, query, n, include_images=True):
        assert base == "http://searxng:8080"
        return {"results": [{"title": "Suna", "url": "https://github.com/kortix-ai/suna", "content": "c"}]}

    async def fake_scrape(url, include_html=False):
        return {"data": {"markdown": "# Page", "metadata": {"title": "T"}}}

    monkeypatch.setattr(wst, "searxng_search", fake_search)
    monkeypatch.setattr(wst, "local_scrape", fake_scrape)

    tool = wst.WebSearchTool()  # used to raise ValueError without both paid keys
    assert tool.tavily_client is None and tool.use_firecrawl is False

    res = await tool.web_search("suna", 5)
    assert res.success
    assert json.loads(res.output) == [{"title": "Suna", "url": "https://github.com/kortix-ai/suna"}]

    res = await tool.scrape_webpage("example.com")
    assert res.success
    assert "# Page" in res.output


async def test_web_search_reports_missing_backend(monkeypatch):
    from agent.tools import web_search_tool as wst
    monkeypatch.setattr(config, "TAVILY_API_KEY", None)
    monkeypatch.setattr(config, "SEARXNG_URL", None)
    res = await wst.WebSearchTool().web_search("q", 5)
    assert not res.success
    assert "SEARXNG_URL" in res.output


def test_sandbox_client_is_lazy():
    from sandbox.sandbox import daytona, SandboxNotConfiguredError
    if daytona.configured:
        pytest.skip("Daytona key present in environment")
    with pytest.raises(SandboxNotConfiguredError):
        daytona.create
