"""YAML configuration loading, CLI overrides, artifact paths and checkpoint resolution."""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

STAGES = ["pretrain", "sft", "dpo"]

DEFAULTS: dict[str, Any] = {
    "project": "default",
    "title": "the provided documents",
    "system_prompt": None,
    "mode": "scratch",  # scratch | pretrained
    "seed": 42,
    "device": "auto",  # auto | mps | cuda | cpu
    "paths": {
        "input_dir": "input/{project}",
        "data_dir": "data/{project}",
        "checkpoint_dir": "checkpoints/{project}-{mode}",
    },
    "download": {
        "gutenberg": {},  # {filename: gutenberg_id}
    },
    "ingest": {
        "chunk_chars": 1000,
        "chunk_overlap": 150,
        "min_chunk_chars": 100,
        "strip_gutenberg": True,
        "unwrap_txt_lines": True,
    },
    "tokenizer": {
        "vocab_size": 4096,
        "min_frequency": 2,
    },
    "scratch": {
        "preset": "tiny",
        "dropout": 0.1,
        "presets": {
            "tiny": {"n_layer": 6, "n_head": 4, "n_embd": 256, "block_size": 512},
            "small": {"n_layer": 8, "n_head": 8, "n_embd": 512, "block_size": 512},
            "medium": {"n_layer": 12, "n_head": 12, "n_embd": 768, "block_size": 1024},
        },
    },
    "pretrained": {
        "model_name": "Qwen/Qwen2.5-0.5B-Instruct",
        "finetune": "lora",  # lora | full
        "dtype": "float32",
        "save_dtype": "bfloat16",
        "gradient_checkpointing": True,
        "max_seq_len": 1024,
        "lora": {
            "r": 16,
            "alpha": 32,
            "dropout": 0.05,
            "target_modules": [
                "q_proj", "k_proj", "v_proj", "o_proj",
                "gate_proj", "up_proj", "down_proj",
            ],
        },
    },
    "pretrain": {
        "init_from": "base",
        "max_steps": 3000,
        "batch_size": 16,
        "grad_accum": 1,
        "seq_len": None,
        "lr": 6e-4,
        "min_lr_ratio": 0.1,
        "warmup_steps": 100,
        "weight_decay": 0.1,
        "val_fraction": 0.1,
        "eval_every": 250,
        "eval_batches": 20,
        "early_stopping_patience": 5,
        "log_every": 25,
    },
    "qa": {
        "base_url": None,  # None = OpenAI; e.g. http://localhost:11434/v1 for Ollama
        "api_key_env": "OPENAI_API_KEY",
        "sources": None,  # restrict to these input filenames, e.g. [alice_in_wonderland.txt]
        "model": "gpt-5-mini",
        "pairs_per_chunk": 3,
        "max_chunks": None,
        "temperature": None,
        "workers": 4,
    },
    "rag": {
        "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
        "top_k": 3,
    },
    "sft": {
        "init_from": "auto",
        "context_k": 2,
        "epochs": 3,
        "batch_size": 8,
        "grad_accum": 1,
        "lr": 3e-4,
        "min_lr_ratio": 0.1,
        "warmup_steps": 50,
        "weight_decay": 0.0,
        "val_fraction": 0.05,
        "eval_every": 100,
        "early_stopping_patience": 5,
        "log_every": 10,
    },
    "rate": {
        "checkpoint": "auto",
        "temperature": 0.9,
        "top_p": 0.95,
        "max_new_tokens": 200,
    },
    "dpo": {
        "init_from": "auto",
        "beta": 0.1,
        "epochs": 2,
        "batch_size": 2,
        "grad_accum": 2,
        "lr": 1e-5,
        "min_lr_ratio": 0.1,
        "warmup_steps": 10,
        "weight_decay": 0.0,
        "log_every": 5,
    },
    "generate": {
        "checkpoint": "auto",
        "use_rag": True,
        "max_new_tokens": 256,
        "temperature": 0.7,
        "top_p": 0.9,
    },
    "web": {
        "host": "127.0.0.1",
        "port": 7860,
    },
}


def deep_merge(base: dict, override: dict) -> dict:
    out = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = deep_merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


_FLOAT_RE = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)[eE][+-]?\d+$")


def coerce_numbers(node: Any) -> Any:
    """PyYAML (YAML 1.1) reads `1e-4` as a string; turn such values into floats."""
    if isinstance(node, dict):
        return {k: coerce_numbers(v) for k, v in node.items()}
    if isinstance(node, list):
        return [coerce_numbers(v) for v in node]
    if isinstance(node, str) and _FLOAT_RE.match(node):
        return float(node)
    return node


def apply_overrides(cfg: dict, overrides: list[str]) -> dict:
    """Apply `dotted.key=value` overrides; values are parsed as YAML scalars."""
    for item in overrides:
        key, sep, raw = item.partition("=")
        if not sep or not key:
            raise ValueError(f"Invalid override {item!r}; expected KEY=VALUE")
        node = cfg
        parts = key.split(".")
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        node[parts[-1]] = yaml.safe_load(raw)
    return cfg


def load_config(path: str | Path | None = None, overrides: list[str] | None = None) -> dict:
    user: dict = {}
    if path is not None:
        with open(path, encoding="utf-8") as f:
            user = yaml.safe_load(f) or {}
    cfg = deep_merge(DEFAULTS, user)
    cfg = coerce_numbers(apply_overrides(cfg, overrides or []))
    if cfg["mode"] not in ("scratch", "pretrained"):
        raise ValueError(f"mode must be 'scratch' or 'pretrained', got {cfg['mode']!r}")
    return cfg


@dataclass
class Paths:
    input_dir: Path
    data_dir: Path
    checkpoint_dir: Path

    @property
    def corpus_dir(self) -> Path:
        return self.data_dir / "corpus"

    @property
    def chunks(self) -> Path:
        return self.data_dir / "chunks.jsonl"

    @property
    def tokenizer(self) -> Path:
        return self.data_dir / "tokenizer.json"

    @property
    def qa(self) -> Path:
        return self.data_dir / "qa.jsonl"

    @property
    def qa_progress(self) -> Path:
        return self.data_dir / "qa_progress.json"

    @property
    def index_dir(self) -> Path:
        return self.data_dir / "index"

    @property
    def prefs(self) -> Path:
        return self.checkpoint_dir / "prefs.jsonl"

    def stage(self, name: str) -> Path:
        return self.checkpoint_dir / name


def get_paths(cfg: dict) -> Paths:
    fmt = {"project": cfg["project"], "mode": cfg["mode"]}
    p = cfg["paths"]
    return Paths(
        input_dir=Path(p["input_dir"].format(**fmt)),
        data_dir=Path(p["data_dir"].format(**fmt)),
        checkpoint_dir=Path(p["checkpoint_dir"].format(**fmt)),
    )


def is_checkpoint(path: Path) -> bool:
    return (path / "meta.json").exists()


def resolve_checkpoint(cfg: dict, spec: str | None, stage: str | None = None) -> Path | None:
    """Turn a checkpoint spec into a directory, or None meaning "start from the base model".

    spec: "base" | "auto" | "pretrain" | "sft" | "dpo" | a filesystem path.
    "auto" picks the most recent existing stage before `stage` (or any stage if `stage` is None).
    """
    paths = get_paths(cfg)
    if spec in (None, "base"):
        return None
    if spec == "auto":
        candidates = STAGES[: STAGES.index(stage)] if stage in STAGES else STAGES
        for name in reversed(candidates):
            if is_checkpoint(paths.stage(name)):
                return paths.stage(name)
        return None
    if spec in STAGES:
        path = paths.stage(spec)
        if not is_checkpoint(path):
            raise FileNotFoundError(f"No '{spec}' checkpoint at {path}; run `ale4 {spec}` first.")
        return path
    path = Path(spec)
    if not is_checkpoint(path):
        raise FileNotFoundError(f"{path} is not an ale4 checkpoint (missing meta.json).")
    return path
