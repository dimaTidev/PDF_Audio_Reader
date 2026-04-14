import re
import fitz  # PyMuPDF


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
