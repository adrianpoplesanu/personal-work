"""A common interface over the from-scratch GPT and pretrained HuggingFace models.

Every training stage (pretrain, SFT, DPO) and inference talk to a `Backend`, so the same code
path works for both `mode: scratch` and `mode: pretrained`.
"""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from pathlib import Path

import torch
import torch.nn as nn

from ale4.config import get_paths
from ale4.models.gpt import GPT, GPTConfig
from ale4.tokenizer.bpe import END, EOT, PAD, render_chat
from ale4.utils import sample_next


def _write_meta(path: Path, meta: dict) -> None:
    meta = {**meta, "saved_at": time.strftime("%Y-%m-%d %H:%M:%S")}
    (path / "meta.json").write_text(json.dumps(meta, indent=2))


class Backend:
    kind: str
    model: nn.Module
    device: torch.device
    max_len: int
    end_text: str
    eos_id: int
    pad_id: int
    stop_ids: set[int]

    def encode(self, text: str) -> list[int]:
        raise NotImplementedError

    def decode(self, ids: list[int]) -> str:
        raise NotImplementedError

    def format_prompt(self, messages: list[dict]) -> str:
        raise NotImplementedError

    def logits(self, input_ids: torch.Tensor, attention_mask: torch.Tensor | None = None) -> torch.Tensor:
        raise NotImplementedError

    def generate(self, prompt: str, max_new_tokens: int, temperature: float, top_p: float) -> str:
        raise NotImplementedError

    def prepare_training(self) -> None:
        self.model.train()

    def finalize(self) -> None:
        """Called after training, before saving (e.g. merges LoRA adapters)."""

    def save(self, path: Path, extra: dict | None = None) -> None:
        raise NotImplementedError

    def param_counts(self) -> tuple[int, int]:
        total = sum(p.numel() for p in self.model.parameters())
        trainable = sum(p.numel() for p in self.model.parameters() if p.requires_grad)
        return total, trainable


class ScratchBackend(Backend):
    kind = "scratch"

    def __init__(self, model: GPT, tokenizer, device: torch.device):
        self.model = model.to(device)
        self.tokenizer = tokenizer
        self.device = device
        self.max_len = model.config.block_size
        self.end_text = END
        self.eos_id = tokenizer.token_to_id(EOT)
        self.pad_id = tokenizer.token_to_id(PAD)
        self.stop_ids = {tokenizer.token_to_id(END), self.eos_id}

    def encode(self, text: str) -> list[int]:
        return self.tokenizer.encode(text).ids

    def decode(self, ids: list[int]) -> str:
        return self.tokenizer.decode(list(ids), skip_special_tokens=True)

    def format_prompt(self, messages: list[dict]) -> str:
        return render_chat(messages, add_generation_prompt=True)

    def logits(self, input_ids, attention_mask=None):
        return self.model(input_ids)

    @torch.no_grad()
    def generate(self, prompt: str, max_new_tokens: int, temperature: float, top_p: float) -> str:
        self.model.eval()
        ids = self.encode(prompt)[-self.max_len:]
        x = torch.tensor([ids], dtype=torch.long, device=self.device)
        out: list[int] = []
        for _ in range(max_new_tokens):
            next_id = sample_next(self.model(x[:, -self.max_len:])[0, -1], temperature, top_p)
            if next_id in self.stop_ids:
                break
            out.append(next_id)
            x = torch.cat([x, torch.tensor([[next_id]], device=self.device)], dim=1)
        return self.decode(out)

    def save(self, path: Path, extra: dict | None = None) -> None:
        path.mkdir(parents=True, exist_ok=True)
        torch.save(self.model.state_dict(), path / "model.pt")
        (path / "gpt_config.json").write_text(json.dumps(asdict(self.model.config), indent=2))
        self.tokenizer.save(str(path / "tokenizer.json"))
        _write_meta(path, {"kind": self.kind, **(extra or {})})


class PretrainedBackend(Backend):
    kind = "pretrained"

    def __init__(self, model, tokenizer, device: torch.device, model_cfg: dict, source: str):
        self.model = model.to(device)
        self.tokenizer = tokenizer
        self.device = device
        self.cfg = model_cfg
        self.source = source
        self.max_len = model_cfg["max_seq_len"]
        self.end_text = tokenizer.eos_token
        self.eos_id = tokenizer.eos_token_id
        self.pad_id = tokenizer.pad_token_id if tokenizer.pad_token_id is not None else self.eos_id
        self.stop_ids = {self.eos_id}
        endoftext = tokenizer.convert_tokens_to_ids("<|endoftext|>")
        if isinstance(endoftext, int) and endoftext != tokenizer.unk_token_id:
            self.stop_ids.add(endoftext)

    def encode(self, text: str) -> list[int]:
        return self.tokenizer(text, add_special_tokens=False).input_ids

    def decode(self, ids: list[int]) -> str:
        return self.tokenizer.decode(list(ids), skip_special_tokens=True)

    def format_prompt(self, messages: list[dict]) -> str:
        return self.tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)

    def logits(self, input_ids, attention_mask=None):
        return self.model(input_ids=input_ids, attention_mask=attention_mask).logits

    def _is_peft(self) -> bool:
        return hasattr(self.model, "peft_config")

    def prepare_training(self) -> None:
        if self.cfg["gradient_checkpointing"] and not self._is_peft():
            self.model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
            self.model.enable_input_require_grads()
        self.model.config.use_cache = False
        if self.cfg["finetune"] == "lora" and not self._is_peft():
            from peft import LoraConfig, get_peft_model

            lora = self.cfg["lora"]
            self.model = get_peft_model(
                self.model,
                LoraConfig(
                    r=lora["r"],
                    lora_alpha=lora["alpha"],
                    lora_dropout=lora["dropout"],
                    target_modules=lora["target_modules"],
                    task_type="CAUSAL_LM",
                ),
            )
        elif self.cfg["finetune"] not in ("lora", "full"):
            raise ValueError(f"pretrained.finetune must be 'lora' or 'full', got {self.cfg['finetune']!r}")
        self.model.train()

    def finalize(self) -> None:
        if self._is_peft():
            self.model = self.model.merge_and_unload()
        if getattr(self.model, "is_gradient_checkpointing", False):
            self.model.gradient_checkpointing_disable()
        self.model.config.use_cache = True
        self.model.eval()

    @torch.no_grad()
    def generate(self, prompt: str, max_new_tokens: int, temperature: float, top_p: float) -> str:
        self.model.eval()
        inputs = self.tokenizer(prompt, return_tensors="pt", add_special_tokens=False).to(self.device)
        sampling = {"do_sample": True, "temperature": temperature, "top_p": top_p} if temperature > 0 else {"do_sample": False}
        output = self.model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            pad_token_id=self.pad_id,
            eos_token_id=sorted(self.stop_ids),
            **sampling,
        )
        return self.decode(output[0, inputs.input_ids.shape[1]:].tolist())

    def save(self, path: Path, extra: dict | None = None) -> None:
        path.mkdir(parents=True, exist_ok=True)
        if self._is_peft():
            raise RuntimeError("Call finalize() before save() to merge LoRA adapters.")
        self.model.to(getattr(torch, self.cfg["save_dtype"])).save_pretrained(path, safe_serialization=True)
        self.tokenizer.save_pretrained(path)
        _write_meta(path, {"kind": self.kind, "base_model": self.cfg["model_name"], **(extra or {})})


def _load_scratch(cfg: dict, path: Path | None, device: torch.device) -> ScratchBackend:
    from tokenizers import Tokenizer

    if path is None:
        tok_path = get_paths(cfg).tokenizer
        if not tok_path.exists():
            raise FileNotFoundError(f"No tokenizer at {tok_path}; run `ale4 tokenizer` first.")
        tokenizer = Tokenizer.from_file(str(tok_path))
        preset_name = cfg["scratch"]["preset"]
        preset = cfg["scratch"]["presets"][preset_name]
        config = GPTConfig(vocab_size=tokenizer.get_vocab_size(), dropout=cfg["scratch"]["dropout"], **preset)
        model = GPT(config)
    else:
        tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        config = GPTConfig(**json.loads((path / "gpt_config.json").read_text()))
        model = GPT(config)
        model.load_state_dict(torch.load(path / "model.pt", map_location="cpu", weights_only=True))
    return ScratchBackend(model, tokenizer, device)


def _load_pretrained(cfg: dict, path: Path | None, device: torch.device) -> PretrainedBackend:
    from transformers import AutoModelForCausalLM, AutoTokenizer

    model_cfg = cfg["pretrained"]
    source = str(path) if path is not None else model_cfg["model_name"]
    tokenizer = AutoTokenizer.from_pretrained(source)
    model = AutoModelForCausalLM.from_pretrained(source, dtype=getattr(torch, model_cfg["dtype"]))
    return PretrainedBackend(model, tokenizer, device, model_cfg, source)


def load_backend(cfg: dict, path: Path | None, device: torch.device) -> Backend:
    if path is not None:
        meta = json.loads((path / "meta.json").read_text())
        if meta["kind"] != cfg["mode"]:
            raise ValueError(f"Checkpoint {path} is a '{meta['kind']}' model but config mode is '{cfg['mode']}'.")
    if cfg["mode"] == "scratch":
        backend = _load_scratch(cfg, path, device)
    else:
        backend = _load_pretrained(cfg, path, device)
    total, _ = backend.param_counts()
    print(f"Loaded {backend.kind} model from {path or 'base'} ({total / 1e6:.1f}M params) on {device}")
    return backend
