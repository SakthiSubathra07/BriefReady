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
