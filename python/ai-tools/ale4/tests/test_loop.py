import itertools

import torch

from ale4.train.loop import run_training


class _Backend:
    def __init__(self):
        self.model = torch.nn.Linear(2, 1)

    def param_counts(self):
        n = sum(p.numel() for p in self.model.parameters())
        return n, n


def test_early_stopping_stops_after_patience_evals_without_improvement():
    backend = _Backend()
    steps = []

    def loss_fn(_):
        steps.append(1)
        return backend.model(torch.ones(1, 2)).pow(2).sum()

    eval_losses = iter([1.0, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
    run_training(
        backend,
        loss_fn=loss_fn,
        batches=itertools.repeat(None),
        total_steps=100,
        lr=1e-3,
        warmup_steps=1,
        weight_decay=0.0,
        log_every=1000,
        eval_fn=lambda: next(eval_losses),
        eval_every=1,
        patience=3,
    )
    assert len(steps) == 5
