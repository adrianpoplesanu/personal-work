"""Generate grounded question/answer pairs from chunks with the OpenAI API (resumable)."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor, as_completed

from ale4.config import get_paths
from ale4.utils import append_jsonl, read_jsonl

SYSTEM_PROMPT = (
    "You create training data for a question-answering assistant. "
    "Given a passage from a document, write question-answer pairs that can be answered "
    "using only that passage. Always respond with JSON."
)

USER_TEMPLATE = """Passage from {title}:
\"\"\"
{text}
\"\"\"

Write up to {n} diverse question-answer pairs about this passage.
Rules:
- Each question must be answerable from the passage alone and make sense on its own
  (do not say "the passage" or "the text"; name characters, concepts and events explicitly).
- Answers must be faithful to the passage, 1-3 sentences, in plain language.
- Mix factual, explanatory ("why"/"how") and descriptive questions.
- If the passage has no meaningful content (e.g. a table of contents or license text), return an empty list.

Respond as: {{"pairs": [{{"question": "...", "answer": "..."}}]}}"""


def parse_pairs(content: str) -> list[dict]:
    data = json.loads(content)
    pairs = data.get("pairs", []) if isinstance(data, dict) else []
    return [
        {"question": p["question"].strip(), "answer": p["answer"].strip()}
        for p in pairs
        if isinstance(p, dict) and p.get("question") and p.get("answer")
    ]


def make_client(qc: dict):
    """OpenAI client for api.openai.com or any OpenAI-compatible server (Ollama, OpenRouter, ...)."""
    from openai import OpenAI

    api_key = os.environ.get(qc["api_key_env"])
    if not api_key:
        if qc["base_url"] is None:
            raise RuntimeError(f"Set the {qc['api_key_env']} environment variable first.")
        api_key = "not-needed"  # local servers such as Ollama ignore the key
    return OpenAI(api_key=api_key, base_url=qc["base_url"])


def generate_qa(cfg: dict) -> None:
    paths = get_paths(cfg)
    qc = cfg["qa"]
    chunks = read_jsonl(paths.chunks)
    if not chunks:
        raise FileNotFoundError(f"No chunks at {paths.chunks}; run `ale4 ingest` first.")
    if qc["sources"]:
        chunks = [c for c in chunks if c["source"] in set(qc["sources"])]
        if not chunks:
            raise ValueError(f"No chunks match qa.sources={qc['sources']}")

    done: set[str] = set(json.loads(paths.qa_progress.read_text())) if paths.qa_progress.exists() else set()
    todo = [c for c in chunks if c["id"] not in done]
    already = len(chunks) - len(todo)
    if qc["max_chunks"] is not None:
        todo = todo[: max(0, qc["max_chunks"] - already)]
    print(f"{already} of {len(chunks)} chunks already processed, {len(todo)} to go (model: {qc['model']})")
    if not todo:
        return

    client = make_client(qc)

    def request(chunk: dict) -> list[dict]:
        kwargs = {}
        if qc["temperature"] is not None:
            kwargs["temperature"] = qc["temperature"]
        response = client.chat.completions.create(
            model=qc["model"],
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": USER_TEMPLATE.format(title=cfg["title"], text=chunk["text"], n=qc["pairs_per_chunk"])},
            ],
            **kwargs,
        )
        return parse_pairs(response.choices[0].message.content or "{}")

    total_pairs, failures = 0, 0
    with ThreadPoolExecutor(max_workers=qc["workers"]) as pool:
        futures = {pool.submit(request, c): c for c in todo}
        for n, future in enumerate(as_completed(futures), 1):
            chunk = futures[future]
            try:
                pairs = future.result()
            except Exception as exc:  # keep going; failed chunks are retried on the next run
                failures += 1
                print(f"  {chunk['id']}: failed ({exc})")
                continue
            append_jsonl(paths.qa, [{"chunk_id": chunk["id"], "source": chunk["source"], **p} for p in pairs])
            done.add(chunk["id"])
            paths.qa_progress.write_text(json.dumps(sorted(done)))
            total_pairs += len(pairs)
            if n % 10 == 0 or n == len(todo):
                print(f"  {n}/{len(todo)} chunks, {total_pairs} new pairs")

    print(f"Done: {total_pairs} new pairs -> {paths.qa}" + (f" ({failures} chunks failed; rerun to retry)" if failures else ""))
