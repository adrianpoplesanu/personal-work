"""Build chat prompts (system + passages + question) that fit the model's context window."""

from __future__ import annotations

DEFAULT_SYSTEM = (
    "You are a helpful assistant that answers questions about {title}. "
    "Use the provided passages when they are relevant. "
    "If the answer is not in the passages, say that you don't know."
)


def build_messages(cfg: dict, question: str, contexts: list[str]) -> list[dict]:
    system = cfg.get("system_prompt") or DEFAULT_SYSTEM.format(title=cfg["title"])
    if contexts:
        passages = "\n\n".join(f"[{i + 1}] {c}" for i, c in enumerate(contexts))
        user = f"Passages:\n{passages}\n\nQuestion: {question}"
    else:
        user = question
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def fit_messages(cfg: dict, backend, question: str, contexts: list[str], reserve: int) -> list[dict]:
    """Build messages whose formatted prompt leaves `reserve` tokens free.

    Drops the lowest-ranked passages first, then truncates the last remaining one.
    """
    budget = backend.max_len - reserve
    contexts = list(contexts)
    while True:
        messages = build_messages(cfg, question, contexts)
        n_tokens = len(backend.encode(backend.format_prompt(messages)))
        if n_tokens <= budget or not contexts:
            return messages
        if len(contexts) > 1:
            contexts.pop()
            continue
        ctx_ids = backend.encode(contexts[0])
        keep = len(ctx_ids) - (n_tokens - budget) - 8
        if keep < 16:
            contexts = []
        else:
            contexts[0] = backend.decode(ctx_ids[:keep])
