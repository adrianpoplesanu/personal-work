"""A small decoder-only transformer that scores the next character."""

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from config import ModelConfig


class CausalSelfAttention(nn.Module):
    """Each position looks backward and builds a weighted mix of earlier positions."""

    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.n_head = config.n_head
        self.head_dim = config.n_embd // config.n_head
        self.query = nn.Linear(config.n_embd, config.n_embd)
        self.key = nn.Linear(config.n_embd, config.n_embd)
        self.value = nn.Linear(config.n_embd, config.n_embd)
        self.out = nn.Linear(config.n_embd, config.n_embd)
        self.attn_drop = nn.Dropout(config.dropout)
        self.resid_drop = nn.Dropout(config.dropout)
        mask = torch.tril(torch.ones(config.block_size, config.block_size, dtype=torch.bool))
        self.register_buffer("causal_mask", mask, persistent=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        batch, time, channels = x.shape
        query = self._split_heads(self.query(x), batch, time)
        key = self._split_heads(self.key(x), batch, time)
        value = self._split_heads(self.value(x), batch, time)

        # (batch, heads, time, head_dim) x (batch, heads, head_dim, time)
        scores = (query @ key.transpose(-2, -1)) / math.sqrt(self.head_dim)
        scores = scores.masked_fill(~self.causal_mask[:time, :time], float("-inf"))
        weights = self.attn_drop(F.softmax(scores, dim=-1))

        mixed = weights @ value
        mixed = mixed.transpose(1, 2).contiguous().view(batch, time, channels)
        return self.resid_drop(self.out(mixed))

    def _split_heads(self, tensor: torch.Tensor, batch: int, time: int) -> torch.Tensor:
        tensor = tensor.view(batch, time, self.n_head, self.head_dim)
        return tensor.transpose(1, 2)


class FeedForward(nn.Module):
    """A small network applied independently at every position."""

    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        hidden = 4 * config.n_embd
        self.expand = nn.Linear(config.n_embd, hidden)
        self.project = nn.Linear(hidden, config.n_embd)
        self.drop = nn.Dropout(config.dropout)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.drop(self.project(F.gelu(self.expand(x))))


class TransformerBlock(nn.Module):
    """Attention, then a feed-forward network. Each adds onto its input."""

    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.norm1 = nn.LayerNorm(config.n_embd)
        self.attn = CausalSelfAttention(config)
        self.norm2 = nn.LayerNorm(config.n_embd)
        self.ff = FeedForward(config)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.attn(self.norm1(x))
        x = x + self.ff(self.norm2(x))
        return x


class LanguageModel(nn.Module):
    """Map a window of character ids to a score for every possible next character."""

    def __init__(self, config: ModelConfig) -> None:
        super().__init__()
        self.config = config
        self.token_embedding = nn.Embedding(config.vocab_size, config.n_embd)
        self.position_embedding = nn.Embedding(config.block_size, config.n_embd)
        self.embed_drop = nn.Dropout(config.dropout)
        self.blocks = nn.ModuleList(TransformerBlock(config) for _ in range(config.n_layer))
        self.norm = nn.LayerNorm(config.n_embd)
        self.output = nn.Linear(config.n_embd, config.vocab_size)

        self.apply(self._init_weights)
        # Attention and the feed-forward layer both add onto the running vector.
        # Starting those additions small keeps a deep stack calm on step one.
        residual_std = 0.02 / math.sqrt(2 * config.n_layer)
        for block in self.blocks:
            nn.init.normal_(block.attn.out.weight, mean=0.0, std=residual_std)
            nn.init.normal_(block.ff.project.weight, mean=0.0, std=residual_std)

    def _init_weights(self, module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.Embedding):
            nn.init.normal_(module.weight, mean=0.0, std=0.02)

    def forward(
        self, idx: torch.Tensor, targets: torch.Tensor | None = None
    ) -> tuple[torch.Tensor, torch.Tensor | None]:
        _batch, time = idx.shape
        if time > self.config.block_size:
            raise ValueError(
                f"sequence length {time} is longer than block_size {self.config.block_size}"
            )

        positions = torch.arange(time, device=idx.device)
        x = self.token_embedding(idx) + self.position_embedding(positions)
        x = self.embed_drop(x)
        for block in self.blocks:
            x = block(x)
        logits = self.output(self.norm(x))

        loss = None
        if targets is not None:
            loss = F.cross_entropy(
                logits.reshape(-1, logits.size(-1)),
                targets.reshape(-1),
            )
        return logits, loss

    @torch.no_grad()
    def generate(
        self,
        idx: torch.Tensor,
        max_new_tokens: int,
        temperature: float = 1.0,
        top_k: int | None = None,
    ) -> torch.Tensor:
        """Append characters one at a time, each chosen from the model's scores."""
        if temperature < 0:
            raise ValueError("temperature must be 0 or greater")
        if max_new_tokens < 0:
            raise ValueError("max_new_tokens must be 0 or greater")

        was_training = self.training
        self.eval()
        try:
            for _ in range(max_new_tokens):
                window = idx[:, -self.config.block_size :]
                logits, _ = self(window)
                logits = logits[:, -1, :]
                if top_k is not None:
                    k = min(top_k, logits.size(-1))
                    cutoff = torch.topk(logits, k).values[:, -1:]
                    logits = logits.masked_fill(logits < cutoff, float("-inf"))
                if temperature == 0:
                    next_id = torch.argmax(logits, dim=-1, keepdim=True)
                else:
                    probs = F.softmax(logits / temperature, dim=-1)
                    next_id = torch.multinomial(probs, num_samples=1)
                idx = torch.cat((idx, next_id), dim=1)
        finally:
            self.train(was_training)
        return idx

    def parameter_count(self) -> int:
        return sum(param.numel() for param in self.parameters() if param.requires_grad)
