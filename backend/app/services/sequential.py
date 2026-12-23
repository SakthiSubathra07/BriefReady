"""One instance per request. No global results, credentials or project data."""

import asyncio
from collections import Counter
from time import perf_counter

from app.services.inference import Adapter, Failure, Task, validate


class Sequential:
    def __init__(self, adapters: tuple[Adapter, ...], cap: float, budget: float = 290):
        self.adapters = adapters
        self.deadline = perf_counter() + budget
        self.cap = cap
        self.metrics = Counter()
        self.stopped = None

    async def run(self, task: Task):
        if self.stopped:
            raise self.stopped
        error = Failure(
            503, "unavailable", "Intelligent analysis is unavailable.", True
        )
        for i, adapter in enumerate(self.adapters):
            remaining = self.deadline - perf_counter()
            if remaining <= 0 or self.metrics["attempts"] >= 12:
                raise Failure(504, "timeout", "Analysis budget exhausted.", True)
            timeout = min(self.cap, remaining / (len(self.adapters) - i))
            self.metrics["attempts"] += 1
            if i:
                self.metrics["fallback_attempts"] += 1
            start = perf_counter()
            try:
                async with asyncio.timeout(timeout):
                    raw = await adapter.complete(task, timeout)
                result = validate(task, raw)
                self.metrics["validated"] += 1
                if i:
                    self.metrics["recovered"] += 1
                return result
            except (ValueError, TypeError, RecursionError):
                self.metrics["invalid"] += 1
                error = Failure(
                    502, "invalid_output", "Invalid model response. Try again.", True
                )
            except TimeoutError:
                error = Failure(504, "timeout", "Model timed out. Try again.", True)
            except ConnectionError:
                error = Failure(
                    503, "network", "Inference unavailable. Try again.", True
                )
            except Failure as exc:
                error = exc
            except Exception:  # noqa: BLE001 - contain adapter errors, never retry unknown failures.
                error = Failure(
                    502,
                    "adapter",
                    "Intelligent analysis failed. Review your existing work.",
                )
            finally:
                self.metrics[task.schema.__name__ + "_seconds"] += (
                    perf_counter() - start
                )
            self.metrics["failed"] += 1
            # Only explicitly classified cloud throttling authorizes a switch.
            if error.retryable and error.status == 429 and error.code == "cloud_quota":
                continue
            if (
                not error.retryable
                or error.status in (401, 403, 429)
                or error.code
                not in {"invalid_output", "network", "timeout", "provider"}
            ):
                self.stopped = error
                raise error
        if error.code == "cloud_quota":
            error = Failure(
                429, "rate_limit", "Analysis is busy. Try again later.", True
            )
        raise error
