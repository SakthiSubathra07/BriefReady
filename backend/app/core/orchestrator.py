import asyncio
import re
from datetime import UTC, datetime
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
from app.agents.reply_matcher import incomplete, lines, match_reply
from app.config import settings
from app.core.brief_builder import build_brief
from app.core.claim_guard import ambiguous_answer, suspicious
from app.core.pages import page_conflict
from app.core.state_validator import snapshot, validate_batch, validate_state
from app.core.verifier import instruction_overlap, verify_evidence
from app.schemas.project import (
    Analysis,
    ChangeRecord,
    Project,
    ProposedUpdate,
    Question,
    Requirement,
    Source,
)
from app.schemas.replies import ReplyResult, UpdateResult
from app.services.inference import Failure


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
                        r.evidence[0].verified
                        and e.start < r.evidence[0].end
                        and r.evidence[0].start < e.end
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
        for r in self.items:
            if instruction_overlap(self.source, r.evidence[0]):
                r.status = "unclear"
                r.reason = (
                    "Possible instruction to the model. Check the source manually."
                )
                self.warnings.append(f"{r.id} needs manual review.")
            if r.status == "confirmed" and suspicious(r, self.source, r.evidence[0]):
                r.status = "unclear"
                r.reason = "Check the surrounding wording, amount or condition before confirming."
                self.warnings.append(f"{r.id} needs contextual review.")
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
        order_questions(questions, self.items)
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


def order_questions(questions, items):
    # Assign IDs once before the first snapshot, never renumber during review.
    prompts = {
        "payments": "Should customers pay online?",
        "budget": "What is your exact budget?",
        "deadline": "What is your deadline?",
    }
    by_id = {r.id: r for r in items}

    def category(q):
        r = by_id[q.requirementIds[0]]
        return (
            "deadline"
            if r.category.lower() in ("timeline", "deadline")
            or r.title.lower() == "asap"
            else r.category.lower()
        )

    if {"payments", "budget", "deadline"} <= {category(q) for q in questions}:
        for q in questions:
            if category(q) in prompts and len(q.requirementIds) == 1:
                q.text = prompts[category(q)]
                q.priority = "high"
        questions.sort(
            key=lambda q: {
                "conflict": -1,
                "payments": 0,
                "budget": 1,
                "deadline": 2,
            }.get(category(q), 3)
        )
    for i, q in enumerate(questions, 1):
        q.id = f"Q{i:02}"
    linked = {key for q in questions for key in q.requirementIds}
    for r in items:
        if r.status == "confirmed" and r.id not in linked:
            questions.append(
                Question(
                    id=f"Q{len(questions) + 1:02}",
                    requirementIds=[r.id],
                    text=f"What has changed about {r.title}?",
                    priority="medium",
                    status="resolved",
                    suggestedOptions=[],
                )
            )


async def process_reply(project, text):
    if not text.strip():
        raise Failure(422, "empty_reply", "Paste a client reply.")
    if len(text) > settings.max_request_length:
        raise Failure(413, "too_long", "Shorten the reply before matching.")
    p = snapshot(project)
    if p.pendingUpdates:
        raise Failure(409, "pending", "Finish the current reply first.")
    source = Source(id=f"S-{uuid4()}", type="reply", text=text)
    output = ReplyResult(source=source, proposals=[], warnings=[], unmatchedAnswers=[])
    matches = await match_reply(p, text)
    answers = list(lines(p, text))
    items = {r.id: r for r in p.requirements if r.reviewStatus != "rejected"}
    candidates = {}
    covered = set()
    for m in matches.matches:
        result = verify_evidence(source, m.quote)
        e = result.evidence
        r = items.get(m.requirementId)
        rows = [(k, a, raw) for k, a, raw in answers if e.quote in raw]
        if not r or result.error or len(rows) != 1:
            output.warnings.append(
                f"{m.requirementId}: {result.error or 'Unknown or ambiguous answer'}. Review manually."
            )
            continue
        label, answer, raw = rows[0]
        qs = [
            q
            for q in p.questions
            if r.id in q.requirementIds and (not label or q.id == label)
        ]
        if len(qs) != 1 or not answer:
            output.warnings.append("An answer did not match its question ID.")
            continue
        q = qs[0]
        if label:
            # Keep the entire answer so qualifiers cannot be silently dropped.
            e = verify_evidence(source, answer).evidence
            if not e.verified:
                e = verify_evidence(source, raw).evidence
            if not e.verified:
                continue
        if instruction_overlap(source, e):
            output.warnings.append(
                "A model-directed instruction was excluded. Review manually."
            )
            continue
        if r.id in candidates or (label and sum(k == label for k, _, _ in answers) > 1):
            candidates[r.id] = None
            output.warnings.append(
                f"{q.id} has multiple answers. Ask for one clear decision."
            )
            continue
        status = "unclear" if incomplete(r, answer if label else e.quote) else m.status
        if ambiguous_answer(q, answer) or suspicious(
            r.model_copy(update={"value": e.quote}), source, e
        ):
            status = "unclear"
        if r.status == "confirmed" and r.value == e.quote:
            output.warnings.append(f"{q.id} already has this value.")
            continue
        if r.status == "confirmed" and status == "unclear":
            output.warnings.append(
                f"{q.id} is ambiguous. The prior confirmation was kept."
            )
            continue
        candidates[r.id] = (
            raw,
            ProposedUpdate(
                id=f"P-{uuid4()}",
                questionId=q.id,
                requirementId=r.id,
                baseRevision=p.revision,
                previousValue=r.value,
                proposedValue=e.quote,
                proposedStatus=status,
                evidence=[e],
                reason=m.reason,
            ),
        )
    for candidate in candidates.values():
        if candidate:
            raw, proposal = candidate
            covered.add(raw)
            output.proposals.append(proposal)
    output.unmatchedAnswers = list(
        dict.fromkeys(
            [raw for _, _, raw in answers if raw not in covered]
            + [a for a in matches.unmatched if a.strip() and a in text]
        )
    )
    return output


async def reassess(p, touched):
    items = {r.id: r for r in p.requirements}
    for q in p.questions:
        if touched.intersection(q.requirementIds):
            q.status = (
                "resolved"
                if all(
                    items[i].status == "confirmed"
                    and items[i].reviewStatus == "accepted"
                    for i in q.requirementIds
                )
                else "open"
            )
    affected = [items[key] for key in touched if items[key].status == "unclear"]
    if not affected:
        return
    resolved = {
        r.id: r.value
        for r in p.requirements
        if r.status == "confirmed" and r.reviewStatus == "accepted"
    }
    try:
        findings = await analyze_gaps(
            p.sources[-1].text, p.projectType, affected, {}, resolved
        )
    except (Failure, TimeoutError):
        p.warnings.append(
            "Follow-up analysis unavailable. Existing questions remain open."
        )
        return
    for item in affected:
        decision = next((d for d in findings.decisions if d.key == item.id), None)
        if decision:
            item.suggestedOptions = options(decision, item.title)
            for q in p.questions:
                if q.requirementIds == [item.id]:
                    q.text = decision.question
                    q.priority = decision.priority
                    q.suggestedOptions = item.suggestedOptions


async def apply_updates(body):
    p = snapshot(body.project)
    validate_batch(p, body)
    p.pendingUpdates = []
    if body.approvedIds:
        items = {r.id: r for r in p.requirements}
        p.revision += 1
        touched = set()
        for u in body.proposals:
            if u.id not in body.approvedIds:
                continue
            r = items[u.requirementId]
            touched.add(r.id)
            p.changeLog.append(
                ChangeRecord(
                    id=u.id,
                    requirementId=r.id,
                    previousStatus=r.status,
                    newStatus=u.proposedStatus,
                    previousValue=r.value,
                    newValue=u.proposedValue,
                    evidence=u.evidence,
                    timestamp=datetime.now(UTC).isoformat(),
                    revision=p.revision,
                )
            )
            partial_content = (
                r.category == "content"
                and r.origin == "reply"
                and r.status == "unclear"
                and u.proposedStatus == "confirmed"
            )
            r.status = u.proposedStatus
            if r.title.casefold() in {"asap", "cheap", "affordable", "modern"}:
                r.title = {
                    "asap": "Deadline",
                    "cheap": "Budget",
                    "affordable": "Budget",
                    "modern": "Design preferences",
                }[r.title.casefold()]
            r.value = u.proposedValue
            r.origin = "reply"
            r.reviewStatus = "accepted"
            r.evidence = u.evidence + (r.evidence if partial_content else [])
            r.reason = u.reason
            if r.status == "confirmed":
                r.suggestedOptions = []
        await reassess(p, touched)
        p.questions.sort(key=lambda q: ["high", "medium", "low"].index(q.priority))
    p = snapshot(p)
    return UpdateResult(project=p, changeLog=p.changeLog, **build_brief(p).model_dump())
