import math

import numpy as np
import pytest
import torch

from ale4.rag.index import Retriever
from ale4.rate import preference_rows
from ale4.train.dpo import dpo_loss


def test_dpo_loss_is_log2_when_policy_equals_reference():
    x = torch.tensor([-10.0, -5.0])
    loss, metrics = dpo_loss(x, x, x, x, beta=0.1)
    assert loss.item() == pytest.approx(math.log(2))
    assert metrics["margin"] == pytest.approx(0.0)


def test_dpo_loss_decreases_when_chosen_gains_probability():
    ref_c, ref_r = torch.tensor([-10.0]), torch.tensor([-10.0])
    better, _ = dpo_loss(torch.tensor([-8.0]), torch.tensor([-12.0]), ref_c, ref_r, beta=0.1)
    worse, _ = dpo_loss(torch.tensor([-12.0]), torch.tensor([-8.0]), ref_c, ref_r, beta=0.1)
    assert better.item() < math.log(2) < worse.item()


def test_retriever_ranks_and_excludes():
    chunks = [{"id": "a", "text": "cats"}, {"id": "b", "text": "dogs"}, {"id": "c", "text": "birds"}]
    vectors = {"cats": [1, 0, 0], "dogs": [0, 1, 0], "birds": [0, 0, 1], "kitten": [0.9, 0.1, 0]}

    def embed(texts):
        return np.array([vectors[t] for t in texts], dtype=np.float32)

    retriever = Retriever(chunks, embed([c["text"] for c in chunks]), embed)
    assert [r["id"] for r in retriever.search("kitten", 2)] == ["a", "b"]
    assert retriever.search("kitten", 1, exclude_ids={"a"})[0]["id"] == "b"


def test_preference_rows():
    sample = {"question": "q", "messages": [], "a": "A", "b": "B"}
    assert preference_rows(sample, "b")[0] == {"question": "q", "messages": [], "chosen": "B", "rejected": "A"}
    custom = preference_rows(sample, "custom", "mine")
    assert [r["rejected"] for r in custom] == ["A", "B"]
    assert all(r["chosen"] == "mine" for r in custom)
    with pytest.raises(ValueError):
        preference_rows(sample, "custom", "  ")
