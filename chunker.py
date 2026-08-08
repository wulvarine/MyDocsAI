"""
Milestone 3, step 1: cut parsed document blocks into retrieval-sized chunks.

A block from parsers.py can be an entire PDF page or doc section - too
coarse to embed as a single vector without blurring its meaning. This
splits each block further, snapping cuts to whitespace so words are never
split mid-way, and keeps a small overlap between consecutive chunks so an
idea that falls on a boundary isn't lost from both sides.

Chunking never merges across blocks - a chunk always belongs to exactly
one locator (page/heading), so citations stay precise.

split_text() is also reused directly by summarize.py's map-reduce path
(milestone 7), with a much larger max_chars - the splitting mechanism
(cut at whitespace near a size limit) is generic; the right chunk *size*
depends on the purpose (small for embedding precision here, large for
minimizing LLM calls there).
"""

from dataclasses import dataclass

from parsers import ParsedDocument

MAX_CHARS = 800
OVERLAP_CHARS = 100


@dataclass
class Chunk:
    chunk_id: str
    text: str
    source_path: str
    format: str
    locator: str


def split_text(text: str, max_chars: int = MAX_CHARS, overlap_chars: int = OVERLAP_CHARS) -> list[str]:
    text = text.strip()
    if len(text) <= max_chars:
        return [text] if text else []

    pieces = []
    start = 0
    while start < len(text):
        end = start + max_chars
        if end < len(text):
            # Don't cut a word in half - back up to the last space before the limit.
            snap = text.rfind(" ", start, end)
            if snap > start:
                end = snap
        piece = text[start:end].strip()
        if piece:
            pieces.append(piece)
        if end >= len(text):
            break
        start = end - overlap_chars  # step back so the next chunk overlaps this one
    return pieces


def chunk_document(doc: ParsedDocument) -> list[Chunk]:
    chunks = []
    for block_index, block in enumerate(doc.blocks):
        pieces = split_text(block.text)
        for piece_index, piece in enumerate(pieces):
            chunk_id = f"{doc.source_path}::block{block_index}::chunk{piece_index}"
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    text=piece,
                    source_path=doc.source_path,
                    format=doc.format,
                    locator=block.locator,
                )
            )
    return chunks
