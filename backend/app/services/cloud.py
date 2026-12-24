"""Cloud transports. State is local to this server worker and its event loop."""

import asyncio
import json
import logging
import math
import random
import re
import time
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime

import httpx

from app.services.inference import Failure, Task, unique, validate

log = logging.getLogger("briefready.metrics")


# HTTPX includes the Cloudflare account in its default INFO URL.
def _omit_cloud_url(record):
    return "api.cloudflare.com/client/v4/accounts/" not in record.getMessage()


logging.getLogger("httpx").addFilter(_omit_cloud_url)


def retry_seconds(value):
    if not value:
        return 0
    try:
        seconds = float(value)
        return seconds if math.isfinite(seconds) and seconds > 0 else 0
    except ValueError:
        try:
            return max(0, parsedate_to_datetime(value).timestamp() - time.time())
        except (ValueError, TypeError, OverflowError, OSError):
            return 0


def invalid():
    return Failure(502, "invalid_output", "Invalid model response. Try again.", True)


def blocked():
    return Failure(422, "refused", "Analysis declined. Continue manually.")


class Cloud:
    def __init__(self, config, transport=None):
        self.config = config
        self.transport = transport
        self.model = getattr(config, self.name + "_model")
        self.slots = asyncio.Semaphore(config.inference_concurrency)
        self.until = 0
        self.probing = False
        self.pending = {}
        self.failures = 0

    def pause(self, seconds=0):
        self.failures = min(6, self.failures + 1)
        delay = self.config.inference_cooldown_seconds * 2 ** (self.failures - 1)
        self.until = max(
            self.until, time.monotonic() + max(seconds, delay * random.uniform(1, 1.2))
        )

    async def complete(self, task: Task, timeout: float) -> str:
        # Only identical, concurrent operations share work. Never cache finished projects.
        entry = self.pending.get(task)
        if entry is None or entry[0].done():
            entry = [asyncio.create_task(self._execute(task, timeout)), 0]
            self.pending[task] = entry
        entry[1] += 1
        try:
            async with asyncio.timeout(timeout):
                return await asyncio.shield(entry[0])
        finally:
            entry[1] -= 1
            if not entry[1]:
                if self.pending.get(task) is entry:
                    del self.pending[task]
                if not entry[0].done():
                    entry[0].cancel()
                await asyncio.gather(entry[0], return_exceptions=True)

    async def _execute(self, task, timeout):
        started = time.monotonic()
        outcome = "cancelled"
        usage = {}
        try:
            async with asyncio.timeout(timeout), self.slots:
                if self.until > time.monotonic() or self.probing:
                    raise Failure(503, "provider", "Service cooling down.", True)
                probe = bool(self.until)
                self.probing = probe
                previous = self.until
                try:
                    raw = await self._request(task, timeout, usage)
                    # Mark the provider healthy only after contract validation.
                    validate(task, raw)
                    if self.until == previous:
                        self.until = self.failures = 0
                    outcome = "ok"
                    return raw
                except asyncio.CancelledError:
                    if time.monotonic() - started >= timeout:
                        self.pause()
                    raise
                except (TimeoutError, httpx.HTTPError):
                    self.pause()
                    raise
                finally:
                    if probe:
                        self.probing = False
        except Failure as exc:
            outcome = exc.code
            raise
        except (httpx.TimeoutException, TimeoutError):
            outcome = "timeout"
            raise Failure(504, "timeout", "Analysis timed out.", True) from None
        except httpx.HTTPError:
            outcome = "network"
            raise Failure(503, "network", "Inference unavailable.", True) from None
        except (
            ValueError,
            TypeError,
            IndexError,
            KeyError,
            RecursionError,
            AttributeError,
        ):
            outcome = "invalid_output"
            raise invalid() from None
        finally:
            log.info(
                "provider=%s model=%s outcome=%s seconds=%.3f usage=%s",
                self.name,
                "[redacted]"
                if contains_secret(self.config, self.model)
                else self.model,
                outcome,
                time.monotonic() - started,
                usage,
            )

    def body(self, task):
        schema = json.dumps(task.schema.model_json_schema(), separators=(",", ":"))
        return {
            "model": self.model,
            "stream": False,
            "messages": [
                {
                    "role": "system",
                    "content": task.prompt
                    + "\nReturn only one JSON object matching this schema. No Markdown.\n"
                    + schema,
                },
                {"role": "user", "content": task.payload},
            ],
            "max_completion_tokens": {
                "Extraction": 4096,
                "Corrections": 1536,
                "Matches": 2048,
            }.get(task.schema.__name__, 3072),
        }

    async def _request(self, task, timeout, usage):
        url, key = self.destination()
        if (
            not key
            or not key.isascii()
            or not key.isprintable()
            or any(c.isspace() for c in key)
        ):
            raise Failure(503, "configuration", "Check backend inference credentials.")
        if (
            contains_secret(self.config, self.model)
            or contains_secret(self.config, task.payload)
            or contains_secret(self.config, task.prompt)
        ):
            raise Failure(422, "invalid_input", "Remove credentials before submitting.")
        async with httpx.AsyncClient(
            transport=self.transport,
            timeout=timeout,
            trust_env=False,
            follow_redirects=False,
        ) as client:
            for attempt in range(2):
                usage["retries"] = attempt
                try:
                    async with client.stream(
                        "POST",
                        url,
                        headers={"Authorization": "Bearer " + key},
                        json=self.body(task),
                    ) as res:
                        body = bytearray()
                        async for chunk in res.aiter_bytes():
                            if len(body) + len(chunk) > 1048576:
                                raise Failure(502, "provider", "Response too large.")
                            body.extend(chunk)
                        return self.parse(res, body, task, usage)
                except httpx.ConnectError:
                    if attempt:
                        raise
                    await asyncio.sleep(random.uniform(0.1, 0.25))
        raise RuntimeError("Retry limit reached")

    def parse(self, res, body, task, usage):
        status = res.status_code
        if status in (401, 403):
            raise Failure(503, "configuration", "Check backend inference access.")
        if (
            status == 451
            or re.search(
                rb"content[_ -]?filter|safety_violation|policy_violation|moderation_blocked",
                body,
                re.IGNORECASE,
            )
            and not res.is_success
        ):
            raise blocked()
        if status == 429 or status >= 500 or status == 408:
            delay = retry_seconds(res.headers.get("retry-after"))
            if (
                self.name == "cloudflare"
                and status == 429
                and re.search(rb'"code"\s*:\s*"?3036\b', body)
            ):
                now = datetime.now(UTC)
                delay = max(
                    delay, 86400 - now.hour * 3600 - now.minute * 60 - now.second
                )
            self.pause(delay)
            if status == 429:
                raise Failure(429, "cloud_quota", "Analysis is busy.", True)
            raise Failure(502, "provider", "Service unavailable.", True)
        if status == 400 and re.search(rb'"code"\s*:\s*"json_validate_failed"', body):
            raise invalid()
        if not res.is_success:
            raise Failure(502, "provider", "Inference request rejected.")
        data = json.loads(body, object_pairs_hook=unique)
        if not isinstance(data, dict):
            raise invalid()
        if data.get("error") or data.get("errors") or data.get("success") is False:
            raise Failure(502, "provider", "Service rejected the operation.")
        for k, v in (data.get("usage") or {}).items():
            if (
                k in ("prompt_tokens", "completion_tokens", "total_tokens")
                and type(v) is int
            ):
                usage[k] = v
        choice = data["choices"][0]
        msg = choice.get("message") or {}
        if msg.get("refusal") or choice.get("finish_reason") in (
            "content_filter",
            "safety",
            "refusal",
        ):
            raise blocked()
        raw = msg.get("content")
        if not isinstance(raw, str) or not raw.strip():
            raise invalid()
        if re.match(
            r"(?i)\s*(?:I (?:can['’]t|cannot|am unable|won['’]t)|I['’]m sorry|sorry[, ])",
            raw,
        ):
            raise blocked()
        if choice.get("finish_reason") == "length":
            raise invalid()
        decoded = json.dumps(
            json.loads(raw, object_pairs_hook=unique), ensure_ascii=False
        )
        if (
            contains_secret(self.config, decoded)
            or json.dumps(task.prompt, ensure_ascii=False)[1:-1] in decoded
        ):
            raise Failure(502, "invalid_output", "Unsafe inference output.")
        return raw


def contains_secret(config, text):
    return any(
        value and value in text
        for value in (
            config.cloudflare_account_id.get_secret_value(),
            config.groq_api_key.get_secret_value(),
            config.cloudflare_api_token.get_secret_value(),
        )
    )


class Groq(Cloud):
    name = "groq"

    def destination(self):
        return (
            "https://api.groq.com/openai/v1/chat/completions",
            self.config.groq_api_key.get_secret_value(),
        )

    def body(self, task):
        return dict(
            super().body(task),
            response_format={"type": "json_object"},
            reasoning_effort="low",
        )


class Cloudflare(Cloud):
    name = "cloudflare"

    def destination(self):
        account = self.config.cloudflare_account_id.get_secret_value()
        if not re.fullmatch("[0-9a-fA-F]{32}", account):
            raise Failure(503, "configuration", "Check Cloudflare account ID.")
        return (
            f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/v1/chat/completions",
            self.config.cloudflare_api_token.get_secret_value(),
        )
