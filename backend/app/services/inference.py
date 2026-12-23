"""Transport-neutral tasks. Only the composition root selects live adapters."""

import json
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel


class Failure(Exception):
    def __init__(self, status, code, message, retryable=False):
        super().__init__(message)
        self.status = status
        self.code = code
        self.retryable = retryable


@dataclass(frozen=True)
class Task:
    prompt: str
    payload: str
    schema: type[BaseModel]


class Adapter(Protocol):
    async def complete(self, task: Task, timeout: float) -> str: ...


class Runner(Protocol):
    async def run(self, task: Task) -> BaseModel: ...


current: ContextVar[Runner] = ContextVar("inference")


async def generate[T: BaseModel](
    prompt: str, text: str, schema: type[T], *, context: dict | None = None
) -> T:
    task = Task(
        prompt,
        json.dumps({"client_request": text, **(context or {})}, ensure_ascii=False),
        schema,
    )
    return await current.get().run(task)


def unique(pairs):
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError("Duplicate key")
        data[key] = value
    return data


def validate(task, raw):
    if not isinstance(raw, str) or len(raw) > 262144:
        raise ValueError("Invalid output")
    raw.encode("utf8")
    data = json.loads(raw, object_pairs_hook=unique)
    result = task.schema.model_validate(data)
    result.model_dump_json()  # Reject unpaired surrogate escapes before rendering.
    context = json.loads(task.payload)
    if "corrections" in data:
        keys = [r["id"] for r in data["corrections"]]
        allowed = {r["id"] for r in context["failed"]}
    elif "decisions" in data:
        keys = [r["key"] for r in data["decisions"]]
        allowed = set(context["checklist"]) | {r["id"] for r in context["requirements"]}
    elif "matches" in data:
        allowed = {r["id"] for r in context["requirements"]}
        if any(m["requirementId"] not in allowed for m in data["matches"]):
            raise ValueError("Unknown reply target")
        return result
    else:
        return result
    if len(keys) != len(set(keys)) or not set(keys) <= allowed:
        raise ValueError("Invalid task relationship")
    return result
