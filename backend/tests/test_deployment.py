"""Production boundary tests. Only in-process and mock transports are used."""

import asyncio
import json
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.agents.extractor import Extraction
from app.config import Settings, load_settings
from app.main import app
from app.services.hosted import HostedAdapter, configured_adapters
from app.services.inference import Failure, Task
from app.services.sequential import Sequential

SITE = "https://brief.example.org"
ENDPOINT = "https://inference.example.org/tasks"
MARKER = "synthetic" + "-private-canary"


def production(**changes):
    options = {
        "app_env": "production",
        "llm_mode": "live",
        "frontend_origin": SITE,
        "llm_provider": "hosted",
        "inference_url": ENDPOINT,
        "llm_api_key": MARKER,
    }
    options.update(changes)
    return Settings(_env_file=None, **options)


@pytest.mark.parametrize(
    "origin",
    [
        "*",
        "http://app.example.org",
        "https://app.example.org/path",
        "https://localhost",
        "https://127.0.0.1",
        "https://user@example.org",
        "https://*.example.org",
        "https://example.org?bad",
        "",
    ],
)
def test_invalid_production_origin(origin):
    with pytest.raises(ValidationError):
        production(frontend_origin=origin)


def test_settings(monkeypatch):
    cfg = production(
        frontend_origin=SITE + "/, https://other.example.org",
        port=10001,
        host="0.0.0.0",
    )
    assert cfg.origins == [SITE, "https://other.example.org"]
    assert cfg.port == 10001 and cfg.host == "0.0.0.0"
    assert configured_adapters(production(llm_provider="ollama")) == ()
    assert isinstance(configured_adapters(cfg)[0], HostedAdapter)
    for private in (MARKER, ENDPOINT):
        assert private not in repr(cfg) + cfg.model_dump_json()
    monkeypatch.setenv("PORT", "70000")
    monkeypatch.setenv("LLM_API_KEY", MARKER)
    with pytest.raises(RuntimeError, match="PORT") as exc:
        load_settings()
    assert MARKER not in str(exc.value)


def run(cfg, handler):
    task = Task(
        "task instructions", json.dumps({"client_request": "Need a logo"}), Extraction
    )

    async def execute():
        client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
        with patch("app.services.hosted.httpx.AsyncClient", return_value=client):
            return await Sequential(configured_adapters(cfg), 1).run(task)

    return asyncio.run(execute())


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org",
        "https://localhost/api",
        "https://127.0.0.1",
        "https://user@example.org",
        "https://example.org/task?q=abc",
        "",
    ],
)
def test_reject_unsafe_endpoint(url):
    with pytest.raises(Failure) as error:
        run(production(inference_url=url), lambda _: pytest.fail("Unexpected dispatch"))
    assert error.value.code == "configuration"


def test_isolated_task_transport():
    def handler(request):
        data = json.loads(request.content)
        assert str(request.url) == ENDPOINT
        assert request.headers["Authorization"] == "Bearer " + MARKER
        assert MARKER not in request.content.decode()
        assert data["input"] == {"client_request": "Need a logo"}
        assert data["schema"] == Extraction.model_json_schema()
        assert data["task"] == "Extraction"
        return httpx.Response(200, json={"projectType": "Design", "requirements": []})

    assert run(production(), handler).projectType == "Design"


@pytest.mark.parametrize(
    ("status", "code"),
    [
        (302, "provider"),
        (403, "provider"),
        (429, "rate_limit"),
        (503, "provider"),
        (200, "invalid_output"),
    ],
)
def test_remote_errors_are_private(status, code):
    def handler(_):
        return httpx.Response(status, text=MARKER)

    with pytest.raises(Failure) as error:
        run(production(), handler)
    assert error.value.code == code and MARKER not in str(error.value)


def test_hosted_timeout():
    def handler(_):
        raise httpx.ReadTimeout(MARKER)

    with pytest.raises(Failure) as error:
        run(production(), handler)
    assert error.value.status == 504 and MARKER not in str(error.value)


def test_live_without_inference_keeps_manual_routes(monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "llm_mode", "live")
    with patch.object(app, "state") as state:
        state.adapters = ()
        client = TestClient(app)
        health = client.get("/api/health")
        assert health.json() == {"status": "ok", "mode": "live"}
        assert health.headers["cache-control"] == "no-store"
        assert (
            client.post(
                "/api/analyze", json={"client_request": "Need a logo"}
            ).status_code
            == 503
        )
        project = {
            "projectId": "manual",
            "projectType": "Manual project",
            "revision": 0,
            "sources": [{"id": "S1", "type": "request", "text": "Need a logo"}],
            "questions": [],
            "requirements": [],
            "pendingUpdates": [],
            "changeLog": [],
            "warnings": [],
        }
        reviewed = client.post(
            "/api/review",
            json={
                "project": project,
                "reviewActions": [
                    {"type": "add", "title": "Logo", "value": "Ask about size"}
                ],
            },
        ).json()
        draft = client.post("/api/generate-brief", json={"project": reviewed}).json()
        assert "Ask about size" in draft["brief"] and not draft["deliverables"]


@pytest.mark.parametrize("private", [MARKER, ENDPOINT])
def test_configuration_echo_is_blocked(private):
    def handler(_):
        return httpx.Response(200, json={"projectType": private, "requirements": []})

    with pytest.raises(Failure) as error:
        run(production(), handler)
    assert private not in str(error.value) and error.value.code == "invalid_output"
