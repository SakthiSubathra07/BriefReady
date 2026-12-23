"""Offline only. No adapters from this module are registered by the application."""

import asyncio
import json
import logging
from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from app.agents.extractor import SAMPLE
from app.config import Settings, settings
from app.main import app
from app.services.inference import Failure

client = TestClient(app)


def extraction(quote="$500", category="budget"):
    return json.dumps(
        {
            "projectType": "General",
            "requirements": [
                {
                    "title": category,
                    "value": quote,
                    "quote": quote,
                    "status": "confirmed",
                    "category": category,
                    "reason": "Explicit",
                }
            ],
        }
    )


valid = extraction()
gaps = '{"decisions":[],"conflicts":[]}'
conflict = json.dumps(
    {
        "decisions": [],
        "conflicts": [
            {
                "first": "$500",
                "second": "$900",
                "reason": "Two amounts",
                "question": "Which amount?",
            }
        ],
    }
)


@pytest.fixture
def simulate(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "live")
    trace = []
    active = False

    class Double:
        def __init__(self, name, script):
            self.name = name
            self.script = script

        async def complete(self, task, timeout):
            nonlocal active
            assert not active and timeout > 0
            active = True
            try:
                trace.append(task.schema.__name__[0] + self.name)
                await asyncio.sleep(0)
                response = self.script.pop(0)
                if isinstance(response, Exception):
                    raise response
                if response == "down":
                    raise ConnectionError()
                if response == "stall":
                    await asyncio.sleep(5)
                return response
            finally:
                active = False

    def configure(*scripts):
        app.state.adapters = tuple(
            Double(name, list(script)) for name, script in zip("ABC", scripts)
        )
        return trace

    original = app.state.adapters
    try:
        yield configure
    finally:
        app.state.adapters = original


def analyze(text="Budget $500."):
    return client.post("/api/analyze", json={"client_request": text})


@pytest.mark.parametrize(
    ("scripts", "order"),
    [
        (([valid, gaps], [], []), "EA FA"),
        (([valid, "down"], [gaps], []), "EA FA FB"),
        ((["down", gaps], ["{"], [valid]), "EA EB EC FA"),
    ],
)
def test_sequence(simulate, scripts, order):
    trace = simulate(*scripts)
    p = analyze().json()["project"]
    assert trace == order.split()
    r = p["requirements"][0]
    assert r["status"] == "confirmed" and r["evidence"][0]["verified"]
    assert r["reviewStatus"] == "pending"


def test_outage(simulate):
    trace = simulate(["down"], ["down"], ["down"])
    result = analyze()
    assert trace == ["EA", "EB", "EC"]
    assert result.status_code == 503 and "project" not in result.json()


def test_preserve_verified_extraction(simulate):
    trace = simulate([valid, "down"], ["down"], ["down"])
    p = analyze().json()["project"]
    assert trace == ["EA", "FA", "FB", "FC"]
    assert p["warnings"] and p["requirements"][0]["evidence"] == [
        {"verified": True, "sourceId": "S1", "start": 7, "end": 11, "quote": "$500"}
    ]


@pytest.mark.parametrize("findings", [gaps, conflict])
def test_conflicting_models_or_omission(simulate, findings):
    simulate([valid, "down"], [findings])
    p = analyze("Budget $500. Budget $900.").json()["project"]
    assert p["requirements"][0]["status"] == "unclear"
    if findings == conflict:
        assert any(r["category"] == "conflict" for r in p["requirements"])


def test_new_model_cannot_apply_change(simulate):
    reply = json.dumps(
        {
            "matches": [
                {
                    "requirementId": "R01",
                    "quote": "$900",
                    "status": "confirmed",
                    "reason": "Changed",
                }
            ],
            "unmatched": [],
        }
    )
    trace = simulate([valid, gaps, "down"], [reply])
    p = analyze().json()["project"]
    p = client.post(
        "/api/review",
        json={
            "project": p,
            "reviewActions": [{"type": "accept", "requirementId": "R01"}],
        },
    ).json()
    result = client.post(
        "/api/process-reply", json={"project": p, "replyText": "Change to $900."}
    ).json()
    assert trace == ["EA", "FA", "MA", "MB"]
    proposal = result["proposals"][0]
    assert proposal["previousValue"] == "$500" and proposal["proposedValue"] == "$900"
    p["sources"].append(result["source"])
    p["pendingUpdates"] = result["proposals"]
    body = {
        "project": p,
        "proposals": p["pendingUpdates"],
        "baseRevision": p["revision"],
        "approvedIds": [],
    }
    rejected = client.post("/api/apply-updates", json=body).json()["project"]
    assert rejected["requirements"] == p["requirements"]
    assert rejected["revision"] == p["revision"]
    tampered = deepcopy(body)
    tampered["approvedIds"] = [proposal["id"]]
    tampered["proposals"][0]["proposedStatus"] = "unclear"
    assert client.post("/api/apply-updates", json=tampered).status_code == 422


@pytest.mark.parametrize(
    "bad",
    [
        "{}",
        '{"projectType":"a","projectType":"b","requirements":[]}',
        valid.replace('"confirmed"', '"guess"'),
        valid.replace('"$500"', "500"),
        valid.replace('"reason":', '"extra":0,"reason":'),
    ],
)
def test_strict_output(simulate, bad):
    simulate([bad])
    assert analyze().json()["code"] == "invalid_output"


@pytest.mark.parametrize("status", [401, 403, 429])
def test_access_or_quota_stops_chain(simulate, status):
    trace = simulate([Failure(status, "provider", "Stopped", True)], [valid])
    assert analyze().status_code == status
    assert trace == ["EA"]


def test_bounded_timeout(simulate, monkeypatch):
    monkeypatch.setattr(settings, "llm_timeout_seconds", 0.05)
    trace = simulate(["stall", gaps], [valid])
    assert analyze().status_code == 200 and trace == ["EA", "EB", "FA"]


@pytest.mark.parametrize(
    ("text", "quote"),
    [
        ("No checkout.", "checkout"),
        ("Budget $5000.", "$500"),
        ("Up to $500.", "$500"),
        ("Only if approved, add checkout.", "checkout"),
    ],
)
def test_guard(simulate, text, quote):
    simulate([extraction(quote), gaps])
    assert analyze(text).json()["project"]["requirements"][0]["status"] == "unclear"


def test_bare_yes_match_and_apply(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "demo")
    p = analyze(SAMPLE).json()["project"]
    p["questions"][0]["text"] = "Should customers pay online or in store?"
    reply = client.post(
        "/api/process-reply", json={"project": p, "replyText": "Q01: Yes"}
    ).json()
    u = reply["proposals"][0]
    assert u["proposedStatus"] == "unclear"
    u["proposedStatus"] = "confirmed"
    p["pendingUpdates"] = [u]
    p["sources"].append(reply["source"])
    assert (
        client.post(
            "/api/apply-updates",
            json={
                "project": p,
                "proposals": [u],
                "approvedIds": [u["id"]],
                "baseRevision": 0,
            },
        ).status_code
        == 422
    )


def test_private_metrics(simulate, caplog):
    secret = "sensitive-fixture"
    cfg = Settings(llm_api_key=secret)
    assert secret not in repr(cfg) and "llm_api_key" not in cfg.model_dump()
    simulate([valid, gaps])
    with caplog.at_level(logging.INFO, logger="briefready.metrics"):
        assert analyze("Budget $500. " + secret).status_code == 200
    assert "attempts" in caplog.text and secret not in caplog.text


def test_unexpected_adapter_error_keeps_progress(simulate):
    trace = simulate([valid, RuntimeError("private output")], [gaps])
    result = analyze()
    assert result.status_code == 200 and "private output" not in result.text
    assert result.json()["project"]["requirements"][0]["evidence"][0]["verified"]
    assert result.json()["warnings"] and trace == ["EA", "FA"]


def test_invalid_decision_links_trigger_only_gap_retry(simulate):
    bad = json.dumps(
        {
            "decisions": [
                {
                    "key": "R999",
                    "priority": "high",
                    "question": "Bad link?",
                    "options": [],
                }
            ],
            "conflicts": [],
        }
    )
    trace = simulate([valid, bad], [gaps])
    result = analyze().json()
    assert trace == ["EA", "FA", "FB"]
    assert (
        not result["warnings"]
        and result["project"]["requirements"][0]["value"] == "$500"
    )


def test_invalid_question_links_block_review(simulate):
    simulate([valid, gaps])
    p = analyze().json()["project"]
    q = p["questions"][0]
    q["requirementIds"] *= 2
    res = client.post(
        "/api/review",
        json={
            "project": p,
            "reviewActions": [{"type": "accept", "requirementId": "R01"}],
        },
    )
    assert res.status_code == 422 and res.json()["code"] == "invalid_input"
