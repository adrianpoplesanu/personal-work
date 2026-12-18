from __future__ import annotations

import pytest

from ale4.config import load_config

SAMPLE_TEXT = """*** START OF THE PROJECT GUTENBERG EBOOK TEST ***

CHAPTER I.
Down the Rabbit-Hole

Alice was beginning to get very tired of sitting by her sister on the
bank, and of having nothing to do: once or twice she had peeped into
the book her sister was reading, but it had no pictures or
conversations in it, "and what is the use of a book," thought Alice
"without pictures or conversations?"

So she was considering in her own mind (as well as she could, for the
hot day made her feel very sleepy and stupid), whether the pleasure of
making a daisy-chain would be worth the trouble of getting up and
picking the daisies, when suddenly a White Rabbit with pink eyes ran
close by her.

There was nothing so very remarkable in that; nor did Alice think it so
very much out of the way to hear the Rabbit say to itself, "Oh dear!
Oh dear! I shall be late!"

*** END OF THE PROJECT GUTENBERG EBOOK TEST ***
License text that must be removed.
"""


@pytest.fixture
def tiny_cfg(tmp_path):
    """Config for a very small scratch model, writing everything under tmp_path, on CPU."""
    cfg = load_config(None, [
        "project=test",
        "title=a test book",
        "mode=scratch",
        "device=cpu",
        f"paths.input_dir={tmp_path / 'input'}",
        f"paths.data_dir={tmp_path / 'data'}",
        f"paths.checkpoint_dir={tmp_path / 'ckpt'}",
        "ingest.chunk_chars=300",
        "ingest.chunk_overlap=50",
        "ingest.min_chunk_chars=20",
        "tokenizer.vocab_size=400",
        "tokenizer.min_frequency=1",
        "scratch.presets.tiny={n_layer: 2, n_head: 2, n_embd: 32, block_size: 256}",
        "pretrain.max_steps=3",
        "pretrain.batch_size=2",
        "pretrain.seq_len=64",
        "pretrain.eval_every=2",
        "pretrain.eval_batches=1",
        "sft.epochs=1",
        "sft.batch_size=2",
        "sft.context_k=1",
        "dpo.epochs=1",
        "dpo.batch_size=1",
        "dpo.grad_accum=1",
    ])
    (tmp_path / "input").mkdir()
    (tmp_path / "input" / "book.txt").write_text(SAMPLE_TEXT * 3)
    return cfg
