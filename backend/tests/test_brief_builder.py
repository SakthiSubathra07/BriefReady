import pytest
from fastapi.testclient import TestClient

from app.agents.extractor import SAMPLE
from app.config import settings
from app.main import app

client = TestClient(app)


@pytest.fixture
def project(monkeypatch):
    monkeypatch.setattr(settings, "llm_mode", "demo")
    return client.post("/api/analyze", json={"client_request": SAMPLE}).json()[
        "project"
    ]


def review(p, *actions):
    return client.post("/api/review", json={"project": p, "reviewActions": actions})


def brief(p):
    result = client.post("/api/generate-brief", json={"project": p})
    assert result.status_code == 200
    return result.json()


def action(kind, id):
    return {"type": kind, "requirementId": id}


def test_review(project):
    p = review(
        project,
        action("accept", "R02"),
        action("accept", "R07"),
        action("reject", "R04"),
    ).json()
    assert p["revision"] == 1 and p["sources"] == project["sources"]
    assert p["requirements"][6]["status"] == "unclear"
    assert p["requirements"][6]["reviewStatus"] == "accepted"
    assert (
        p["requirements"][6]["suggestedOptions"]
        == project["requirements"][6]["suggestedOptions"]
    )
    b = brief(p)
    assert brief(p) == b
    assert b["deliverables"] == ["Homepage"]
    assert "Contact page" not in b["brief"]
    assert "## Timeline\nTo be confirmed" in b["brief"]
    assert any("R07" in q["requirementIds"] for q in b["questions"])
    restored = review(p, action("undo", "R04")).json()
    assert restored["requirements"][3] == project["requirements"][3]


def test_edit_and_add(project):
    p = review(
        project,
        {
            "type": "edit",
            "requirementId": "R02",
            "title": "New landing",
            "value": "New copy",
        },
        {"type": "add", "title": "Photo shoot", "value": "Optional"},
    ).json()
    edited = p["requirements"][1]
    assert edited["origin"] == "manual" and edited["reviewStatus"] == "edited"
    assert edited["evidence"] == project["requirements"][1]["evidence"]
    p = review(
        p, action("accept", edited["id"]), action("accept", p["requirements"][-1]["id"])
    ).json()
    b = brief(p)
    assert not b["deliverables"]
    scope, notes = b["brief"].split("## Freelancer notes")
    assert "New landing" not in scope and "Photo shoot" not in scope
    assert "New landing" in notes and "Photo shoot" in notes


def test_untrusted_flags(project):
    r = project["requirements"][1]
    r["reviewStatus"] = "accepted"
    r["evidence"][0].update(verified=False, start=999)
    assert brief(project)["deliverables"] == ["Homepage"]
    r["evidence"][0].update(verified=True, quote="Never requested")
    assert brief(project)["deliverables"] == []
    assert "## Confirmed scope\nTo be confirmed" in brief(project)["brief"]


def test_rejected_questions(project):
    p = review(project, action("reject", "R07")).json()
    assert not any("R07" in q["requirementIds"] for q in brief(p)["questions"])
    assert p["questions"] == project["questions"]
    assert brief(review(p, action("undo", "R07")).json()) == brief(project)


def test_conflict(project):
    item = project["requirements"][1]
    item.update(category="conflict", reviewStatus="accepted")
    assert not brief(project)["deliverables"]


@pytest.mark.parametrize(
    "bad",
    [
        action("accept", "invalid"),
        action("undo", "R01"),
        action("approve", "R01"),
        {"type": "add", "title": "  ", "value": "x"},
        {**action("accept", "R01"), "status": "confirmed"},
    ],
)
def test_invalid_actions(project, bad):
    response = review(project, bad)
    assert response.status_code == 422 and response.json()["message"]


def test_empty_snapshot(project):
    project["sources"] = []
    assert (
        client.post("/api/generate-brief", json={"project": project}).status_code == 422
    )
