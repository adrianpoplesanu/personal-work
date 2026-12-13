"""Tests for calc / lookup / finish tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from ale3.parse import Action
from ale3.tools import ToolError, ToolRegistry, calc, lookup


def test_calc_add() -> None:
    assert calc("12 + 30") == "42"


def test_calc_division_matches_trajectories() -> None:
    assert calc("100 / 4") == "25.0"
    assert calc("80 / 2") == "40.0"


def test_calc_precedence() -> None:
    assert calc("20 - 5 * 2") == "10"
    assert calc("(10 + 5) * 2") == "30"


def test_calc_rejects_names() -> None:
    with pytest.raises(ToolError):
        calc("__import__('os').system('ls')")


def test_lookup(tmp_path: Path) -> None:
    path = tmp_path / "knowledge.txt"
    path.write_text("Paris is the capital of France.\nBerlin is the capital of Germany.\n")
    facts = path.read_text().splitlines()
    assert "Paris" in lookup("capital of France", facts)
    assert lookup("Atlantis", facts) == "not found"


def test_registry_finish(tmp_path: Path) -> None:
    path = tmp_path / "knowledge.txt"
    path.write_text("x\n")
    tools = ToolRegistry(path)
    result = tools.run(Action(name="finish", args="42"))
    assert result.finished is True
    assert result.answer == "42"


def test_registry_unknown(tmp_path: Path) -> None:
    path = tmp_path / "knowledge.txt"
    path.write_text("x\n")
    tools = ToolRegistry(path)
    with pytest.raises(ToolError, match="unknown tool"):
        tools.run(Action(name="hack", args="1"))
