from copy import deepcopy
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.agents import reply_matcher
from app.agents.extractor import SAMPLE
from app.agents.reply_matcher import Match, Matches
from app.config import settings
from app.main import app
from app.services.llm_client import Failure

client = TestClient(app)
example = "Q01: Yes, online payments are required.\nQ02: My budget is ₹25,000.\nQ03: January 20, 2027."


@pytest.fixture
def p(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "demo")
    return post("analyze", client_request=SAMPLE)["project"]


def post(path, status=200, **body):
    r = client.post("/api/" + path, json=body)
    assert r.status_code == status, r.text
    return r.json()


def match(p, text=example):
    return post("process-reply", project=p, replyText=text)


def batch(p, text=example):
    result = match(p, text)
    project = deepcopy(p)
    updates = result["proposals"]
    project["sources"].append(result["source"])
    project["pendingUpdates"] = updates
    return {
        "project": project,
        "proposals": updates,
        "approvedIds": [u["id"] for u in updates],
        "baseRevision": p["revision"],
    }


def test_rounds(p):
    assert [q["text"] for q in p["questions"][:3]] == [
        "Should customers pay online?",
        "What is your exact budget?",
        "What is your deadline?",
    ]
    b = batch(p)
    assert len(b["proposals"]) == 3
    assert b["project"]["requirements"] == p["requirements"]
    assert "25,000" not in post("generate-brief", project=b["project"])["brief"]
    b["approvedIds"].pop()
    result = post("apply-updates", **b)
    first = result["project"]
    assert first["revision"] == 1 and first["pendingUpdates"] == []
    assert "₹25,000" in result["brief"] and "January 20" not in result["brief"]
    assert any(q["id"] == "Q03" for q in result["questions"])
    assert (
        len(first["changeLog"]) == 2
        and first["changeLog"][1]["previousStatus"] == "missing"
    )
    assert first["sources"][-1]["text"] == example
    post("apply-updates", status=409, **{**b, "project": first})
    second = post("apply-updates", **batch(first, "Q02: Updated budget ₹30,000."))[
        "project"
    ]
    assert second["sources"][:2] == first["sources"]
    assert second["changeLog"][-1]["previousValue"] == "My budget is ₹25,000."
    assert second["revision"] == 2 and second["changeLog"][-1]["timestamp"]
    assert (
        second["changeLog"][-1]["evidence"][0]["sourceId"]
        == second["sources"][-1]["id"]
    )


def test_partial_two_of_five(p):
    p["questions"] = p["questions"][:5]
    b = batch(p, "1. Yes, pay online.\n2. ₹25,000")
    result = post("apply-updates", **b)
    assert [q["id"] for q in result["questions"]] == ["Q03", "Q04", "Q05"]


def test_reject_all(p):
    b = batch(p)
    b["approvedIds"] = []
    updated = post("apply-updates", **b)["project"]
    assert not updated["changeLog"] and updated["requirements"] == p["requirements"]
    assert updated["questions"] == p["questions"]


def test_unicode_evidence(p):
    text = "😀 Hello\nQ02: ₹42,000"
    result = match(p, text)
    e = result["proposals"][0]["evidence"][0]
    assert (
        e["verified"]
        and text.encode("utf-16-le")[2 * e["start"] : 2 * e["end"]].decode("utf-16-le")
        == "₹42,000"
    )
    assert result["unmatchedAnswers"] == ["😀 Hello"]


def test_conflicting_answers(p):
    result = match(p, "Q02: ₹10,000\nQ02: ₹20,000")
    assert result["warnings"] and not result["proposals"]
    b = batch(p, "Q03: Maybe Friday?")
    assert b["proposals"][0]["proposedStatus"] == "unclear"
    assert any(q["id"] == "Q03" for q in post("apply-updates", **b)["questions"])


@pytest.mark.parametrize(
    "bad",
    [
        "duplicate",
        "unknown",
        "twice",
        "question",
        "source",
        "fabricated",
        "changed",
        "stale",
    ],
)
def test_validation(p, bad):
    b = batch(p)
    u = b["proposals"][0]
    if bad == "duplicate":
        b["proposals"].append(u)
    if bad == "unknown":
        b["approvedIds"] = ["absent"]
    if bad == "twice":
        b["approvedIds"].append(u["id"])
    if bad == "question":
        u["questionId"] = "Q02"
    if bad == "source":
        u["evidence"][0]["sourceId"] = "S1"
    if bad == "fabricated":
        u["evidence"][0]["quote"] = u["proposedValue"] = "Invented"
    if bad == "changed":
        u["proposedValue"] = "Free shipping"
    if bad == "stale":
        b["baseRevision"] = 3
    post("apply-updates", status=409 if bad == "stale" else 422, **b)


def test_natural_language_and_hallucination(monkeypatch, p):
    monkeypatch.setattr(settings, "llm_mode", "live")
    items = [
        Match(
            requirementId=q["requirementIds"][0],
            quote=t,
            status="confirmed",
            reason="Answer",
        )
        for q, t in zip(p["questions"][:2], ["invented", "I can spend ₹300."])
    ]
    mock = AsyncMock(return_value=Matches(matches=items, unmatched=[]))
    monkeypatch.setattr(reply_matcher, "generate", mock)
    result = match(p, "I can spend ₹300.")
    assert (
        len(result["proposals"]) == 1 and result["proposals"][0]["questionId"] == "Q02"
    )
    assert result["warnings"]


@pytest.mark.parametrize("code", [429, 504, 502])
def test_error(p, monkeypatch, code):
    monkeypatch.setattr(settings, "llm_mode", "live")
    monkeypatch.setattr(
        reply_matcher,
        "generate",
        AsyncMock(side_effect=Failure(code, "provider", "Try again.", True)),
    )
    assert post("process-reply", project=p, replyText="Hi", status=code)["retryable"]


def test_blank(p):
    post("process-reply", project=p, replyText="  ", status=422)


def test_content_follow_up(p):
    item = next(r for r in p["requirements"] if r["category"] == "content")
    q = next(q for q in p["questions"] if item["id"] in q["requirementIds"])
    first = post("apply-updates", **batch(p, q["id"] + ": I provide photos."))[
        "project"
    ]
    assert (
        next(r for r in first["requirements"] if r["id"] == item["id"])["status"]
        == "unclear"
    )
    second = post("apply-updates", **batch(first, q["id"] + ": You write copy."))
    assert "I provide photos. You write copy." in second["brief"]
    assert all(question["id"] != q["id"] for question in second["questions"])


def test_pending_blocks_unrelated_reviews(p):
    b = batch(p)
    post(
        "review",
        status=409,
        project=b["project"],
        reviewActions=[{"type": "accept", "requirementId": "R02"}],
    )


def test_supplied_offsets_recomputed(p):
    b = batch(p)
    b["proposals"][0]["evidence"][0].update(start=500, end=999, verified=False)
    result = post("apply-updates", **b)
    evidence = result["changeLog"][0]["evidence"][0]
    assert evidence["verified"] and evidence["start"] == 5
