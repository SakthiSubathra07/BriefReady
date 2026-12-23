"""Optional HTTPS task transport for a separately authorized inference service."""

import json

import httpx

from app.config import Settings, public_https
from app.services.cloud import Cloudflare, Groq
from app.services.inference import Adapter, Failure, Task


class HostedAdapter:
    def __init__(self, config: Settings):
        self.config = config

    async def complete(self, task: Task, timeout: float) -> str:
        endpoint = self.config.inference_url.get_secret_value()
        key = self.config.llm_api_key.get_secret_value()
        if (
            not public_https(endpoint)
            or not key
            or not key.isascii()
            or not key.isprintable()
            or key.strip() != key
        ):
            raise Failure(
                503,
                "configuration",
                "Intelligent analysis is unavailable. Continue manually.",
            )
        payload = {
            "task": task.schema.__name__,
            "instructions": task.prompt,
            "input": json.loads(task.payload),
            "schema": task.schema.model_json_schema(),
        }
        try:
            async with (
                httpx.AsyncClient(
                    trust_env=False, follow_redirects=False, timeout=timeout
                ) as client,
                client.stream(
                    "POST",
                    endpoint,
                    json=payload,
                    headers={
                        "Authorization": f"Bearer {key}",
                        "Accept": "application/json",
                    },
                ) as response,
            ):
                if response.status_code == 429:
                    raise Failure(
                        429, "rate_limit", "Analysis is busy. Try again later.", True
                    )
                if not response.is_success:
                    raise Failure(
                        502,
                        "provider",
                        "The inference service could not complete the task.",
                        response.status_code >= 500,
                    )
                if (
                    response.headers.get("content-type", "")
                    .split(";")[0]
                    .strip()
                    .lower()
                    != "application/json"
                ):
                    raise Failure(
                        502, "invalid_output", "Expected a JSON result.", True
                    )
                body = bytearray()
                async for chunk in response.aiter_bytes():
                    if len(body) + len(chunk) > 1048576:
                        raise Failure(
                            502, "invalid_output", "Inference response too large.", True
                        )
                    body.extend(chunk)
                raw = body.decode("utf8")

                # Fail closed if a service echoes its configuration into JSON strings.
                def guard(value):
                    if isinstance(value, str):
                        if key in value or endpoint in value:
                            raise Failure(
                                502, "invalid_output", "Unsafe inference response."
                            )
                    elif isinstance(value, list):
                        for member in value:
                            guard(member)
                    elif isinstance(value, dict):
                        for member in value.values():
                            guard(member)

                guard(json.loads(raw))
                return raw
        except httpx.TimeoutException:
            raise Failure(
                504, "timeout", "Analysis timed out. Try again.", True
            ) from None
        except httpx.HTTPError:
            raise Failure(
                503,
                "network",
                "Inference unavailable. Continue manually or retry.",
                True,
            ) from None


def configured_adapters(config: Settings) -> tuple[Adapter, ...]:
    if config.llm_provider == "cloud":
        providers = {"groq": Groq, "cloudflare": Cloudflare}
        return tuple(
            providers[name](config)
            for name in (
                config.inference_primary_provider,
                config.inference_fallback_provider,
            )
        )
    if config.llm_provider == "hosted":
        return (HostedAdapter(config),)
    if config.app_env == "development" and config.llm_provider == "ollama":
        from app.services.llm_client import LocalAdapter

        return (LocalAdapter(),)
    return ()
