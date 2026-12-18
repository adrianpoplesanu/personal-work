"""Load a trained checkpoint (plus the RAG index) and answer questions or continue text."""

from __future__ import annotations

from ale4.config import resolve_checkpoint
from ale4.models.backend import load_backend
from ale4.prompting import fit_messages
from ale4.rag.index import Retriever
from ale4.utils import get_device


class Assistant:
    def __init__(self, cfg: dict, checkpoint: str | None = None):
        self.cfg = cfg
        self.gen = cfg["generate"]
        path = resolve_checkpoint(cfg, checkpoint or self.gen["checkpoint"])
        if path is None and cfg["mode"] == "scratch":
            raise FileNotFoundError("No trained scratch checkpoint found; run `ale4 pretrain` (and `ale4 sft`) first.")
        self.checkpoint = path
        self.backend = load_backend(cfg, path, get_device(cfg["device"]))
        self.backend.model.eval()
        self.retriever = Retriever.load(cfg)

    def _settings(self, temperature, top_p, max_new_tokens) -> tuple[float, float, int]:
        return (
            self.gen["temperature"] if temperature is None else temperature,
            self.gen["top_p"] if top_p is None else top_p,
            self.gen["max_new_tokens"] if max_new_tokens is None else max_new_tokens,
        )

    def build_prompt(self, question: str, use_rag: bool, max_new_tokens: int) -> tuple[list[dict], list[dict]]:
        contexts = []
        if use_rag and self.retriever is not None:
            contexts = self.retriever.search(question, self.cfg["rag"]["top_k"])
        reserve = min(max_new_tokens, self.backend.max_len // 2)
        messages = fit_messages(self.cfg, self.backend, question, [c["text"] for c in contexts], reserve)
        return messages, contexts

    def answer(
        self,
        question: str,
        use_rag: bool | None = None,
        temperature: float | None = None,
        top_p: float | None = None,
        max_new_tokens: int | None = None,
    ) -> tuple[str, list[dict], list[dict]]:
        """Returns (answer, retrieved contexts, prompt messages)."""
        temperature, top_p, max_new_tokens = self._settings(temperature, top_p, max_new_tokens)
        use_rag = self.gen["use_rag"] if use_rag is None else use_rag
        messages, contexts = self.build_prompt(question, use_rag, max_new_tokens)
        text = self.backend.generate(self.backend.format_prompt(messages), max_new_tokens, temperature, top_p)
        return text.strip(), contexts, messages

    def complete(self, prompt: str, temperature=None, top_p=None, max_new_tokens=None) -> str:
        temperature, top_p, max_new_tokens = self._settings(temperature, top_p, max_new_tokens)
        return self.backend.generate(prompt, max_new_tokens, temperature, top_p)


def format_sources(contexts: list[dict], width: int = 200) -> str:
    lines = []
    for i, c in enumerate(contexts, 1):
        snippet = " ".join(c["text"].split())
        snippet = snippet[:width] + ("…" if len(snippet) > width else "")
        lines.append(f"[{i}] {c['id']} (score {c['score']:.2f}): {snippet}")
    return "\n".join(lines)


def chat_cli(cfg: dict, checkpoint: str | None = None, use_rag: bool | None = None) -> None:
    assistant = Assistant(cfg, checkpoint)
    use_rag = cfg["generate"]["use_rag"] if use_rag is None else use_rag
    if use_rag and assistant.retriever is None:
        print("No RAG index found (run `ale4 index`); answering without retrieval.")
    print("Ask a question. Commands: /rag on|off, /sources, /quit")
    last_contexts: list[dict] = []
    while True:
        try:
            question = input("\nyou> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not question:
            continue
        if question in ("/quit", "/exit"):
            return
        if question.startswith("/rag"):
            use_rag = question.endswith("on")
            print(f"RAG {'on' if use_rag else 'off'}")
            continue
        if question == "/sources":
            print(format_sources(last_contexts) or "(no passages used)")
            continue
        text, last_contexts, _ = assistant.answer(question, use_rag=use_rag)
        print(f"bot> {text}")


def generate_cli(cfg: dict, prompt: str, checkpoint: str | None = None, max_new_tokens: int | None = None) -> None:
    assistant = Assistant(cfg, checkpoint)
    print(prompt + assistant.complete(prompt, max_new_tokens=max_new_tokens))
