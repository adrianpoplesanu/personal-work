"""Tests for ReAct Action / Thought parsing."""

from __future__ import annotations

from ale3.parse import extract_action, extract_last_thought, truncate_at_action


def test_extract_action_complete() -> None:
    text = "Thought: add\nAction: calc[12 + 30]\n"
    action = extract_action(text)
    assert action is not None
    assert action.name == "calc"
    assert action.args == "12 + 30"


def test_extract_action_incomplete_ignored() -> None:
    text = "Thought: add\nAction: calc[12 + 30"
    assert extract_action(text) is None


def test_extract_finish() -> None:
    action = extract_action("Action: finish[Paris]\n")
    assert action is not None
    assert action.name == "finish"
    assert action.args == "Paris"


def test_extract_last_thought() -> None:
    text = "Thought: first\nAction: calc[1]\nObservation: 1\nThought: second\n"
    assert extract_last_thought(text) == "second"


def test_truncate_at_action() -> None:
    text = "Thought: x\nAction: lookup[q]\nObservation: should drop\n"
    assert truncate_at_action(text) == "Thought: x\nAction: lookup[q]\n"
