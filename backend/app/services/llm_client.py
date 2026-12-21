import asyncio
import json
import re

import httpx
import ollama
from pydantic import BaseModel

from app.config import settings


class Failure(Exception):
    def __init__(self, status, code, message, retryable=False):
        super().__init__(message)
        self.status = status
        self.code = code
        self.retryable = retryable


async def generate[T: BaseModel](
    prompt: str, text: str, schema: type[T], *, context: dict | None = None
) -> T:
    model = settings.llm_model
    if (
        settings.llm_provider != "ollama"
        or not re.fullmatch(r"[\w.:-]+", model)
        or "cloud" in model.lower()
    ):
        raise Failure(
            503, "configuration", "Configure a local Ollama model in backend/.env."
        )
    timeout = settings.llm_timeout_seconds
    try:
        async with (
            asyncio.timeout(timeout),
            ollama.AsyncClient(
                host="http://127.0.0.1:11434",
                timeout=timeout,
                trust_env=False,
                follow_redirects=False,
            ) as client,
        ):
            response = await client.chat(
                model=model,
                messages=[
                    {"role": "system", "content": prompt},
                    {
                        "role": "user",
                        "content": json.dumps(
                            {"client_request": text, **(context or {})},
                            ensure_ascii=False,
                        ),
                    },
                ],
                think=False,
                keep_alive="1m",
                format=schema.model_json_schema(),
                options={"temperature": 0, "num_predict": 4096, "num_ctx": 8192},
            )
            return schema.model_validate_json(response.message.content or "")
    except (TimeoutError, httpx.TimeoutException):
        raise Failure(
            504, "timeout", "Model timed out. Try a shorter request.", True
        ) from None
    except ollama.ResponseError as exc:
        if exc.status_code == 429:
            raise Failure(
                429, "rate_limit", "Model is busy. Try again later.", True
            ) from None
        raise Failure(
            502, "provider", "Model request failed. Check the installed model.", True
        ) from None
    except (ConnectionError, httpx.HTTPError):
        raise Failure(
            503,
            "network",
            "Cannot reach Ollama. Start the local service and retry.",
            True,
        ) from None
    except (ValueError, TypeError, KeyError, ollama.RequestError):
        raise Failure(
            502, "invalid_output", "Invalid model response. Try again.", True
        ) from None
