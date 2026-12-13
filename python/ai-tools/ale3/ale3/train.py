"""Train a tiny BPE-tokenized GPT on ReAct trajectory text."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch
from tqdm import tqdm

from ale3.config import TrainConfig
from ale3.model import GPT
from ale3.tokenizer import BpeTokenizer


def pick_device(requested: str) -> torch.device:
    if requested == "cuda" and torch.cuda.is_available():
        return torch.device("cuda")
    if requested == "mps" and getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        return torch.device("mps")
    if requested == "auto":
        if torch.cuda.is_available():
            return torch.device("cuda")
        if getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
            return torch.device("mps")
        return torch.device("cpu")
    return torch.device("cpu")


def find_line_starts(text: str, tokenizer: BpeTokenizer, prefix: str) -> list[int]:
    """Token indices where a line begins with ``prefix``."""
    starts: list[int] = []
    search_at = 0
    while True:
        idx = text.find(prefix, search_at)
        if idx < 0:
            break
        if idx == 0 or text[idx - 1] == "\n":
            starts.append(len(tokenizer.encode(text[:idx])))
        search_at = idx + len(prefix)
    return starts


def find_episode_starts(text: str, tokenizer: BpeTokenizer) -> list[int]:
    """Token indices where a line begins with ``User:`` (episode boundaries)."""
    return find_line_starts(text, tokenizer, "User:")


def find_aligned_starts(text: str, tokenizer: BpeTokenizer) -> list[int]:
    """
    Positions the agent actually conditions on: episode starts and the token
    after each Observation line (next Thought / Action turn).
    """
    starts = find_episode_starts(text, tokenizer)
    # Start windows at the character after each full Observation line.
    search_at = 0
    while True:
        idx = text.find("Observation:", search_at)
        if idx < 0:
            break
        end = text.find("\n", idx)
        if end < 0:
            break
        starts.append(len(tokenizer.encode(text[: end + 1])))
        search_at = end + 1
    # de-dupe while preserving order
    seen: set[int] = set()
    out: list[int] = []
    for s in starts:
        if s not in seen:
            seen.add(s)
            out.append(s)
    return out


def get_batch(
    data: torch.Tensor,
    batch_size: int,
    block_size: int,
    device: torch.device,
    episode_starts: list[int] | None = None,
    episode_frac: float = 0.9,
) -> tuple[torch.Tensor, torch.Tensor]:
    """
    Sample training windows.

    Prefer windows aligned to agent turn boundaries (``User:`` / after
    ``Observation:``) so inference prompts match training contexts.
    """
    max_start = data.size(0) - block_size - 1
    if max_start < 0:
        raise ValueError(
            f"corpus too short ({data.size(0)} tokens) for block_size={block_size}"
        )

    valid_episodes: list[int] = []
    if episode_starts:
        valid_episodes = [s for s in episode_starts if 0 <= s <= max_start]

    starts: list[int] = []
    for _ in range(batch_size):
        use_episode = bool(valid_episodes) and torch.rand(1).item() < episode_frac
        if use_episode:
            starts.append(int(valid_episodes[int(torch.randint(0, len(valid_episodes), (1,)).item())]))
        else:
            starts.append(int(torch.randint(0, max_start + 1, (1,)).item()))

    ix = torch.tensor(starts, dtype=torch.long)
    x = torch.stack([data[i : i + block_size] for i in ix])
    y = torch.stack([data[i + 1 : i + block_size + 1] for i in ix])
    return x.to(device), y.to(device)


def train(config: TrainConfig) -> None:
    torch.manual_seed(config.seed)
    device = pick_device(config.device)

    text = Path(config.data_path).read_text(encoding="utf-8")
    print(f"training BPE tokenizer (target vocab_size={config.vocab_size})...")
    tokenizer = BpeTokenizer.train(text, vocab_size=config.vocab_size)
    data = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    episode_starts = find_aligned_starts(text, tokenizer)

    if data.size(0) <= config.block_size + 1:
        raise ValueError(
            f"corpus too short ({data.size(0)} tokens) for block_size={config.block_size}"
        )

    model = GPT(tokenizer.vocab_size, config).to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=config.learning_rate)

    ckpt_dir = Path(config.checkpoint_dir)
    ckpt_dir.mkdir(parents=True, exist_ok=True)

    print(
        f"device={device} | vocab={tokenizer.vocab_size} | "
        f"params={sum(p.numel() for p in model.parameters()):,} | "
        f"tokens={data.size(0):,} | episode_starts={len(episode_starts)}"
    )

    model.train()
    pbar = tqdm(range(1, config.max_steps + 1), desc="train")
    for step in pbar:
        xb, yb = get_batch(
            data,
            config.batch_size,
            config.block_size,
            device,
            episode_starts=episode_starts,
        )
        _, loss = model(xb, yb)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        optimizer.step()

        if step % config.eval_interval == 0 or step == 1:
            pbar.set_postfix(loss=f"{loss.item():.4f}")

    tokenizer.save(ckpt_dir / "tokenizer.json")
    torch.save(
        {
            "model_state": model.state_dict(),
            "config": config.__dict__,
            "vocab_size": tokenizer.vocab_size,
        },
        ckpt_dir / "model.pt",
    )
    print(f"saved checkpoint to {ckpt_dir}/")


def load_model(checkpoint_dir: Path, device: torch.device) -> tuple[GPT, BpeTokenizer]:
    tok_path = checkpoint_dir / "tokenizer.json"
    model_path = checkpoint_dir / "model.pt"
    if not tok_path.exists() or not model_path.exists():
        raise FileNotFoundError(
            f"missing checkpoint files in {checkpoint_dir} "
            "(expected tokenizer.json and model.pt). Run train.py first."
        )

    tokenizer = BpeTokenizer.load(tok_path)
    ckpt = torch.load(model_path, map_location=device, weights_only=False)
    cfg_dict = ckpt["config"]
    train_config = TrainConfig(
        **{k: cfg_dict[k] for k in TrainConfig.__dataclass_fields__ if k in cfg_dict}
    )
    model = GPT(ckpt["vocab_size"], train_config)
    model.load_state_dict(ckpt["model_state"])
    model.to(device)
    model.eval()
    return model, tokenizer


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", default=TrainConfig.data_path)
    parser.add_argument("--checkpoint-dir", default=TrainConfig.checkpoint_dir)
    parser.add_argument("--block-size", type=int, default=TrainConfig.block_size)
    parser.add_argument("--n-embd", type=int, default=TrainConfig.n_embd)
    parser.add_argument("--n-layer", type=int, default=TrainConfig.n_layer)
    parser.add_argument("--n-head", type=int, default=TrainConfig.n_head)
    parser.add_argument("--dropout", type=float, default=TrainConfig.dropout)
    parser.add_argument("--batch-size", type=int, default=TrainConfig.batch_size)
    parser.add_argument("--lr", type=float, default=TrainConfig.learning_rate)
    parser.add_argument("--max-steps", type=int, default=TrainConfig.max_steps)
    parser.add_argument("--eval-interval", type=int, default=TrainConfig.eval_interval)
    parser.add_argument(
        "--vocab-size",
        type=int,
        default=TrainConfig.vocab_size,
        help="BPE vocabulary size (256 base bytes + merges)",
    )
    parser.add_argument("--seed", type=int, default=TrainConfig.seed)
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "cpu", "cuda", "mps"],
        help="compute device (auto picks cuda/mps/cpu)",
    )
    args = parser.parse_args()

    config = TrainConfig(
        data_path=args.data,
        checkpoint_dir=args.checkpoint_dir,
        block_size=args.block_size,
        n_embd=args.n_embd,
        n_layer=args.n_layer,
        n_head=args.n_head,
        dropout=args.dropout,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        max_steps=args.max_steps,
        eval_interval=args.eval_interval,
        vocab_size=args.vocab_size,
        seed=args.seed,
        device=args.device,
    )
    train(config)


if __name__ == "__main__":
    main()
