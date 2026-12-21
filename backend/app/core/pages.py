import re

NUMBERS = [
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
]
COUNT = re.compile(r"\b(\d+|" + "|".join(NUMBERS) + r")[\s‑–-]+pages?\b", re.IGNORECASE)


def page_conflict(text):
    match = COUNT.search(text)
    if not match:
        return
    tail = re.split(r"[.!?;]", text[match.end() :], 1)[0]
    listing = re.search(
        r"(?:\bwith\b|\bincluding\b|:|\bnamely\b)\s*(.+)",
        tail,
        re.IGNORECASE | re.DOTALL,
    )
    if not listing:
        return
    names = listing[1].strip()
    parts = re.split(
        r"\s*(?:,\s*(?:and\s+)?|\s+and\s+|\s*&\s*)", names, flags=re.IGNORECASE
    )
    if len(parts) < 2 or any(not p or len(p.split()) > 4 for p in parts):
        return
    count = (
        int(match[1])
        if match[1].isdigit() and len(match[1]) < 5
        else NUMBERS.index(match[1].lower())
        if match[1].isalpha()
        else None
    )
    if count is None or count >= len(parts):
        return
    return (
        match[0],
        names,
        f"The request specifies {count} pages but lists {len(parts)}.",
        f"Which pages should be included — all {len(parts)} listed pages or a selection of {count}?",
    )
