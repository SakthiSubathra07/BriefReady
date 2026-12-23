import asyncio
import re

import httpx
import ollama

from app.config import settings
from app.services.inference import Failure, Task


class LocalAdapter:
    async def complete(self, task: Task, timeout: float) -> str:
        model = settings.llm_model
        if (
            settings.llm_provider != "ollama"
            or not re.fullmatch(r"[\w.:-]+", model)
            or "cloud" in model.lower()
        ):
            raise Failure(
                503, "configuration", "Configure a local Ollama model in backend/.env."
            )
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
                        {"role": "system", "content": task.prompt},
                        {
                            "role": "user",
                            "content": task.payload,
                        },
                    ],
                    think=False,
                    keep_alive="1m",
                    format=task.schema.model_json_schema(),
                    options={"temperature": 0, "num_predict": 4096, "num_ctx": 8192},
                )
                return response.message.content or ""
        except (TimeoutError, httpx.TimeoutException):
            raise Failure(
                504, "timeout", "Model timed out. Try a shorter request.", True
            ) from None
        except ollama.ResponseError as exc:
            if 400 <= exc.status_code < 500 and exc.status_code != 429:
                raise Failure(
                    502, "configuration", "The configured model rejected this request."
                ) from None
            if exc.status_code == 429:
                raise Failure(
                    429, "rate_limit", "Model is busy. Try again later.", True
                ) from None
            raise Failure(
                502,
                "provider",
                "Model request failed. Check the installed model.",
                True,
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
