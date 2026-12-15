"""Split scraped pages into small, self-contained chunks for retrieval.

Strategy:
  1. Split each page at markdown headings (#, ##, ...), remembering the heading path.
  2. Within a section, pack whole paragraphs/lists together up to MAX_WORDS.
     A paragraph that is too long on its own is split at sentence boundaries.
  3. Merge tiny neighbouring chunks (under MIN_WORDS) so we don't index fragments.

Pages with no headings (e.g. hand-copied text) are chunked by paragraph.
Pure functions, no network calls, so they are easy to test.
"""
import re

MAX_WORDS = 250
MIN_WORDS = 60

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")


def word_count(text: str) -> int:
    return len(text.split())


def split_sections(text: str) -> list[tuple[str, str]]:
    """Return [(heading_path, body), ...]. heading_path looks like 'Title > Subheading'."""
    sections: list[tuple[str, str]] = []
    stack: list[tuple[int, str]] = []  # (level, heading text)
    body: list[str] = []

    def flush() -> None:
        content = "\n".join(body).strip()
        if content:
            sections.append((" > ".join(h for _, h in stack), content))
        body.clear()

    for line in text.splitlines():
        match = HEADING_RE.match(line)
        if match:
            flush()
            level, heading = len(match.group(1)), match.group(2)
            while stack and stack[-1][0] >= level:
                stack.pop()
            stack.append((level, heading))
        else:
            body.append(line)
    flush()
    return sections


def _split_long_paragraph(paragraph: str, max_words: int) -> list[str]:
    """Split one oversized paragraph at sentence boundaries."""
    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    pieces, current = [], []
    for sentence in sentences:
        if current and word_count(" ".join(current + [sentence])) > max_words:
            pieces.append(" ".join(current))
            current = []
        current.append(sentence)
    if current:
        pieces.append(" ".join(current))
    return pieces


def pack_paragraphs(body: str, max_words: int = MAX_WORDS) -> list[str]:
    """Group paragraphs (blocks separated by blank lines) into chunks <= max_words."""
    blocks: list[str] = []
    for paragraph in re.split(r"\n\s*\n", body):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if word_count(paragraph) > max_words:
            blocks.extend(_split_long_paragraph(paragraph, max_words))
        else:
            blocks.append(paragraph)

    chunks, current = [], []
    for block in blocks:
        if current and word_count("\n\n".join(current + [block])) > max_words:
            chunks.append("\n\n".join(current))
            current = []
        current.append(block)
    if current:
        chunks.append("\n\n".join(current))
    return chunks


def chunk_document(doc: dict, max_words: int = MAX_WORDS, min_words: int = MIN_WORDS) -> list[dict]:
    """Turn one raw document (from data/raw/*.json) into a list of chunk dicts."""
    raw_chunks: list[tuple[str, str]] = []  # (heading, text)
    for heading, body in split_sections(doc["text"]):
        for piece in pack_paragraphs(body, max_words):
            raw_chunks.append((heading, piece))

    # Merge tiny chunks into the one after them (or before, for the last one).
    merged: list[tuple[str, str]] = []
    for heading, text in raw_chunks:
        if merged and word_count(merged[-1][1]) < min_words and (
            word_count(merged[-1][1]) + word_count(text) <= max_words * 1.2
        ):
            prev_heading, prev_text = merged.pop()
            label = f"{prev_heading}\n\n" if prev_heading and prev_heading != heading else ""
            merged.append((prev_heading, f"{prev_text}\n\n{label}{text}".strip()))
        else:
            merged.append((heading, text))

    chunks = []
    for index, (heading, text) in enumerate(merged):
        chunks.append(
            {
                "chunk_id": f"{doc['id']}-{index:03d}",
                "source_id": doc["id"],
                "org": doc.get("org"),
                "scope": doc.get("scope"),
                "url": doc.get("url"),
                "title": doc.get("title"),
                "page_date": doc.get("page_date"),
                "scraped_at": doc.get("scraped_at"),
                "manual": doc.get("manual", False),
                "heading": heading or None,
                "text": text,
                "word_count": word_count(text),
            }
        )
    return chunks


def embedding_text(chunk: dict) -> str:
    """Text to embed: page title and heading give each chunk its context."""
    header = " | ".join(part for part in (chunk.get("title"), chunk.get("heading")) if part)
    return f"{header}\n{chunk['text']}" if header else chunk["text"]
