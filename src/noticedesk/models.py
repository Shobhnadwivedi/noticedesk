"""Core data models for NoticeDesk: one ``Document`` has many ``Page`` objects.

The PDF loader creates them, scripts/ingest_pdfs.py stores them (Day 3),
and FastAPI returns them (ADR-007). They are frozen so a page's text can't be
changed by accident, and extra="forbid" turns a typo'd field into an error.
"""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

__all__ = ["MAX_TITLE_LENGTH", "DocType", "Document", "Page"]
MAX_TITLE_LENGTH = 500

DocType = Literal["circular", "notification", "act", "rule", "notice", "other"]


class _Frozen(BaseModel):
    """Shared settings: immutable, no unknown fields, strip stray whitespace."""

    model_config = ConfigDict(frozen=True, extra="forbid", str_strip_whitespace=True)


class Document(_Frozen):
    """One source PDF (a CBIC circular, notification, notice ...).

    Attributes:
        id: SHA-256 of the file's bytes, so re-ingesting can't duplicate it.
        title: PDF metadata title, else the file name.
        source_url: where the PDF came from, for citations.
        doc_type: kind of document; used for filtering in retrieval.
        issued_on: date printed on the document, if known.
    """

    id: str = Field(pattern=r"^[0-9a-f]{64}$")
    title: str = Field(min_length=1, max_length=MAX_TITLE_LENGTH)
    source_url: HttpUrl | None = None
    doc_type: DocType = "circular"
    issued_on: date | None = None


class Page(_Frozen):
    """The cleaned text of one page of a ``Document``.

    Attributes:
        document_id: the Document.id this page belongs to.
        page_number: 1-based, as a PDF viewer shows it, so citations match.
        text: text after clean_text(). "" for a scanned page; it is kept so
            numbering stays right and OCR can fill it later.
    """

    document_id: str = Field(pattern=r"^[0-9a-f]{64}$")
    page_number: int = Field(ge=1)
    text: str = ""
