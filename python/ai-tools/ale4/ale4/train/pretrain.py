"""Next-token (language modeling) training on the raw corpus."""

from __future__ import annotations

import torch

from ale4.config import get_paths, resolve_checkpoint
from ale4.models.backend import load_backend
from ale4.train.loop import lm_loss, run_training
from ale4.utils import get_device, set_seed


def run_pretrain(cfg: dict) -> None:
    set_seed(cfg["seed"])
    device = get_device(cfg["device"])
    paths = get_paths(cfg)
    pc = cfg["pretrain"]

    docs = sorted(paths.corpus_dir.glob("*.txt"))
    if not docs:
        raise FileNotFoundError(f"No corpus in {paths.corpus_dir}; run `ale4 ingest` first.")

    backend = load_backend(cfg, resolve_checkpoint(cfg, pc["init_from"], "pretrain"), device)
    backend.prepare_training()

    seq_len = min(pc["seq_len"] or backend.max_len, backend.max_len)
    train_ids: list[int] = []
    val_ids: list[int] = []
    for doc in docs:
        ids = backend.encode(doc.read_text(encoding="utf-8")) + [backend.eos_id]
        n_val = int(len(ids) * pc["val_fraction"])
        train_ids.extend(ids[: len(ids) - n_val])
        val_ids.extend(ids[len(ids) - n_val:])
    train_data = torch.tensor(train_ids, dtype=torch.long)
    val_data = torch.tensor(val_ids, dtype=torch.long) if len(val_ids) > seq_len + 1 else None
    if val_data is None:
        train_data = torch.tensor(train_ids + val_ids, dtype=torch.long)
    if len(train_data) <= seq_len:
        seq_len = len(train_data) - 1
    print(
        f"Corpus: {len(docs)} docs, train {len(train_data):,} tokens, "
        f"val {0 if val_data is None else len(val_data):,} tokens (last {pc['val_fraction']:.0%} of each doc), seq_len {seq_len}"
    )

    generator = torch.Generator().manual_seed(cfg["seed"])

    def windows(source: torch.Tensor, batch_size: int) -> torch.Tensor:
        starts = torch.randint(len(source) - seq_len, (batch_size,), generator=generator)
        return torch.stack([source[s : s + seq_len] for s in starts.tolist()]).to(device)

    def batches():
        while True:
            yield windows(train_data, pc["batch_size"])

    def loss_fn(x):
        return lm_loss(backend, x, x)

    eval_fn = None
    if val_data is not None:

        @torch.no_grad()
        def eval_fn() -> float:
            backend.model.eval()
            losses = [lm_loss(backend, x, x).item() for x in (windows(val_data, pc["batch_size"]) for _ in range(pc["eval_batches"]))]
            return sum(losses) / len(losses)

    run_training(
        backend,
        loss_fn=loss_fn,
        batches=batches(),
        total_steps=pc["max_steps"],
        lr=pc["lr"],
        warmup_steps=pc["warmup_steps"],
        weight_decay=pc["weight_decay"],
        min_lr_ratio=pc["min_lr_ratio"],
        grad_accum=pc["grad_accum"],
        log_every=pc["log_every"],
        eval_fn=eval_fn,
        eval_every=pc["eval_every"],
        keep_best=backend.kind == "scratch",
        patience=pc["early_stopping_patience"],
    )
    backend.finalize()
    out = paths.stage("pretrain")
    backend.save(out, {"stage": "pretrain"})
    print(f"Saved pretrain checkpoint -> {out}")
