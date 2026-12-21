import asyncio
from unittest.mock import AsyncMock

import pytest

from app.agents.extractor import Claim, Extraction
from app.agents.gap_analyst import Conflict, Decision, Findings
from app.config import settings
from app.core import orchestrator as flow


@pytest.fixture
def run(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "live")
    monkeypatch.setattr(flow, "repair_quotes", AsyncMock(return_value={}))
    monkeypatch.setattr(
        flow,
        "analyze_gaps",
        AsyncMock(return_value=Findings(decisions=[], conflicts=[])),
    )

    def execute(text, quotes, kind="website"):
        claims = [
            Claim(
                category="page" if q == "Home" else q,
                title=q,
                value=q,
                quote=q,
                status="unclear"
                if q in ["modern", "cheap", "ASAP", "affordable"]
                else "confirmed",
                reason="Test",
            )
            for q in quotes
        ]
        monkeypatch.setattr(
            flow,
            "extract",
            AsyncMock(return_value=Extraction(projectType=kind, requirements=claims)),
        )
        return asyncio.run(flow.analyze_request(text)).project

    return execute


def test_retry_exhaustion(run):
    p = run("Home", ["Home", "Stripe"])
    assert flow.repair_quotes.await_count == 2
    assert list(flow.repair_quotes.await_args.args[1]) == ["R02"]
    assert p.requirements[0].status == "confirmed"
    assert (
        p.requirements[1].status == "unclear"
        and not p.requirements[1].evidence[0].verified
    )
    assert len(flow.analyze_gaps.await_args.args[2]) == 1


def test_recovery(run):
    flow.repair_quotes.return_value = {"R01": "menu", "R02": "invented"}
    p = run("menu Home", ["a menu", "Home"])
    assert flow.repair_quotes.await_count == 1
    assert [r.evidence[0].quote for r in p.requirements[:2]] == ["menu", "Home"]


def test_conflict(run):
    p = run(
        "I want a three-page website with Home, About, Products, Gallery and Contact.",
        ["three-page website", "Home"],
    )
    conflict = next(r for r in p.requirements if r.category == "conflict")
    assert [e.quote for e in conflict.evidence] == [
        "three-page",
        "Home, About, Products, Gallery and Contact",
    ]
    assert all(e.verified for e in conflict.evidence) and conflict.status == "unclear"
    assert p.questions[0].priority == "high" and "5" in p.questions[0].text
    assert not any(r.category == "payments" for r in p.requirements)


def test_bakery(run):
    flow.analyze_gaps.return_value = Findings(
        decisions=[
            Decision(
                key="R01",
                options=["Bold", "Flat", "Simple"],
                priority="medium",
                question="Which design?",
            )
        ],
        conflicts=[],
    )
    p = run(
        "I need a modern website for my bakery. It should have a homepage, menu and contact page. I want online ordering. Make it affordable and finish it ASAP.",
        [
            "modern",
            "affordable",
            "ASAP",
            "homepage",
            "menu",
            "contact page",
            "online ordering",
        ],
    )
    assert p.requirements[0].suggestedOptions == ["Bold", "Flat", "Simple"]
    assert all(
        len(r.suggestedOptions) == 3 and r.status == "unclear"
        for r in p.requirements[:3]
    )
    assert {"checkout", "payments", "fulfilment", "hosting"} <= {
        r.category for r in p.requirements if r.status == "missing"
    }
    assert all(
        not r.evidence and r.value is None
        for r in p.requirements
        if r.status == "missing"
    )


def test_partial_general(run):
    flow.analyze_gaps.side_effect = TimeoutError()
    p = run("cheap logo", ["cheap", "logo"], "design")
    assert p.warnings and len(p.requirements[0].suggestedOptions) == 3
    assert not any(
        r.category in {"pages", "hosting", "payments"} for r in p.requirements
    )


def test_false_conflict(run):
    flow.analyze_gaps.return_value = Findings(
        decisions=[],
        conflicts=[
            Conflict(first="Home", second="Fake", question="Which?", reason="Mismatch")
        ],
    )
    p = run("Home", ["Home"])
    assert p.warnings and all(r.category != "conflict" for r in p.requirements)


def test_bundled_terms(run):
    p = run("modern cheap site ASAP", ["site"])
    vague = [r for r in p.requirements if r.status == "unclear"]
    assert {r.value for r in vague} == {"modern", "cheap", "ASAP"}
    assert all(
        len(set(r.suggestedOptions)) == 3 and r.evidence[0].verified for r in vague
    )


def test_unverified_claim_cannot_hide_gap(run):
    p = run("Home", ["Home", "budget"])
    assert any(r.status == "missing" and r.category == "budget" for r in p.requirements)


def test_question_deduplication(run):
    flow.analyze_gaps.return_value = Findings(
        decisions=[
            Decision(key=k, question=q, priority="high", options=[])
            for k, q in [("budget", "How much?"), ("deadline", "How much ?")]
        ],
        conflicts=[],
    )
    p = run("Home", ["Home"])
    assert (
        len(next(q for q in p.questions if q.text == "How much?").requirementIds) == 2
    )
