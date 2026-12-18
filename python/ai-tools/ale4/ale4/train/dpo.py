"""Direct Preference Optimization on human pairwise preferences collected with `ale4 rate`."""

from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from ale4.config import get_paths, resolve_checkpoint
from ale4.models.backend import load_backend
from ale4.train.loop import IGNORE_INDEX, epoch_batches, pad_batch, run_training
from ale4.utils import get_device, read_jsonl, set_seed


def sequence_logps(backend, input_ids: torch.Tensor, labels: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    """Sum of log-probabilities of the supervised (non-ignored) tokens, per sequence."""
    logits = backend.logits(input_ids, attention_mask)[:, :-1].float()
    targets = labels[:, 1:]
    mask = targets != IGNORE_INDEX
    token_logps = -F.cross_entropy(
        logits.transpose(1, 2), targets.clamp(min=0), reduction="none"
    )
    return (token_logps * mask).sum(dim=-1)


def dpo_loss(
    policy_chosen: torch.Tensor,
    policy_rejected: torch.Tensor,
    ref_chosen: torch.Tensor,
    ref_rejected: torch.Tensor,
    beta: float,
) -> tuple[torch.Tensor, dict]:
    logits = beta * ((policy_chosen - ref_chosen) - (policy_rejected - ref_rejected))
    loss = -F.logsigmoid(logits).mean()
    return loss, {
        "reward_acc": (logits > 0).float().mean().item(),
        "margin": (logits / beta).mean().item(),
    }


def build_pair(backend, row: dict) -> tuple[list[int], list[int], list[int], list[int]] | None:
    prompt_ids = backend.encode(backend.format_prompt(row["messages"]))
    room = backend.max_len - len(prompt_ids)
    if room < 8:
        return None
    chosen = backend.encode(row["chosen"].strip() + backend.end_text)[:room]
    rejected = backend.encode(row["rejected"].strip() + backend.end_text)[:room]
    ignore = [IGNORE_INDEX] * len(prompt_ids)
    return prompt_ids + chosen, ignore + chosen, prompt_ids + rejected, ignore + rejected


def run_dpo(cfg: dict) -> None:
    set_seed(cfg["seed"])
    device = get_device(cfg["device"])
    paths = get_paths(cfg)
    dc = cfg["dpo"]

    prefs = read_jsonl(paths.prefs)
    if not prefs:
        raise FileNotFoundError(f"No preferences at {paths.prefs}; run `ale4 rate` first.")

    backend = load_backend(cfg, resolve_checkpoint(cfg, dc["init_from"], "dpo"), device)
    backend.prepare_training()
    for module in backend.model.modules():
        if isinstance(module, nn.Dropout):
            module.p = 0.0

    pairs = [p for p in (build_pair(backend, r) for r in prefs) if p is not None]
    print(f"DPO pairs: {len(pairs)} (from {len(prefs)} preference rows)")

    def collate(idx):
        seqs = [pairs[i][0] for i in idx] + [pairs[i][2] for i in idx]
        labels = [pairs[i][1] for i in idx] + [pairs[i][3] for i in idx]
        return pad_batch(seqs, labels, backend.pad_id, device)

    # Reference log-probs are scored once from the starting policy, so no frozen copy stays in memory.
    ref = torch.zeros(len(pairs), 2)
    with torch.no_grad():
        backend.model.eval()
        for start in range(0, len(pairs), dc["batch_size"]):
            idx = list(range(start, min(start + dc["batch_size"], len(pairs))))
            logps = sequence_logps(backend, *collate(idx)).cpu()
            ref[idx, 0], ref[idx, 1] = logps[: len(idx)], logps[len(idx):]

    def batches():
        for idx in epoch_batches(len(pairs), dc["batch_size"], cfg["seed"]):
            yield [int(i) for i in idx]

    def loss_fn(idx):
        logps = sequence_logps(backend, *collate(idx))
        n = len(idx)
        r = ref[idx].to(device)
        return dpo_loss(logps[:n], logps[n:], r[:, 0], r[:, 1], dc["beta"])

    total_steps = max(1, math.ceil(len(pairs) * dc["epochs"] / (dc["batch_size"] * dc["grad_accum"])))
    run_training(
        backend,
        loss_fn=loss_fn,
        batches=batches(),
        total_steps=total_steps,
        lr=dc["lr"],
        warmup_steps=min(dc["warmup_steps"], total_steps // 10 + 1),
        weight_decay=dc["weight_decay"],
        min_lr_ratio=dc["min_lr_ratio"],
        grad_accum=dc["grad_accum"],
        log_every=dc["log_every"],
    )
    backend.finalize()
    out = paths.stage("dpo")
    backend.save(out, {"stage": "dpo", "num_pairs": len(pairs)})
    print(f"Saved DPO checkpoint -> {out}")
