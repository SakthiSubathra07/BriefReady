import asyncio
import json

import httpx
import pytest

from app import personalize
from app.config import Settings
from app.services.cloud import Cloudflare, Groq
from app.services.inference import current
from app.services.sequential import Sequential


def test_ai_draft_is_shaped_for_the_form(monkeypatch):
    class Fake:
        async def run(self, task):
            return task.schema(
                questions=[{"label": f"Question {i}?"} for i in range(5)],
                concepts=[
                    {"style": s, "headline": "Fresh cakes", "sections": ["a", "b", "c"]}
                    for s in ("Editorial", "Catalogue", "Studio")
                ],
            )

    monkeypatch.setattr(personalize.settings, "llm_mode", "live")
    token = current.set(Fake())
    try:
        pack = asyncio.run(personalize.draft("Bakery", "I sell cakes."))
    finally:
        current.reset(token)
    assert pack["source"] == "ai"
    assert len({q["id"] for q in pack["questions"]}) == 5
    assert set(pack["concepts"]) == {"Editorial", "Catalogue", "Studio"}


def test_draft_runs_through_groq_then_cloudflare(monkeypatch):
    raw = json.dumps(
        {
            "questions": [{"label": f"Question {i}?", "options": []} for i in range(5)],
            "concepts": [
                {"style": s, "headline": "Fresh cakes", "sections": ["a", "b", "c"]}
                for s in ("Editorial", "Catalogue", "Studio")
            ],
        }
    )
    hosts = []

    def handle(req):
        hosts.append(req.url.host)
        if req.url.host == "api.groq.com":
            return httpx.Response(503)
        choice = {"message": {"content": raw}, "finish_reason": "stop"}
        body = {"choices": [choice]}
        if "/ai/v1/" not in req.url.path:
            body = {"success": True, "result": body}
        return httpx.Response(200, json=body)

    config = Settings(
        _env_file=None,
        llm_provider="cloud",
        groq_api_key="synthetic-primary",
        cloudflare_api_token="synthetic-secondary",
        cloudflare_account_id="abcdef12" * 4,
    )
    adapters = tuple(c(config, httpx.MockTransport(handle)) for c in (Groq, Cloudflare))
    monkeypatch.setattr(personalize.settings, "llm_mode", "live")
    token = current.set(Sequential(adapters, 20, 60))
    try:
        pack = asyncio.run(personalize.draft("Bakery", "I sell cakes."))
    finally:
        current.reset(token)
    assert pack["source"] == "ai"
    assert hosts == ["api.groq.com", "api.cloudflare.com"]


@pytest.mark.parametrize("groq_status, expected", [(200, ["groq"]), (503, ["groq", "cloudflare"])])
def test_draft_through_cloud_adapters(monkeypatch, groq_status, expected):
    """Mocked HTTP: the real Groq and Cloudflare adapters and failover runner."""
    seen = []
    pack = {
        "questions": [{"label": f"Question {i}?", "options": []} for i in range(8)],
        "concepts": [
            {"style": s, "headline": "Fresh cakes", "sections": ["a", "b", "c"]}
            for s in ("Editorial", "Catalogue", "Studio")
        ],
    }

    def reply(request):
        name = "groq" if "groq" in request.url.host else "cloudflare"
        seen.append(name)
        if name == "groq" and groq_status != 200:
            return httpx.Response(groq_status)
        message = {"content": json.dumps(pack)}
        return httpx.Response(200, json={"choices": [{"message": message, "finish_reason": "stop"}]})

    config = Settings(
        _env_file=None,
        llm_mode="live",
        groq_api_key="test-groq",
        cloudflare_api_token="test-cf",
        cloudflare_account_id="a" * 32,
    )
    transport = httpx.MockTransport(reply)
    runner = Sequential([Groq(config, transport), Cloudflare(config, transport)], 20, 60)
    monkeypatch.setattr(personalize.settings, "llm_mode", "live")
    token = current.set(runner)
    try:
        result = asyncio.run(personalize.draft("Bakery", "I sell cakes."))
    finally:
        current.reset(token)
    assert result["source"] == "ai"
    assert len(result["questions"]) == 8
    assert seen == expected
