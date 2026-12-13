"""Built-in tools for the ReAct agent: calc, lookup, finish."""

from __future__ import annotations

import ast
import operator
from dataclasses import dataclass
from pathlib import Path

from ale3.parse import Action


class ToolError(ValueError):
    """Raised when a tool call is invalid or fails."""


_BIN_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.USub: operator.neg,
}


def _eval_ast(node: ast.AST) -> float:
    if isinstance(node, ast.Expression):
        return _eval_ast(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_eval_ast(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
        left = _eval_ast(node.left)
        right = _eval_ast(node.right)
        return _BIN_OPS[type(node.op)](left, right)
    raise ToolError("only +, -, *, /, parentheses, and numbers are allowed")


def calc(expr: str) -> str:
    """Evaluate a safe arithmetic expression."""
    expr = expr.strip()
    if not expr:
        raise ToolError("empty expression")
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ToolError(f"invalid expression: {expr}") from exc
    value = _eval_ast(tree)
    # Match trajectory style: division results keep a decimal (100/4 -> 25.0).
    if "/" in expr:
        if value == int(value):
            return f"{int(value)}.0"
        return repr(value)
    if value == int(value):
        return str(int(value))
    return repr(value)


def load_knowledge(path: str | Path) -> list[str]:
    text = Path(path).read_text(encoding="utf-8")
    return [line.strip() for line in text.splitlines() if line.strip()]


def lookup(query: str, facts: list[str]) -> str:
    """Return the first knowledge line containing the query (case-insensitive)."""
    q = query.strip().lower()
    if not q:
        raise ToolError("empty lookup query")
    for line in facts:
        if q in line.lower():
            return line
    return "not found"


@dataclass
class ToolResult:
    observation: str
    finished: bool = False
    answer: str | None = None


class ToolRegistry:
    """Dispatch Action calls to calc / lookup / finish."""

    def __init__(self, knowledge_path: str | Path) -> None:
        self.facts = load_knowledge(knowledge_path)

    def run(self, action: Action) -> ToolResult:
        name = action.name
        args = action.args
        if name == "calc":
            return ToolResult(observation=calc(args))
        if name == "lookup":
            return ToolResult(observation=lookup(args, self.facts))
        if name == "finish":
            return ToolResult(observation=args, finished=True, answer=args)
        raise ToolError(f"unknown tool: {name}")
