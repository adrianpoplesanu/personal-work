"""Teach the language model to predict the next character."""

import argparse
import math
from dataclasses import asdict
from pathlib import Path

import torch

from config import PRESETS, ModelConfig
from data import load_text, make_batch, split_ids
from model import LanguageModel
from tokenizer import CharTokenizer


def parse_args() -> argparse.Namespace:
    preset_help = ", ".join(sorted(PRESETS))
    parser = argparse.ArgumentParser(description="Train the character language model.")
    parser.add_argument("--data", default="data/sample.txt", help="UTF-8 text file")
    parser.add_argument("--preset", choices=sorted(PRESETS), default="laptop")
    parser.add_argument("--steps", type=int, default=None, help=f"override the {preset_help} preset")
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--block-size", type=int, default=None, help="characters of memory")
    parser.add_argument("--n-layer", type=int, default=None, help="transformer blocks")
    parser.add_argument("--n-head", type=int, default=None, help="attention heads per block")
    parser.add_argument("--n-embd", type=int, default=None, help="vector width")
    parser.add_argument("--dropout", type=float, default=None)
    parser.add_argument("--learning-rate", type=float, default=None)
    parser.add_argument("--weight-decay", type=float, default=None)
    parser.add_argument("--eval-interval", type=int, default=50)
    parser.add_argument("--eval-batches", type=int, default=8)
    parser.add_argument("--grad-clip", type=float, default=1.0)
    parser.add_argument("--val-fraction", type=float, default=0.1)
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default="auto", help="auto, cpu, cuda, or mps")
    parser.add_argument("--checkpoint-dir", default="checkpoints")
    return parser.parse_args()


def resolve(args: argparse.Namespace) -> dict:
    preset = PRESETS[args.preset]
    preset_keys = (
        "block_size",
        "n_layer",
        "n_head",
        "n_embd",
        "dropout",
        "batch_size",
        "steps",
        "learning_rate",
        "weight_decay",
    )
    settings = {
        key: preset[key] if getattr(args, key) is None else getattr(args, key) for key in preset_keys
    }
    settings.update(
        {
            "preset": args.preset,
            "data": args.data,
            "eval_interval": args.eval_interval,
            "eval_batches": args.eval_batches,
            "grad_clip": args.grad_clip,
            "val_fraction": args.val_fraction,
            "seed": args.seed,
            "device": args.device,
            "checkpoint_dir": args.checkpoint_dir,
        }
    )
    if not 0 < settings["val_fraction"] < 0.5:
        raise SystemExit("--val-fraction must be greater than 0 and less than 0.5")
    if settings["steps"] < 1 or settings["batch_size"] < 1:
        raise SystemExit("--steps and --batch-size must be at least 1")
    if settings["eval_interval"] < 1 or settings["eval_batches"] < 1:
        raise SystemExit("--eval-interval and --eval-batches must be at least 1")
    return settings


def pick_device(name: str) -> torch.device:
    if name != "auto":
        return torch.device(name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def set_seed(seed: int) -> None:
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def build_optimizer(model: LanguageModel, learning_rate: float, weight_decay: float) -> torch.optim.AdamW:
    """Decay the matrices. Leave biases and layer-norm scales alone."""
    decaying: list[torch.nn.Parameter] = []
    plain: list[torch.nn.Parameter] = []
    for param in model.parameters():
        if not param.requires_grad:
            continue
        if param.ndim >= 2:
            decaying.append(param)
        else:
            plain.append(param)
    return torch.optim.AdamW(
        [
            {"params": decaying, "weight_decay": weight_decay},
            {"params": plain, "weight_decay": 0.0},
        ],
        lr=learning_rate,
        betas=(0.9, 0.95),
    )


@torch.no_grad()
def estimate_loss(
    model: LanguageModel,
    splits: dict[str, torch.Tensor],
    settings: dict,
    device: torch.device,
) -> dict[str, float]:
    """Average the loss over a handful of random batches. Dropout is off."""
    model.eval()
    scores: dict[str, float] = {}
    for name, ids in splits.items():
        total = 0.0
        for _ in range(settings["eval_batches"]):
            inputs, targets = make_batch(
                ids, settings["block_size"], settings["batch_size"], device
            )
            _logits, loss = model(inputs, targets)
            total += loss.item()
        scores[name] = total / settings["eval_batches"]
    model.train()
    return scores


def save_checkpoint(
    path: Path,
    model: LanguageModel,
    tokenizer: CharTokenizer,
    step: int,
    val_loss: float,
) -> None:
    torch.save(
        {
            "model": model.state_dict(),
            "model_config": asdict(model.config),
            "tokenizer": tokenizer.state_dict(),
            "step": step,
            "val_loss": val_loss,
        },
        path,
    )


def show_example(tokenizer: CharTokenizer, train_ids: torch.Tensor, block_size: int) -> None:
    preview = min(12, block_size)
    chars = tokenizer.decode(train_ids[:preview].tolist())
    mapping = " ".join(f"{ch!r}:{tokenizer.stoi[ch]}" for ch in chars)
    window = tokenizer.decode(train_ids[:block_size].tolist())
    target = tokenizer.decode(train_ids[1 : block_size + 1].tolist())
    print("first characters and their ids:")
    print(f"  {mapping}")
    print("one training window, and the targets shifted forward by one character:")
    print(f"  input:  {window!r}")
    print(f"  target: {target!r}")


def main() -> None:
    args = parse_args()
    settings = resolve(args)
    set_seed(settings["seed"])
    device = pick_device(settings["device"])

    text = load_text(settings["data"])
    tokenizer = CharTokenizer(text)
    ids = torch.tensor(tokenizer.encode(text), dtype=torch.long)
    train_ids, val_ids = split_ids(ids, settings["val_fraction"], settings["block_size"])

    model = LanguageModel(
        ModelConfig(
            vocab_size=tokenizer.vocab_size,
            block_size=settings["block_size"],
            n_layer=settings["n_layer"],
            n_head=settings["n_head"],
            n_embd=settings["n_embd"],
            dropout=settings["dropout"],
        )
    ).to(device)
    optimizer = build_optimizer(model, settings["learning_rate"], settings["weight_decay"])

    print(f"device: {device}")
    print(f"preset: {settings['preset']}")
    print(f"characters: {len(ids)} total, {len(train_ids)} train, {len(val_ids)} held out")
    print(f"vocabulary: {tokenizer.vocab_size} characters")
    print(f"parameters: {model.parameter_count():,}")
    print(
        "a model that assigns every character the same probability "
        f"sits near loss {math.log(tokenizer.vocab_size):.3f}"
    )
    print(
        "settings: "
        + ", ".join(
            f"{key}={settings[key]}"
            for key in (
                "steps",
                "batch_size",
                "block_size",
                "n_layer",
                "n_head",
                "n_embd",
                "dropout",
                "learning_rate",
                "weight_decay",
            )
        )
    )
    show_example(tokenizer, train_ids, settings["block_size"])

    checkpoint_dir = Path(settings["checkpoint_dir"])
    checkpoint_dir.mkdir(parents=True, exist_ok=True)
    latest_path = checkpoint_dir / "latest.pt"
    best_path = checkpoint_dir / "best.pt"
    print(f"checkpoints: {latest_path} and {best_path}")
    print("a new run replaces both files")

    splits = {"train": train_ids, "val": val_ids}
    best_val = float("inf")

    def evaluate(step: int) -> None:
        nonlocal best_val
        losses = estimate_loss(model, splits, settings, device)
        marker = ""
        if losses["val"] < best_val:
            best_val = losses["val"]
            save_checkpoint(best_path, model, tokenizer, step, losses["val"])
            marker = "  saved best"
        save_checkpoint(latest_path, model, tokenizer, step, losses["val"])
        print(
            f"step {step:4d}  train {losses['train']:.3f}  val {losses['val']:.3f}{marker}",
            flush=True,
        )

    evaluate(0)
    for step in range(1, settings["steps"] + 1):
        inputs, targets = make_batch(
            train_ids, settings["block_size"], settings["batch_size"], device
        )
        _logits, loss = model(inputs, targets)
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), settings["grad_clip"])
        optimizer.step()

        if step % settings["eval_interval"] == 0 or step == settings["steps"]:
            evaluate(step)
        elif step % 10 == 0:
            print(f"step {step:4d}  batch {loss.item():.3f}", flush=True)

    best = torch.load(best_path, map_location=device, weights_only=False)
    model.load_state_dict(best["model"])
    prompt = "Mira opened"
    prompt_ids = torch.tensor([tokenizer.encode(prompt)], dtype=torch.long, device=device)
    generated = model.generate(prompt_ids, max_new_tokens=240, temperature=0.8, top_k=20)
    print("sample from the best checkpoint, temperature 0.8, top-k 20:")
    print(tokenizer.decode(generated[0].tolist()))
    print(f"longer sample: python generate.py --checkpoint {best_path}")


if __name__ == "__main__":
    main()
