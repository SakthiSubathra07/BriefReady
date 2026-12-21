import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.core.state_validator import snapshot
from app.schemas.project import Contract, Project, Question

TEMPLATE = Environment(
    loader=FileSystemLoader(Path(__file__).parents[1] / "templates"),
    undefined=StrictUndefined,
    autoescape=False,
).get_template("project_brief.jinja2")


class BriefResult(Contract):
    brief: str
    deliverables: list[str]
    questions: list[Question]


def line(text):
    return " ".join(text.split())


def describe(r):
    title = line(r.title)
    value = line(r.value or "")
    if r.origin == "request":
        # Verified text takes precedence over unsupported model paraphrases.
        quotes = [line(e.quote) for e in r.evidence]
        # Keep the requested project noun when one quotation bundles vague modifiers.
        for quote in quotes:
            if re.search(r"\b(modern|cheap|affordable|asap)\b", quote, re.IGNORECASE):
                noun = re.search(
                    r"\b(?:e-commerce website|website|mobile app|logo|landing page)\b",
                    quote,
                    re.IGNORECASE,
                )
                if noun:
                    return noun[0]
        if not any(
            title.casefold() in quote.casefold()
            and value.casefold() in quote.casefold()
            for quote in quotes
        ):
            return " / ".join(quotes)
    if r.origin == "reply" and r.category == "content" and len(r.evidence) > 1:
        value = " ".join(line(e.quote) for e in reversed(r.evidence))
    return (
        title
        if not value or title.casefold() == value.casefold()
        else f"{title} — {value}"
    )


def build_brief(project: Project) -> BriefResult:
    project = snapshot(project)
    active = {r.id: r for r in project.requirements if r.reviewStatus != "rejected"}
    agreed = {
        r.id: r
        for r in active.values()
        if r.status == "confirmed"
        and r.reviewStatus == "accepted"
        and r.origin != "manual"
        and r.category != "conflict"
        and r.evidence
        and all(e.verified for e in r.evidence)
    }
    questions = []
    for q in project.questions:
        links = [i for i in q.requirementIds if i in active and i not in agreed]
        if links and q.status == "open":
            questions.append(
                q.model_copy(update={"requirementIds": links, "text": line(q.text)})
            )
    questions.sort(key=lambda q: ["high", "medium", "low"].index(q.priority))

    def matches(pattern):
        return [
            describe(r)
            for r in agreed.values()
            if re.search(pattern, r.category + " " + r.title, re.IGNORECASE)
        ]

    pages = matches(r"\bpages?\b|homepage|deliverables?")
    features = matches(r"feature|functionality|online order|ordering|order products")
    deliverables = list(dict.fromkeys(pages + features))
    sections = {
        "Project title": [line(project.projectType)],
        "Project objective": matches("objective|purpose|goal"),
        "Confirmed scope": [describe(r) for r in agreed.values()],
        "Pages and deliverables": pages,
        "Features": features,
        "Budget": matches("budget|price|cost"),
        "Timeline": matches("timeline|deadline|delivery date"),
        "Client responsibilities": matches(
            r"client (?:will|provides?|responsibilit)|client_responsibilit"
        ),
        "Freelancer responsibilities": matches(
            r"freelancer (?:will|provides?|responsibilit)|freelancer_responsibilit"
        ),
        "Acceptance criteria": matches("acceptance|definition of done"),
        "Freelancer notes and assumptions (not client-confirmed)": [
            describe(r) for r in active.values() if r.origin == "manual"
        ],
        "Outstanding decisions": [
            line(r.title) + " — To be confirmed"
            for r in active.values()
            if r.id not in agreed
        ],
    }
    return BriefResult(
        brief=TEMPLATE.render(
            sections=sections, deliverables=deliverables, questions=questions
        ).strip(),
        deliverables=deliverables,
        questions=questions,
    )
