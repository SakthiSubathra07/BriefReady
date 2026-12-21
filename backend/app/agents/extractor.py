from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field

from app.config import settings
from app.schemas.project import Contract
from app.services.llm_client import Failure, generate

PROMPT = (Path(__file__).parents[1] / "prompts/extractor.txt").read_text(
    encoding="utf8"
)
SAMPLE = "I need a modern e-commerce website with a homepage, product page and contact page. Customers should be able to order products online. I need it ASAP."
Text = Annotated[str, Field(pattern=r"\S")]


class Claim(Contract):
    category: Text
    title: Text
    value: Text
    status: Literal["confirmed", "unclear"]
    quote: Text
    reason: Text


class Extraction(Contract):
    projectType: Text
    requirements: list[Claim] = Field(max_length=100)


async def extract(text: str) -> Extraction:
    if settings.llm_mode == "live":
        return await generate(PROMPT, text, Extraction)
    if " ".join(text.split()) != SAMPLE:
        raise Failure(
            422,
            "sample_only",
            "Offline demo accepts only the sample. Load it or switch the backend to live mode.",
        )
    items = [
        (
            "project",
            "E-commerce website",
            "e-commerce website",
            "The client specifies the site type.",
        ),
        ("page", "Homepage", "homepage", "The client requests a homepage."),
        ("page", "Product page", "product page", "The client names a product page."),
        ("page", "Contact page", "contact page", "The client asks for a contact page."),
        (
            "feature",
            "Online ordering",
            "order products online",
            "Customers should be able to place orders online.",
        ),
        (
            "design",
            "Modern design",
            "modern",
            "No visual style or reference is specified.",
        ),
        ("deadline", "Deadline", "ASAP", "There is no exact delivery date."),
    ]
    return Extraction(
        projectType="E-commerce website",
        requirements=[
            Claim(
                category=c,
                title=t,
                value=q,
                status="unclear" if c in {"design", "deadline"} else "confirmed",
                quote=q,
                reason=r,
            )
            for c, t, q, r in items
        ],
    )
