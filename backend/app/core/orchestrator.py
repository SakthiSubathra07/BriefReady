import asyncio
import re
from enum import Enum, auto
from uuid import uuid4

from app.agents.extractor import extract, repair_quotes
from app.agents.gap_analyst import (
    Conflict,
    Findings,
    analyze_gaps,
    checklist,
    options_for,
)
from app.config import settings
from app.core.pages import page_conflict
from app.core.state_validator import validate_state
from app.core.verifier import verify_evidence
from app.schemas.project import Analysis, Project, Question, Requirement, Source
from app.services.llm_client import Failure


class Stage(Enum):
    EXTRACTION = auto()
    VERIFICATION = auto()
    REPAIR = auto()
    GAPS = auto()
    CONFLICTS = auto()
    VALIDATION = auto()


def normalize(s):
    return re.sub(r"\W+", " ", s.casefold()).strip()


def options(decision, term):
    if decision:
        choices = list(
            {normalize(x): x.strip() for x in decision.options if normalize(x)}.values()
        )
        if len(choices) >= 3:
            return choices[:3]
    return options_for(term)


class Pipeline:
    def __init__(self, text, resolved=None):
        self.source = Source(id="S1", type="request", text=text)
        self.resolved = resolved or {}
        self.items = []
        self.questions = {}
        self.warnings = []
        self.stage = Stage.EXTRACTION
        self.conflicted = set()

    def add(self, **fields):
        item = Requirement(
            id=f"R{len(self.items) + 1:02}",
            origin="request",
            reviewStatus="pending",
            suggestedOptions=[],
            **fields,
        )
        self.items.append(item)
        return item

    def ask(self, item, text, priority):
        key = normalize(text)
        if key in self.questions:
            q = self.questions[key]
            if item.id not in q.requirementIds:
                q.requirementIds.append(item.id)
            if ["high", "medium", "low"].index(priority) < [
                "high",
                "medium",
                "low",
            ].index(q.priority):
                q.priority = priority
            return
        self.questions[key] = Question(
            id=f"Q{len(self.questions) + 1:02}",
            requirementIds=[item.id],
            text=text,
            priority=priority,
            status="open",
            suggestedOptions=item.suggestedOptions,
        )

    async def verify(self, claims):
        self.stage = Stage.VERIFICATION
        pending = {}
        for claim in claims:
            result = verify_evidence(self.source, claim.quote)
            item = self.add(
                **claim.model_dump(exclude={"quote"}), evidence=[result.evidence]
            )
            if item.category == "conflict":
                item.category = "statement"
                item.status = "unclear"
            if result.error:
                pending[item.id] = (item, result.error)
        for _ in range(2):
            if not pending or settings.llm_mode != "live":
                break
            self.stage = Stage.REPAIR
            try:
                async with asyncio.timeout_at(self.deadline):
                    fixes = await repair_quotes(self.source.text, pending)
            except (Failure, TimeoutError):
                self.warnings.append(
                    "Quote correction unavailable. Check flagged items."
                )
                break
            for key, quote in fixes.items():
                if key not in pending:
                    continue
                item, _ = pending[key]
                result = verify_evidence(self.source, quote)
                if result.error:
                    pending[key] = (item, result.error)
                else:
                    item.evidence = [result.evidence]
                    del pending[key]
        for item, error in pending.values():
            item.status = "unclear"
            item.reason = f"{error}. Check this interpretation manually."
            self.warnings.append(f"{item.id} needs manual review.")

    def ensure_vague_terms(self):
        # Keep separate decisions when the extractor bundles style, price and timing.
        terms = {
            "modern": ("design", "Modern design", "No visual reference is specified."),
            "cheap": ("budget", "Cheap", "The price limit is unspecified."),
            "affordable": ("budget", "Affordable", "The price limit is unspecified."),
            "asap": ("deadline", "Deadline", "An exact date is needed."),
        }
        for word, (category, title, reason) in terms.items():
            match = re.search(r"\b" + word + r"\b", self.source.text, re.IGNORECASE)
            if not match or re.search(
                r"\b(?:not|avoid|never)\s+$",
                self.source.text[: match.start()],
                re.IGNORECASE,
            ):
                continue
            quote = match[0]
            existing = next(
                (
                    r
                    for r in self.items
                    if r.evidence[0].quote.strip().casefold() == word
                    or (r.status == "unclear" and (r.value or "").casefold() == word)
                ),
                None,
            )
            if existing:
                if existing.status == "confirmed":
                    existing.status = "unclear"
                    existing.reason = reason
                continue
            if any(
                r.status == "unclear"
                and word in r.evidence[0].quote.casefold()
                and r.category.lower() == category
                for r in self.items
            ):
                continue
            result = verify_evidence(self.source, quote)
            self.add(
                category=category,
                title=title,
                status="unclear",
                value=quote,
                reason=result.error or reason,
                evidence=[result.evidence],
            )

    def conflicts(self, findings):
        self.stage = Stage.CONFLICTS
        mismatch = page_conflict(self.source.text)
        pairs = set()
        conflicts = []
        if mismatch:
            a, b, reason, question = mismatch
            conflicts.append(
                Conflict(first=a, second=b, reason=reason, question=question)
            )
        for c in findings.conflicts:
            if mismatch and re.search(
                "page", c.reason + " " + c.question, re.IGNORECASE
            ):
                continue
            conflicts.append(c)
        for c in conflicts:
            evidence = [
                verify_evidence(self.source, q).evidence for q in (c.first, c.second)
            ]
            pair = frozenset((e.start, e.end) for e in evidence)
            if len(pair) != 2 or not all(e.verified for e in evidence):
                self.warnings.append(
                    "A possible conflict lacked two distinct verified quotes. Check the original."
                )
                continue
            if pair in pairs:
                continue
            pairs.add(pair)
            related = []
            for r in self.items:
                if (
                    r.status == "confirmed"
                    and r.evidence
                    and any(
                        e.quote.casefold() in r.evidence[0].quote.casefold()
                        or (not mismatch and r.evidence[0].quote in e.quote)
                        for e in evidence
                    )
                ):
                    r.status = "unclear"
                    related.append(r)
                    self.conflicted.add(r.id)
                    r.reason = (
                        "Part of a conflicting request. Confirm the intended scope."
                    )
            item = self.add(
                category="conflict",
                title="Page count conflict"
                if mismatch and c == conflicts[0]
                else "Conflicting statements",
                status="unclear",
                reason=c.reason,
                value=None,
                evidence=evidence,
            )
            item.suggestedOptions = [
                "Use the first statement",
                "Use the second statement",
                "Revise both",
            ]
            self.ask(item, c.question, "high")
            for affected in related:
                affected.suggestedOptions = [
                    "Keep as requested",
                    "Adjust scope",
                    "Remove from scope",
                ]
                self.ask(affected, c.question, "high")

    def decisions(self, checks, findings):
        suggestions = {d.key: d for d in findings.decisions}
        for r in self.items:
            if (
                r.status != "unclear"
                or r.category == "conflict"
                or r.id in self.conflicted
                or r.id in self.resolved
            ):
                continue
            d = suggestions.get(r.id)
            term = r.title + " " + r.category + " " + (r.value or "")
            r.suggestedOptions = options(d, term)
            priority = (
                "high"
                if re.search(
                    "cost|budget|timeline|deadline|asap|price", term, re.IGNORECASE
                )
                else "medium"
            )
            self.ask(
                r,
                d.question if d else f"What specifically should “{r.title}” mean?",
                d.priority if d else priority,
            )
        if not self.items:
            return
        for key, check in checks.items():
            if any(
                re.search(
                    check["pattern"],
                    r.category + " " + r.title + " " + (r.value or ""),
                    re.IGNORECASE,
                )
                for r in self.items
                if r.evidence and all(e.verified for e in r.evidence)
            ):
                continue
            d = suggestions.get(key)

            item = self.add(
                category=key,
                title=check["title"],
                status="missing",
                value=None,
                evidence=[],
                reason="No explicit decision was identified in the request.",
            )
            self.ask(
                item,
                d.question if d else check["question"],
                d.priority if d else check["priority"],
            )

    async def run(self):
        text = self.source.text
        self.deadline = asyncio.get_running_loop().time() + 295
        result = await extract(text)
        await self.verify(result.requirements)
        self.ensure_vague_terms()
        self.stage = Stage.GAPS
        checks = checklist(result.projectType, text, self.resolved)
        verified = [r for r in self.items if r.evidence[0].verified]
        try:
            async with asyncio.timeout_at(self.deadline):
                findings = await analyze_gaps(
                    text, result.projectType, verified, checks, self.resolved
                )
        except (Failure, TimeoutError):
            self.warnings.append(
                "AI gap analysis unavailable. Showing checklist suggestions only."
            )
            findings = Findings(decisions=[], conflicts=[])
        self.conflicts(findings)
        self.decisions(checks, findings)
        self.stage = Stage.VALIDATION
        questions = sorted(
            self.questions.values(),
            key=lambda q: ["high", "medium", "low"].index(q.priority),
        )
        project = Project(
            projectId=str(uuid4()),
            revision=0,
            projectType=result.projectType,
            sources=[self.source],
            requirements=self.items,
            questions=questions,
            pendingUpdates=[],
            changeLog=[],
            warnings=self.warnings,
        )
        return Analysis(project=validate_state(project), warnings=self.warnings)


async def analyze_request(text):
    if not text.strip():
        raise Failure(422, "empty", "Enter a client request.")
    if len(text) > settings.max_request_length:
        raise Failure(
            413,
            "too_long",
            f"Limit your request to {settings.max_request_length} characters.",
        )
    try:
        async with asyncio.timeout(300):
            return await Pipeline(text).run()
    except TimeoutError:
        raise Failure(
            504, "timeout", "Analysis timed out. Try a shorter request.", True
        ) from None
