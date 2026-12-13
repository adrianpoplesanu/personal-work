"""Run a trained GPT as a ReAct agent with tools."""

from __future__ import annotations

import argparse
from pathlib import Path

import torch

from ale3.config import AgentConfig
from ale3.model import GPT
from ale3.parse import extract_action, truncate_at_action
from ale3.tokenizer import BpeTokenizer
from ale3.tools import ToolError, ToolRegistry
from ale3.train import load_model, pick_device


def build_prompt(question: str) -> str:
    return f"User: {question.strip()}\n"


def run_agent(
    model: GPT,
    tokenizer: BpeTokenizer,
    tools: ToolRegistry,
    question: str,
    *,
    max_new_tokens: int,
    max_tool_steps: int,
    temperature: float,
    top_k: int | None,
    device: torch.device,
) -> str:
    """
    ReAct loop: generate until Action, execute tool, append Observation, repeat
    until finish[...] or max_tool_steps.
    """
    transcript = build_prompt(question)
    print(transcript, end="")

    for _ in range(max_tool_steps):
        ids = tokenizer.encode(transcript)
        if len(ids) > model.block_size:
            ids = ids[-model.block_size :]
        idx = torch.tensor([ids], dtype=torch.long, device=device)

        _, new_text = model.generate_until_action(
            idx,
            tokenizer,
            max_new_tokens=max_new_tokens,
            temperature=temperature,
            top_k=top_k,
        )
        continuation = truncate_at_action(new_text)
        if not continuation.strip():
            print("\n[agent stopped: empty generation]")
            break

        if not continuation.endswith("\n"):
            continuation += "\n"
        transcript += continuation
        print(continuation, end="")

        action = extract_action(continuation)
        if action is None:
            print("[agent stopped: no Action line]")
            break

        try:
            result = tools.run(action)
        except ToolError as exc:
            line = f"Observation: error: {exc}\n"
            transcript += line
            print(line, end="")
            continue

        if result.finished:
            print(f"\nFinal answer: {result.answer}")
            break

        line = f"Observation: {result.observation}\n"
        transcript += line
        print(line, end="")
    else:
        print("\n[agent stopped: max tool steps]")

    return transcript


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint-dir", default=AgentConfig.checkpoint_dir)
    parser.add_argument("--knowledge", default=AgentConfig.knowledge_path)
    parser.add_argument("--question", default=AgentConfig.question)
    parser.add_argument("--max-new-tokens", type=int, default=AgentConfig.max_new_tokens)
    parser.add_argument("--max-tool-steps", type=int, default=AgentConfig.max_tool_steps)
    parser.add_argument("--temperature", type=float, default=AgentConfig.temperature)
    parser.add_argument("--top-k", type=int, default=AgentConfig.top_k)
    parser.add_argument("--no-top-k", action="store_true", help="disable top-k filtering")
    parser.add_argument("--seed", type=int, default=AgentConfig.seed)
    parser.add_argument(
        "--device",
        default="auto",
        choices=["auto", "cpu", "cuda", "mps"],
    )
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    device = pick_device(args.device)
    top_k = None if args.no_top_k else args.top_k

    model, tokenizer = load_model(Path(args.checkpoint_dir), device)
    tools = ToolRegistry(args.knowledge)
    run_agent(
        model,
        tokenizer,
        tools,
        question=args.question,
        max_new_tokens=args.max_new_tokens,
        max_tool_steps=args.max_tool_steps,
        temperature=args.temperature,
        top_k=top_k,
        device=device,
    )


if __name__ == "__main__":
    main()
