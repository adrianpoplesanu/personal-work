"""Tests for BpeTokenizer."""

from __future__ import annotations

from pathlib import Path

import pytest

from ale3.tokenizer import BpeTokenizer


def test_round_trip() -> None:
    text = "User: What is 2 + 2?\nAction: calc[2 + 2]\n"
    tok = BpeTokenizer.train(text, vocab_size=300)
    assert tok.decode(tok.encode(text)) == text


def test_vocab_grows_with_merges() -> None:
    text = "low low low low lower lower newest newest newest"
    tok = BpeTokenizer.train(text, vocab_size=280)
    assert tok.vocab_size >= 256
    assert tok.vocab_size <= 280
    assert len(tok.merges) == tok.vocab_size - 256


def test_save_load(tmp_path: Path) -> None:
    text = "Action: finish[ok]\nThought: done\n"
    tok = BpeTokenizer.train(text, vocab_size=280)
    path = tmp_path / "tokenizer.json"
    tok.save(path)
    loaded = BpeTokenizer.load(path)
    assert loaded.vocab_size == tok.vocab_size
    assert loaded.encode(text) == tok.encode(text)


def test_load_rejects_old_char_tokenizer(tmp_path: Path) -> None:
    path = tmp_path / "tokenizer.json"
    path.write_text('{"chars": ["a", "b", "c"]}', encoding="utf-8")
    with pytest.raises(ValueError, match="character tokenizer"):
        BpeTokenizer.load(path)
