"""Parse Thought / Action lines from ReAct-style model text."""

from __future__ import annotations

import re
from dataclasses import dataclass


_ACTION_RE = re.compile(
    r"^Action:\s*([A-Za-z_][A-Za-z0-9_]*)\[(.*)\]\s*$",
    re.MULTILINE,
)
_THOUGHT_RE = re.compile(r"^Thought:\s*(.*)$", re.MULTILINE)


@dataclass(frozen=True)
class Action:
    name: str
    args: str


def extract_action(text: str) -> Action | None:
    """
    Return the first complete ``Action: name[args]`` line in ``text``.

    Incomplete trailing lines (no closing ``]``) are ignored so generation
    can continue until a full action appears.
    """
    match = _ACTION_RE.search(text)
    if match is None:
        return None
    return Action(name=match.group(1).lower(), args=match.group(2))


def extract_last_thought(text: str) -> str | None:
    """Return the text of the last Thought line, if any."""
    matches = list(_THOUGHT_RE.finditer(text))
    if not matches:
        return None
    return matches[-1].group(1).strip()


def truncate_at_action(text: str) -> str:
    """Keep text through the end of the first complete Action line."""
    match = _ACTION_RE.search(text)
    if match is None:
        return text
    # Include through end of the matched line
    end = match.end()
    # If there is a newline right after, keep it for cleaner transcripts
    if end < len(text) and text[end] == "\n":
        end += 1
    return text[:end]
