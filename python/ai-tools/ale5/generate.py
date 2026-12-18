"""Load a checkpoint and continue a prompt one character at a time."""

import argparse
from pathlib import Path

import torch

from config import ModelConfig
from model import LanguageModel
from tokenizer import CharTokenizer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate text from a trained checkpoint.")
    parser.add_argument("--checkpoint", default="checkpoints/best.pt")
    parser.add_argument("--prompt", default="Mira opened")
    parser.add_argument("--length", type=int, default=400, help="characters to append")
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.8,
        help="0 always picks the highest score; larger values wander more",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=20,
        help="keep only the k highest scores before sampling; 0 keeps them all",
    )
    parser.add_argument("--seed", type=int, default=1337)
    parser.add_argument("--device", default="auto", help="auto, cpu, cuda, or mps")
    return parser.parse_args()


def pick_device(name: str) -> torch.device:
    if name != "auto":
        return torch.device(name)
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def main() -> None:
    args = parse_args()
    if args.length < 0:
        raise SystemExit("--length must be 0 or greater")
    if args.temperature < 0:
        raise SystemExit("--temperature must be 0 or greater")
    if args.top_k < 0:
        raise SystemExit("--top-k must be 0 or greater")

    checkpoint_path = Path(args.checkpoint)
    if not checkpoint_path.is_file():
        raise SystemExit(
            f"no checkpoint at {checkpoint_path}. Train first with: python train.py"
        )

    torch.manual_seed(args.seed)
    device = pick_device(args.device)
    blob = torch.load(checkpoint_path, map_location=device, weights_only=False)
    tokenizer = CharTokenizer.from_state_dict(blob["tokenizer"])
    model = LanguageModel(ModelConfig(**blob["model_config"])).to(device)
    model.load_state_dict(blob["model"])

    prompt_ids = torch.tensor([tokenizer.encode(args.prompt)], dtype=torch.long, device=device)
    top_k = None if args.top_k == 0 else args.top_k
    generated = model.generate(
        prompt_ids,
        max_new_tokens=args.length,
        temperature=args.temperature,
        top_k=top_k,
    )
    print(
        f"checkpoint step {blob['step']}, val loss {blob['val_loss']:.3f}, device {device}"
    )
    print(tokenizer.decode(generated[0].tolist()))


if __name__ == "__main__":
    main()
