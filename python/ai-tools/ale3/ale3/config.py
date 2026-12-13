from dataclasses import dataclass


@dataclass
class TrainConfig:
    """Hyperparameters for a small educational GPT trained on ReAct text."""

    data_path: str = "data/trajectories.txt"
    checkpoint_dir: str = "checkpoints"
    block_size: int = 256  # must fit a full User→Action→Observation→finish episode
    n_embd: int = 128
    n_layer: int = 4
    n_head: int = 4
    dropout: float = 0.0
    batch_size: int = 16
    learning_rate: float = 3e-4
    max_steps: int = 3000
    eval_interval: int = 100
    # 256 = raw bytes (no merges). Larger BPE vocabs merge across "?\nThought:"
    # and break agent prompts that end on "?\n" alone.
    vocab_size: int = 256
    seed: int = 42
    device: str = "cpu"  # set to "cuda", "mps", or "auto"


@dataclass
class AgentConfig:
    """Defaults for the ReAct tool-using agent loop."""

    checkpoint_dir: str = "checkpoints"
    knowledge_path: str = "data/knowledge.txt"
    question: str = "What is 12 + 30?"
    max_new_tokens: int = 80
    max_tool_steps: int = 8
    temperature: float = 0.0  # greedy by default for reliable tool calls
    top_k: int | None = None
    seed: int = 42
    device: str = "cpu"
