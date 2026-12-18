"""Load the training file and cut it into the windows the model studies."""

from pathlib import Path

import torch


def load_text(path: str) -> str:
    file = Path(path)
    if not file.is_file():
        raise FileNotFoundError(f"training file not found: {path}")
    text = file.read_text(encoding="utf-8")
    if text.strip() == "":
        raise ValueError(f"training file is empty: {path}")
    return text


def split_ids(
    ids: torch.Tensor, val_fraction: float, block_size: int
) -> tuple[torch.Tensor, torch.Tensor]:
    """Keep an early stretch for training and a tail for validation.

    Windows are drawn inside one stretch at a time, so a window never
    crosses the cut.
    """
    minimum = block_size + 1
    if len(ids) < 2 * minimum:
        raise ValueError(
            f"the text has {len(ids)} characters. It needs at least {2 * minimum} "
            f"so the training stretch and the held-out stretch can each fill a "
            f"window of {block_size} characters."
        )

    val_count = max(minimum, int(len(ids) * val_fraction))
    train_count = len(ids) - val_count
    if train_count < minimum:
        raise ValueError(
            "the held-out fraction leaves too little text for training. "
            "Lower --val-fraction or add more text."
        )
    return ids[:train_count], ids[train_count:]


def make_batch(
    ids: torch.Tensor,
    block_size: int,
    batch_size: int,
    device: torch.device,
) -> tuple[torch.Tensor, torch.Tensor]:
    """Draw random windows.

    Each window holds block_size input characters. The target is the same
    stretch shifted one character forward, so every position has a next
    character to predict. The last index read is start + block_size.
    """
    starts = torch.randint(0, len(ids) - block_size, (batch_size,))
    inputs = torch.stack([ids[start : start + block_size] for start in starts.tolist()])
    targets = torch.stack(
        [ids[start + 1 : start + 1 + block_size] for start in starts.tolist()]
    )
    return inputs.to(device), targets.to(device)
