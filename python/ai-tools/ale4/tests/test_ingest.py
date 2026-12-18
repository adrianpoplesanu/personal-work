from ale4.data.ingest import chunk_text, strip_gutenberg, unwrap_lines

from conftest import SAMPLE_TEXT


def test_strip_gutenberg_removes_header_and_license():
    text = strip_gutenberg(SAMPLE_TEXT)
    assert "START OF" not in text
    assert "License text" not in text
    assert "Down the Rabbit-Hole" in text


def test_unwrap_lines_joins_paragraph_lines():
    text = unwrap_lines("one\ntwo\n\nthree\nfour\n")
    assert text == "one two\n\nthree four"


def test_chunk_text_respects_size_and_overlaps():
    paragraphs = [f"Paragraph {i} " + "word " * 20 for i in range(10)]
    chunks = chunk_text("\n\n".join(paragraphs), size=300, overlap=150)
    assert len(chunks) > 1
    assert all(len(c) <= 300 for c in chunks)
    first_last_par = chunks[0].split("\n\n")[-1]
    assert chunks[1].startswith(first_last_par)


def test_chunk_text_splits_long_paragraph():
    long_paragraph = "This is a sentence. " * 100
    chunks = chunk_text(long_paragraph, size=200, overlap=0)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
