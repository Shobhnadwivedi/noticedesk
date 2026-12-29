"""Tests for clean_text(): normalise raw PDF text without changing legal content."""

import math

import pytest

from noticedesk.text_utils import approx_token_count, clean_text, split_sentences

REFERENCE_IN = (
    "Show Cause Notice\r\nUnder Sec-\ntion 73(1)  of CGST\nAct\n\n\n\n"
    "Page 1 of 3\nDemand: ₹1,25,000"
)

REFERENCE_OUT = "Show Cause Notice Under Section 73(1) of CGST Act\n\nDemand: ₹1,25,000"


@pytest.mark.parametrize(
    "raw", [None, "", "   \n\t "], ids=["none", "empty", "whitespace"]
)
def test_blank_input_returns_empty(raw: str | None) -> None:
    assert clean_text(raw) == ""


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        # Line endings and page breaks become plain spaces.
        ("a\r\nb", "a b"),
        ("end\x0cStart", "end Start"),
        # NFKC: ligature 'ﬁ' -> 'fi', no-break space -> space, e+accent -> 'é'.
        ("\ufb01led\u00a0on", "filed on"),
        ("cafe\u0301", "café"),
        # Paragraphs: a whitespace-only line counts as blank; many blanks -> one break.
        ("a\n \n b", "a\n\nb"),
        ("a\n\n\n\nb", "a\n\nb"),
        # Must NOT change: legal references, amounts, IDs, mid-line page mentions.
        (
            "Sec 73(1) of CGST Act, ₹1,25,000, GSTIN 27AAPFU0939F1ZV",
            "Sec 73(1) of CGST Act, ₹1,25,000, GSTIN 27AAPFU0939F1ZV",
        ),
        ("See Page 2 of 5 of the order", "See Page 2 of 5 of the order"),
        ("P a g e 1 of 29\nBody", "Body"),
        # Everything at once: hyphen join + footer removal + paragraph keep.
        (REFERENCE_IN, REFERENCE_OUT),
    ],
    ids=[
        "crlf",
        "form-feed",
        "nfkc-ligature-nbsp",
        "nfkc-combining-accent",
        "spaced-blank-line",
        "many-blank-lines",
        "legal-text-exact",
        "page-mention-mid-line",
        "spaced-page-header",
        "reference-notice",
    ],
)
def test_clean_text(raw: str, expected: str) -> None:
    assert clean_text(raw) == expected


def test_keep_lines_flag() -> None:
    """keep_lines=True preserves single newlines (useful for 'label:\\nvalue' fields)."""
    raw = "GSTIN:\n27ABC"
    assert clean_text(raw, keep_lines=True) == "GSTIN:\n27ABC"
    assert clean_text(raw) == "GSTIN: 27ABC"


@pytest.mark.parametrize("raw", [REFERENCE_IN, "a\r\n\n\nb\x0c", "\ufb01le  x"])
def test_idempotent(raw: str) -> None:
    """Cleaning already-clean text must change nothing."""
    once = clean_text(raw)
    assert clean_text(once) == once


@pytest.mark.xfail(strict=True, reason="Known bug: hyphen join only handles letters")
def test_hyphen_between_digits() -> None:
    assert clean_text("FY 2023-\n24") == "FY 2023-24"


BLANK = pytest.mark.parametrize(
    "text", [None, "", "   \n\t "], ids=["none", "empty", "whitespace"]
)


# --- split_sentences ---------------------------------------------------------
@BLANK
def test_split_blank_returns_empty_list(text: str | None) -> None:
    """Guard clause: always a list, never None or [""]."""
    assert split_sentences(text) == []


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            "Reply filed. Notice closed.",
            ["Reply filed.", "Notice closed."],
            id="basic-period",
        ),
        pytest.param(
            "Is it due? Yes! Pay now.",
            ["Is it due?", "Yes!", "Pay now."],
            id="question-exclamation",
        ),
        pytest.param(
            "Pay ₹1,250.50 by 12.03.2024 now. Done.",
            ["Pay ₹1,250.50 by 12.03.2024 now.", "Done."],
            id="no-split-inside-numbers",
        ),
        pytest.param(
            "Demand u/s Sec. 73 is Rs. 500. Reply now.",
            ["Demand u/s Sec. 73 is Rs. 500.", "Reply now."],
            id="always-glue-sec-rs",
        ),
        pytest.param(
            "Issued to M/s ABC Pvt. Ltd. The taxpayer replied.",
            ["Issued to M/s ABC Pvt. Ltd.", "The taxpayer replied."],
            id="maybe-end-splits-before-capital",
        ),
        pytest.param(
            "Sold by ABC Co. (India) today. Next.",
            ["Sold by ABC Co. (India) today.", "Next."],
            id="maybe-end-glues-before-paren",
        ),
        pytest.param(
            "See (Sec. 16) for details. Next point.",
            ["See (Sec. 16) for details.", "Next point."],
            id="abbrev-after-bracket",
        ),
        pytest.param(
            "Order of the Hon’ble. Justice Rao ruled. Next.",
            ["Order of the Hon’ble. Justice Rao ruled.", "Next."],
            id="curly-apostrophe",
        ),
        pytest.param(
            "As held in Smith et al. 2019 case. Next.",
            ["As held in Smith et al. 2019 case.", "Next."],
            id="two-word-abbrev",
        ),
        pytest.param(
            "First para ends here\n\nSecond para.",
            ["First para ends here", "Second para."],
            id="paragraph-boundary",
        ),
    ],
)
def test_split_sentences(text: str, expected: list[str]) -> None:
    assert split_sentences(text) == expected


def test_split_loses_no_text() -> None:
    """Joining the sentences must give back every word, in order."""
    text = "Demand u/s Sec. 73 raised. Pay Rs. 500 by 12.03.2024! Why?"
    assert " ".join(split_sentences(text)) == text


# Known limitations, pinned (not xfail): a behaviour change turns red and
# forces a docstring update.
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param(
            "Refer Sec. 16 (as amended.) The reply is late.",
            ["Refer Sec. 16 (as amended.) The reply is late."],
            id="limitation-period-before-bracket",
        ),
        pytest.param(
            "Reply was filed. e-Way bill was missing.",
            ["Reply was filed. e-Way bill was missing."],
            id="limitation-lowercase-start",
        ),
        pytest.param(
            "Under the said Sec. The reply is due.",
            ["Under the said Sec. The reply is due."],
            id="limitation-glue-word-at-end",
        ),
    ],
)
def test_split_known_limitations(text: str, expected: list[str]) -> None:
    assert split_sentences(text) == expected


def test_clean_page_footer_splits_paragraph() -> None:
    """Limitation: a removed footer line leaves a paragraph break behind."""
    assert clean_text("tax is\nPage 1 of 3\ndue") == "tax is\n\ndue"


# --- approx_token_count ------------------------------------------------------
@BLANK
def test_tokens_blank_is_zero(text: str | None) -> None:
    assert approx_token_count(text) == 0


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("a", 2, id="one-char-rounds-up-by-words"),
        pytest.param("Pay now.", 3, id="words-estimate-wins"),
        pytest.param("27AAPFU0939F1ZV", 4, id="chars-estimate-wins"),
        pytest.param("Rs. 5,000 due", 4, id="docstring-example"),
    ],
)
def test_tokens_known_values(text: str, expected: int) -> None:
    assert approx_token_count(text) == expected


@pytest.mark.parametrize(
    "text", ["Pay now.", "27AAPFU0939F1ZV", "a b c d e f g", "x" * 101]
)
def test_tokens_never_below_either_estimate(text: str) -> None:
    """Property: the result is the max, so it is >= both estimates."""
    n = approx_token_count(text)
    assert n >= math.ceil(len(text) / 4)
    assert n >= math.ceil(len(text.split()) / 0.75)


def test_tokens_grow_with_text() -> None:
    """Property: more text never means fewer tokens."""
    short = "Demand raised under Sec. 73."
    assert approx_token_count(short * 2) >= approx_token_count(short)
