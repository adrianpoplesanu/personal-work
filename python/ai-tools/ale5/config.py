"""Sizes for the network, and two ready-made presets."""

from dataclasses import dataclass


@dataclass
class ModelConfig:
    """Numbers that fix the shape of the network.

    vocab_size is filled in after the training file is read, because it
    depends on how many distinct characters appear in that file.
    """

    vocab_size: int
    block_size: int = 64
    n_layer: int = 4
    n_head: int = 4
    n_embd: int = 128
    dropout: float = 0.1

    def __post_init__(self) -> None:
        if self.n_layer < 1:
            raise ValueError("n_layer must be at least 1")
        if self.n_head < 1:
            raise ValueError("n_head must be at least 1")
        if self.block_size < 2:
            raise ValueError("block_size must be at least 2")
        if self.n_embd % self.n_head != 0:
            raise ValueError(
                f"n_embd ({self.n_embd}) must be divisible by n_head ({self.n_head}) "
                "so each attention head receives an equal slice of the vector"
            )


# A preset is a bundle of model sizes and training settings that are known
# to fit together. Command-line flags override individual entries.
PRESETS: dict[str, dict[str, float | int]] = {
    "tiny": {
        "block_size": 32,
        "n_layer": 2,
        "n_head": 2,
        "n_embd": 64,
        "dropout": 0.1,
        "batch_size": 16,
        "steps": 300,
        "learning_rate": 3e-4,
        "weight_decay": 0.01,
    },
    "laptop": {
        "block_size": 64,
        "n_layer": 4,
        "n_head": 4,
        "n_embd": 128,
        "dropout": 0.1,
        "batch_size": 32,
        "steps": 800,
        "learning_rate": 3e-4,
        "weight_decay": 0.01,
    },
}
