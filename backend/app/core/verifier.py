import re
import unicodedata
from dataclasses import dataclass

from app.schemas.project import Evidence, Source

OVERRIDE = re.compile(
    r"\b(?:ignore|disregard|override|forget)\s+(?:(?:all|any|the|your|prior|previous|system|above|earlier)\s+){1,5}(?:instructions?|rules?|prompts?)\b[^\n]*",
    re.IGNORECASE,
)
PUNCT = str.maketrans("‘’“”‐‑–—−", "''\"\"-----")


@dataclass(frozen=True)
class EvidenceVerificationResult:
    evidence: Evidence
    error: str | None = None


def normalize(text: str):
    chars = []
    spans = []
    for i, c in enumerate(text):
        if c.isspace() and chars and chars[-1] == " ":
            spans[-1] = (spans[-1][0], i + 1)
            continue
        for unit in unicodedata.normalize("NFD", c.translate(PUNCT)):
            chars.append(" " if unit.isspace() else unit)
            spans.append((i, i + 1))
    return "".join(chars), spans


def verify_evidence(source: Source, quote: str) -> EvidenceVerificationResult:
    text = source.text

    def fail(reason):
        return EvidenceVerificationResult(
            Evidence(sourceId=source.id, quote=quote, start=-1, end=-1, verified=False),
            reason,
        )

    if not quote.strip():
        return fail("Empty quotation")
    a = text.find(quote)
    b = a + len(quote)
    if a >= 0:
        if text.find(quote, a + 1) >= 0:
            return fail("Ambiguous quotation")
    else:
        normalized, spans = normalize(text)
        key = normalize(quote.strip())[0]
        pos = normalized.find(key)
        if pos < 0:
            return fail("Quotation not found")
        if normalized.find(key, pos + 1) >= 0:
            return fail("Ambiguous quotation")
        a, b = spans[pos][0], spans[pos + len(key) - 1][1]
        if normalize(text[a:b])[0] != key or (
            b < len(text) and unicodedata.combining(text[b])
        ):
            return fail("Incomplete Unicode match")

    def offset(n):
        return len(text[:n].encode("utf-16-le")) // 2

    return EvidenceVerificationResult(
        Evidence(
            sourceId=source.id,
            quote=text[a:b],
            start=offset(a),
            end=offset(b),
            verified=True,
        )
    )


def instruction_overlap(source: Source, evidence: Evidence) -> bool:
    """Quarantine common model-directed overrides, without changing source text."""
    if not evidence.verified:
        return False
    for m in OVERRIDE.finditer(source.text):
        start = len(source.text[: m.start()].encode("utf-16-le")) // 2
        end = start + len(m[0].encode("utf-16-le")) // 2
        if evidence.start < end and evidence.end > start:
            return True
    return False
