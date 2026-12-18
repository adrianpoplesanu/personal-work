"""Shared training utilities: optimizer, LR schedule, padding, masked LM loss and the main loop."""

from __future__ import annotations

import copy
import math
import time
from typing import Callable, Iterator

import numpy as np
import torch
import torch.nn.functional as F

IGNORE_INDEX = -100


def lr_at(step: int, total: int, warmup: int, peak: float, min_ratio: float) -> float:
    if step < warmup:
        return peak * (step + 1) / warmup
    progress = (step - warmup) / max(total - warmup, 1)
    return peak * (min_ratio + (1 - min_ratio) * 0.5 * (1 + math.cos(math.pi * min(progress, 1.0))))


def make_optimizer(model: torch.nn.Module, lr: float, weight_decay: float) -> torch.optim.Optimizer:
    params = [p for p in model.parameters() if p.requires_grad]
    decay = [p for p in params if p.dim() >= 2]
    no_decay = [p for p in params if p.dim() < 2]
    return torch.optim.AdamW(
        [{"params": decay, "weight_decay": weight_decay}, {"params": no_decay, "weight_decay": 0.0}],
        lr=lr,
        betas=(0.9, 0.95),
    )


def pad_batch(
    seqs: list[list[int]], labels: list[list[int]], pad_id: int, device: torch.device
) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Right-pad token/label sequences; returns (input_ids, labels, attention_mask)."""
    width = max(len(s) for s in seqs)
    input_ids = torch.full((len(seqs), width), pad_id, dtype=torch.long)
    label_ids = torch.full((len(seqs), width), IGNORE_INDEX, dtype=torch.long)
    mask = torch.zeros((len(seqs), width), dtype=torch.long)
    for i, (s, l) in enumerate(zip(seqs, labels)):
        input_ids[i, : len(s)] = torch.tensor(s)
        label_ids[i, : len(l)] = torch.tensor(l)
        mask[i, : len(s)] = 1
    return input_ids.to(device), label_ids.to(device), mask.to(device)


def lm_loss(backend, input_ids: torch.Tensor, labels: torch.Tensor, attention_mask=None) -> torch.Tensor:
    logits = backend.logits(input_ids, attention_mask)[:, :-1]
    return F.cross_entropy(
        logits.reshape(-1, logits.size(-1)).float(), labels[:, 1:].reshape(-1), ignore_index=IGNORE_INDEX
    )


def epoch_batches(n: int, batch_size: int, seed: int) -> Iterator[np.ndarray]:
    """Endless stream of shuffled index batches, epoch after epoch."""
    rng = np.random.default_rng(seed)
    while True:
        perm = rng.permutation(n)
        for i in range(0, n, batch_size):
            yield perm[i : i + batch_size]


def run_training(
    backend,
    *,
    loss_fn: Callable,
    batches: Iterator,
    total_steps: int,
    lr: float,
    warmup_steps: int,
    weight_decay: float,
    min_lr_ratio: float = 0.1,
    grad_accum: int = 1,
    grad_clip: float = 1.0,
    log_every: int = 10,
    eval_fn: Callable[[], float] | None = None,
    eval_every: int | None = None,
    keep_best: bool = False,
    patience: int | None = None,
) -> None:
    """Generic optimizer loop. `loss_fn(batch)` returns a loss or (loss, metrics dict).

    With `keep_best` (scratch models only), the weights with the lowest eval loss are restored at the end.
    With `patience`, training stops after that many evaluations without improvement.
    """
    model = backend.model
    optimizer = make_optimizer(model, lr, weight_decay)
    total, trainable = backend.param_counts()
    print(f"Training {trainable / 1e6:.2f}M / {total / 1e6:.1f}M params for {total_steps} steps")

    best_loss, best_state, evals_since_best = float("inf"), None, 0
    start = time.time()
    model.train()
    for step in range(total_steps):
        current_lr = lr_at(step, total_steps, warmup_steps, lr, min_lr_ratio)
        for group in optimizer.param_groups:
            group["lr"] = current_lr

        loss_sum, metrics_sum = 0.0, {}
        for _ in range(grad_accum):
            out = loss_fn(next(batches))
            loss, metrics = out if isinstance(out, tuple) else (out, {})
            (loss / grad_accum).backward()
            loss_sum += loss.item() / grad_accum
            for k, v in metrics.items():
                metrics_sum[k] = metrics_sum.get(k, 0.0) + v / grad_accum
        torch.nn.utils.clip_grad_norm_([p for p in model.parameters() if p.requires_grad], grad_clip)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)

        last = step == total_steps - 1
        if step % log_every == 0 or last:
            extras = " ".join(f"{k} {v:.3f}" for k, v in metrics_sum.items())
            print(
                f"step {step + 1:>5}/{total_steps} | loss {loss_sum:.4f} | lr {current_lr:.2e} | "
                f"{time.time() - start:.0f}s {extras}".rstrip()
            )
        if eval_fn is not None and eval_every and ((step + 1) % eval_every == 0 or last):
            val = eval_fn()
            marker = ""
            if val < best_loss:
                best_loss, evals_since_best = val, 0
                marker = " (best)"
                if keep_best:
                    best_state = copy.deepcopy({k: v.detach().cpu() for k, v in model.state_dict().items()})
            else:
                evals_since_best += 1
            print(f"  eval loss {val:.4f} | ppl {math.exp(min(val, 20)):.2f}{marker}")
            model.train()
            if patience and evals_since_best >= patience and not last:
                print(f"Early stopping at step {step + 1}: no eval improvement for {patience} evaluations")
                break

    if keep_best and best_state is not None:
        model.load_state_dict(best_state)
        print(f"Restored best weights (eval loss {best_loss:.4f})")
