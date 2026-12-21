import pytest

from app.core.verifier import verify_evidence
from app.schemas.project import Source


@pytest.mark.parametrize(
    "text,quote,expected,start",
    [
        ("😀 Home", "Home", "Home", 3),
        ("😀 Start “café” — now", '"cafe\u0301" - now', "“café” — now", 9),
        ("a\n  b", "a b", "a\n  b", 0),
        ("Use e\u0301", "é", "e\u0301", 4),
        ("go 😀 now", "😀", "😀", 3),
    ],
)
def test_spans(text, quote, expected, start):
    e = verify_evidence(Source(id="S2", type="reply", text=text), quote).evidence
    assert e.verified and e.start == start and e.quote == expected
    assert (
        text.encode("utf-16-le")[2 * e.start : 2 * e.end].decode("utf-16-le")
        == expected
    )


@pytest.mark.parametrize(
    "text,quote,error",
    [
        ("Home", " ", "Empty"),
        ("Home", "Stripe", "not found"),
        ("Home Home", "Home", "Ambiguous"),
        ("aaa", "aa", "Ambiguous"),
        ("a  b a\nb", "a b", "Ambiguous"),
    ],
)
def test_rejected(text, quote, error):
    result = verify_evidence(Source(id="S1", type="request", text=text), quote)
    assert (
        not result.evidence.verified
        and error in result.error
        and result.evidence.start == -1
    )
