import re
from pathlib import Path
from typing import Literal

from pydantic import Field

from app.agents.extractor import Text
from app.config import settings
from app.schemas.project import Contract
from app.services.inference import generate

PROMPT = (Path(__file__).parents[1] / "prompts/reply_matcher.txt").read_text(
    encoding="utf8"
)
LABEL = re.compile(
    r"^\s*(?:\d+[.)]\s*)?\[?(Q\d+)\]?(?:\s*[:.)-]\s*|\s+|$)", re.IGNORECASE
)
UNCERTAIN = re.compile(
    r"\b(?:maybe|possibly|unsure|tbd|asap|not sure|either|or|not yet|probably|undecided|depends|not decided)\b|\?",
    re.IGNORECASE,
)


class Match(Contract):
    requirementId: Text
    quote: Text
    status: Literal["confirmed", "unclear"]
    reason: Text


class Matches(Contract):
    matches: list[Match] = Field(max_length=100)
    unmatched: list[str]


def lines(project, text):
    # Plain numbers refer to the current displayed order. Explicit IDs survive filtering.
    active = {
        r.id
        for r in project.requirements
        if r.reviewStatus != "rejected"
        and not (r.status == "confirmed" and r.reviewStatus == "accepted")
    }
    visible = [
        q.id
        for q in sorted(
            project.questions, key=lambda q: ["high", "medium", "low"].index(q.priority)
        )
        if q.status == "open" and active.intersection(q.requirementIds)
    ]
    for raw in text.splitlines():
        if not raw.strip():
            continue
        label = LABEL.match(raw)
        ordinal = re.match(r"^\s*(\d{1,3})[.):]\s+", raw)
        if label:
            yield label[1].upper(), raw[label.end() :].strip(), raw
        elif ordinal:
            n = int(ordinal[1])
            yield (
                visible[n - 1] if 0 < n <= len(visible) else "unknown",
                raw[ordinal.end() :].strip(),
                raw,
            )
        else:
            yield None, raw.strip(), raw


async def match_reply(project, text):
    links = {q.id: q for q in project.questions}
    if settings.llm_mode == "demo":
        # Explicit offline mode handles numbered answers only.
        result = Matches(matches=[], unmatched=[])
        for key, answer, raw in lines(project, text):
            q = links.get(key)
            if not q or len(q.requirementIds) != 1 or not answer:
                result.unmatched.append(raw)
                continue
            result.matches.append(
                Match(
                    requirementId=q.requirementIds[0],
                    quote=raw,
                    status="unclear" if UNCERTAIN.search(answer) else "confirmed",
                    reason="Offline demo matched the question number. Check the answer before approval.",
                )
            )
        return result
    context = {
        "projectType": project.projectType,
        "originalRequest": project.sources[0].text,
        "questions": [
            {
                "id": q.id,
                "text": q.text,
                "requirementIds": q.requirementIds,
                "status": q.status,
            }
            for q in project.questions
        ],
        "requirements": [
            {
                "id": r.id,
                "title": r.title,
                "value": r.value,
                "status": r.status,
                "reviewStatus": r.reviewStatus,
                "quotes": [e.quote for e in r.evidence if e.verified],
            }
            for r in project.requirements
            if r.reviewStatus != "rejected"
        ],
        "numberedAnswers": [
            {"questionId": k, "answer": a} for k, a, _ in lines(project, text) if k
        ],
    }
    return await generate(PROMPT, text, Matches, context=context)


def incomplete(item, answer):
    if UNCERTAIN.search(answer) or item.category == "conflict":
        return True
    key = item.category.lower()
    if key == "content":
        visuals = re.search(r"photos?|pictures?|images?", answer, re.IGNORECASE)
        writing = re.search(r"copy|text|descriptions?|writing", answer, re.IGNORECASE)
        if item.origin == "reply" and item.status == "unclear":
            prior = item.value or ""
            if visuals and re.search(
                r"copy|text|descriptions?|writing", prior, re.IGNORECASE
            ):
                return False
            if writing and re.search(
                r"photos?|pictures?|images?", prior, re.IGNORECASE
            ):
                return False
        return bool(visuals) != bool(writing)
    return bool(
        key in {"budget", "deadline", "timeline"}
        and re.fullmatch(
            r"(yes|no|ok|soon|cheap|affordable)[.!]?", answer, re.IGNORECASE
        )
    )
