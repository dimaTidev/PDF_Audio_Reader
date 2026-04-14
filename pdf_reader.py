import re
import statistics
import fitz  # PyMuPDF


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

Section = dict  # {"index": int, "title": str, "text": str}


# ---------------------------------------------------------------------------
# Public: whole-document extraction (existing behaviour)
# ---------------------------------------------------------------------------

def extract_text(pdf_path: str) -> str:
    doc = fitz.open(pdf_path)
    pages = []
    for page in doc:
        pages.append(page.get_text())
    doc.close()
    return _clean("\n".join(pages))


def _clean(text: str) -> str:
    # Fix hyphenated line breaks (word- \nword → word word)
    text = re.sub(r"-\n(\w)", r"\1", text)
    # Collapse single newlines into spaces (paragraph continuation)
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    # Collapse multiple blank lines into one paragraph break
    text = re.sub(r"\n{2,}", "\n\n", text)
    # Remove page numbers (standalone number lines)
    text = re.sub(r"^\s*\d+\s*$", "", text, flags=re.MULTILINE)
    # Normalize whitespace
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


# ---------------------------------------------------------------------------
# Public: section-based extraction
# ---------------------------------------------------------------------------

def extract_sections(pdf_path: str) -> list[Section]:
    """Return a list of sections, each with an index, title, and cleaned text.

    Detection priority:
    1. PDF table-of-contents bookmarks (most reliable for tagged books).
    2. Font-size heuristics (fallback when the PDF has no TOC).
    """
    doc = fitz.open(pdf_path)
    toc = doc.get_toc()  # [[level, title, page_1based], ...]
    top_level = [e for e in toc if e[0] == 1]
    if top_level:
        sections = _find_sections_by_toc(doc, top_level)
    else:
        sections = _find_sections_by_fonts(doc)
    doc.close()
    return sections


def _find_sections_by_toc(doc: fitz.Document, toc_entries: list) -> list[Section]:
    """Build sections from the PDF's built-in TOC bookmarks."""
    page_count = doc.page_count
    sections: list[Section] = []

    for i, (_, title, start_page_1based) in enumerate(toc_entries):
        start = start_page_1based - 1  # convert to 0-based
        # End is the start of the next top-level entry, or the last page
        if i + 1 < len(toc_entries):
            end = toc_entries[i + 1][2] - 1  # exclusive, 0-based
        else:
            end = page_count

        text = _extract_page_range_text(doc, start, end)
        if not text.strip():
            continue
        sections.append({"index": len(sections) + 1, "title": title.strip(), "text": text})

    return sections


def _find_sections_by_fonts(doc: fitz.Document) -> list[Section]:
    """Detect section boundaries by finding headings via font-size analysis."""
    # First pass: collect all span sizes to determine median body text size
    all_sizes: list[float] = []
    for page in doc:
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:  # type 0 = text
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    size = span.get("size", 0)
                    if size > 0:
                        all_sizes.append(size)

    if not all_sizes:
        # No font info available; treat the whole doc as one section
        full_text = _extract_page_range_text(doc, 0, doc.page_count)
        return [{"index": 1, "title": "Full Document", "text": full_text}]

    body_size = statistics.median(all_sizes)
    heading_threshold = body_size * 1.25

    # Second pass: walk pages and split on heading spans
    sections: list[Section] = []
    current_title = "Introduction"
    current_pages: list[int] = []

    def _flush(title: str, pages: list[int]) -> None:
        if not pages:
            return
        text = _extract_page_range_text(doc, pages[0], pages[-1] + 1)
        if text.strip():
            sections.append({"index": len(sections) + 1, "title": title, "text": text})

    for page_num, page in enumerate(doc):
        page_is_heading = False
        for block in page.get_text("dict")["blocks"]:
            if block.get("type") != 0:
                continue
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    size = span.get("size", 0)
                    flags = span.get("flags", 0)
                    is_bold = bool(flags & 2**4)  # bit 4 = bold
                    text = span.get("text", "").strip()
                    if size >= heading_threshold and is_bold and text and not page_is_heading:
                        # This page starts a new section
                        _flush(current_title, current_pages)
                        current_title = text
                        current_pages = [page_num]
                        page_is_heading = True
                        break
                if page_is_heading:
                    break

        if not page_is_heading:
            current_pages.append(page_num)

    _flush(current_title, current_pages)
    return sections


def _extract_page_range_text(doc: fitz.Document, start: int, end: int) -> str:
    """Extract and clean text from pages [start, end) (0-based, end exclusive)."""
    pages = []
    for page_num in range(start, min(end, doc.page_count)):
        pages.append(doc[page_num].get_text())
    return _clean("\n".join(pages))


# ---------------------------------------------------------------------------
# Public: name sanitisation (used by main.py too)
# ---------------------------------------------------------------------------

def sanitize_name(title: str) -> str:
    """Return a filesystem-safe version of a section title."""
    # Remove characters illegal on Windows/Linux filesystems
    safe = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", title)
    # Collapse whitespace to underscores
    safe = re.sub(r"\s+", "_", safe.strip())
    # Remove leading dots/underscores
    safe = safe.lstrip("._")
    # Truncate
    return safe[:60] or "Section"


# ---------------------------------------------------------------------------
# Chunking
# ---------------------------------------------------------------------------

def chunk_text(text: str, max_chars: int = 500) -> list[str]:
    """Split text into sentence-boundary-aligned chunks."""
    # Split on sentence endings
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks: list[str] = []
    current = ""
    for sentence in sentences:
        if len(current) + len(sentence) + 1 > max_chars and current:
            chunks.append(current.strip())
            current = sentence
        else:
            current = (current + " " + sentence).strip() if current else sentence
    if current:
        chunks.append(current.strip())
    return chunks
