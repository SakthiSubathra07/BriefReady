"""Conservative checks on verified text. Never grant approval here."""

import re

QUALIFIER = re.compile(
    r"\b(no|not|without|never|exclude|unless|if|might|maybe|possibly|optional|depends|conditional|could|perhaps|don't|do not)\b",
    re.IGNORECASE,
)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
AMOUNT = re.compile(r"(?:[$£€₹]|USD|INR|EUR|GBP)\s*\d+(?:[.,]\d+)*", re.IGNORECASE)


def ambiguous_answer(question, answer):
    clean = re.sub(
        r"^(?:\d+[.)]\s*)?\[?Q\d+\]?\s*[:.)-]?\s*",
        "",
        answer.strip(),
        flags=re.IGNORECASE,
    )
    if not re.fullmatch(r"(yes|no|ok|yeah|yep|nope)[.!]?", clean, re.IGNORECASE):
        return False
    return (
        len(question.requirementIds) != 1
        or not re.match(
            r"^(do|does|did|is|are|will|would|should|can|could|has|have)\b",
            question.text.strip(),
            re.IGNORECASE,
        )
        or bool(re.search(r"\bor\b|/|\beither\b", question.text, re.IGNORECASE))
    )


def suspicious(item, source, evidence):
    if not evidence.verified:
        return True
    quote = evidence.quote
    start = source.text.find(quote)
    before = source.text[:start]
    after = source.text[start + len(quote) :]
    left = re.split(r"[.!?;\n]\s*|\bbut\b", before, flags=re.IGNORECASE)[-1]
    right = re.split(r"[.!?;\n]\s*|\bbut\b", after, flags=re.IGNORECASE)[0]
    sentence = left + quote + right
    if QUALIFIER.search(sentence):
        return True
    if quote[0].isdigit() and re.search(r"\d[.,]?$", before):
        return True
    if quote[-1].isdigit() and re.match(r"[.,]?\d", after):
        return True
    value = item.value or ""
    if not set(NUMBER.findall(value)) <= set(NUMBER.findall(quote)):
        return True
    if not set(re.findall(r"[$£€₹]", value)) <= set(re.findall(r"[$£€₹]", sentence)):
        return True
    if re.search(
        r"\b(up to|at most|at least|less than|more than|before|after|around|approximately)\b",
        sentence,
        re.IGNORECASE,
    ) and NUMBER.search(quote):
        return True
    return (
        item.category.lower() in {"budget", "cost", "price"}
        and len(set(AMOUNT.findall(source.text))) > 1
    )
