from app.config import settings
from app.core.claim_guard import ambiguous_answer, suspicious
from app.core.verifier import instruction_overlap, verify_evidence
from app.schemas.project import Project


def validate_state(project: Project) -> Project:
    sources = {s.id: s for s in project.sources}
    for item in project.requirements:
        item.evidence = [
            verify_evidence(sources[e.sourceId], e.quote).evidence
            for e in item.evidence
        ]
        if item.status == "confirmed" and (
            not item.evidence or not all(e.verified for e in item.evidence)
        ):
            raise ValueError("Unsupported confirmation")
    return Project.model_validate(project.model_dump())


def snapshot(project: Project) -> Project:
    from app.services.inference import Failure

    if (
        not project.sources
        or project.sources[0].type != "request"
        or not project.projectId.strip()
        or any(not s.text.strip() for s in project.sources)
    ):
        raise Failure(
            422, "invalid_project", "Provide the original project and source text."
        )
    if any(len(s.text) > settings.max_request_length for s in project.sources):
        raise Failure(413, "too_long", "A source exceeds the request length limit.")
    if (
        len(project.requirements) > 500
        or len(project.questions) > 500
        or any(len(r.evidence) > 100 for r in project.requirements)
    ):
        raise Failure(
            413,
            "snapshot_limit",
            "Project is too large. Copy the current draft before resetting.",
        )
    copy = project.model_copy(deep=True)
    sources = {s.id: s for s in copy.sources}
    for r in copy.requirements:
        if not r.title.strip():
            raise Failure(422, "invalid_requirement", "Provide a requirement title.")
        if r.status == "confirmed" and (
            r.category == "conflict"
            or r.origin == "manual"
            or r.reviewStatus == "edited"
            or any(sources[e.sourceId].type != r.origin for e in r.evidence)
            or not r.evidence
            or not all(
                verify_evidence(sources[e.sourceId], e.quote).evidence.verified
                for e in r.evidence
            )
        ):
            r.status = "unclear"
            r.reason = (
                "Check the original request before treating this as client-confirmed."
            )
    checked = validate_state(copy)
    conflicts = [
        e
        for r in checked.requirements
        if r.category == "conflict"
        for e in r.evidence
        if e.verified
    ]
    for r in checked.requirements:
        if r.status != "confirmed":
            continue
        if any(
            suspicious(r, sources[e.sourceId], e)
            or instruction_overlap(sources[e.sourceId], e)
            or any(
                e.sourceId == c.sourceId and c.start < e.end and c.end > e.start
                for c in conflicts
            )
            for e in r.evidence
        ):
            r.status = "unclear"
            r.reason = (
                "Evidence overlaps a conflict or model instruction. Review manually."
            )
    return checked


def validate_batch(project, body):
    from app.agents.reply_matcher import incomplete, lines
    from app.services.inference import Failure

    def invalid(message):
        raise Failure(422, "invalid_proposal", message)

    if project.revision != body.baseRevision or any(
        u.baseRevision != project.revision for u in body.proposals
    ):
        raise Failure(
            409, "stale_revision", "This project has changed. Match the reply again."
        )
    ids = {u.id for u in body.proposals}
    if (
        len(ids) != len(body.proposals)
        or len(set(body.approvedIds)) != len(body.approvedIds)
        or not set(body.approvedIds) <= ids
    ):
        invalid("Unknown or duplicate proposal IDs.")
    if project.pendingUpdates != body.proposals:
        invalid("Use the complete pending proposal batch.")
    source = project.sources[-1]
    if source.type != "reply" or any(
        c.id in ids or any(e.sourceId == source.id for e in c.evidence)
        for c in project.changeLog
    ):
        invalid("This reply cannot be applied again.")
    questions = {q.id: q for q in project.questions}
    requirements = {r.id: r for r in project.requirements}
    touched = set()
    for u in body.proposals:
        r = requirements.get(u.requirementId)
        q = questions.get(u.questionId)
        if (
            not q
            or not r
            or r.id not in q.requirementIds
            or r.reviewStatus == "rejected"
            or r.id in touched
            or r.value != u.previousValue
        ):
            invalid("Invalid question or requirement relationship.")
        touched.add(r.id)
        if (
            len(u.evidence) != 1
            or u.evidence[0].sourceId != source.id
            or u.proposedStatus == "missing"
        ):
            invalid("Use evidence from the latest reply.")
        e = verify_evidence(source, u.evidence[0].quote).evidence
        if (
            not e.verified
            or instruction_overlap(source, e)
            or e.quote != u.proposedValue
        ):
            invalid("The proposed value must match the verified reply quote.")
        if any(
            k and k != q.id and e.quote in raw
            for k, _, raw in lines(project, source.text)
        ):
            invalid("Answer belongs to another question.")
        if r.status == "confirmed" and u.proposedStatus != "confirmed":
            invalid("An uncertain answer cannot replace a confirmed requirement.")
        if u.proposedStatus == "confirmed" and (
            incomplete(r, e.quote)
            or ambiguous_answer(q, e.quote)
            or suspicious(r.model_copy(update={"value": e.quote}), source, e)
        ):
            invalid("Ambiguous evidence cannot confirm a decision.")
        u.evidence = [e]
