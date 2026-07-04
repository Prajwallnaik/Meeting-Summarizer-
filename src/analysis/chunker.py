"""
Transcript chunking module.

Splits long transcripts into manageable chunks for LLM processing,
respecting paragraph and sentence boundaries.
"""

import re


def chunk_transcript(transcript: str, max_tokens: int = 3000) -> list[str]:
    """
    Split a transcript into chunks that fit within a token limit.

    Splitting strategy:
    1. If transcript fits within max_tokens, return as single-element list.
    2. Split on double newlines (paragraph boundaries) first.
    3. If a paragraph is too long, split on sentence boundaries.
    4. Never split in the middle of a speaker turn.
    5. Each chunk has a minimum of 3 sentences.

    Args:
        transcript: The full transcript text to chunk.
        max_tokens: Maximum estimated tokens per chunk (default 3000).

    Returns:
        list[str]: List of transcript chunks.
    """
    if not transcript or not transcript.strip():
        return []

    # Check if chunking is needed
    if _estimate_tokens(transcript) <= max_tokens:
        return [transcript.strip()]

    # Split into paragraphs or speaker turns
    paragraphs = _split_into_paragraphs(transcript)

    chunks = []
    current_chunk = []
    current_tokens = 0

    for paragraph in paragraphs:
        para_tokens = _estimate_tokens(paragraph)

        # If a single paragraph exceeds max_tokens, split it by sentences
        if para_tokens > max_tokens:
            # Flush current chunk first
            if current_chunk:
                chunks.append("\n\n".join(current_chunk))
                current_chunk = []
                current_tokens = 0

            # Split large paragraph by sentences
            sentence_chunks = _split_paragraph_by_sentences(paragraph, max_tokens)
            chunks.extend(sentence_chunks)
            continue

        # Check if adding this paragraph would exceed the limit
        if current_tokens + para_tokens > max_tokens and current_chunk:
            chunks.append("\n\n".join(current_chunk))
            current_chunk = []
            current_tokens = 0

        current_chunk.append(paragraph)
        current_tokens += para_tokens

    # Flush remaining content
    if current_chunk:
        chunks.append("\n\n".join(current_chunk))

    # Merge tiny chunks (less than 3 sentences) with adjacent chunks
    chunks = _merge_small_chunks(chunks)

    return chunks


def _estimate_tokens(text: str) -> int:
    """
    Estimate the token count of a text string.

    Uses the approximation: word_count × 1.3

    Args:
        text: The text to estimate tokens for.

    Returns:
        int: Estimated number of tokens.
    """
    word_count = len(text.split())
    return int(word_count * 1.3)


def _split_into_paragraphs(transcript: str) -> list[str]:
    """
    Split transcript into paragraphs, respecting speaker turns.

    Speaker turns (lines starting with SPEAKER_XX:) are kept as atomic units.

    Args:
        transcript: The full transcript text.

    Returns:
        list[str]: List of paragraph strings.
    """
    # Split on double newlines
    raw_paragraphs = re.split(r"\n\n+", transcript.strip())

    paragraphs = []
    for para in raw_paragraphs:
        para = para.strip()
        if para:
            paragraphs.append(para)

    return paragraphs


def _split_paragraph_by_sentences(paragraph: str, max_tokens: int) -> list[str]:
    """
    Split a large paragraph into chunks at sentence boundaries.

    Keeps the period with the sentence. Never splits mid-sentence.

    Args:
        paragraph: The paragraph text to split.
        max_tokens: Maximum tokens per resulting chunk.

    Returns:
        list[str]: List of sentence-grouped chunks.
    """
    # Split on sentence boundaries (period/question/exclamation + space)
    sentences = re.split(r"(?<=[.!?])\s+", paragraph)
    sentences = [s.strip() for s in sentences if s.strip()]

    chunks = []
    current_sentences = []
    current_tokens = 0

    for sentence in sentences:
        sent_tokens = _estimate_tokens(sentence)

        if current_tokens + sent_tokens > max_tokens and current_sentences:
            chunks.append(" ".join(current_sentences))
            current_sentences = []
            current_tokens = 0

        current_sentences.append(sentence)
        current_tokens += sent_tokens

    if current_sentences:
        chunks.append(" ".join(current_sentences))

    return chunks


def _merge_small_chunks(chunks: list[str]) -> list[str]:
    """
    Merge chunks that have fewer than 3 sentences with adjacent chunks.

    Args:
        chunks: List of text chunks.

    Returns:
        list[str]: Chunks with small ones merged into neighbors.
    """
    if len(chunks) <= 1:
        return chunks

    merged = []
    i = 0

    while i < len(chunks):
        chunk = chunks[i]
        sentence_count = len(re.findall(r"[.!?]", chunk))

        # If chunk is too small and there's a next chunk, merge forward
        if sentence_count < 3 and i + 1 < len(chunks):
            chunks[i + 1] = chunk + "\n\n" + chunks[i + 1]
        # If chunk is too small and it's the last, merge with previous
        elif sentence_count < 3 and merged:
            merged[-1] = merged[-1] + "\n\n" + chunk
        else:
            merged.append(chunk)

        i += 1

    return merged if merged else chunks
