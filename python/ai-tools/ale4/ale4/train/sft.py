"""Supervised fine-tuning on generated Q&A pairs, with the source passage(s) in the prompt."""

from __future__ import annotations

import math

import numpy as np
import torch

from ale4.config import get_paths, resolve_checkpoint
from ale4.models.backend import load_backend
from ale4.prompting import fit_messages
from ale4.rag.index import Retriever
from ale4.train.loop import IGNORE_INDEX, epoch_batches, lm_loss, pad_batch, run_training
from ale4.utils import get_device, read_jsonl, set_seed


def build_sft_examples(cfg: dict, backend, qa_rows: list[dict], chunks_by_id: dict, retriever) -> list[tuple[list[int], list[int]]]:
    """Each example is (input_ids, labels); only answer tokens are supervised.

    The gold passage the pair was generated from comes first, followed by up to
    `context_k - 1` retrieved passages, mirroring what the model sees at inference time.
    """
    k = cfg["sft"]["context_k"]
    examples, skipped = [], 0
    for row in qa_rows:
        contexts: list[str] = []
        if k > 0:
            gold = chunks_by_id.get(row["chunk_id"])
            if gold:
                contexts.append(gold["text"])
            if retriever is not None and k > len(contexts):
                extra = retriever.search(row["question"], k - len(contexts), exclude_ids={row["chunk_id"]})
                contexts.extend(c["text"] for c in extra)

        answer_ids = backend.encode(row["answer"].strip() + backend.end_text)
        messages = fit_messages(cfg, backend, row["question"], contexts, reserve=len(answer_ids))
        prompt_ids = backend.encode(backend.format_prompt(messages))
        if len(prompt_ids) + len(answer_ids) > backend.max_len:
            skipped += 1
            continue
        examples.append((prompt_ids + answer_ids, [IGNORE_INDEX] * len(prompt_ids) + answer_ids))
    if skipped:
        print(f"Skipped {skipped} examples that did not fit in {backend.max_len} tokens")
    return examples


def run_sft(cfg: dict) -> None:
    set_seed(cfg["seed"])
    device = get_device(cfg["device"])
    paths = get_paths(cfg)
    sc = cfg["sft"]

    qa_rows = read_jsonl(paths.qa)
    if not qa_rows:
        raise FileNotFoundError(f"No Q&A pairs at {paths.qa}; run `ale4 gen-qa` first.")
    chunks_by_id = {c["id"]: c for c in read_jsonl(paths.chunks)}
    retriever = Retriever.load(cfg) if sc["context_k"] > 1 else None
    if sc["context_k"] > 1 and retriever is None:
        print("No RAG index found; training with the gold passage only (run `ale4 index` to add retrieved passages).")

    backend = load_backend(cfg, resolve_checkpoint(cfg, sc["init_from"], "sft"), device)
    backend.prepare_training()

    examples = build_sft_examples(cfg, backend, qa_rows, chunks_by_id, retriever)
    rng = np.random.default_rng(cfg["seed"])
    order = rng.permutation(len(examples))
    n_val = int(len(examples) * sc["val_fraction"])
    val = [examples[i] for i in order[:n_val]]
    train = [examples[i] for i in order[n_val:]]
    print(f"SFT examples: {len(train)} train, {len(val)} val")

    def collate(batch):
        return pad_batch([e[0] for e in batch], [e[1] for e in batch], backend.pad_id, device)

    def batches():
        for idx in epoch_batches(len(train), sc["batch_size"], cfg["seed"]):
            yield collate([train[i] for i in idx])

    def loss_fn(batch):
        input_ids, labels, mask = batch
        return lm_loss(backend, input_ids, labels, mask)

    eval_fn = None
    if val:

        @torch.no_grad()
        def eval_fn() -> float:
            backend.model.eval()
            losses = []
            for i in range(0, len(val), sc["batch_size"]):
                input_ids, labels, mask = collate(val[i : i + sc["batch_size"]])
                losses.append(lm_loss(backend, input_ids, labels, mask).item())
            return sum(losses) / len(losses)

    total_steps = max(1, math.ceil(len(train) * sc["epochs"] / (sc["batch_size"] * sc["grad_accum"])))
    run_training(
        backend,
        loss_fn=loss_fn,
        batches=batches(),
        total_steps=total_steps,
        lr=sc["lr"],
        warmup_steps=min(sc["warmup_steps"], total_steps // 10 + 1),
        weight_decay=sc["weight_decay"],
        min_lr_ratio=sc["min_lr_ratio"],
        grad_accum=sc["grad_accum"],
        log_every=sc["log_every"],
        eval_fn=eval_fn,
        eval_every=sc["eval_every"],
        keep_best=backend.kind == "scratch",
        patience=sc["early_stopping_patience"],
    )
    backend.finalize()
    out = paths.stage("sft")
    backend.save(out, {"stage": "sft"})
    print(f"Saved SFT checkpoint -> {out}")
