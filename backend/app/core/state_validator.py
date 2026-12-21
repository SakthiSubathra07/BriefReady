from app.core.verifier import verify_evidence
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
    from app.services.llm_client import Failure

    if (
        not project.sources
        or not project.projectId.strip()
        or any(not s.text.strip() for s in project.sources)
    ):
        raise Failure(
            422, "invalid_project", "Provide the original project and source text."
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
    return validate_state(copy)
