"""Collect human pairwise preferences between two sampled answers (input for DPO)."""

from __future__ import annotations

import random
import textwrap

from ale4.config import get_paths
from ale4.inference import Assistant, format_sources
from ale4.utils import append_jsonl, read_jsonl


def candidate_questions(cfg: dict) -> list[str]:
    """Generated questions not yet rated, shuffled."""
    paths = get_paths(cfg)
    rated = {r["question"] for r in read_jsonl(paths.prefs)}
    questions = list(dict.fromkeys(r["question"] for r in read_jsonl(paths.qa) if r["question"] not in rated))
    random.Random(cfg["seed"]).shuffle(questions)
    return questions


def sample_pair(assistant: Assistant, question: str, use_rag: bool | None = None) -> dict:
    rc = assistant.cfg["rate"]
    kwargs = {"use_rag": use_rag, "temperature": rc["temperature"], "top_p": rc["top_p"], "max_new_tokens": rc["max_new_tokens"]}
    a, contexts, messages = assistant.answer(question, **kwargs)
    b = assistant.answer(question, **kwargs)[0]
    if b == a:
        b = assistant.answer(question, **kwargs)[0]
    return {"question": question, "messages": messages, "contexts": contexts, "a": a, "b": b}


def preference_rows(sample: dict, choice: str, custom_answer: str | None = None) -> list[dict]:
    """choice: "a" | "b" | "custom" (both bad; `custom_answer` is preferred over both)."""
    base = {"question": sample["question"], "messages": sample["messages"]}
    if choice == "a":
        return [{**base, "chosen": sample["a"], "rejected": sample["b"]}]
    if choice == "b":
        return [{**base, "chosen": sample["b"], "rejected": sample["a"]}]
    if choice == "custom":
        if not custom_answer or not custom_answer.strip():
            raise ValueError("custom choice requires an answer")
        answers = dict.fromkeys([sample["a"], sample["b"]])
        return [{**base, "chosen": custom_answer.strip(), "rejected": r} for r in answers]
    raise ValueError(f"unknown choice {choice!r}")


def _show(label: str, text: str) -> None:
    print(f"\n--- {label} ---")
    print(textwrap.fill(text, width=100) if text else "(empty)")


def rate_cli(cfg: dict, checkpoint: str | None = None) -> None:
    assistant = Assistant(cfg, checkpoint or cfg["rate"]["checkpoint"])
    prefs_path = get_paths(cfg).prefs
    questions = candidate_questions(cfg)
    print(
        f"Rating model {assistant.checkpoint or 'base'}; {len(read_jsonl(prefs_path))} preferences so far.\n"
        "For each question: [1] A is better  [2] B is better  [w] both bad, write your own  "
        "[s] skip  [c] custom question  [q] quit"
    )
    while True:
        question = questions.pop() if questions else input("\nNo generated questions left. Type a question (empty to quit): ").strip()
        if not question:
            return
        sample = sample_pair(assistant, question)
        print("\n" + "=" * 100 + f"\nQ: {question}")
        if sample["contexts"]:
            print("Passages:\n" + format_sources(sample["contexts"], width=150))
        _show("A", sample["a"])
        _show("B", sample["b"])

        while True:
            key = input("\nchoice [1/2/w/s/c/q]> ").strip().lower()
            if key in ("1", "2"):
                rows = preference_rows(sample, "a" if key == "1" else "b")
            elif key == "w":
                custom = input("your answer> ").strip()
                if not custom:
                    continue
                rows = preference_rows(sample, "custom", custom)
            elif key == "s":
                rows = []
            elif key == "c":
                custom_q = input("question> ").strip()
                if custom_q:
                    questions.append(custom_q)
                rows = []
            elif key == "q":
                return
            else:
                continue
            break
        if rows:
            append_jsonl(prefs_path, rows)
            print(f"Saved ({len(read_jsonl(prefs_path))} preferences total)")
