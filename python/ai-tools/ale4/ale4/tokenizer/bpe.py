"""Byte-level BPE tokenizer (HuggingFace `tokenizers`) and chat template for scratch models."""

from __future__ import annotations

from typing import Iterable

from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

from ale4.config import get_paths

PAD = "<|pad|>"
EOT = "<|endoftext|>"
SYSTEM = "<|system|>"
USER = "<|user|>"
ASSISTANT = "<|assistant|>"
END = "<|end|>"
SPECIAL_TOKENS = [PAD, EOT, SYSTEM, USER, ASSISTANT, END]

_ROLE_TOKENS = {"system": SYSTEM, "user": USER, "assistant": ASSISTANT}


def train_bpe(texts: Iterable[str], vocab_size: int, min_frequency: int = 2) -> Tokenizer:
    tokenizer = Tokenizer(models.BPE())
    tokenizer.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
    tokenizer.decoder = decoders.ByteLevel()
    trainer = trainers.BpeTrainer(
        vocab_size=vocab_size,
        min_frequency=min_frequency,
        special_tokens=SPECIAL_TOKENS,
        initial_alphabet=pre_tokenizers.ByteLevel.alphabet(),
        show_progress=False,
    )
    tokenizer.train_from_iterator(texts, trainer=trainer)
    return tokenizer


def render_chat(messages: list[dict], add_generation_prompt: bool = True) -> str:
    parts = [f"{_ROLE_TOKENS[m['role']]}\n{m['content']}{END}\n" for m in messages]
    if add_generation_prompt:
        parts.append(f"{ASSISTANT}\n")
    return "".join(parts)


def train_tokenizer(cfg: dict) -> None:
    paths = get_paths(cfg)
    docs = sorted(paths.corpus_dir.glob("*.txt"))
    if not docs:
        raise FileNotFoundError(f"No corpus in {paths.corpus_dir}; run `ale4 ingest` first.")
    texts = [d.read_text(encoding="utf-8") for d in docs]
    tok_cfg = cfg["tokenizer"]
    tokenizer = train_bpe(texts, tok_cfg["vocab_size"], tok_cfg["min_frequency"])
    paths.tokenizer.parent.mkdir(parents=True, exist_ok=True)
    tokenizer.save(str(paths.tokenizer))
    n_tokens = sum(len(tokenizer.encode(t).ids) for t in texts)
    n_chars = sum(len(t) for t in texts)
    print(
        f"Trained BPE with {tokenizer.get_vocab_size()} tokens -> {paths.tokenizer}\n"
        f"Corpus: {n_chars:,} chars = {n_tokens:,} tokens ({n_chars / max(n_tokens, 1):.2f} chars/token)"
    )
