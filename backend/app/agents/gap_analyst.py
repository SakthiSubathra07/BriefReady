import json
import re
from pathlib import Path

from pydantic import Field

from app.agents.extractor import Text
from app.config import settings
from app.schemas.project import Contract, Priority
from app.services.llm_client import generate

ROOT = Path(__file__).parents[1]
PROMPT = (ROOT / "prompts/gap_analyst.txt").read_text(encoding="utf8")
CHECKLISTS = {
    name: json.loads((ROOT / f"checklists/{name}.json").read_text(encoding="utf8"))
    for name in ("general", "website")
}


class Decision(Contract):
    key: Text
    question: Text
    priority: Priority
    options: list[Text]


class Conflict(Contract):
    first: Text
    second: Text
    reason: Text
    question: Text


class Findings(Contract):
    decisions: list[Decision] = Field(max_length=100)
    conflicts: list[Conflict] = Field(max_length=20)


def checklist(project_type, text, resolved):
    website = re.search(
        r"web\s*site|web design|e-?commerce|landing page|online store",
        project_type + " " + text,
        re.IGNORECASE,
    )
    selling = re.search(
        r"order\w* online|online order|order products online|online store|e-?commerce|sell\w* online|shopping cart",
        text,
        re.IGNORECASE,
    )
    if re.search(r"\b(?:no|without|don.t need) online order", text, re.IGNORECASE):
        selling = False
    return {
        k: v
        for k, v in CHECKLISTS["website" if website else "general"].items()
        if k not in resolved and (selling or not v.get("requires"))
    }


async def analyze_gaps(text, project_type, verified, checks, resolved):
    if settings.llm_mode == "demo":
        return Findings(decisions=[], conflicts=[])
    data = {
        "projectType": project_type,
        "requirements": [
            {
                "id": r.id,
                "title": r.title,
                "status": r.status,
                "quotes": [e.quote for e in r.evidence],
            }
            for r in verified
        ],
        "checklist": {k: v["title"] for k, v in checks.items()},
        "resolved": resolved,
    }
    return await generate(PROMPT, text, Findings, context=data)


def options_for(term):
    for pattern, options in [
        (
            "modern|design|style|sleek|visual|premium",
            ["Minimalist", "Premium", "Colourful"],
        ),
        (
            "cheap|affordable|budget|cost|price",
            ["Fixed spending cap", "Flexible range", "Quote by phase"],
        ),
        (
            "soon|asap|date|timeline|deadline|urgent|quick",
            ["Within a week", "Within two weeks", "Within a month"],
        ),
        (
            "simple|easy",
            ["Essential features only", "Guided steps", "Single-screen layout"],
        ),
    ]:
        if re.search(pattern, term, re.IGNORECASE):
            return options
    return [
        "Specify a measurable target",
        "Share a reference example",
        "Leave out of initial scope",
    ]
