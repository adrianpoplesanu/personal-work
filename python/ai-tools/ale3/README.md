# ale3 — ReAct agent from text trajectories

Train a tiny PyTorch GPT by **imitating ReAct-format trajectories**, then run it as a tool-using agent (`Thought` → `Action` → `Observation` → … → `finish`).

## Pipeline

1. **Tokenization** — byte-level (default vocab 256, no BPE merges) on `data/trajectories.txt`
2. **Training** — next-token prediction with windows aligned to `User:` / `Observation:` turns
3. **Agent loop** — sample until `Action: name[args]`, run the tool, append `Observation:`, repeat
4. **Tools** — `calc`, `lookup`, `finish`

Default vocab is 256 on purpose: larger BPE vocabs merge across `?\nThought:` and then agent prompts ending in `?\n` no longer match training token boundaries.

## Requirements

- Python **3.10–3.12** recommended
- PyTorch 2.1+

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

python -m ale3.train --device auto --max-steps 3000
python -m ale3.agent --question "What is 12 + 30?" --device auto
python -m ale3.agent --question "What is the capital of France?" --device auto

# Agent defaults to greedy decoding (temperature 0). Retrain after pulling
# training/config changes — old checkpoints will not match.
#
# Defaults that matter for agents: vocab_size=256 (no BPE boundary bugs),
# block_size=256 (full episode fits in context).

pytest -q
```

## Action format

```
User: What is 12 + 30?
Thought: I should add the numbers with the calculator.
Action: calc[12 + 30]
Observation: 42
Thought: The sum is 42.
Action: finish[42]
```

Supported tools:

| Action | Effect |
|--------|--------|
| `calc[expr]` | Safe arithmetic (`+ - * / ()`) |
| `lookup[query]` | Substring search in `data/knowledge.txt` |
| `finish[answer]` | End the episode |

## Project layout

```
ale3/
  ale3/
    config.py      # TrainConfig, AgentConfig
    tokenizer.py   # byte-level BPE
    model.py       # small GPT + generate_until_action
    train.py       # imitation training + checkpoints
    parse.py       # Action / Thought parsing
    tools.py       # calc, lookup, finish
    agent.py       # ReAct CLI loop
  data/
    trajectories.txt
    knowledge.txt
  tests/
  checkpoints/
```

## Checkpoints

After training, `checkpoints/` contains:

- `tokenizer.json` — BPE merges
- `model.pt` — weights + config

Required by `python -m ale3.agent`.
