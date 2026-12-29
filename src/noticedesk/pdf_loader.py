"""Load a PDF into a ``Document`` plus one cleaned ``Page`` per PDF page.

pypdf only (pure Python, small Docker image: ADR-012). No OCR yet: a scanned
page comes back with text="" for the planned Tesseract step to fill.
"""

import hashlib
import logging
import re
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

from pypdf import PageObject, PdfReader
from pypdf.errors import PdfReadError

from noticedesk.models import MAX_TITLE_LENGTH, DocType, Document, Page
from noticedesk.text_utils import clean_text

__all__ = ["PdfLoadError", "load_pdf"]

logger = logging.getLogger(__name__)

# Titles that Office fills in by itself: "Microsoft Word - x.docx", "Untitled",
# or a bare file name such as "draft_final.docx".
_JUNK_TITLE_RE = re.compile(
    r"^(microsoft (word|excel|powerpoint)\b|untitled)|\.(docx?|xlsx?|pptx?|pdf)$",
    re.IGNORECASE,
)

# "6th July, 2022", also "6 th July 2022" (pypdf can detach the superscript "th").
_DATE_RE = re.compile(
    r"\b(\d{1,2})\s*(?:st|nd|rd|th)?\s+"
    r"(January|February|March|April|May|June|July|August|September|October"
    r"|November|December)\s*,?\s*(\d{4})\b",
    re.IGNORECASE,
)


class PdfLoadError(ValueError):
    """The file is not a readable PDF (corrupt, or locked with a password)."""


def load_pdf(
    path: str | Path,
    *,
    source_url: str | None = None,
    doc_type: DocType = "circular",
) -> tuple[Document, list[Page]]:
    """Parse ``path`` into a ``Document`` and its pages.

    Args:
        path: the PDF file, e.g. data/raw/circular_250_2025-06-24.pdf.
        source_url: the page it was downloaded from (for citations).
        doc_type: what kind of document this is.

    Returns:
        (document, pages): one Page per PDF page, in order, numbered from 1.

    Raises:
        FileNotFoundError: path does not exist.
        PdfLoadError: the file is corrupt or password-protected.
    """
    path = Path(path)
    data = path.read_bytes()  # read once: used for the hash and for parsing
    doc_id = hashlib.sha256(data).hexdigest()

    try:
        reader = PdfReader(BytesIO(data))
        # Many government PDFs are "encrypted" with an empty password.
        if reader.is_encrypted and not reader.decrypt(""):
            raise PdfLoadError(f"{path.name}: PDF is password-protected")
        raw_pages = [
            _extract(page, path.name, i) for i, page in enumerate(reader.pages, 1)
        ]
        meta_title = reader.metadata.title if reader.metadata else None
    except PdfReadError as exc:
        raise PdfLoadError(f"{path.name}: not a readable PDF ({exc})") from exc

    pages = [
        Page(document_id=doc_id, page_number=i, text=clean_text(raw))
        for i, raw in enumerate(raw_pages, 1)
    ]
    document = Document(
        id=doc_id,
        title=_pick_title(meta_title, path.stem),
        source_url=source_url,
        doc_type=doc_type,
        issued_on=_find_issue_date(pages[0].text) if pages else None,
    )

    empty = sum(1 for p in pages if not p.text)
    if empty:
        logger.warning(
            "%s: %d of %d pages have no text (scanned?)", path.name, empty, len(pages)
        )
    return document, pages


def _pick_title(meta_title: str | None, fallback: str) -> str:
    """Use the PDF's own title unless it is missing, too long or junk."""
    title = (meta_title or "").strip()
    if not title or len(title) > MAX_TITLE_LENGTH or _JUNK_TITLE_RE.search(title):
        return fallback
    return title


def _find_issue_date(first_page: str) -> date | None:
    """Return the date printed in the letterhead, or None if unsure.

    Only the text before "Subject" is searched: later dates usually belong to
    other circulars that this one refers to. Two different dates there also
    count as unsure: a wrong date is worse than a missing one.
    """
    header, subject, _ = first_page.partition("Subject")
    dates = set(_DATE_RE.findall(header)) if subject else set()
    if len(dates) != 1:
        return None
    try:
        return datetime.strptime(" ".join(dates.pop()), "%d %B %Y").date()
    except ValueError:  # an impossible date such as 31 June
        return None


""" The trade-off: some real circulars with two header dates will now give None. You can fill those in by hand, but a wrong date would go unnoticed."""


def _extract(page: PageObject, filename: str, number: int) -> str:
    """Extract one page's raw text; one broken page must not sink the file."""
    try:
        return page.extract_text() or ""
    except Exception as exc:  # noqa: BLE001 - pypdf raises many types on bad pages
        logger.warning("%s page %d: text extraction failed (%s)", filename, number, exc)
        return ""
