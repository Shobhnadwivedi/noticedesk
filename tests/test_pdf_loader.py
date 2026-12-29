"""Tests for load_pdf: small PDFs built on the fly, plus one real fixture."""

from datetime import date
from pathlib import Path

import pytest
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from noticedesk.models import MAX_TITLE_LENGTH
from noticedesk.pdf_loader import PdfLoadError, load_pdf

FIXTURE = Path(__file__).parent / "fixtures" / "circular_170_p1_p5.pdf"


@pytest.fixture
def make_pdf(tmp_path):
    """Return a function that writes a PDF: one string per page, "" = no text."""

    def _make(
        *pages, title=None, password=None, algorithm="RC4-128", name="circular_1.pdf"
    ):
        writer = PdfWriter()
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        for text in pages:
            page = writer.add_blank_page(width=595, height=842)
            page[NameObject("/Resources")] = DictionaryObject(
                {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
            )
            # PDF drawing commands: Tj prints a line, T* moves to the next one.
            lines = " ".join(f"({line}) Tj T*" for line in text.split("\n"))
            stream = DecodedStreamObject()
            stream.set_data(f"BT /F1 12 Tf 14 TL 50 800 Td {lines} ET".encode())
            page[NameObject("/Contents")] = writer._add_object(stream)
        if title is not None:
            writer.add_metadata({"/Title": title})
        if password is not None:
            writer.encrypt(
                user_password=password, owner_password="owner", algorithm=algorithm
            )
        path = tmp_path / name
        writer.write(path)
        return path

    return _make


# --- pages -------------------------------------------------------------------


def test_pages_are_cleaned_numbered_from_1_and_linked(make_pdf):
    doc, pages = load_pdf(make_pdf("Notice under Sec-\ntion 73\nPage 1 of 2", "Second"))

    assert [(p.page_number, p.text) for p in pages] == [
        (1, "Notice under Section 73"),
        (2, "Second"),
    ]
    assert {p.document_id for p in pages} == {doc.id}


def test_empty_page_is_kept_and_warned_about(make_pdf, caplog):
    _, pages = load_pdf(make_pdf("First", "", "Third"))

    assert [p.text for p in pages] == ["First", "", "Third"]
    assert "1 of 3 pages have no text" in caplog.text


# --- document fields ---------------------------------------------------------


def test_id_depends_on_content_not_file_name(make_pdf):
    original = make_pdf("Same content", name="a.pdf")
    renamed = original.with_name("b.pdf")
    renamed.write_bytes(original.read_bytes())
    other = make_pdf("Other content", name="c.pdf")

    assert load_pdf(original)[0].id == load_pdf(renamed)[0].id
    assert load_pdf(original)[0].id != load_pdf(other)[0].id


@pytest.mark.parametrize(
    ("meta_title", "expected"),
    [
        ("Clarification on ITC", "Clarification on ITC"),
        ("Guide to Microsoft Word", "Guide to Microsoft Word"),
        (None, "circular_1"),
        ("   ", "circular_1"),
        ("Microsoft Word - 20191118_Circular.docx", "circular_1"),
        ("Untitled", "circular_1"),
        ("draft_final.DOC", "circular_1"),
        ("x" * MAX_TITLE_LENGTH, "x" * MAX_TITLE_LENGTH),
        ("x" * (MAX_TITLE_LENGTH + 1), "circular_1"),
    ],
)
def test_title_falls_back_to_file_name_when_missing_or_junk(
    make_pdf, meta_title, expected
):
    doc, _ = load_pdf(make_pdf("Text", title=meta_title))
    assert doc.title == expected


@pytest.mark.parametrize(
    ("first_page", "expected"),
    [
        ("Dated the 6th July, 2022\nSubject: ITC", date(2022, 7, 6)),
        ("dated the 18 th November 2019\nSubject: Refunds", date(2019, 11, 18)),
        ("No date here\nSubject: refer circular dated 1st May, 2020", None),
        ("Dated the 31st June, 2022\nSubject: impossible date", None),
        ("Refer circular dated 1st May, 2020", None),
        ("Amended 1st May, 2020\nDated 6th July, 2022\nSubject: two dates", None),
        ("6th July, 2022\nDated 6th July, 2022\nSubject: same", date(2022, 7, 6)),
    ],
)
def test_issued_on_is_read_only_from_the_letterhead(make_pdf, first_page, expected):
    doc, _ = load_pdf(make_pdf(first_page))
    assert doc.issued_on == expected


def test_source_url_and_doc_type_are_passed_through(make_pdf):
    url = "https://cbic-gst.gov.in/x.pdf"
    doc, _ = load_pdf(make_pdf("Text"), source_url=url, doc_type="notice")
    assert (str(doc.source_url), doc.doc_type) == (url, "notice")


# --- bad files ---------------------------------------------------------------


@pytest.mark.parametrize("algorithm", ["RC4-128", "AES-256"])
def test_empty_password_is_unlocked_automatically(make_pdf, algorithm):
    _, pages = load_pdf(make_pdf("Readable", password="", algorithm=algorithm))
    assert pages[0].text == "Readable"


def test_real_password_raises(make_pdf):
    with pytest.raises(PdfLoadError, match="password-protected"):
        load_pdf(make_pdf("Secret", password="hunter2"))


def test_corrupt_file_raises(tmp_path):
    path = tmp_path / "broken.pdf"
    path.write_bytes(b"this is not a pdf")
    with pytest.raises(PdfLoadError, match="not a readable PDF"):
        load_pdf(path)


def test_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_pdf(tmp_path / "nope.pdf")


# --- one real circular -------------------------------------------------------


def test_real_circular_pages():
    """Pages 1 and 5 of CBIC Circular 170/02/2022-GST."""
    doc, pages = load_pdf(FIXTURE)

    assert len(pages) == 2
    assert doc.issued_on == date(2022, 7, 6)
    assert "Circular No. 170/02/2022-GST" in pages[0].text
    assert "1,75,000 1,75,000 7,50,000" in pages[1].text
    assert "Page 5 of 7" not in pages[1].text
