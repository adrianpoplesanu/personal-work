"""Smoke test: one training step on tiny trajectory text."""

from __future__ import annotations

from pathlib import Path

import torch

from ale3.config import TrainConfig
from ale3.model import GPT
from ale3.tokenizer import BpeTokenizer
from ale3.train import find_episode_starts, get_batch


def test_find_episode_starts() -> None:
    text = "User: a?\nThought: x\nAction: finish[a]\n\nUser: b?\nThought: y\nAction: finish[b]\n"
    tokenizer = BpeTokenizer.train(text, vocab_size=300)
    starts = find_episode_starts(text, tokenizer)
    assert starts[0] == 0
    assert len(starts) == 2
    assert starts[1] == len(tokenizer.encode(text[: text.index("User: b?")]))


def test_one_train_step(tmp_path: Path) -> None:
    text = (Path(__file__).resolve().parents[1] / "data" / "trajectories.txt").read_text(
        encoding="utf-8"
    )
    # Use a short repeated corpus so block_size fits
    corpus = (text[:800] + "\n") * 4
    config = TrainConfig(
        block_size=32,
        n_embd=32,
        n_layer=1,
        n_head=4,
        dropout=0.0,
        batch_size=2,
        vocab_size=300,
    )
    tokenizer = BpeTokenizer.train(corpus, vocab_size=config.vocab_size)
    data = torch.tensor(tokenizer.encode(corpus), dtype=torch.long)
    assert data.size(0) > config.block_size + 1
    episode_starts = find_episode_starts(corpus, tokenizer)
    assert episode_starts

    model = GPT(tokenizer.vocab_size, config)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    xb, yb = get_batch(
        data,
        config.batch_size,
        config.block_size,
        torch.device("cpu"),
        episode_starts=episode_starts,
    )
    _, loss = model(xb, yb)
    assert loss is not None
    loss.backward()
    optimizer.step()
    assert loss.item() > 0.0
