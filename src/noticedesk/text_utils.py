"""Text helpers for NoticeDesk: clean, split and measure GST-notice text.

Where this fits in NoticeDesk
-----------------------------
The RAG pipeline is::

    PDF -> raw text -> clean_text() -> split_sentences() -> chunks -> embeddings -> search -> LLM

1. ``clean_text()`` undoes PDF *layout* noise (Windows line endings, page
   breaks, "Page 2 of 5" footers, words hyphenated across lines, wrapped
   lines) while keeping the *meaning* exactly: section numbers like
   "73(1)", amounts like "₹1,25,000" and GSTINs must survive untouched.
2. ``split_sentences()`` cuts cleaned text into sentences without breaking at
   GST abbreviations such as "Sec. 73", "Rs. 500" or "M/s ABC Pvt. Ltd.".
   Sentences are the building blocks for chunks.
3. ``approx_token_count()`` cheaply estimates how many LLM tokens a piece of
   text uses, so the chunker never sends more text than a model can take.

Design rules (from docs/DECISIONS.md)
-------------------------------------
* Standard library only (``math``, ``re``, ``unicodedata``). No new
  dependencies, so it costs ₹0 (ADR-002) and stays light enough for the
  512 MB Render host (ADR-010).
* Pure functions: the same input always gives the same output, with no files,
  network or global state. That makes them trivial to test.
* Every function accepts ``None`` and returns an "empty" value instead of
  crashing, because pypdf returns ``None`` or ``""`` for scanned pages.

The known limitations of all three functions, with examples and the reason
each one exists, are listed in the docstring at the END of this file.
"""

import math
import re
import unicodedata

__all__ = ["approx_token_count", "clean_text", "split_sentences"]


# =============================================================================
# clean_text
# =============================================================================
# Every regex is compiled ONCE when the module is imported, not on every call.
# This is the main speed win when we clean hundreds of pages.

# Invisible control characters. The ranges skip \x09 (tab) and \x0a (newline)
# on purpose, because those carry layout we still need.
_CTRL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")

# A whole line that is only a "Page X of Y" footer/header.
# ^ and $ match at every line because of re.MULTILINE.
# [ \t] instead of \s, so the pattern can never swallow a newline and
# accidentally delete the line before or after it.
_PAGE_RE = re.compile(
    r"^[ \t]*P[ \t]*a[ \t]*g[ \t]*e[ \t]+\d{1,4}[ \t]+of[ \t]+\d{1,4}[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)

# A word split across two lines with a hyphen: "tax-\npayer" -> "taxpayer".
# Lowercase letters only, so "2023-\n24" (a financial year) is left alone.
_HYPHEN_RE = re.compile(r"([a-z])-\n([a-z])")

# A single newline (not part of "\n\n"): a printed line that wrapped.
_SOFT_NL_RE = re.compile(r"(?<!\n)\n(?!\n)")

# Runs of spaces and tabs.
_SPACES_RE = re.compile(r"[ \t]+")

# Three or more newlines in a row.
_MANY_NL_RE = re.compile(r"\n{3,}")


def clean_text(text: str | None, keep_lines: bool = False) -> str:
    """Normalise raw PDF text from a GST notice or circular.

    Rule of thumb: undo the layout, keep the meaning. We never lowercase and
    never remove punctuation or numbers, because "Sec 73(1)", "₹1,25,000" and
    GSTINs must come out exactly as they went in.

    Args:
        text: raw text from ``pypdf`` (``page.extract_text()``). May be
            ``None`` or ``""`` for scanned pages.
        keep_lines: ``False`` (default) joins wrapped lines into flowing text,
            which is what chunking wants. ``True`` keeps single newlines, which
            helps field extraction ("GSTIN:" on one line, the value on the next).

    Returns:
        Cleaned text. Paragraphs are separated by exactly one blank line
        (``"\\n\\n"``). Returns ``""`` for ``None``, non-strings and blank input.

    >>> clean_text("Show Cause Notice\\r\\nUnder Sec-\\ntion 73(1)  of CGST\\nAct")
    'Show Cause Notice Under Section 73(1) of CGST Act'
    >>> clean_text("GSTIN:\\n27ABC", keep_lines=True)
    'GSTIN:\\n27ABC'
    >>> clean_text(None)
    ''
    """
    # Step 1: guard. None, non-strings and whitespace-only input -> "".
    if not isinstance(text, str) or not text.strip():
        return ""

    # Step 2: Unicode normalisation (NFKC). Turns look-alike characters into
    # standard ones: the "ﬁ" ligature -> "fi", a non-breaking space -> " ".
    # NFKC (not NFKD) recomposes characters, so "é" and Devanagari stay whole.
    text = unicodedata.normalize("NFKC", text)

    # Step 3: one kind of newline only. "\r\n" (Windows) must be replaced
    # BEFORE the lone "\r" (old Mac), or "\r\n" would become "\n\n".
    # "\x0c" is the form feed pypdf uses for a page break. It becomes "\n"
    # here, before step 4 would delete it and glue two pages together.
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\x0c", "\n")

    # Step 4: delete invisible control characters.
    text = _CTRL_RE.sub("", text)

    # Step 5: delete "Page X of Y" lines (the line becomes empty).
    text = _PAGE_RE.sub("", text)

    # Step 6: strip spaces from each line, so a line holding only " " can't
    # hide a paragraph break ("\n \n" becomes "\n\n").
    text = "\n".join(line.strip() for line in text.split("\n"))

    # Step 7: re-join words hyphenated across a line break. This must run
    # BEFORE step 8, or "Sec-\ntion" would become "Sec- tion".
    text = _HYPHEN_RE.sub(r"\1\2", text)

    # Step 8: a single newline is a wrapped line, so it becomes a space.
    # "\n\n" (a real paragraph break) is not touched.
    if not keep_lines:
        text = _SOFT_NL_RE.sub(" ", text)

    # Step 9: collapse runs of spaces/tabs into one space.
    text = _SPACES_RE.sub(" ", text)

    # Step 10: at most one blank line between paragraphs.
    text = _MANY_NL_RE.sub("\n\n", text)

    # Step 11: trim both ends.
    return text.strip()


# =============================================================================
# split_sentences
# =============================================================================
# Strategy: let a simple regex split TOO OFTEN (it also cuts after "Sec."),
# then glue the wrong cuts back together in Python. A simple regex plus a
# simple loop is far easier to read and test than one giant regex.
#
# Two abbreviation sets instead of one:
#   _ALWAYS_GLUE -> words that are (almost) never the last word of a sentence,
#                   e.g. "Sec. 73", "Rs. 500", "M/s ABC". Always join the next piece.
#   _MAYBE_END   -> words that CAN end a sentence ("...Pvt. Ltd. The taxpayer...").
#                   Join only if the next piece starts with a digit or "(".
# Risky single letters and common words (s, p, j, re, min, ex, ca, ind, app ...)
# are deliberately left out: they glued real sentences together.
# frozenset = an immutable set, so no code can change it by accident, and
# "x in set" is O(1) on average.

_ALWAYS_GLUE = frozenset(
    {
        # Legal / statutory
        "sec", "secs", "sub-sec", "sub-secs", "u/s", "r/w", "art", "arts",
        "cl", "cls", "sub-cl", "para", "paras", "sub-para", "sch", "sched",
        "chap", "pt", "prov", "expl", "reg", "regs", "r",
        # GST documents
        "no", "nos", "sr", "sl", "s.no", "sl.no", "sr.no", "notif", "circ",
        "dt", "dtd", "f.no", "file.no", "annex", "encl", "appx", "corrig",
        # Financial
        "rs", "amt", "qty", "approx", "cr", "lak", "lacs", "mn", "bn",
        "fig", "figs", "a/c", "p.a", "f.y", "a.y",
        # Designations and titles (always come before a name)
        "govt", "dept", "commr", "asst", "addl", "jt", "dy", "supdt", "insp",
        "offr", "secy", "regd", "hon", "hon'ble",
        "mr", "mrs", "ms", "sh", "smt", "prof", "m/s", "pvt",
        # Legal proceedings
        "v", "vs", "adv", "w.p", "s.l.p", "c.a", "i.a", "o.a", "c.p", "c.j",
        # Latin / connectors (always mid-sentence)
        "i.e", "e.g", "viz", "cf", "w.e.f", "w.r.t",
        "c/o", "s/o", "d/o", "w/o", "a.k.a",
        # Publication references
        "pp", "pg", "pgs", "vol", "vols", "ver", "exh",
        # Months (usually followed by a date or a year)
        "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept",
        "oct", "nov", "dec",
    }
)  # fmt: skip

_MAYBE_END = frozenset(
    {
        "ltd", "co", "corp", "inc", "llp", "bros", "etc", "et al",
        "ibid", "supra", "infra", "ref", "doc", "docs", "ann", "ord",
        "kg", "gm", "mg", "ltr", "ml", "km", "cm", "mm", "sq", "ft", "mt",
        "hrs", "mins", "a.m", "p.m",
    }
)  # fmt: skip

# Split AFTER ". ? !" when followed by whitespace and then A-Z, a digit or "(".
#   (?<=[.?!])  lookbehind: the punctuation stays with its own sentence
#   \s+         the whitespace we cut at (it is removed)
#   (?=[A-Z\d(]) lookahead: peek at the next character without consuming it
# Requiring whitespace is what keeps "₹1,250.50" and "12.03.2024" in one piece.
_SENT_END_RE = re.compile(r"(?<=[.?!])\s+(?=[A-Z\d(])")

# Paragraph break = newline, any whitespace, newline.
# Catches "\n\n", "\n \n" and "\r\n\r\n" (a plain .split("\n\n") misses these).
_PARA_RE = re.compile(r"\n\s*\n")

# Opening brackets/quotes to strip from the front of a word: "(Sec." -> "sec".
# Includes curly quotes, which PDFs often contain.
_LEAD_PUNCT = "([{\"'“‘"


def _tail_tokens(text: str) -> set[str]:
    """Return the last word AND the last two words of ``text``, normalised.

    Why two? Multi-word abbreviations like "et al" can only be matched by
    looking at the last two words together.

    Normalisation steps:
      1. Curly apostrophe (’) -> straight (') so "Hon’ble" matches "hon'ble".
      2. Lowercase, because the sets are lowercase ("Sec" and "SEC" -> "sec").
      3. Strip leading brackets/quotes, e.g. "(Sec." -> "Sec.".
      4. Strip the trailing ".", e.g. "sec." -> "sec".

    >>> sorted(_tail_tokens("Smith et al."))
    ['al', 'et al']
    """
    words = text.replace("’", "'").lower().split()[-2:]
    words = [w.lstrip(_LEAD_PUNCT).rstrip(".") for w in words]
    return {words[-1], " ".join(words)}


def _should_glue(buffer: str, next_piece: str | None) -> bool:
    """Decide whether ``buffer`` ends in an abbreviation, not a real sentence end.

    - Ends in an _ALWAYS_GLUE word -> True (keep joining).
    - Ends in a _MAYBE_END word    -> True only if the next piece starts with
                                      a digit or "(" ("Co. (India)", "5 kg. 10").
    - Otherwise                    -> False (the sentence is complete).

    >>> _should_glue("Demand u/s Sec.", "73 of the Act.")
    True
    >>> _should_glue("Issued to M/s ABC Pvt. Ltd.", "The taxpayer replied.")
    False
    """
    tails = _tail_tokens(buffer)
    if tails & _ALWAYS_GLUE:  # "&" = set intersection: any word in common?
        return True
    if tails & _MAYBE_END:
        return next_piece is not None and next_piece[:1] in "0123456789("
    return False


def split_sentences(text: str | None) -> list[str]:
    """Split cleaned GST-notice text into sentences, abbreviation aware.

    Expects text that has already been through ``clean_text()``.

    Args:
        text: cleaned text. May be ``None``.

    Returns:
        A list of sentences with no leading/trailing whitespace. Always a
        list: ``[]`` for ``None``, non-strings and blank input.

    >>> split_sentences("Demand u/s Sec. 73 is Rs. 1,250.50. Reply in 30 days.")
    ['Demand u/s Sec. 73 is Rs. 1,250.50.', 'Reply in 30 days.']
    >>> split_sentences("Issued to M/s ABC Pvt. Ltd. The taxpayer replied.")
    ['Issued to M/s ABC Pvt. Ltd.', 'The taxpayer replied.']
    >>> split_sentences("See (Sec. 16) for details. Next point.")
    ['See (Sec. 16) for details.', 'Next point.']
    >>> split_sentences(None)
    []
    """
    # Step 1: guard. Always return a list, never None.
    if not isinstance(text, str) or not text.strip():
        return []

    sentences: list[str] = []

    # Step 2: split into paragraphs on blank lines. A sentence never crosses a
    # paragraph boundary.
    for para in _PARA_RE.split(text):
        # Step 3: over-split with the regex ("Sec." | "73 ...").
        # Step 4: strip each piece and drop empty ones, so stray whitespace
        # never reaches the output.
        pieces = [p.strip() for p in _SENT_END_RE.split(para) if p.strip()]

        # Step 5: glue pieces back together while the buffer ends in an
        # abbreviation. We look ONE piece ahead (next_piece) to decide the
        # _MAYBE_END cases.
        buffer = ""
        for i, piece in enumerate(pieces):
            buffer = f"{buffer} {piece}" if buffer else piece
            next_piece = pieces[i + 1] if i + 1 < len(pieces) else None

            if next_piece is not None and _should_glue(buffer, next_piece):
                continue  # not a real sentence end yet, keep gluing

            # Step 6: a complete sentence. The last piece of a paragraph
            # always lands here (next_piece is None), so no text is ever lost.
            sentences.append(buffer)
            buffer = ""

    return sentences


# =============================================================================
# approx_token_count
# =============================================================================

# Four characters per token is a rule of thumb for typical English text. It
# varies across tokenizers and document types (see the limitations below).
CHARS_PER_TOKEN = 4
WORDS_PER_TOKEN = 0.75  # i.e. about 1.33 tokens per word


def approx_token_count(text: str | None) -> int:
    """Cheap token estimate. Approximate, so it errs on the high side.

    Computes two rough estimates and returns the larger one:
      * by characters: ``ceil(len(text) / 4)``
      * by words:      ``ceil(word_count / 0.75)``

    Why the larger one? Overestimating only makes a chunk a little smaller.
    Underestimating can overflow the LLM's context limit and fail the call.

    Swap in a real tokenizer later (that change needs an ADR).

    >>> approx_token_count("Rs. 5,000 due")  # by_chars = 4, by_words = 4
    4
    >>> approx_token_count("")
    0
    """
    # Step 1: guard. None, non-strings and blank input -> 0 tokens.
    if not isinstance(text, str) or not text.strip():
        return 0

    # Step 2: estimate from the character count, rounded UP (math.ceil),
    # because a partial token is still a token.
    by_chars = math.ceil(len(text) / CHARS_PER_TOKEN)

    # Step 3: estimate from the word count, also rounded UP.
    # .split() with no argument splits on any run of whitespace.
    by_words = math.ceil(len(text.split()) / WORDS_PER_TOKEN)

    # Step 4: return the SAFER (bigger) estimate.
    return max(by_chars, by_words)


# =============================================================================
# Known limitations
# =============================================================================
# The string below is not assigned to anything, so Python ignores it at
# runtime. It is documentation only, kept next to the code it describes.
# The r"""...""" (raw string) keeps "\n" in the examples as two visible
# characters instead of a real line break.

r"""
KNOWN LIMITATIONS
=================

clean_text()
------------
1. Only "Page X of Y" footers are removed.
   Example: "- 2 -", "Page 2" or a running header like
   "F. No. CBIC-20001/4/2024-GST" repeated on every page stays in the text.
   Why: removing bare numbers or repeated lines safely needs the whole
   document (to see which lines repeat on every page). A bare-number rule
   was tried and dropped because it deleted real amounts and section
   numbers that sat alone on a line.

2. A real hyphen at the end of a line is deleted.
   Example: "e-\nway bill" -> "eway bill", "sub-\nsection" -> "subsection".
   Why: from the text alone we can't tell a word that pypdf broke across
   lines ("tax-\npayer") from a word that really has a hyphen ("e-way").
   We chose to fix the common case.
   Related: the rule only joins lowercase letters, so "2023-\n24" and
   "GSTR-\n3B" are not glued, but step 8 still turns their newline into a
   space: they come out as "2023- 24" and "GSTR- 3B". A financial year or
   form name broken across lines therefore gets a stray space.

3. Tables and lists turn into one long line (when keep_lines=False).
   Example: "Tax\n10,000\nInterest\n2,500" -> "Tax 10,000 Interest 2,500".
   Why: pypdf gives us plain text without table structure, and a single
   newline inside a table looks exactly like a wrapped line in a paragraph.
   Use keep_lines=True for field extraction. Proper tables need a layout
   parser (Docling), which ADR-012 defers until evals show tables failing.

4. A page break is treated as an ordinary line break.
   Example: a paragraph that ends at the bottom of page 1 is joined to the
   first paragraph of page 2 with a space.
   Why: "\x0c" becomes a single "\n" so that a sentence running across two
   pages stays whole. The cost is that a paragraph boundary at a page
   break is lost. Page numbers for citations are kept separately, because
   load_pdf() cleans one page at a time.

5. NFKC normalisation changes some characters.
   Example: "½" -> "1⁄2", "²" -> "2", full-width "１２" -> "12".
   Why: NFKC is what turns ligatures ("ﬁ" -> "fi") and non-breaking spaces
   into normal characters. These side effects are rare in GST notices and
   harmless for search.

6. It cannot fix text that was never extracted.
   Example: a scanned notice returns "" from pypdf, so clean_text("") -> "".
   Why: there is no text layer to clean. OCR (Tesseract) is a later step.

7. Removing a 'Page X of Y' line leaves a paragraph break.
   Example: 'tax is\nPage 1 of 3\ndue' -> 'tax is\n\ndue'.
   Why: the footer line is emptied, not deleted, so the newlines around it become 
   '\n\n'. A sentence that crosses a page footer is split into two paragraphs.

split_sentences()
-----------------
1. A sentence that really ends in an _ALWAYS_GLUE word is merged with the
   next one.
   Example: "The demand is under the said Sec. The reply is due." comes
   back as ONE sentence. "The answer is no. The taxpayer replied." too.
   Why: "Sec." is followed by a number in 99% of notices, so we always
   glue. Telling the rare exception apart needs grammar, not a word list.
   Rare in notices, and harmless for RAG chunking.

2. A sentence that ends in an abbreviation NOT in either set is split.
   Example: "As per Notfn. 12/2017-CT, rate is 18%." -> "As per Notfn." |
   "12/2017-CT, rate is 18%." ("notfn" is not in the sets).
   Why: the sets are hand-made from the abbreviations we have seen so far.
   Add new ones as you meet them in real circulars.

3. Sentences that start with a lowercase letter or a quote are not split.
   Example: "Reply was filed. e-Way bill was missing." stays as one
   sentence, and so does 'He said. "Pay now."'.
   Why: the regex only splits before A-Z, a digit or "(". Allowing
   lowercase would split after every abbreviation not in our sets.

4. Hindi sentences are not split.
   Example: "नोटिस जारी किया गया। उत्तर दें।" stays as one sentence.
   Why: Hindi ends sentences with the danda "।", not ".", and the regex
   only looks for ". ? !". Bilingual notices would need "।" added.

5. Short, risky abbreviations are not recognised.
   Example: "S. 73 applies. Pay now." -> "S." | "73 applies." | "Pay now."
   Why: "s", "p", "j", "ca", "re", "min" and "ex" were in the list once,
   but they are also ordinary words or names. With "ca" in the list,
   "The notice was sent to the CA. The reply was late." came back as ONE
   sentence. Missing a few abbreviations was the smaller evil.

6. It assumes the text was cleaned first.
   Example: split_sentences("Demand raised.\nPage 1 of 3\nReply now.")
   -> "Demand raised." | "Page 1 of 3\nReply now.": the footer and the
   newline end up inside a sentence.
   Why: one job per function. clean_text() handles layout, this handles
   sentences.

7. No split after '.)' or '."'.
   Example: 'Refer Sec. 16 (as amended.) The reply is late.' stays one sentence.
   Why: the regex only splits right after '. ? !', and here a bracket sits 
   between the period and the space.

approx_token_count()
--------------------
1. It underestimates non-English text.
   Example: "कारण बताओ नोटिस" (15 characters, 3 words) is estimated at 4
   tokens. Real tokenizers often need 2-3x more for Devanagari.
   Why: "4 characters per token" was measured on English. Tokenizers learn
   their vocabulary mostly from English, so other scripts break into many
   more, smaller pieces.

2. It underestimates IDs, codes and messy OCR text.
   Example: a GSTIN like "27AAPFU0939F1ZV" (15 characters, 1 word) is
   estimated at 4 tokens, but random-looking letter/digit mixes usually
   split into many more. OCR noise like "S3c. 7 3(l)" does the same.
   Why: these strings don't look like common English words, so the
   tokenizer has no single token for them.

3. It is not tied to any real tokenizer.
   Example: the same text can be a different number of tokens on Groq
   (Llama models) and on Gemini, and this function gives one number for
   both.
   Why: a real tokenizer adds a dependency (and a download) and is
   different for every provider. The router (ADR-003) can switch models,
   so a single cheap estimate is good enough for Week 1. Replacing it with
   a real tokenizer needs an ADR.

4. It overestimates on purpose for short, normal English.
   Example: "Pay now." (8 characters, 2 words) -> max(2, 3) = 3 tokens.
   Why: we return the bigger of the two estimates and round up. That
   makes chunks slightly smaller than needed, which is the safe direction.
"""
