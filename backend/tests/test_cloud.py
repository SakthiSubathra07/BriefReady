"""Run without credentials, outbound connections or a local model."""

import asyncio
import json
import logging
import time
from email.utils import formatdate

import httpx
import pytest
from fastapi.testclient import TestClient

from app.agents.extractor import PROMPT, Extraction
from app.config import Settings, settings
from app.main import app
from app.services.cloud import Cloudflare, Groq, retry_seconds
from app.services.hosted import configured_adapters
from app.services.inference import Failure, Task
from app.services.sequential import Sequential

PRIVATE = "synthetic private business message"
KEY = "synthetic-primary-canary"
TOKEN = "synthetic-secondary-canary"
ACCOUNT = "abcdef12" * 4
CFG = Settings(
    _env_file=None,
    llm_provider="cloud",
    groq_api_key=KEY,
    cloudflare_api_token=TOKEN,
    cloudflare_account_id=ACCOUNT,
)
TASK = Task(PROMPT, json.dumps({"client_request": PRIVATE}), Extraction)
VALID = '{"projectType":"Website","requirements":[]}'


def reply(raw=VALID, **fields):
    return httpx.Response(
        200,
        json={
            "choices": [
                {"message": {"content": raw, **fields}, "finish_reason": "stop"}
            ],
            "usage": {"total_tokens": 15},
        },
    )


def providers(handler):
    return tuple(cls(CFG, httpx.MockTransport(handler)) for cls in (Groq, Cloudflare))


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "kind",
    [
        "ok",
        "badjson",
        "schema",
        "duplicate",
        "empty",
        "timeout",
        "server",
        "rate",
        "json_error",
        "blankbody",
    ],
)
async def test_cloud(kind, caplog):
    trace = []

    def handle(req):
        trace.append(req.url.host)
        data = json.loads(req.content)
        primary = req.url.host == "api.groq.com"
        assert req.headers["authorization"] == "Bearer " + (KEY if primary else TOKEN)
        assert data["model"] == (CFG.groq_model if primary else CFG.cloudflare_model)
        assert data["messages"][1]["content"] == TASK.payload
        assert ("response_format" in data) == primary
        if not primary:
            assert ACCOUNT in str(req.url)
            return reply()
        if kind == "timeout":
            raise httpx.ReadTimeout(PRIVATE)
        if kind == "server":
            return httpx.Response(503, text=KEY)
        if kind == "rate":
            return httpx.Response(429)
        if kind == "blankbody":
            return httpx.Response(200, content=b"")
        if kind == "json_error":
            return httpx.Response(400, json={"error": {"code": "json_validate_failed"}})
        return reply(
            {
                "badjson": "{",
                "schema": "{}",
                "empty": "",
                "duplicate": '{"projectType":"one","projectType":"two","requirements":[]}',
            }.get(kind, VALID)
        )

    with caplog.at_level(logging.INFO):
        result = await Sequential(providers(handle), 1).run(TASK)
    assert result.projectType == "Website"
    assert trace == ["api.groq.com"] + ([] if kind == "ok" else ["api.cloudflare.com"])
    assert "total_tokens" in caplog.text
    for private in [KEY, TOKEN, ACCOUNT, PRIVATE, PROMPT]:
        assert private not in caplog.text + repr(CFG) + CFG.model_dump_json()


@pytest.mark.asyncio
@pytest.mark.parametrize("case", [400, 401, 403, 451, "refusal", "echo", "policy"])
async def test_no_switch(case):
    calls = []

    def handle(req):
        calls.append(req.url.host)
        if case == "refusal":
            return reply(None, refusal="declined")
        if case == "echo":
            return reply(VALID.replace("Website", KEY))
        if case == "policy":
            return httpx.Response(503, text="safety_violation")
        return httpx.Response(case, text=KEY)

    with pytest.raises(Failure) as exc:
        await Sequential(providers(handle), 1).run(TASK)
    assert calls == ["api.groq.com"] and KEY not in str(exc.value)


@pytest.mark.asyncio
async def test_quota_and_recovery():
    calls = []

    def handle(req):
        calls.append(req.url.host)
        if len(calls) == 1:
            return httpx.Response(429, headers={"Retry-After": "120"})
        return reply()

    pair = providers(handle)
    for _ in range(2):
        await Sequential(pair, 1).run(TASK)
    assert pair[0].until > time.monotonic() + 115
    assert calls == ["api.groq.com", "api.cloudflare.com", "api.cloudflare.com"]
    pair[0].until = time.monotonic() - 1
    await Sequential(pair, 1).run(TASK)
    assert calls[-1] == "api.groq.com" and not pair[0].until
    assert retry_seconds(formatdate(time.time() + 100, usegmt=True)) > 95


@pytest.mark.asyncio
async def test_duplicate_and_cancel():
    calls = []

    async def handle(req):
        calls.append(req.url.host)
        await asyncio.sleep(0.03)
        return reply()

    pair = providers(handle)
    a, b = [asyncio.create_task(Sequential(pair, 1).run(TASK)) for _ in range(2)]
    await asyncio.sleep(0.005)
    a.cancel()
    with pytest.raises(asyncio.CancelledError):
        await a
    assert (await b).projectType == "Website"
    assert calls == ["api.groq.com"] and not pair[0].pending


def test_cloud_pipeline(monkeypatch):
    calls = []

    def handle(req):
        calls.append(req.url.host)
        if len(calls) == 1:
            return reply(
                '{"projectType":"Website","requirements":[{"category":"budget","title":"Budget","value":"$500","quote":"$500","reason":"Explicit","status":"confirmed"}]}'
            )
        if len(calls) == 2:
            return httpx.Response(429)
        if len(calls) == 3:
            return reply('{"decisions":[],"conflicts":[]}')
        return reply(
            '{"matches":[{"requirementId":"R01","quote":"$900","status":"confirmed","reason":"New price"}],"unmatched":[]}'
        )

    monkeypatch.setitem(app.state._state, "adapters", providers(handle))
    monkeypatch.setattr(settings, "llm_mode", "live")
    with TestClient(app) as client:
        p = client.post(
            "/api/analyze", json={"client_request": "Website. Budget $500."}
        ).json()["project"]
        assert p["requirements"][0]["evidence"][0]["verified"]
        p = client.post(
            "/api/review",
            json={
                "project": p,
                "reviewActions": [{"type": "accept", "requirementId": "R01"}],
            },
        ).json()
        response = client.post(
            "/api/process-reply", json={"project": p, "replyText": "Change to $900."}
        )
        proposal = response.json()["proposals"][0]
        assert (
            proposal["previousValue"] == "$500" and proposal["proposedValue"] == "$900"
        )
    assert calls == ["api.groq.com"] * 2 + ["api.cloudflare.com"] * 2


def test_both_down(monkeypatch):
    monkeypatch.setitem(
        app.state._state,
        "adapters",
        providers(lambda req: httpx.Response(503, text=TOKEN)),
    )
    monkeypatch.setattr(settings, "llm_mode", "live")
    response = TestClient(app).post("/api/analyze", json={"client_request": PRIVATE})
    assert response.status_code == 502 and response.json()["retryable"]
    assert TOKEN not in response.text and PRIVATE not in response.text


def test_default_cloud():
    cfg = Settings(_env_file=None, llm_provider="cloud")
    assert [type(c) for c in configured_adapters(cfg)] == [Groq, Cloudflare]


@pytest.mark.asyncio
async def test_same_task_timeout_and_cleanup():
    async def wait(req):
        if req.url.host == "api.groq.com":
            await asyncio.sleep(3)
        return reply()

    pair = providers(wait)
    assert (await Sequential(pair, 0.05).run(TASK)).projectType == "Website"
    assert not pair[0].pending and pair[0].until > time.monotonic()


@pytest.mark.asyncio
async def test_daily_limit_and_invalid_backup():
    pair = providers(lambda req: httpx.Response(429, json={"errors": [{"code": 3036}]}))
    with pytest.raises(Failure) as exc:
        await Sequential(pair, 1).run(TASK)
    assert exc.value.code == "rate_limit"
    assert all(adapter.until > time.monotonic() for adapter in pair)
    with pytest.raises(Failure) as exc:
        await Sequential(providers(lambda req: reply("{}")), 1).run(TASK)
    assert exc.value.code == "invalid_output"


@pytest.mark.asyncio
async def test_connect_retry_bounded():
    calls = []

    def handler(req):
        calls.append(req.url.host)
        if req.url.host == "api.groq.com":
            raise httpx.ConnectError(PRIVATE)
        return reply()

    await Sequential(providers(handler), 2).run(TASK)
    assert calls == ["api.groq.com"] * 2 + ["api.cloudflare.com"]


@pytest.mark.asyncio
async def test_concurrency_cap():
    active = peak = 0

    async def handler(req):
        nonlocal active, peak
        active += 1
        peak = max(active, peak)
        await asyncio.sleep(0.01)
        active -= 1
        return reply()

    pair = providers(handler)
    await asyncio.gather(
        *(
            Sequential(pair, 1).run(
                Task(PROMPT, json.dumps({"client_request": str(i)}), Extraction)
            )
            for i in range(8)
        )
    )
    assert peak == CFG.inference_concurrency
