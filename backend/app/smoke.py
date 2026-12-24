"""One explicit synthetic probe. Never falls back to a second model."""

import argparse
import asyncio
import json

from app.agents.extractor import PROMPT, Extraction
from app.config import settings
from app.services.cloud import Cloudflare, Groq
from app.services.inference import Failure, Task
from app.services.sequential import Sequential


async def smoke(provider):
    adapter = {"groq": Groq, "cloudflare": Cloudflare}[provider](settings)
    task = Task(
        PROMPT,
        json.dumps({"client_request": "Create a bakery website with a menu page."}),
        Extraction,
    )
    try:
        result = await Sequential(
            (adapter,),
            settings.llm_timeout_seconds,
            settings.inference_deadline_seconds,
        ).run(task)
    except Failure as error:
        raise SystemExit(f"{provider} failed: {error.code}") from None
    if not any(
        item.quote and item.quote in json.loads(task.payload)["client_request"]
        for item in result.requirements
    ):
        raise SystemExit("Schema valid, but no matching source quote.")
    print(f"{provider} passed schema and source-quote checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("provider", choices=["groq", "cloudflare"])
    asyncio.run(smoke(parser.parse_args().provider))
