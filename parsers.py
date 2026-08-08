"""
Milestone 2: turn mixed-format documents into clean, structured text.

Every parser below produces the same shape (ParsedDocument -> list of
TextBlocks), regardless of source format. That's the point: everything
downstream (chunking, embedding, retrieval) can work against one uniform
shape and never needs to know or care whether a piece of text originally
came from a PDF, a Word doc, or a webpage.

Each TextBlock carries a "locator" - where in the original document this
text came from (a page number, a heading). This is what lets later
milestones produce real citations ("handbook.pdf, page 4") instead of just
"somewhere in this file."
"""

from dataclasses import dataclass, field
from pathlib import Path
import re

from bs4 import BeautifulSoup
from docx import Document as DocxDocument
from pypdf import PdfReader


@dataclass
class TextBlock:
    text: str
    locator: str  # e.g. "page 3", "## Setup", or "" if the doc has no substructure


@dataclass
class ParsedDocument:
    source_path: str
    format: str  # 'txt' | 'md' | 'html' | 'pdf' | 'docx'
    blocks: list[TextBlock] = field(default_factory=list)


def parse_txt(path: Path) -> ParsedDocument:
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    return ParsedDocument(str(path), "txt", [TextBlock(text, "")])


def parse_md(path: Path) -> ParsedDocument:
    raw = path.read_text(encoding="utf-8", errors="replace")

    # Split on markdown headings (#, ##, ###...) while keeping the heading
    # text itself as the locator for the block that follows it.
    # Anything before the first heading becomes one locator-less block.
    heading_pattern = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)
    matches = list(heading_pattern.finditer(raw))

    if not matches:
        return ParsedDocument(str(path), "md", [TextBlock(raw.strip(), "")])

    blocks = []
    preamble = raw[: matches[0].start()].strip()
    if preamble:
        blocks.append(TextBlock(preamble, ""))

    for i, match in enumerate(matches):
        heading_text = match.group(2).strip()
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw)
        body = raw[start:end].strip()
        blocks.append(TextBlock(body, heading_text))

    return ParsedDocument(str(path), "md", blocks)


def parse_html(path: Path) -> ParsedDocument:
    raw = path.read_text(encoding="utf-8", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")

    # Strip elements that are never real content.
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()

    headings = soup.find_all(["h1", "h2", "h3"])
    if not headings:
        text = soup.get_text(separator="\n", strip=True)
        return ParsedDocument(str(path), "html", [TextBlock(text, "")])

    blocks = []
    for i, heading in enumerate(headings):
        heading_text = heading.get_text(strip=True)
        # Collect all text between this heading and the next one.
        parts = []
        for sibling in heading.find_next_siblings():
            if sibling in headings[i + 1:]:
                break
            parts.append(sibling.get_text(separator="\n", strip=True))
        body = "\n".join(p for p in parts if p)
        blocks.append(TextBlock(body, heading_text))

    return ParsedDocument(str(path), "html", blocks)


def parse_pdf(path: Path) -> ParsedDocument:
    reader = PdfReader(str(path))
    blocks = []
    for i, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if text:
            blocks.append(TextBlock(text, f"page {i + 1}"))
    return ParsedDocument(str(path), "pdf", blocks)


def parse_docx(path: Path) -> ParsedDocument:
    doc = DocxDocument(str(path))
    blocks = []
    current_heading = ""
    current_lines: list[str] = []

    def flush():
        body = "\n".join(current_lines).strip()
        if body:
            blocks.append(TextBlock(body, current_heading))

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        if para.style.name.startswith("Heading"):
            flush()
            current_heading = text
            current_lines = []
        else:
            current_lines.append(text)
    flush()

    return ParsedDocument(str(path), "docx", blocks)


_PARSERS = {
    ".txt": parse_txt,
    ".md": parse_md,
    ".html": parse_html,
    ".htm": parse_html,
    ".pdf": parse_pdf,
    ".docx": parse_docx,
}


def parse_document(path: str | Path) -> ParsedDocument:
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix not in _PARSERS:
        raise ValueError(f"No parser for file type: {suffix}")
    return _PARSERS[suffix](path)
